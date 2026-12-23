from pathlib import Path

import pytest

MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "ph-pii-base-32m"


def _redactor(precision):
    onnx = MODEL_DIR / "onnx" / ("model.onnx" if precision == "fp32" else "model.int8.onnx")
    if not onnx.exists():
        pytest.skip(f"weights not downloaded: {onnx.name} (see models/README.md)")
    from ph_pii_base import PHRedactor
    return PHRedactor(MODEL_DIR, precision=precision)


@pytest.fixture(scope="session")
def fp32():
    return _redactor("fp32")


@pytest.fixture(scope="session", params=["fp32", "int8"])
def model(request):
    return _redactor(request.param)
