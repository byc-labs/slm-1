"""SDK tests. Model tests are skipped until the weights are downloaded."""
import json

import pytest

from ph_pii_base.redactor import PHRedactor, _merge_spans


def test_merge_spans_unions_overlaps_and_prefers_rule_category():
    assert _merge_spans([(0, 5, "NAME"), (10, 15, "PHONE")], [(3, 8, "ID_NUMBER")]) == [
        (0, 8, "ID_NUMBER"), (10, 15, "PHONE")]
    assert _merge_spans([(0, 4, "NAME"), (4, 8, "NAME")], []) == [(0, 4, "NAME"), (4, 8, "NAME")]
    assert _merge_spans([(0, 3, "A"), (2, 6, "A"), (5, 9, "A")], []) == [(0, 9, "A")]
    assert _merge_spans([], []) == []


def test_constructor_rejects_bad_arguments(tmp_path):
    with pytest.raises(ValueError):
        PHRedactor(tmp_path, precision="fp16")
    with pytest.raises(ValueError):
        PHRedactor(tmp_path, max_length=64, stride=64)


def test_quickstart(model):
    masked, spans = model.redact("Contact demo@example.invalid")
    assert spans and "demo@example.invalid" not in masked


def test_empty_and_whitespace_input(model):
    assert model.detect_raw("") == []
    assert model.detect_raw("   \n\t ") == []
    assert model.redact("") == ("", [])


def test_spans_are_sorted_disjoint_and_in_bounds(fp32):
    text = ("Si Maria Santos (maria.santos@example.com, 0917 555 0123) ay may TIN 123-456-789-000 "
            "at nakatira sa Blk 5 Lot 2, Brgy San Isidro, Quezon City.")
    spans = fp32.detect(text)
    assert spans
    last = 0
    for s, e, cat in spans:
        assert last <= s < e <= len(text) and cat
        last = e


def test_redact_reuses_placeholder_for_repeated_value(fp32):
    masked, _ = fp32.redact("Email maria.santos@example.com, ulit: maria.santos@example.com")
    assert masked.count("[EMAIL_1]") == 2 and "[EMAIL_2]" not in masked


def test_rules_catch_ids_in_plain_text(fp32):
    masked, _ = fp32.redact("TIN 123-456-789-000 at mobile 0917 555 0123")
    assert "123-456-789-000" not in masked and "0917 555 0123" not in masked


def test_field_rule_masks_whole_value(fp32):
    assert fp32.redact("anything at all", field="email") == ("[EMAIL_1]", [(0, 15, "EMAIL")])


def test_long_input_is_covered_past_the_first_window(fp32):
    filler = "Ang pulong ay gaganapin sa susunod na linggo ayon sa napagkasunduan. " * 120
    text = filler + "Email: maria.santos@example.com"
    assert len(fp32.tokenizer.encode(text).overflowing) >= 1
    masked, _ = fp32.redact(text)
    assert "maria.santos@example.com" not in masked


def test_redact_value_walks_nested_json(fp32):
    out = fp32.redact_value({
        "customer": {"email": "maria.santos@example.com", "mobile": 639175550123},
        "notes": ["TIN 123-456-789-000"],
        "payload": json.dumps({"email": "maria.santos@example.com"}),
        "count": 3, "active": True, "missing": None,
    })
    dumped = json.dumps(out)
    assert "maria.santos" not in dumped and "639175550123" not in dumped and "123-456-789-000" not in dumped
    assert out["count"] == 3 and out["active"] is True and out["missing"] is None


def test_redact_value_matches_camel_case_keys(fp32):
    out = fp32.redact_value({
        "mobileNumber": 639175550123, "sssNumber": 3412345678, "tinNo": "123456789",
        "accountNumber": "0012345678", "emailAddress": "maria.santos@example.com",
    })
    assert out == {
        "mobileNumber": "[PHONE_1]", "sssNumber": "[ID_NUMBER_1]", "tinNo": "[ID_NUMBER_1]",
        "accountNumber": "[ID_NUMBER_1]", "emailAddress": "[EMAIL_1]",
    }
    assert fp32.redact_value({"mobileApp": "v2", "accountType": 3}) == {"mobileApp": "v2", "accountType": 3}


def test_redact_value_uses_the_parent_key_for_name_and_address(fp32):
    out = fp32.redact_value({
        "customer": {"name": "Bong", "address": "12 Mabini St"},
        "patients": [{"name": "Baby"}],
        "payload": json.dumps({"beneficiary": {"name": "Jun"}}),
        "branch": {"name": "Makati", "address": "Ayala Avenue"},
        "tools": [{"name": "search"}],
    })
    assert out["customer"] == {"name": "[NAME_1]", "address": "[ADDRESS_1]"}
    assert out["patients"] == [{"name": "[NAME_1]"}]
    assert json.loads(out["payload"]) == {"beneficiary": {"name": "[NAME_1]"}}
    assert out["branch"]["name"] == "Makati"
    assert out["tools"] == [{"name": "search"}]


def test_analyze_dpa_flags_sensitive_context(fp32):
    report = fp32.analyze_dpa("Si Maria Santos ay na-diagnose ng diabetes. PhilHealth 12-025489123-4.")
    assert report["requires_spi_policy_action"] is True
    assert "SPI_HEALTH" in report["spi_context_domains"]
    assert "PH_PHILHEALTH" in report["spi_id_types"]
    assert "12-025489123-4" not in report["masked_text"]
