"""Rule tests. They need no model weights. All values are invented."""
import pytest

from ph_pii_base.ph_validators import detect_ph_validators


def found(text):
    return {(text[s:e], cat, sub) for s, e, cat, sub in detect_ph_validators(text, return_ph_subtype=True)}


@pytest.mark.parametrize("text,value,cat,subtype", [
    ("Tawagan mo ako sa 0917 555 0123 mamaya", "0917 555 0123", "PHONE", "PH_MOBILE"),
    ("Mobile: +63 917 555 0123", "+63 917 555 0123", "PHONE", "PH_MOBILE"),
    ("wa.me/?phone=%2B639175550123", "%2B639175550123", "PHONE", "PH_MOBILE"),
    ("Office line (02) 8555-0123", "(02) 8555-0123", "PHONE", "PH_LANDLINE"),
    ("TIN 123-456-789-000", "123-456-789-000", "ID_NUMBER", "PH_TIN"),
    ("TIN: 123456789", "123456789", "ID_NUMBER", "PH_TIN"),
    ("SSS no. 34-1234567-8", "34-1234567-8", "ID_NUMBER", "PH_SSS"),
    ("PhilHealth 12-025489123-4", "12-025489123-4", "ID_NUMBER", "PH_PHILHEALTH"),
    ("Pag-IBIG MID 1234-5678-9012", "1234-5678-9012", "ID_NUMBER", "PH_PAGIBIG"),
    ("PhilSys PCN 1234-5678-9012-3456", "1234-5678-9012-3456", "ID_NUMBER", "PH_PHILSYS"),
    ("UMID CRN 0012-3456789-0", "0012-3456789-0", "ID_NUMBER", "PH_UMID"),
    ("License N01-23-456789", "N01-23-456789", "ID_NUMBER", "PH_LTO_LICENSE"),
    ("Passport P1234567A", "P1234567A", "ID_NUMBER", "PH_PASSPORT"),
    ("PRC license no 7284613", "7284613", "ID_NUMBER", "PH_PRC"),
    ("Your OTP is 482913", "482913", "SECRET", "PH_FINTECH_SECRET"),
    ("Authorization: Bearer abc123.def456.ghi789", "abc123.def456.ghi789", "SECRET", "PH_BEARER_TOKEN"),
    ("x-webhook-secret: whk_9f8e7d6c", "whk_9f8e7d6c", "SECRET", "PH_WEBHOOK_SECRET"),  # gitleaks:allow
    ("Recovery code: A1B2-C3D4", "A1B2-C3D4", "SECRET", "PH_RECOVERY_CODE"),
    ("DOB: 03/15/1990", "03/15/1990", "DOB", "PH_DOB"),
    ("Kapanganakan: March 15, 1990", "March 15, 1990", "DOB", "PH_DOB"),
])
def test_detects(text, value, cat, subtype):
    assert (value, cat, subtype) in found(text)


def test_spoken_mobile_number():
    text = "ang number ko ay zero nine one seven five five five zero one two three"
    assert any(cat == "PHONE" and sub == "PH_MOBILE_SPOKEN" for _, cat, sub in found(text))


def test_residential_address():
    text = "Nakatira sa Blk 5 Lot 2, Brgy San Isidro, Quezon City"
    assert any(cat == "ADDRESS" for _, cat, _ in found(text))


def test_tabular_ids_follow_their_header():
    text = "SSS\tAMOUNT\n3412345678\t1500\n"
    assert ("3412345678", "ID_NUMBER", "PH_SSS") in found(text)


def test_ocr_corrupted_id_with_context():
    assert ("12-O25489l23-4", "ID_NUMBER", "PH_PHILHEALTH") in found("PhilHealth 12-O25489l23-4")


@pytest.mark.parametrize("text", [
    "",
    "Order 1234-5678-9012 shipped",          # 12 digits, no Pag-IBIG context
    "Card 1234-5678-9012-3456",              # 16 digits, no PhilSys context
    "Reference P1234567A",                   # passport shape, no passport context
    "The meeting is on 03/15/1990",          # date, no birth-date label
    "Invoice 7284613 is paid",               # 7 digits, no PRC context
    "Report_12-3456789-0.xlsx",              # ID shape inside a file name
    "Call extension 5550123",
])
def test_ignores_without_context(text):
    assert found(text) == set()


def test_default_return_shape_is_triples():
    assert set(detect_ph_validators("TIN 123-456-789-000")) == {(4, 19, "ID_NUMBER")}


def test_spans_are_in_bounds_and_nonempty():
    text = "TIN 123-456-789-000, SSS 34-1234567-8, 0917 555 0123, OTP: 123456, DOB: 1990-03-15"
    for s, e, _ in detect_ph_validators(text):
        assert 0 <= s < e <= len(text)
