# Run SLM-1 in Docker

`docker/Dockerfile` builds an image that holds the SLM-1 SDK, the ONNX weights and a small HTTP
service (`docker/server.py`). The container needs no network access at run time and sends
nothing anywhere.

The service is a reference, written with the Python standard library so that it adds no
dependency. It has **no authentication and no TLS**. Run it on a private network or behind your
own gateway. For heavy traffic, call `PHRedactor` from your own web framework and reuse this
Dockerfile.

Read [LIMITATIONS.md](LIMITATIONS.md) first. A container does not change what SLM-1 misses.

## Build

From the repository root:

```sh
docker build -f docker/Dockerfile -t slm-1 .
```

The build downloads the weights from Hugging Face at a fixed commit and checks them against
`SHA256SUMS.txt`. The build fails if a file does not match. `model.safetensors` is left out
because the SDK reads only the ONNX files.

| Build argument | Default | Purpose |
|---|---|---|
| `SLM1_REVISION` | commit `4b04757…` | Commit of `byc-labs/slm-1` on Hugging Face to download |
| `PYTHON_IMAGE` | `python:3.12-slim` | Base image. Pin it by digest for reproducible builds |

On an Apple M4 (arm64) the image is 796 MB as Docker reports it: 181 MB of weights, 185 MB of
Python packages and the base image.

## Run

```sh
docker run -d --name slm-1 \
  --read-only --cap-drop ALL --security-opt no-new-privileges \
  --network none \
  --memory 1g --cpus 4 \
  slm-1
```

With `--network none` the container cannot be reached from the host. That suits a job that
calls it with `docker exec`. To accept requests from the host, replace `--network none` with a
port bound to the loopback address:

```sh
  -p 127.0.0.1:8080:8080
```

The process runs as user 10001, not root, and writes no files.

| Variable | Default | Purpose |
|---|---|---|
| `SLM1_PRECISION` | `fp32` | `fp32` for SLM-1, `int8` for SLM-1Q |
| `SLM1_THREADS` | `4` | ONNX Runtime threads. Match it to `--cpus` |
| `SLM1_MAX_BYTES` | `65536` | Largest request body accepted. Larger requests get status 413 |
| `SLM1_NORMALIZE` | `1` | Normalize text before detection (see below). `0` turns it off |
| `SLM1_PORT` | `8080` | Port inside the container |

## Call it

Plain text:

```sh
curl -s http://127.0.0.1:8080/redact -H 'Content-Type: application/json' \
  -d '{"text": "Si Maria Santos, maria.santos@example.com, 0917 555 0123"}'
```

```json
{"masked_text": "Si [NAME_1], [EMAIL_1], [PHONE_1]",
 "spans": [{"start": 3, "end": 15, "category": "NAME"},
           {"start": 17, "end": 41, "category": "EMAIL"},
           {"start": 43, "end": 56, "category": "PHONE"}],
 "normalized": true}
```

Nested JSON, which goes through `redact_value()`:

```sh
curl -s http://127.0.0.1:8080/redact -H 'Content-Type: application/json' \
  -d '{"value": {"customer": {"email": "maria.santos@example.com", "mobile": 639175550123}, "count": 3}}'
```

```json
{"masked": {"customer": {"email": "[EMAIL_1]", "mobile": "[PHONE_1]"}, "count": 3}, "normalized": true}
```

Send exactly one of `text` or `value`. `GET /healthz` returns `{"status": "ok"}`, and the image
declares it as its health check.

| Status | Meaning |
|---|---|
| 200 | Masked result |
| 400 | Body is not JSON, has neither or both of `text` and `value`, or is nested too deeply |
| 411 | `Content-Length` header missing |
| 413 | Body larger than `SLM1_MAX_BYTES` |
| 500 | Detection failed. The response and the log name the error type only |

## What the service does that the SDK does not

- **It normalizes input.** Before detection it applies Unicode NFKC and removes invisible format
  characters (Unicode category Cf, which includes zero-width spaces and joiners). This undoes the
  zero-width and full-width rewrites that LIMITATIONS.md describes. The masked text and the span
  offsets refer to the normalized text, not to the bytes you sent. Dictionary keys are not
  normalized. Set `SLM1_NORMALIZE=0` if you need offsets into the original text.
- **It caps request size.** The SDK has no input limit, and detection time grows with length.
- **It runs one detection at a time.** Requests queue behind a lock. Run more containers for
  more throughput.

## Measured on one machine

Apple M4, Docker 29.10 (arm64), `--cpus 4`, FP32. Treat these as one data point.

| Measure | Result |
|---|---|
| Request with a 78-character text, end to end | 6 to 16 ms |
| Request with a 64 KB text (the default limit) | 5.6 s |
| Memory after those requests, FP32 | 253 MiB |
| Memory after one short request, INT8 | 139 MiB |
| `docker stop` | about 1 s, exit code 0 |

A request near the size limit holds the lock for seconds. Lower `SLM1_MAX_BYTES`, or split long
documents in the caller, if short requests must not wait.

## Logs

The service writes one line per request to standard error, such as `POST /redact 200`. It
never logs request bodies, results, query strings or error messages. Your own proxy or gateway
may log bodies. Check it, because the input and the spans are personal information.

## What is still yours to do

- Authentication, TLS and rate limiting, in the gateway in front of the service.
- A second control for sensitive data. SLM-1 is a detection aid, not a guarantee.
- Rebuilding the image when the base image or the dependencies receive security fixes.
