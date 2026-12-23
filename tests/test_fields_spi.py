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
