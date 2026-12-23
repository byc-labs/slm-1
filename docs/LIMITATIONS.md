# SLM-1 v1.0: limitations and acceptable use

SLM-1 is a detection aid. It lowers the amount of personal information that leaves a system.
It does not guarantee that all of it is found. Read this page before you rely on it.

## Acceptable use

Use SLM-1 to find and mask personal information in text you are allowed to process: logs,
tickets, prompts, exports and test data.

Do not use it:
- as the only safeguard for sensitive personal information, or as proof of legal compliance;
- to decide anything about a person, such as eligibility, employment or credit;
- to identify, profile, track or re-identify people, or to harvest personal data from text;
- to test how to slip personal data past someone else's controls.

SLM-1 does not confer compliance with RA 10173 or any other law, and it is not certified by the
National Privacy Commission. The organization that processes the data stays accountable.

## Measured accuracy

On the four public suites, with the SDK rules, the model fully covers about 93.4% of labeled
entities and flags 14 of 127 clean documents. See the README for the full table. These numbers
describe those suites only. One suite also served as a development set, and the AI-generated
suites were not fully re-labeled by people. See `benchmarks/eval-suites/README.md`.

## Simple obfuscation defeats detection

`security/robustness_eval.py` rewrites each labeled entity with a simple trick and counts how
many rewritten entities are still fully covered. Results for FP32 with the SDK rules (INT8 is
within one point):

| Rewrite applied to each entity | Entities | Covered before | Covered after |
|---|---:|---:|---:|
| Zero-width space every three characters | 1,629 | 94.4% | 2.3% |
| `@` and `.` written as `[at]` and `[dot]` (e-mail) | 196 | 97.4% | 0.0% |
| A space between every character (values with digits) | 1,008 | 96.3% | 36.5% |
| Full-width digits | 1,008 | 96.3% | 46.4% |
| A line break inside the value | 1,570 | 94.6% | 63.0% |
| Dots in place of hyphens and spaces (values with digits) | 588 | 97.6% | 65.8% |
| Upper case | 943 | 91.2% | 77.0% |
| Cyrillic look-alike letters | 911 | 92.2% | 78.7% |

What this means:
- **SLM-1 does not stop a person who wants to hide data.** It is built for accidental
  exposure, not for an adversary.
- **Normalize text before detection.** Apply Unicode NFKC and remove zero-width and other
  invisible characters. That undoes the zero-width and full-width rewrites. The SDK does not do
  this for you in v1.0.
- Encoded data (Base64, hex, URL-encoded text other than `%2B` phone prefixes, images, archives)
  is not decoded or inspected.

## Gaps in JSON handling (`redact_value`)

- **Dictionary keys are not masked.** `{"maria@example.com": 1}` comes back unchanged.
- **Numbers are scanned only under a known field name.** `{"mobile": 639175550123}` is masked;
  `{"contact": 639175550123}` is not.
- **Only `dict`, `list` and `str` are walked.** Tuples, sets, bytes and custom objects pass
  through unmasked.
- **Very deep nesting raises `RecursionError`.** Nothing leaks, but the call fails. Limit nesting
  depth before you call it on untrusted input.
- **Text that already contains a placeholder is not told apart.** Input `[EMAIL_1]` stays as it
  is, next to placeholders the SDK creates.

## Resource use

- **There is no input-size limit.** Detection time grows in step with input length: about
  0.17 ms per character on a 2020 laptop CPU, so one megabyte of text takes minutes. A service
  must cap request size and set a timeout.
- The rules were tested against crafted inputs up to 80,000 characters. Time grew about in step
  with size and no pattern stalled (`tests/test_resource_use.py`).
- Each `PHRedactor` loads a model into memory. Reuse one instance.

## Other limits

- Trained for Philippine English, Tagalog, Taglish and several regional languages. Other
  languages and scripts are untested.
- Inputs are processed in overlapping windows of 512 tokens. A very long entity that crosses a
  window boundary can be split.
- The rules check the shape of Philippine IDs, not whether an ID is real or belongs to anyone.
- `analyze_dpa()` flags sensitive contexts for review. It does not block anything.
- INT8 results differ slightly between CPU architectures.
- Returned spans and masked text can still contain personal information. Keep input, spans and
  output out of logs.

## The weights

The published files are SafeTensors and ONNX, which hold tensors and a computation graph, not
executable code. They contain no file paths, custom operators or external data references. The
model labels tokens and cannot generate text, so it cannot be prompted to recite training data.
Whether an attacker could infer that a given text was in the training set has not been tested.

## Reporting

Report a bypass that exposes personal data, or an input that crashes or stalls the SDK, privately:
see [SECURITY.md](../SECURITY.md). Use invented data only.
