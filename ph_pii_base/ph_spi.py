"""Layer-2 Contextual RA 10173 Sensitive Personal Information (SPI) Domain Tagger.

Flags document-level SPI risk domains when present alongside an identifiable person,
so --profile ph-dpa can Block, Hold for Local Review, or Route to Local-Only Model.
"""
import re

SPI_DOMAIN_PATTERNS = {
    "SPI_HEALTH": re.compile(
        r"(?i)\b(?:hiv|aids|cancer|tuberculosis|tb\s+positive|diabetes|hypertension|pregnant|pregnancy|"
        r"psychiatric|depression|bipolar|diagnosed\s+with|medical\s+record|patient\s+chart|"
        r"may\s+sakit|na-diagnose|ospital|confined\s+sa|chemotherapy|dialysis|autism)\b"
    ),
    "SPI_LEGAL_CRIMINAL": re.compile(
        r"(?i)\b(?:estafa|convicted|arrested|warrant\s+of\s+arrest|criminal\s+case|nbi\s+hit|"
        r"nakasuhan|kaso\s+sa\s+korte|subpoena|detained|bail|libel\s+case|pending\s+case)\b"
    ),
    "SPI_RELIGION_POLITICS": re.compile(
        r"(?i)\b(?:iglesia\s+ni\s+cristo|roman\s+catholic|born\s+again|muslim|islam|seventh[\-\s]day|"
        r"relihiyon|political\s+affiliation|party[\-\s]list\s+member|voted\s+for)\b"
    ),
    "SPI_EDUCATION": re.compile(
        r"(?i)\b(?:transcript\s+of\s+records|student\s+number|lrn\b|gpa|academic\s+record|expelled|failing\s+grade)\b"
    ),
}

def tag_spi_domains(text: str, has_person_entity: bool = True) -> list[str]:
    if not has_person_entity:
        return []
    return [dom for dom, rx in SPI_DOMAIN_PATTERNS.items() if rx.search(text)]
