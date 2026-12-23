"""Known gaps in v1.0, recorded as tests so a change in behaviour is noticed.

Each test asserts what the SDK does today, which is NOT what a careful caller would want.
SECURITY.md and docs/LIMITATIONS.md describe them. When a gap is fixed, update its test.
"""
import pytest


def test_dict_keys_are_not_masked(fp32):
    out = fp32.redact_value({"maria.santos@example.com": "ok"})
    assert "maria.santos@example.com" in out


def test_numbers_without_a_known_field_name_are_not_scanned(fp32):
    assert fp32.redact_value({"contact": 639175550123}) == {"contact": 639175550123}


def test_tuples_and_bytes_pass_through_unmasked(fp32):
    assert fp32.redact_value(("maria.santos@example.com",)) == ("maria.santos@example.com",)
    assert fp32.redact_value(b"maria.santos@example.com") == b"maria.santos@example.com"


def test_very_deep_nesting_raises_recursion_error(fp32):
    deep = "x"
    for _ in range(5000):
        deep = [deep]
    with pytest.raises(RecursionError):
        fp32.redact_value(deep)


def test_zero_width_characters_defeat_detection(fp32):
    hidden = "\u200b".join("maria.santos@example.com")
    masked, _ = fp32.redact(f"Email: {hidden}")
    assert hidden in masked


def test_input_that_looks_like_a_placeholder_is_left_as_is(fp32):
    masked, _ = fp32.redact("Ticket [EMAIL_1] from maria.santos@example.com")
    assert masked == "Ticket [EMAIL_1] from [EMAIL_1]"
