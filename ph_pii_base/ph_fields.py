"""Philippine field rules for structured values."""
import re
from typing import Optional

PH_FIELD_CATEGORIES = {
    # Structured secrets lose their labels when the gateway visits each value.
    "otp": "SECRET", "mpin": "SECRET", "m_pin": "SECRET", "cvv": "SECRET", "cvc": "SECRET",
    "pin_code": "SECRET", "security_code": "SECRET",
    "bearer": "SECRET", "jwt": "SECRET", "jwt_token": "SECRET", "bearer_token": "SECRET",
    "x_webhook_secret": "SECRET", "webhook_secret": "SECRET",
    "recovery_code": "SECRET", "backup_code": "SECRET", "recovery_token": "SECRET", "backup_token": "SECRET",
    # PH Government & Agency IDs
    "tin": "ID_NUMBER", "tin_no": "ID_NUMBER", "tin_number": "ID_NUMBER",
    "sss": "ID_NUMBER", "sss_no": "ID_NUMBER", "sss_number": "ID_NUMBER",
    "philhealth": "ID_NUMBER", "philhealth_id": "ID_NUMBER", "philhealth_no": "ID_NUMBER", "philhealth_pin": "ID_NUMBER",
    "pagibig": "ID_NUMBER", "pagibig_no": "ID_NUMBER", "hdmf": "ID_NUMBER", "hdmf_no": "ID_NUMBER",
    "philsys": "ID_NUMBER", "psn": "ID_NUMBER", "pcn": "ID_NUMBER", "national_id": "ID_NUMBER",
    "umid": "ID_NUMBER", "crn": "ID_NUMBER", "lto_license": "ID_NUMBER", "prc_no": "ID_NUMBER",
    "drivers_license": "ID_NUMBER", "driver_license": "ID_NUMBER", "license_no": "ID_NUMBER",
    # PH Bank & Account Numbers
    "bdo_account": "ID_NUMBER", "bpi_account": "ID_NUMBER", "bank_account": "ID_NUMBER",
    "account_number": "ID_NUMBER", "account_no": "ID_NUMBER", "acct_no": "ID_NUMBER",
    # PH Phone / E-Wallets
    "gcash": "PHONE", "gcash_number": "PHONE", "gcash_no": "PHONE",
    "maya_number": "PHONE", "paymaya_number": "PHONE", "mobile_no": "PHONE", "mobile_number": "PHONE",
    "cel_no": "PHONE",
    "mobile": "PHONE", "phone": "PHONE", "phone_number": "PHONE", "contact_number": "PHONE",
    # Contact & Birthdate
    "email": "EMAIL", "email_address": "EMAIL",
    "dob": "DOB", "date_of_birth": "DOB", "birth_date": "DOB", "birthdate": "DOB",
    # PH Residential Address (unambiguous)
    "barangay": "ADDRESS", "brgy": "ADDRESS", "subdivision": "ADDRESS",
    "home_address": "ADDRESS", "residential_address": "ADDRESS",
    # Unambiguous Person Names
    "full_name": "NAME", "first_name": "NAME", "last_name": "NAME",
    "middle_name": "NAME", "maiden_name": "NAME", "mothers_maiden_name": "NAME", "nickname": "NAME",
    "patient_name": "NAME", "customer_name": "NAME", "policyholder_name": "NAME",
    "beneficiary_name": "NAME", "applicant_name": "NAME", "employee_name": "NAME",
}

# Parent container keys whose child `"name"` / `"address"` clearly refers to a person
PERSON_CONTAINER_KEYS = {
    "customer", "patient", "policyholder", "beneficiary", "member", "user",
    "client", "applicant", "employee", "person", "contact", "dependent",
    "sender", "recipient", "insured", "owner", "holder", "subscriber",
}

# Non-person containers where `"name"` / `"address"` must NEVER be treated as personal PII
NON_PERSON_CONTAINER_KEYS = {
    "tools", "tool", "branch", "facility", "hospital", "clinic", "merchant",
    "product", "company", "service", "plan", "organization", "org", "vendor",
    "provider", "system", "model", "event", "role",
}


# The same table with separators removed, so `mobileNumber`, `MobileNumber` and `mobile-number`
# all find `mobile_number`. camelCase keys carry no separator to normalize.
_SQUASHED_FIELD_CATEGORIES = {key.replace("_", ""): category for key, category in PH_FIELD_CATEGORIES.items()}


def _norm(field: Optional[str]) -> str:
    if not field:
        return ""
    return re.sub(r"[^a-z0-9]+", "_", str(field).lower()).strip("_")


def _singulars(name: str):
    """`customers` -> `customer`, `branches` -> `branch`, `companies` -> `company`."""
    yield name
    if name.endswith("ies"):
        yield name[:-3] + "y"
    if name.endswith("es"):
        yield name[:-2]
    if name.endswith("s"):
        yield name[:-1]


def ph_field_rule(field: str):
    """Unconditional field-name lookup (backwards-compatible)."""
    norm = _norm(field)
    return PH_FIELD_CATEGORIES.get(norm) or _SQUASHED_FIELD_CATEGORIES.get(norm.replace("_", ""))


def ph_contextual_field_rule(field: str, parent_field: Optional[str] = None) -> Optional[str]:
    """Context-aware field lookup: avoids false positives on tools[].name or branch.name."""
    direct = ph_field_rule(field)
    if direct:
        return direct
    norm_f = _norm(field)
    parents = set(_singulars(_norm(parent_field)))
    if norm_f == "name":
        if parents & PERSON_CONTAINER_KEYS:
            return "NAME"
        return None
    if norm_f == "address":
        if parents & NON_PERSON_CONTAINER_KEYS:
            return None
        return "ADDRESS"
    return None
