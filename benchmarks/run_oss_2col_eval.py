"""Compare the base ONNX decoder with the same decoder plus the MIT PH rules."""
import argparse
import json
import platform
import subprocess
import sys
from collections import Counter
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import numpy as np
import onnxruntime as ort
import tokenizers

ZONE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ZONE))
import ph_pii_base

SUITES = ("holdout", "codex_blind_adversarial", "claude_blind_final", "organic_wiki_ph")


def score_document(doc, predictions):
    text = doc["text"]
    gold, ignore, mask = (bytearray(len(text)) for _ in range(3))
    for start, end, _ in predictions:
        mask[start:end] = b"\x01" * (end - start)
    counts = Counter(docs=1)
    for span in doc.get("spans", []):
        start, end, cat = span["start"], span["end"], span["cat"]
        if cat == "IGNORE":
            ignore[start:end] = b"\x01" * (end - start)
            continue
        gold[start:end] = b"\x01" * (end - start)
        chars = [i for i in range(start, end) if not text[i].isspace()]
        if not chars:
            continue
        counts["entities"] += 1
        counts["strict"] += all(mask[start:end])
        covered = sum(mask[i] for i in chars)
        counts["at_least_95"] += 100 * covered >= 95 * len(chars)
        digits = [i for i in chars if text[i].isdigit()]
        numeric = len(digits) >= 4 or cat in {"ID_NUMBER", "PHONE", "SECRET", "ACCOUNT", "CARD"}
        if numeric and covered and len(digits) >= 2 and not any(mask[i] for i in digits[-2:]):
            counts["trailing_digit_partial_leaks"] += 1
    for i, char in enumerate(text):
        if char.isspace():
            continue
        if gold[i]:
            counts["gold"] += 1
            counts["tp"] += mask[i]
        elif mask[i] and not ignore[i]:
            counts["fp"] += 1
    if not counts["gold"]:
        counts["clean_docs"] += 1
        counts["clean_doc_fps"] += counts["fp"] > 0
    return counts


def summarize(c, times):
    tp, gold, fp, n = c["tp"], c["gold"], c["fp"], c["entities"]
    return dict(docs=c["docs"], tp=tp, gold=gold, fp=fp,
                char_f2=5 * tp / (4 * gold + tp + fp) if gold else None,
                entities=n, strict=c["strict"], at_least_95=c["at_least_95"],
                strict_entity_recall=c["strict"] / n if n else None,
                entity_recall_95=c["at_least_95"] / n if n else None,
                trailing_digit_partial_leaks=c["trailing_digit_partial_leaks"],
                clean_doc_fps=c["clean_doc_fps"], clean_docs=c["clean_docs"],
                median_ms=round(median(times) / 1_000_000, 3))


def evaluate(detect, suites):
    results, totals, timings = {}, Counter(), []
    for name, docs in suites.items():
        for doc in docs[:5]:
            detect(doc["text"])
        counts, times = Counter(), []
        for doc in docs:
            start = perf_counter_ns()
            predictions = detect(doc["text"])
            times.append(perf_counter_ns() - start)
            counts.update(score_document(doc, predictions))
        results[name] = summarize(counts, times)
        totals.update(counts)
        timings.extend(times)
    results["all"] = summarize(totals, timings)
    return results


def cpu_name():
    if sys.platform == "darwin":
        info = subprocess.run(["system_profiler", "SPHardwareDataType"], capture_output=True, text=True)
        for line in info.stdout.splitlines():
            if line.strip().startswith("Chip:"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--int8", type=Path, help="Optional path to model.int8.onnx")
    parser.add_argument("--output", type=Path, default=Path("oss_2col_eval_results.json"))
    args = parser.parse_args()
    if Path(ph_pii_base.__file__).resolve().parent != ZONE / "ph_pii_base":
        raise RuntimeError("Expected the bundled ph_pii_base package")
    suites = {}
    for name in SUITES:
        path = ZONE / "benchmarks" / "eval-suites" / f"{name}.jsonl"
        with path.open(encoding="utf-8") as stream:
            suites[name] = [json.loads(line) for line in stream if line.strip()]
    report = dict(hardware=cpu_name(), onnxruntime=ort.__version__, numpy=np.__version__,
                  tokenizers=tokenizers.__version__, intra_op_num_threads=4, warmup_per_suite=5)
    for precision in ("fp32", "int8"):
        model = ph_pii_base.PHRedactor(ZONE / "models/ph-pii-base-32m", precision=precision,
                                      onnx_path=args.int8 if precision == "int8" else None)
        report[precision] = {}
        for column, detect in (("raw", model.detect_raw), ("sdk", model.detect)):
            report[precision][column] = evaluate(detect, suites)
            print(precision, column, report[precision][column]["all"], flush=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
