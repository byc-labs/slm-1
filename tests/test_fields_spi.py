import pytest

from ph_pii_base.ph_fields import ph_contextual_field_rule, ph_field_rule
from ph_pii_base.ph_spi import tag_spi_domains


@pytest.mark.parametrize("field,category", [
    ("email", "EMAIL"), ("Email Address", "EMAIL"), ("TIN-No", "ID_NUMBER"), ("sss_number", "ID_NUMBER"),
    ("gcash", "PHONE"), ("date_of_birth", "DOB"), ("full_name", "NAME"), ("otp", "SECRET"),
    ("home_address", "ADDRESS"),
])
def test_field_rule(field, category):
    assert ph_field_rule(field) == category


@pytest.mark.parametrize("field", [None, "", "name", "address", "notes", "amount"])
def test_field_rule_unknown(field):
    assert ph_field_rule(field) is None


@pytest.mark.parametrize("field,category", [
    ("mobileNumber", "PHONE"), ("MobileNumber", "PHONE"), ("mobile_number", "PHONE"), ("contactNumber", "PHONE"),
    ("sssNumber", "ID_NUMBER"), ("tinNo", "ID_NUMBER"), ("TINNo", "ID_NUMBER"), ("accountNumber", "ID_NUMBER"),
    ("PhilHealthNo", "ID_NUMBER"), ("emailAddress", "EMAIL"), ("e-mail", "EMAIL"), ("dateOfBirth", "DOB"),
    ("firstName", "NAME"), ("mothersMaidenName", "NAME"), ("otp", "SECRET"), ("webhookSecret", "SECRET"),
])
def test_field_rule_ignores_separators_and_case(field, category):
    assert ph_field_rule(field) == category


@pytest.mark.parametrize("field", [
    "mobileApp", "phoneModel", "emailsSent", "accountType", "nameServer", "pinned", "tint", "otpEnabled",
    "birthdayGreeting", "firstNameRequired",
])
def test_field_rule_does_not_match_longer_names(field):
    assert ph_field_rule(field) is None


def test_contextual_rule_accepts_camel_case_and_plural_containers():
    assert ph_contextual_field_rule("mobileNumber") == "PHONE"
    assert ph_contextual_field_rule("name", "customers") == "NAME"
    assert ph_contextual_field_rule("name", "beneficiaries") == "NAME"
    assert ph_contextual_field_rule("name", "branches") is None
    assert ph_contextual_field_rule("address", "branches") is None
    assert ph_contextual_field_rule("address", "companies") is None
    assert ph_contextual_field_rule("address", "customers") == "ADDRESS"


def test_contextual_name_needs_a_person_container():
    assert ph_contextual_field_rule("name", "customer") == "NAME"
    assert ph_contextual_field_rule("name", "branch") is None
    assert ph_contextual_field_rule("name") is None
    assert ph_contextual_field_rule("address", "hospital") is None
    assert ph_contextual_field_rule("address", "customer") == "ADDRESS"


def test_spi_domains():
    assert tag_spi_domains("Na-diagnose siya ng diabetes") == ["SPI_HEALTH"]
    assert tag_spi_domains("May warrant of arrest at pending case") == ["SPI_LEGAL_CRIMINAL"]
    assert tag_spi_domains("Kumusta ka na?") == []
    assert tag_spi_domains("diagnosed with cancer", has_person_entity=False) == []
