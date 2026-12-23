# SLM-1 public evaluation suites

`run_oss_2col_eval.py` scores four suites: 459 documents, 1,630 labeled entities and
127 clean documents. Every personal detail in these files is **fictitious**. The suites contain
no real customer, patient or employee records.

| Suite | Docs | Clean docs | Origin | License |
|---|---:|---:|---|---|
| `holdout.jsonl` (`en_agent_traces`) | 150 | — | Derived from [AgnostAI/agnost-pii `benchmark/data/agent_traces.jsonl`](https://github.com/AgnostAI/agnost-pii/blob/main/benchmark/data/agent_traces.jsonl), records `agent-150` to `agent-299`, with e-mail domains changed (see below) | MIT, © 2026 Agnost Tech Inc |
| `holdout.jsonl` (`ph_*`) | 120 | — | Synthetic Philippine agent traces, Taglish chat, dialects and hard negatives written by BYC Labs | MIT |
| `codex_blind_adversarial.jsonl` | 120 | 40 | AI-generated synthetic adversarial cases (OpenAI Codex) | MIT |
| `claude_blind_final.jsonl` | 60 | 15 | AI-generated synthetic Viber, BPO OCR, dialect and hard-negative cases (Claude) | MIT |
| `organic_wiki_ph.jsonl` | 9 | 9 | Excerpts of Tagalog Wikipedia articles, unlabeled | **CC BY-SA 4.0**, see [organic_wiki_ph.LICENSE.md](organic_wiki_ph.LICENSE.md) |

`holdout.jsonl` has 63 clean documents across both parts.

## How the suites relate to training

- **No suite was used in gradient training.** The training corpora were deduplicated against
  every suite by SHA-256.
- **`holdout.jsonl` was never used in training, validation or tuning.** AgnostAI's 300-record
  `agent_traces.jsonl` was split in half at the start. Records `agent-150` to `agent-299` are
  in `holdout.jsonl`. Records `agent-0` to `agent-149` went into an internal validation set,
  used only to select the best checkpoint and to inspect errors. Both halves come from the
  same upstream generator, so this slice is held out but not out-of-distribution.
- **`codex_blind_adversarial.jsonl` is not fully blind for the released model.** It was
  generated as a blind exam, then also served as an adversarial development set in earlier
  training rounds, including threshold experiments. Read its scores as development-set results.
- **`claude_blind_final.jsonl` was generated blind** and used only as a final exam.
- **Thresholds.** The released model ships the upstream AgnostAI/agnost-pii `thresholds.json`
  unchanged. No threshold was tuned on any suite for this release.

## How the labels were checked

The two AI-generated suites were verified by program: every span aligns to exact character
offsets with no unmatched spans, records pass schema checks, and documents were deduplicated
against the training corpora. Labels were spot-checked during error analysis. They were
**not** fully re-annotated by people, so some label errors may remain.

## Fake credentials and identifiers

Some records contain values shaped like real secrets and IDs, so that the detector can be
tested on them:

- **API keys.** 21 strings shaped like OpenAI project keys (`sk-proj-…`) and 23 shaped
  like Stripe live keys (`sk_live_…`). All 44 come from the upstream AgnostAI records,
  which publish them the same way. They are random fixtures and grant no access.
- **E-mail addresses.** Addresses in `holdout.jsonl` and `claude_blind_final.jsonl` were
  moved to the reserved domains `example.com`, `example.net` and `example.org`, with label
  offsets adjusted. This includes the records derived from AgnostAI. None was collected from anyone. Do not send mail to them.
- **Phone numbers and government IDs.** Most numbers use reserved or patterned ranges,
  such as `0917 555 01xx`, `09xx 000 41xx` and the UK drama range `0114 496 0xxx`. ID
  numbers are well formed but invented.

Secret scanners will flag these files. `.github/secret_scanning.yml` and `.gitleaks.toml`
exclude this directory. Report a value only if you believe it is a real credential. See
`SECURITY.md`.

## Known evaluation sensitivity

Scores depend on surface details of the test data. Moving the e-mail addresses to reserved
domains changed strict entity recall by about 0.1 points. Treat the published numbers as
specific to these suites.
