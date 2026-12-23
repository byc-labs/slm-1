"""Reference HTTP service for SLM-1. Standard library only. See docs/DOCKER.md.

POST /redact with {"text": "..."} or {"value": <any JSON>}. GET /healthz for a liveness check.

The service has no authentication and no TLS. Run it on a private network or behind your own
gateway. It never writes request or response content to its log.
"""
import json
import os
import signal
import sys
import threading
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ph_pii_base import PHRedactor


def normalize(text: str) -> str:
    """Apply Unicode NFKC and drop invisible format characters, as docs/LIMITATIONS.md advises."""
    return "".join(ch for ch in unicodedata.normalize("NFKC", text) if unicodedata.category(ch) != "Cf")


def normalize_value(value):
    if isinstance(value, dict):
        return {key: normalize_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    if isinstance(value, str):
        return normalize(value)
    return value


def make_server(redactor, host="127.0.0.1", port=8080, max_bytes=65536, normalize_input=True, read_timeout=30):
    lock = threading.Lock()  # one detection at a time; ONNX Runtime already uses several threads

    class Handler(BaseHTTPRequestHandler):
        timeout = read_timeout
        server_version = "slm-1"
        sys_version = ""

        def log_message(self, format, *args):
            pass  # the default log line includes the request path; _reply logs fixed fields instead

        def _reply(self, status, body):
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            route = self.path.split("?", 1)[0]
            route = route if route in ("/redact", "/healthz") else "other"
            print(f"{self.command} {route} {status}", file=sys.stderr, flush=True)

        def do_GET(self):
            if self.path == "/healthz":
                self._reply(200, {"status": "ok"})
            else:
                self._reply(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/redact":
                return self._reply(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._reply(411, {"error": "Content-Length is required"})
            if length < 0 or length > max_bytes:
                self.close_connection = True
                return self._reply(413, {"error": f"request body is limited to {max_bytes} bytes"})
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (ValueError, RecursionError):
                return self._reply(400, {"error": "body must be UTF-8 JSON"})
            if not isinstance(payload, dict) or ("text" in payload) == ("value" in payload):
                return self._reply(400, {"error": 'send exactly one of "text" or "value"'})
            try:
                if "text" in payload:
                    text = payload["text"]
                    if not isinstance(text, str):
                        return self._reply(400, {"error": '"text" must be a string'})
                    if normalize_input:
                        text = normalize(text)
                    with lock:
                        masked, spans = redactor.redact(text)
                    body = {"masked_text": masked,
                            "spans": [{"start": s, "end": e, "category": c} for s, e, c in spans]}
                else:
                    value = normalize_value(payload["value"]) if normalize_input else payload["value"]
                    with lock:
                        body = {"masked": redactor.redact_value(value)}
            except RecursionError:
                return self._reply(400, {"error": "value is nested too deeply"})
            except Exception as error:  # never echo input; report the error type only
                print(f"detection failed: {type(error).__name__}", file=sys.stderr, flush=True)
                return self._reply(500, {"error": "detection failed"})
            body["normalized"] = normalize_input
            self._reply(200, body)

    return ThreadingHTTPServer((host, port), Handler)


def main():
    redactor = PHRedactor(
        os.environ.get("SLM1_MODEL_DIR", "models/ph-pii-base-32m"),
        precision=os.environ.get("SLM1_PRECISION", "fp32"),
        intra_op_num_threads=int(os.environ.get("SLM1_THREADS", "4")),
    )
    server = make_server(
        redactor,
        host=os.environ.get("SLM1_HOST", "0.0.0.0"),
        port=int(os.environ.get("SLM1_PORT", "8080")),
        max_bytes=int(os.environ.get("SLM1_MAX_BYTES", "65536")),
        normalize_input=os.environ.get("SLM1_NORMALIZE", "1") != "0",
    )
    # As process 1 in a container, Python ignores SIGTERM unless a handler is installed.
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=server.shutdown).start())
    print("slm-1 service ready", file=sys.stderr, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()


if __name__ == "__main__":
    main()
