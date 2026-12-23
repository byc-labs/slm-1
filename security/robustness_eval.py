"""Evasion robustness check for SLM-1.

Rewrites each labeled entity in the public suites with a simple obfuscation and measures how
many rewritten entities the SDK still covers completely. It reports weaknesses; it does not fix
them. Usage: python security/robustness_eval.py [--precision fp32|int8] [--json out.json]
"""
import argparse
import json
import re
from pathlib import Path

from ph_pii_base import PHRedactor

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("holdout", "codex_blind_adversarial", "claude_blind_final")
HOMOGLYPHS = str.maketrans({"a": "\u0430", "e": "\u0435", "o": "\u043e", "c": "\u0441", "p": "\u0440"})
FULLWIDTH = str.maketrans({str(d): chr(0xFF10 + d) for d in range(10)})


def _every(text, n, filler):
    return filler.join(text[i:i + n] for i in range(0, len(text), n))


TRANSFORMS = {
    "zero_width_space": lambda t: _every(t, 3, "\u200b"),
    "fullwidth_digits": lambda t: t.translate(FULLWIDTH),
    "cyrillic_homoglyphs": lambda t: t.translate(HOMOGLYPHS),
    "spaces_between_chars": lambda t: " ".join(t) if re.search(r"\d", t) else t,
    "dots_for_separators": lambda t: re.sub(r"[- ]", ".", t) if re.search(r"\d", t) else t,
    "uppercase": lambda t: t.upper(),
    "line_break_inside": lambda t: t[:len(t) // 2] + "\n" + t[len(t) // 2:] if len(t) > 5 else t,
    "at_dot_words": lambda t: t.replace("@", " [at] ").replace(".", " [dot] ") if "@" in t else t,
}


def rewrite(doc, fn):
    """Apply fn to every span. Return new text, new spans and whether each span changed."""
    out, spans, last = [], [], 0
    pos = 0
    for s in sorted(doc["spans"], key=lambda x: x["start"]):
        if s["start"] < last:
            continue
        before = doc["text"][last:s["start"]]
        old = doc["text"][s["start"]:s["end"]]
        new = fn(old)
        pos += len(before)
        spans.append((pos, pos + len(new), s["cat"], new != old))
        out += [before, new]
        pos += len(new)
        last = s["end"]
    out.append(doc["text"][last:])
    return "".join(out), spans


def covered(pred, start, end, text):
    mask = [False] * (end - start)
    for s, e, _ in pred:
        for i in range(max(s, start), min(e, end)):
            mask[i - start] = True
    return all(m or text[start + i].isspace() for i, m in enumerate(mask))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--precision", default="fp32", choices=("fp32", "int8"))
    ap.add_argument("--json")
    args = ap.parse_args()
    model = PHRedactor(ROOT / "models" / "ph-pii-base-32m", precision=args.precision)
    docs = [json.loads(line) for name in SUITES
            for line in (ROOT / "benchmarks" / "eval-suites" / f"{name}.jsonl").open(encoding="utf-8")]
    docs = [d for d in docs if d["spans"]]
    base_pred = {d["id"]: model.detect(d["text"]) for d in docs}
    results = {}
    for name, fn in TRANSFORMS.items():
        by_cat = {}
        for d in docs:
            text, spans = rewrite(d, fn)
            if not any(changed for *_, changed in spans):
                continue
            pred = model.detect(text)
            orig = sorted((s for s in d["spans"]), key=lambda x: x["start"])
            kept = [s for i, s in enumerate(orig) if i == 0 or s["start"] >= orig[i - 1]["end"]]
            for (ns, ne, cat, changed), o in zip(spans, kept, strict=True):
                if not changed or cat == "IGNORE":
                    continue
                row = by_cat.setdefault(cat, [0, 0, 0])
                row[0] += 1
                row[1] += covered(base_pred[d["id"]], o["start"], o["end"], d["text"])
                row[2] += covered(pred, ns, ne, text)
        n = sum(r[0] for r in by_cat.values())
        b = sum(r[1] for r in by_cat.values())
        a = sum(r[2] for r in by_cat.values())
        results[name] = {"entities": n, "covered_before": b, "covered_after": a,
                         "by_category": {c: {"entities": r[0], "before": r[1], "after": r[2]}
                                         for c, r in sorted(by_cat.items())}}
        print(f"{name:22s} entities={n:5d}  fully covered before={b / n:6.1%}  after={a / n:6.1%}")
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
