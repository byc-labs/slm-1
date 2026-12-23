"""Guards against inputs that make the rules slow. They need no model weights."""
import time

import pytest

from ph_pii_base.ph_spi import tag_spi_domains
from ph_pii_base.ph_validators import detect_ph_validators

HOSTILE = {
    "purok": lambda n: "Purok " + "a-" * (n // 2),
    "barangay": lambda n: "Brgy " + "a " * (n // 2),
    "digits_spaced": lambda n: "1 " * (n // 2),
    "ocr_letters": lambda n: "Ol-" * (n // 3),
    "spoken_digits": lambda n: "oh " * (n // 3),
    "bearer": lambda n: "bearer " + "a" * n,
    "jwt": lambda n: "jwt " + "a." * (n // 2),
    "otp": lambda n: "otp" + " is" * (n // 3),
    "tabs": lambda n: "sss\t" * (n // 8) + "\n" + "1\t" * (n // 4),
}


def _seconds(text):
    best = float("inf")
    for _ in range(3):
        start = time.perf_counter()
        detect_ph_validators(text)
        tag_spi_domains(text)
        best = min(best, time.perf_counter() - start)
    return best


@pytest.mark.parametrize("name", sorted(HOSTILE))
def test_rule_time_grows_about_linearly(name):
    small, large = _seconds(HOSTILE[name](20_000)), _seconds(HOSTILE[name](80_000))
    assert large < 5.0, f"{name}: {large:.2f}s for 80k characters"
    assert large < max(small, 0.005) * 12, f"{name}: 4x input took {large / small:.1f}x time"
