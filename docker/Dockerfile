# syntax=docker/dockerfile:1
# Reference image: the SLM-1 SDK, the ONNX weights and a small HTTP service.
# Build from the repository root:  docker build -f docker/Dockerfile -t slm-1 .
# See docs/DOCKER.md.
ARG PYTHON_IMAGE=python:3.12-slim

# Stage 1: download the weights at a fixed revision and verify them.
FROM ${PYTHON_IMAGE} AS weights
# A commit of https://huggingface.co/byc-labs/slm-1. A commit hash, unlike `main`, cannot change later.
ARG SLM1_REVISION=4b0475750bae09684234b321c7f1b4c9fd797059
RUN pip install --no-cache-dir "huggingface_hub>=0.24"
# model.safetensors is skipped: the SDK reads only the ONNX files.
RUN hf download byc-labs/slm-1 \
      config.json thresholds.json tokenizer.json tokenizer_config.json \
      onnx/model.onnx onnx/model.int8.onnx LICENSE NOTICE SHA256SUMS.txt \
      --revision "${SLM1_REVISION}" --local-dir /model \
    && cd /model \
    && grep -v "model.safetensors" SHA256SUMS.txt | sha256sum -c - \
    && rm -rf .cache

# Stage 2: the runtime image. No download tooling, no network needed at run time.
FROM ${PYTHON_IMAGE}
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SLM1_MODEL_DIR=/opt/slm-1/model
WORKDIR /opt/slm-1
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY ph_pii_base ./ph_pii_base
RUN pip install --no-cache-dir .
COPY --from=weights /model ./model
COPY docker/server.py ./server.py
RUN useradd --system --uid 10001 --no-create-home slm
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"]
CMD ["python", "server.py"]
