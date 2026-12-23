# Model files

The SLM-1 weights are not stored in git. Download them from Hugging Face into this directory:

```sh
pip install "huggingface_hub>=0.24"
hf download byc-labs/slm-1 --local-dir models/ph-pii-base-32m
(cd models/ph-pii-base-32m && sha256sum -c SHA256SUMS.txt)
```

Expected layout:

```
models/ph-pii-base-32m/
  config.json  thresholds.json  tokenizer.json  tokenizer_config.json  model.safetensors
  onnx/model.onnx        # SLM-1, FP32 (122.5 MB)
  onnx/model.int8.onnx   # SLM-1Q (INT8), INT8 (46.8 MB)
```
