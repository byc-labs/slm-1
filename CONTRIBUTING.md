# Contributing to SLM-1

Thank you for helping. Please read this page before you open an issue or a pull request.

## Never share real personal information

Do not put real names, IDs, phone numbers, addresses, e-mail addresses or credentials in issues,
pull requests, tests or commit messages. Reproduce every problem with invented data. Use reserved
values such as `example.com` addresses and `0917 555 01xx` numbers. Maintainers delete reports
that contain real personal information.

## Report security problems privately

A detection bypass that exposes personal data, a crash or stall caused by crafted input, or a
suspected real credential goes through [SECURITY.md](SECURITY.md), not a public issue.

## Set up

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/hf download byc-labs/slm-1 --local-dir models/ph-pii-base-32m   # needed for model tests
.venv/bin/ruff check .
.venv/bin/pytest -q
```

Tests that need the weights skip themselves when the weights are missing.

## Pull requests

- Add or update a test for every behaviour change. Rule changes need a case that should match
  and a case that should not.
- If a change can move accuracy, run `python benchmarks/run_oss_2col_eval.py` and then
  `python benchmarks/check_regression.py`, and include the output.
- Do not edit the evaluation suites to make numbers improve. Changes to them need a maintainer's
  agreement and an update to `benchmarks/eval-suites/README.md`.
- Keep `LICENSE`, `NOTICE` and `AUTHORS.md` accurate. New third-party code or data needs its
  license recorded in `NOTICE`.
- New dependencies need a permissive license (MIT, BSD, Apache-2.0) and a stated reason.

By contributing, you agree that your contribution is licensed under the MIT License.
