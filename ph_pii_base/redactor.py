"""Local Philippine PII detection with ONNX Runtime and base PH rules."""
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .ph_fields import ph_contextual_field_rule, ph_field_rule
from .ph_spi import tag_spi_domains
from .ph_validators import detect_ph_validators


def _merge_spans(base_spans, extra_spans):
    """Union overlaps, including chains. Prefer a validator's category."""
    ordered = [(s, e, c, False) for s, e, c in base_spans]
    ordered.extend((s, e, c, True) for s, e, c in extra_spans)
    merged = []
    for start, end, category, rule in sorted(ordered, key=lambda span: span[0]):
        if merged and start < merged[-1][1]:
            start, previous_end, previous_category = merged.pop()
            end = max(end, previous_end)
            if not rule:
                category = previous_category
        merged.append((start, end, category))
    return merged


class PHRedactor:
    def __init__(self, model_dir, precision="fp32", onnx_path=None, max_length=512,
                 stride=64, intra_op_num_threads=4):
        if precision not in ("fp32", "int8"):
            raise ValueError("precision must be fp32 or int8")
        if not 0 <= stride < max_length - 2:
            raise ValueError("stride must be nonnegative and smaller than max_length - 2")
        root = Path(model_dir)
        if onnx_path is None:
            filename = "model.onnx" if precision == "fp32" else "model.int8.onnx"
            onnx_path = root / "onnx" / filename
        options = ort.SessionOptions()
        options.intra_op_num_threads = intra_op_num_threads
        self.session = ort.InferenceSession(str(onnx_path), options, providers=["CPUExecutionProvider"])
        self.tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=max_length, stride=stride)
        config = json.loads((root / "config.json").read_text(encoding="utf-8"))
        self.labels = {int(i): label for i, label in config["id2label"].items()}
        self.thresholds = json.loads((root / "thresholds.json").read_text(encoding="utf-8"))
        self.profile = "ph-dpa"

    def _window_spans(self, text, window):
        ids = np.asarray([window.ids], dtype=np.int64)
        inputs = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
        logits = self.session.run(None, inputs)[0][0]
        winners = logits.argmax(axis=1)
        confidence = 1 / np.exp(logits - logits.max(axis=1, keepdims=True)).sum(axis=1)

        # A window can start inside an entity. Keep its visible portion.
        category = None
        scores = []
        for i, (left, right) in enumerate(window.offsets):
            label = self.labels[winners[i]] if right > left else "O"
            prefix, _, kind = label.partition("-")
            if category and (kind != category or prefix in ("B", "S")):
                yield from self._entity(text, start, end, category, scores)
                category = None
            if prefix == "O":
                continue
            if category is None:
                start, end, category, scores = left, right, kind, []
            end = max(end, right)
            scores.append(float(confidence[i]))
            if prefix in ("E", "S"):
                yield from self._entity(text, start, end, category, scores)
                category = None
        if category:
            yield from self._entity(text, start, end, category, scores)

    def _entity(self, text, start, end, category, scores):
        if sum(scores) / len(scores) >= self.thresholds.get(category, 0):
            while start < end and text[start].isspace():
                start += 1
            while end > start and text[end - 1].isspace():
                end -= 1
            if end > start:
                yield start, end, category

    def detect_raw(self, text: str):
        """Decode BIOES spans with the model thresholds and no field or validator rules."""
        if not text.strip():
            return []
        first = self.tokenizer.encode(text)
        spans = (span for window in (first, *first.overflowing)
                 for span in self._window_spans(text, window))
        return _merge_spans(spans, ())

    def detect(self, text: str):
        return _merge_spans(self.detect_raw(text), detect_ph_validators(text))

    def redact(self, text: str, field: str | None = None):
        category = ph_field_rule(field)
        if category and text.strip():
            return f"[{category}_1]", [(0, len(text), category)]
        spans = self.detect(text)
        out, last, counts, val_map = [], 0, {}, {}
        for s, e, cat in spans:
            out.append(text[last:s])
            key = (cat, text[s:e])
            if key not in val_map:
                counts[cat] = counts.get(cat, 0) + 1
                val_map[key] = f"[{cat}_{counts[cat]}]"
            out.append(val_map[key])
            last = e
        out.append(text[last:])
        return "".join(out), spans

    def redact_value(self, value, field: str | None = None, parent_field: str | None = None):
        """Mask nested JSON values, including JSON stored in strings.

        `parent_field` is the key of the object that holds `field`. It decides whether a bare
        `name` or `address` key refers to a person (`customer.name`) or not (`branch.name`).
        """
        if isinstance(value, dict):
            return {k: self.redact_value(v, str(k), field) for k, v in value.items()}
        if isinstance(value, list):
            return [self.redact_value(v, field, parent_field) for v in value]
        if isinstance(value, str):
            if value.lstrip().startswith(("{", "[")):
                try:
                    parsed = json.loads(value)
                except json.JSONDecodeError:
                    pass
                else:
                    return json.dumps(self.redact_value(parsed, field, parent_field), ensure_ascii=False)
            category = ph_contextual_field_rule(field, parent_field)
            if category and value.strip():
                return f"[{category}_1]"
            return self.redact(value)[0]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            category = ph_contextual_field_rule(field, parent_field)
            if category:
                return f"[{category}_1]"
        return value

    def analyze_dpa(self, text: str):
        masked, spans = self.redact(text)
        ph_subtypes = detect_ph_validators(text, return_ph_subtype=True)
        has_person = any(c in ("NAME", "ID_NUMBER", "EMAIL", "PHONE", "ONLINE_ID") for _, _, c in spans)
        spi_domains = tag_spi_domains(text, has_person_entity=has_person)
        phones = {"PH_MOBILE", "PH_LANDLINE", "PH_MOBILE_SPOKEN"}
        spi_ids = sorted({st for _, _, _, st in ph_subtypes if st.startswith("PH_") and st not in phones})
        return {
            "profile": self.profile,
            "masked_text": masked,
            "spans": spans,
            "spi_id_types": spi_ids,
            "spi_context_domains": spi_domains,
            "requires_spi_policy_action": bool(spi_ids or spi_domains),
        }
