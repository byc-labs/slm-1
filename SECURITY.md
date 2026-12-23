# Security policy

## Report a vulnerability

Use GitHub's **Report a vulnerability** button on the Security tab of this repository. Do not open a
public issue for a suspected vulnerability, a detection bypass that exposes personal data, or a
credential you believe is real.

Never include real personal information in a report. Reproduce the problem with invented data.

## Scope

- The `ph_pii_base` SDK, the benchmark runner and the published SLM-1 / SLM-1Q (INT8) weights.
- Missed detections, partial masking, and inputs that crash or stall the SDK.

SLM-1 is a detection aid. It does not guarantee that every personal detail is found. Review output before
release. SLM-1 does not confer legal compliance or NPC certification.

Known weaknesses, including simple obfuscations that defeat detection, are documented in
[docs/LIMITATIONS.md](docs/LIMITATIONS.md). A new report is most useful when it shows something
that page does not already describe.

## What to expect

Maintainers aim to acknowledge a report within three working days and to tell you what they plan
to do within ten. Fixes ship in a patch release with credit to the reporter, unless you ask not
to be named. Only the latest release is supported.
