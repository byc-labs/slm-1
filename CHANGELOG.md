# Changelog

## 1.0.0

First public release.

- SLM-1 (FP32) and SLM-1Q (INT8) weights, hosted at https://huggingface.co/byc-labs/slm-1.
- SLM-1 SDK (`ph_pii_base`, on PyPI as `solomon-slm-1`): model decoding, Philippine ID, phone, secret, birth-date and address
  rules, nested JSON masking and sensitive-context tagging.
- Four public evaluation suites and a two-column benchmark runner.
- `tokenizers` is limited to versions below 1.0, which removed a method the SDK calls.

Known limitations are listed in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).
