"""Fail if a fresh benchmark run falls below the published figures.

Run benchmarks/run_oss_2col_eval.py first. INT8 figures differ slightly between CPU
architectures, so a small tolerance is allowed. Usage: python benchmarks/check_regression.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 0.003      # absolute drop allowed in F2 and recall
EXTRA_CLEAN_FPS = 1    # extra clean documents flagged allowed
EXTRA_LEAKS = 1        # extra trailing-digit partial leaks allowed
# Metrics where a higher value is worse, with the increase each one may show.
UPPER_BOUNDS = {"clean_doc_fps": EXTRA_CLEAN_FPS, "trailing_digit_partial_leaks": EXTRA_LEAKS}


def pooled(suites):
    if "all" in suites:
        return suites["all"]
    parts = [v for v in suites.values() if isinstance(v, dict) and "gold" in v]
    tp, gold, fp = (sum(p[k] for p in parts) for k in ("tp", "gold", "fp"))
    precision, recall = tp / (tp + fp), tp / gold
    entities = sum(p["entities"] for p in parts)
    return {
        "char_f2": 5 * precision * recall / (4 * precision + recall),
        "strict_entity_recall": sum(p["strict"] for p in parts) / entities,
        "entity_recall_95": sum(p["at_least_95"] for p in parts) / entities,
        "clean_doc_fps": sum(p["clean_doc_fps"] for p in parts),
        "trailing_digit_partial_leaks": sum(p["trailing_digit_partial_leaks"] for p in parts),
    }


def main():
    published = json.loads((ROOT / "benchmarks" / "published_results.json").read_text(encoding="utf-8"))
    fresh = json.loads((ROOT / "oss_2col_eval_results.json").read_text(encoding="utf-8"))
    failures = []
    for precision in ("fp32", "int8"):
        if precision not in fresh:
            print(f"{precision}: not run, skipped")
            continue
        for column in ("raw", "sdk"):
            got, want = pooled(fresh[precision][column]), published[precision][column]
            for metric, target in want.items():
                value = got[metric]
                if metric in UPPER_BOUNDS:
                    ok = value <= target + UPPER_BOUNDS[metric]
                else:
                    ok = value >= target - TOLERANCE
                print(f"{'ok  ' if ok else 'FAIL'} {precision} {column:3s} {metric:28s} {value:.4f} (published {target})")
                if not ok:
                    failures.append((precision, column, metric))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
