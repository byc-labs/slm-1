"""Tests for the reference HTTP service in docker/server.py."""
import importlib.util
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

SERVER_PATH = Path(__file__).resolve().parents[1] / "docker" / "server.py"


def _load():
    spec = importlib.util.spec_from_file_location("slm1_docker_server", SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _call(base, path, payload=None, raw=None):
    data = raw if raw is not None else (json.dumps(payload).encode("utf-8") if payload is not None else None)
    request = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


@pytest.fixture(scope="module")
def base(fp32):
    server = _load().make_server(fp32, port=0, max_bytes=2000)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def test_normalize_undoes_zero_width_and_full_width():
    server = _load()
    assert server.normalize("ma\u200bria@exam\u200bple.com") == "maria@example.com"
    assert server.normalize("\uff10\uff19\uff11\uff17") == "0917"
    assert server.normalize_value({"a": ["x\u200by", 3, None]}) == {"a": ["xy", 3, None]}


def test_healthz(base):
    assert _call(base, "/healthz") == (200, {"status": "ok"})


def test_redact_text(base):
    status, body = _call(base, "/redact", {"text": "Email maria.santos@example.com"})
    assert status == 200 and "maria.santos" not in body["masked_text"]
    assert body["spans"] and set(body["spans"][0]) == {"start", "end", "category"}


def test_redact_text_hidden_by_zero_width_characters(base):
    hidden = "\u200b".join("maria.santos@example.com")
    status, body = _call(base, "/redact", {"text": f"Email: {hidden}"})
    assert status == 200 and body["masked_text"] == "Email: [EMAIL_1]"


def test_redact_value(base):
    status, body = _call(base, "/redact", {"value": {"email": "maria.santos@example.com", "count": 3}})
    assert status == 200 and body["masked"] == {"email": "[EMAIL_1]", "count": 3}


@pytest.mark.parametrize("payload", [{}, {"text": "a", "value": "b"}, {"text": 5}, [1], "x"])
def test_bad_payloads_are_rejected(base, payload):
    assert _call(base, "/redact", payload)[0] == 400


def test_invalid_json_and_unknown_paths(base):
    assert _call(base, "/redact", raw=b"{not json")[0] == 400
    assert _call(base, "/elsewhere", {"text": "a"})[0] == 404
    assert _call(base, "/elsewhere")[0] == 404


def test_oversized_body_is_rejected(base):
    assert _call(base, "/redact", {"text": "x" * 3000})[0] == 413
