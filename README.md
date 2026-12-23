![SLM-1: a compact language model that protects personal data. Open source, by BYC Labs. A document with name, birth date, ID number and phone masked, and a health diagnosis flagged as sensitive. 46.8 MB, runs on CPU.](https://raw.githubusercontent.com/byc-labs/slm-1/main/docs/assets/slm-1.jpeg)

# SLM-1 v1.0

SLM-1 detects personal information in Philippine text on a local CPU. The FP32 ONNX file is 122.5 MB. The SLM-1 SDK uses ONNX Runtime, Tokenizers and NumPy. It needs no PyTorch, upstream Python wrapper or model service.

## Run SLM-1

From a clone of this repository, use Python 3.10 or later (the recorded runs used 3.12). Download the weights first, as described in [models/README.md](models/README.md).

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[download]"
.venv/bin/hf download byc-labs/slm-1 --local-dir models/ph-pii-base-32m
.venv/bin/python - <<'PYTHON'
from ph_pii_base import PHRedactor
model = PHRedactor("models/ph-pii-base-32m", precision="fp32")
masked, spans = model.redact("Contact demo@example.invalid")
assert spans and "demo@example.invalid" not in masked
PYTHON
```

The SDK is published on PyPI as `solomon-slm-1` (`pip install solomon-slm-1`) and imports as `ph_pii_base`.

To run SLM-1 as a container with a small HTTP service, see [docs/DOCKER.md](docs/DOCKER.md).

Use `detect_raw()` for model spans. Use `detect()` to add Philippine rules for IDs, phones and labeled secrets. The SDK merges overlaps. Use `redact_value()` for nested JSON. `analyze_dpa()` flags sensitive contexts for review. It does not block transfers. Keep input, matches and output out of logs.

## Public benchmark

The four suites contain 459 documents, 1,630 labeled entities and 127 clean documents. Both columns use the same decoder, thresholds and overlapping windows within each precision. Only the SDK column adds validators.

| Metric | Raw weights only | Weights + MIT SLM-1 SDK |
|---|---:|---:|
| FP32 · Character F2 | 0.9706 | 0.9766 |
| FP32 · Strict entity recall | 91.72% | 93.44% |
| FP32 · At least 95% coverage | 92.82% | 94.48% |
| FP32 · Trailing-digit partial leaks | 4 | 1 |
| FP32 · Clean documents flagged | 12/127 | 14/127 |
| FP32 · Median detection time | 9.929 ms | 10.223 ms |
| INT8 · Character F2 | 0.9704 | 0.9765 |
| INT8 · Strict entity recall | 91.53% | 93.31% |
| INT8 · At least 95% coverage | 92.58% | 94.29% |
| INT8 · Trailing-digit partial leaks | 4 | 0 |
| INT8 · Clean documents flagged | 12/127 | 14/127 |
| INT8 · Median detection time | 7.491 ms | 7.964 ms |

Strict recall requires every character in an entity, including spaces. Character F2 gives recall more weight than precision. F2 and the 95% measure exclude whitespace. A trailing-digit partial leak means a numeric entity was partly masked and its last two digits remained visible. Zero on that measure still leaves 109 incompletely covered entities for the INT8 SDK. Review sensitive output before release.

The recorded run used an Apple M2, four CPU threads and ONNX Runtime 1.32.0. Each suite had five warmups. Timing covers detection only. The download above includes SLM-1Q (INT8), so the script runs both precisions.

A reproduction on an Intel Core i7-10750H (x86_64, Linux, ONNX Runtime 1.32.0) matched every FP32 accuracy figure and both INT8 strict-recall figures. Three INT8 figures differed slightly: at-least-95% coverage was 92.70% raw and 94.42% with the SDK, raw character F2 was 0.9703, and raw trailing-digit partial leaks were 3. INT8 kernels round differently across CPU architectures. Detection times depend on the host.

After the table was recorded, the last four e-mail addresses in `holdout.jsonl` were moved to reserved domains. In the x86 reproduction this left every strict-recall figure unchanged and raised FP32 character F2 by 0.0001 and FP32 at-least-95% coverage by 0.06 points.

```sh
.venv/bin/python benchmarks/run_oss_2col_eval.py
```

The script writes `oss_2col_eval_results.json` for `holdout`, `codex_blind_adversarial`, `claude_blind_final` and `organic_wiki_ph`.

No suite was used in gradient training. `codex_blind_adversarial` also served as a development set in earlier training rounds, so read its share of these numbers as development-set results. The two AI-generated suites were verified by program and spot-checked, not fully re-annotated by people. See [benchmarks/eval-suites/README.md](benchmarks/eval-suites/README.md).

## License and use

Keep the MIT `LICENSE` and `NOTICE` with the SDK and weights. SLM-1 derives from AgnostAI/agnost-pii and jhu-clsp/ettin-encoder-32m. The evaluation includes synthetic examples, records derived from AgnostAI's MIT benchmark and Tagalog Wikipedia excerpts. E-mail addresses in the suites were moved to reserved example domains. `organic_wiki_ph.jsonl` is licensed CC BY-SA 4.0, not MIT. See [benchmarks/eval-suites/README.md](benchmarks/eval-suites/README.md).

**Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md) before relying on SLM-1.** Simple obfuscation, such as zero-width characters or spaced-out digits, defeats detection, and `redact_value()` does not mask dictionary keys. Normalize untrusted text first and keep a second control for sensitive data.

Report security issues as described in [SECURITY.md](SECURITY.md). To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Authors and citation

SLM-1 is by Joseph "Joe" Josue (model lead and primary author), with Paul Soliman and Jason Cruz, at BYC Labs. It is fine-tuned from [AgnostAI/agnost-pii](https://huggingface.co/AgnostAI/agnost-pii), which is fine-tuned from [jhu-clsp/ettin-encoder-32m](https://huggingface.co/jhu-clsp/ettin-encoder-32m). Their full MIT license texts are in `NOTICE`. See [AUTHORS.md](AUTHORS.md) for credits and BibTeX, and [CITATION.cff](CITATION.cff) for citation metadata.

SLM-1 is a DPA-PH Aligned Technical Control / Privacy-Enhancing Technology (PET). It supports work under RA 10173, RA 11166, RA 11036, NPC Advisory No. 2024-04 and NPC Circular No. 2026-01 (Sec. 4 & 14). It does not confer automatic legal compliance or NPC certification.
