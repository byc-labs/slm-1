# SLM-1: authors, contributors and upstream attribution

**Release:** SLM-1 v1.0 · SLM-1Q (INT8) v1.0 · SLM-1 SDK v1.0
**Publisher:** BYC Labs (research division of BYC Ventures)
**License:** MIT

## Authors and contributors

- **Model lead and primary author:** Joseph "Joe" Josue (BYC Labs)
- **Co-authors and contributors:** Paul Soliman, Jason Cruz (BYC Ventures)
- **Release engineering and maintainers:** BYC Labs Engineering

## Upstream attribution

SLM-1 (`ph-pii-base-32m`) is fine-tuned from MIT-licensed upstream models. Their full license texts are in [`NOTICE`](NOTICE).

1. **AgnostAI/agnost-pii**: MIT License, Copyright (c) 2026 Agnost Tech Inc.
   - Model card: https://huggingface.co/AgnostAI/agnost-pii
   - Source: https://github.com/AgnostAI/agnost-pii
   - Its training data includes third-party datasets under their own licenses: see its [THIRD_PARTY_LICENSES.md](https://github.com/AgnostAI/agnost-pii/blob/main/THIRD_PARTY_LICENSES.md).
2. **jhu-clsp/ettin-encoder-32m**: MIT License, Copyright (c) 2025 Johns Hopkins University Center for Language and Speech Processing. agnost-pii is fine-tuned from this 32M ModernBERT-style encoder.
   - Model card: https://huggingface.co/jhu-clsp/ettin-encoder-32m
   - Source: https://github.com/JHU-CLSP/ettin-encoder-vs-decoder
3. **Fine-tuning data:** synthetic Philippine examples written by BYC Labs, plus English replay data from [nvidia/Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) (CC-BY-4.0) and [gretelai/gretel-pii-masking-en-v1](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1) (Apache-2.0).
4. **Philippine geographic reference data:** public, non-PII tables derived from the Philippine Statistics Authority (PSA) Philippine Standard Geographic Code (PSGC). The tables were used offline to sample synthetic addresses and are not distributed here.

The evaluation suites mix sources under different licenses, including CC BY-SA 4.0 Wikipedia excerpts. See [benchmarks/eval-suites/README.md](benchmarks/eval-suites/README.md).

## How to cite

Machine-readable metadata is in [`CITATION.cff`](CITATION.cff). If you use SLM-1, please cite SLM-1 and its upstream models:

```bibtex
@misc{josue2026slm1,
  title        = {SLM-1: A 32M CPU-First Philippine PII and SPI Detection Model},
  author       = {Josue, Joseph "Joe" and Soliman, Paul and Cruz, Jason and {BYC Labs}},
  year         = {2026},
  publisher    = {BYC Ventures},
  howpublished = {\url{https://github.com/byc-labs/slm-1}},
  note         = {Fine-tuned from AgnostAI/agnost-pii, which is fine-tuned from jhu-clsp/ettin-encoder-32m. MIT License.}
}

@misc{agnostai2026agnostpii,
  title        = {agnost-pii: Open-Source PII Redaction Model},
  author       = {{Agnost Tech Inc}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/AgnostAI/agnost-pii}}
}

@misc{weller2025seqvsseqopen,
  title         = {Seq vs Seq: An Open Suite of Paired Encoders and Decoders},
  author        = {Orion Weller and Kathryn Ricci and Marc Marone and Antoine Chaffin and Dawn Lawrie and Benjamin Van Durme},
  year          = {2025},
  eprint        = {2507.11412},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  url           = {https://arxiv.org/abs/2507.11412}
}
```

## Regulatory framing

SLM-1, SLM-1Q (INT8) and the SLM-1 SDK are DPA-PH Aligned Technical Controls / Privacy-Enhancing Technologies (PETs). They support work under RA 10173, RA 11166, RA 11036, NPC Advisory No. 2024-04 and NPC Circular No. 2026-01 (Sec. 4 & 14). They do not confer automatic legal compliance or NPC certification.
