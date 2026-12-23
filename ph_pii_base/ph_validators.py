"""Deterministic Philippine PII/SPI Validators grounded in official PH agency specs.

Covers:
- BIR TIN (XXX-XXX-XXX-000 / XXX-XXX-XXX-00000 / context-gated 9-12 digits)
- SSS (XX-XXXXXXX-X / context-gated 10 digits)
- PhilHealth PIN (XX-XXXXXXXXX-X / context-gated 12 digits)
- Pag-IBIG / HDMF MID (XXXX-XXXX-XXXX / context-gated 12 digits)
- PhilSys PSN (12 digits) / PCN (XXXX-XXXX-XXXX-XXXX, 16 digits)
- UMID CRN (XXXX-XXXXXXX-X, 12 digits)
- DFA PH Passport (P1234567A / context-gated)
- LTO Driver's License (X00-00-000000)
- PRC License (context-gated 7 digits)
- NTC PH Mobile (+63 9XX XXX XXXX, 09XX-XXX-XXXX, %2B-encoded) & Metro Manila Landline ((02) 8XXX-XXXX)
- GCash / Maya mobile-linked accounts (context-gated)
- Tagalog / Cebuano spoken digit sequences for PH phones
- Context-gated OCR corruption recovery (non-breaking hyphens, O->0, I/l->1, wrapped single newline)
"""
import re

# Valid PH mobile prefixes (NTC Globe/TM, Smart/TNT/Sun, DITO, GOMO)
_PH_MOBILE_PREFIXES = (
    "813|817|895|896|897|898|"
    "904|905|906|907|908|909|910|911|912|913|914|915|916|917|918|919|"
    "920|921|922|923|924|925|926|927|928|929|930|931|932|933|934|935|"
    "936|937|938|939|940|941|942|943|944|945|946|947|948|949|950|951|"
    "952|953|954|955|956|957|958|959|960|961|962|963|964|965|966|967|"
    "968|969|970|971|972|973|974|975|976|977|978|979|980|981|982|983|"
    "984|985|986|987|988|989|990|991|992|993|994|995|996|997|998|999"
)

# Restrict separators to horizontal space/hyphen so regexes never cross tab/newline cell boundaries.
# Allow optional URL-encoded %2B/%2b immediately before 63.
PH_MOBILE_RX = re.compile(
    rf"(?<!\d)(?:(?:(?:%2[Bb]|\+)?63[ \-]?|0)(?:{_PH_MOBILE_PREFIXES}))[ \-]?\d{{3}}[ \-]?\d{{4}}(?!\d)"
)
PH_LANDLINE_RX = re.compile(
    r"(?<!\d)(?:(?:%2[Bb]|\+)?63[ \-]?2|\(0?2\)|02)[ \-]?[35678]\d{3}[ \-]?\d{4}(?!\d)"
)

# Non-alphanumeric boundaries so underscore-separated tokens like "PhilHealth_12-025489123-4.pdf" match
_ALNUM_L = r"(?<![A-Za-z0-9])"
_ALNUM_R = r"(?![A-Za-z0-9])"

# BIR TIN: XXX-XXX-XXX-000 or XXX-XXX-XXX-00000 (dashed), or bare with context
TIN_DASHED_RX = re.compile(rf"{_ALNUM_L}\d{{3}}-\d{{3}}-\d{{3}}(?:-\d{{3,5}})?{_ALNUM_R}")
TIN_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:tin|tax\s*(?:id|identification)?(?:\s*(?:no|num|number|#))?){_ALNUM_R}")

# SSS: XX-XXXXXXX-X
SSS_DASHED_RX = re.compile(rf"{_ALNUM_L}\d{{2}}-\d{{7}}-\d{_ALNUM_R}")
SSS_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:sss|social\s+security)(?:\s*(?:no|num|number|id|#))?{_ALNUM_R}")

# PhilHealth PIN: XX-XXXXXXXXX-X (12 digits)
PHILHEALTH_DASHED_RX = re.compile(rf"{_ALNUM_L}\d{{2}}-\d{{9}}-\d{_ALNUM_R}")
PHILHEALTH_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:philhealth|phic|pin)(?:\s*(?:no|num|number|id|#))?{_ALNUM_R}")

# Pag-IBIG / HDMF MID: XXXX-XXXX-XXXX (12 digits)
PAGIBIG_DASHED_RX = re.compile(rf"{_ALNUM_L}\d{{4}}-\d{{4}}-\d{{4}}{_ALNUM_R}")
PAGIBIG_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:pag[\-\s]?ibig|hdmf|mid)(?:\s*(?:no|num|number|id|#))?{_ALNUM_R}")

# PhilSys PCN (16 digits XXXX-XXXX-XXXX-XXXX) & PSN (12 digits)
PHILSYS_PCN_RX = re.compile(rf"{_ALNUM_L}\d{{4}}-\d{{4}}-\d{{4}}-\d{{4}}{_ALNUM_R}")
PHILSYS_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:philsys|psn|pcn|national\s+id)(?:\s*(?:no|num|number|id|#))?{_ALNUM_R}")

# UMID CRN: XXXX-XXXXXXX-X (12 digits)
UMID_DASHED_RX = re.compile(rf"{_ALNUM_L}\d{{4}}-\d{{7}}-\d{_ALNUM_R}")
UMID_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:umid|crn|common\s+reference)(?:\s*(?:no|num|number|id|#))?{_ALNUM_R}")

# LTO Driver's License: A01-23-456789 (very distinctive, low collision)
LTO_RX = re.compile(rf"{_ALNUM_L}[A-Z]\d{{2}}-\d{{2}}-\d{{6}}{_ALNUM_R}")

# DFA PH Passport: P1234567A / P1234567B / EC1234567 (context-gated to avoid SKU collisions)
PH_PASSPORT_RX = re.compile(rf"{_ALNUM_L}(?:P\d{{7}}[A-Z]|EC\d{{7}}|EB\d{{7}}){_ALNUM_R}")
PASSPORT_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:passport|dfa){_ALNUM_R}")

# PRC License: 7 digits (context-gated)
PRC_CTX_RX = re.compile(rf"(?i){_ALNUM_L}(?:prc|license\s*(?:no|num|number|#)){_ALNUM_R}")

# Generic bare digits for context-gated IDs: horizontal space/hyphen only (never \t or \n),
# min length 7 total chars so 7-digit PRC ("7284613") matches cleanly!
BARE_NUM_RX = re.compile(r"(?<!\d)(\d[\d\- ]{5,18}\d)(?!\d)")

# Context-gated OCR-corrupted IDs (unicode hyphens, O/o->0, I/l->1, optional single wrapped newline)
_OCR_D = r"[\dOoIl]"
_OCR_SEP = r"[ \-\u2010-\u2015\u2212]"
OCR_ID_RX = re.compile(
    rf"{_ALNUM_L}({_OCR_D}(?:{_OCR_SEP}|\r?\n){{0,1}}(?:{_OCR_D}(?:{_OCR_SEP}|\r?\n)?){{8,15}}{_OCR_D}){_ALNUM_R}"
)

# Tagalog / Cebuano / English spoken digits for PH phones
_PH_DIGIT_WORDS = {
    "zero": "0", "oh": "0", "sero": "0", "wala": "0",
    "one": "1", "isa": "1", "usa": "1",
    "two": "2", "dalawa": "2", "duha": "2",
    "three": "3", "tatlo": "3", "tulo": "3",
    "four": "4", "apat": "4", "upat": "4",
    "five": "5", "lima": "5",
    "six": "6", "anim": "6", "unom": "6",
    "seven": "7", "pito": "7",
    "eight": "8", "walo": "8",
    "nine": "9", "siyam": "9", "syam": "9",
}
_WORD_ALT = "|".join(sorted(_PH_DIGIT_WORDS, key=len, reverse=True))
PH_SPOKEN_PHONE_RX = re.compile(
    rf"(?i)\b(?:{_WORD_ALT})(?:[\s,\-]+(?:{_WORD_ALT})){{9,11}}\b"
)

# Tabular header-aligned ID detection (e.g., "SSS\tAMOUNT\n3412345678\t1500")
_TAB_ID_HEADER_MAP = {
    "sss": (10, "PH_SSS"),
    "sss_no": (10, "PH_SSS"),
    "sss_number": (10, "PH_SSS"),
    "tin": (9, "PH_TIN"),
    "tin_no": (9, "PH_TIN"),
    "philhealth": (12, "PH_PHILHEALTH"),
    "philhealth_pin": (12, "PH_PHILHEALTH"),
    "phic": (12, "PH_PHILHEALTH"),
    "pagibig": (12, "PH_PAGIBIG"),
    "hdmf": (12, "PH_PAGIBIG"),
    "umid": (12, "PH_UMID"),
    "prc": (7, "PH_PRC"),
}

# Capture the whole value without the label or enclosing quotes.
SECRET_FIN_RX = re.compile(
    r"""\b(?:otp|mpin|m-pin|pin[ _]+code|cvv|cvc|security[ _]+code)\b["']?"""
    r"""(?: +(?:is|ko|po)\b)*(?: *[:=#] *| +)["']?([0-9]{3,6})\b""",
    re.IGNORECASE,
)
BEARER_RX = re.compile(
    r"""\b(?:authorization["']? *[:=] *["']?bearer +|"""
    r"""(?:bearer|jwt)(?:[ _-]token)?\b["']?(?: *[:=] *| +(?=[\w~+./-]*[0-9._~+/-])))["']?"""
    r"([A-Za-z0-9_~+/-][A-Za-z0-9_~+./-]*[A-Za-z0-9_~+/-]=*)",
    re.IGNORECASE,
)
WEBHOOK_RX = re.compile(
    r"""\b(?:x[-_])?webhook[-_ ]secret["']? *[:=] *["']?([^ \t\r\n"'\x60,;}\]]+)""",
    re.IGNORECASE,
)
RECOVERY_RX = re.compile(
    r"""\b(?:recovery|backup)[ _-]+(?:code|token)\b["']?(?: *[:=] *| +)["']?"""
    r"(?=[A-Za-z0-9_-]*[0-9])([A-Za-z0-9_-]{6,})\b",
    re.IGNORECASE,
)

# Strictly context-gated PH Date of Birth (DOB)
PH_DOB_LABEL_RX = re.compile(
    r"(?i)(?<![A-Za-z])(?:date\s+of\s+birth|birth\s*date|dob|kapanganakan|ipinanganak|nayanak|bday|birthday|"
    r"\bb\.(?= *(?:\d|[a-z]{3,9}\.? +\d)))[ \t]*[:=\-]?[ \t]*"
)
_MONTH_NAMES = (
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
)
PH_DOB_DATE_RX = re.compile(
    rf"(?i)(?:"
    rf"(?:0?[1-9]|1[0-2])[/\-](?:0?[1-9]|[12]\d|3[01])[/\-](?:19\d\d|20\d\d|\d{{2}})"
    rf"|(?:19\d\d|20\d\d)[/\-](?:0?[1-9]|1[0-2])[/\-](?:0?[1-9]|[12]\d|3[01])"
    rf"|{_MONTH_NAMES}\.?[ \t]+(?:0?[1-9]|[12]\d|3[01]),?[ \t]+(?:19\d\d|20\d\d)"
    rf"|(?:0?[1-9]|[12]\d|3[01])[ \t]+{_MONTH_NAMES}\.?,?[ \t]+(?:19\d\d|20\d\d)"
    rf")(?![0-9A-Za-z])"
)

# Deterministic PH Residential Address cues (Blk/Lot/Phase/Purok/Sitio + Brgy/City — zero landmark FPs)
PH_RESIDENTIAL_ADDR_RX = re.compile(
    r"\b(?:"
    r"(?:Blk\.?|Block)\s*\d+[A-Za-z]?(?:[,\s]+(?:Lot|Lt\.?)\s*\d+[A-Za-z]?)?(?:[,\s]+(?:Ph\.?|Phase)\s*\d+[A-Za-z]?)?(?:[,\s]+(?:Brgy\.?|Barangay|Subd\.?|Subdivision|Village|Vill\.?)\s+[A-Za-z0-9.\-\x27 ]{2,45}(?:,\s*[A-Za-z.\- ]{2,30})?)?"
    r"|(?:Purok|Prk\.?|Sitio)\s+[A-Za-z0-9\-]+(?:[,\s]+(?:Brgy\.?|Barangay)\s+[A-Za-z0-9.\-\x27 ]{2,45}(?:,\s*[A-Za-z.\- ]{2,30})?)?"
    r"|(?:Brgy\.?|Barangay)\s+[A-Za-z0-9.\-\x27 ]{2,35},\s*(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\s*(?:City|Municipality|Metro\s+Manila|Cavite|Laguna|Bulacan|Rizal|Cebu|Davao|Iloilo|Pampanga|Pangasinan|Batangas))"
    r")",
    re.IGNORECASE,
)


def _has_ctx(text: str, start: int, end: int, rx: re.Pattern, window: int = 45) -> bool:
    before = text[max(0, start - window):start]
    after = text[end:min(len(text), end + 20)]
    return bool(rx.search(before) or rx.search(after))


def _has_before_ctx(text: str, start: int, rx: re.Pattern, window: int = 30) -> bool:
    before = text[max(0, start - window):start]
    return bool(rx.search(before))


def _touches_underscore(text: str, start: int, end: int) -> bool:
    left_u = start > 0 and text[start - 1] == "_"
    right_u = end < len(text) and text[end] == "_"
    return left_u or right_u


def _normalize_ocr_digits(raw: str) -> str:
    return (
        raw.replace("O", "0").replace("o", "0")
        .replace("I", "1").replace("l", "1")
    )


def _detect_tabular_id_spans(text: str):
    """Detect IDs aligned under a header column in tab-separated blocks (e.g., SSS\\tAMOUNT\\n3412345678\\t1500)."""
    if "\t" not in text or "\n" not in text:
        return []
    found = []
    # Track exact line offsets
    lines = text.splitlines(keepends=True)
    if len(lines) < 2:
        return []
    offsets = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln)

    hdr_raw = lines[0].rstrip("\r\n")
    if "\t" not in hdr_raw:
        return []
    hdr_cols = [re.sub(r"[^a-z0-9]+", "_", c.strip().lower()).strip("_") for c in hdr_raw.split("\t")]
    target_cols = {}
    for col_idx, col_name in enumerate(hdr_cols):
        if col_name in _TAB_ID_HEADER_MAP:
            target_cols[col_idx] = _TAB_ID_HEADER_MAP[col_name]
    if not target_cols:
        return []

    for row_idx in range(1, len(lines)):
        row_str = lines[row_idx].rstrip("\r\n")
        if "\t" not in row_str:
            continue
        row_start = offsets[row_idx]
        cursor = 0
        for col_idx, cell in enumerate(row_str.split("\t")):
            cell_start = row_start + cursor
            cursor += len(cell) + 1  # +1 for tab
            if col_idx not in target_cols:
                continue
            expected_len, subtype = target_cols[col_idx]
            val = cell.strip()
            digits = re.sub(r"[\-\s]", "", val)
            if digits.isdigit() and (len(digits) == expected_len or (subtype == "PH_TIN" and len(digits) in (9, 12, 14))):
                lead_ws = len(cell) - len(cell.lstrip())
                s = cell_start + lead_ws
                e = s + len(val)
                found.append((s, e, "ID_NUMBER", subtype))
    return found


def detect_ph_validators(text: str, return_ph_subtype: bool = False):
    """Return list of (start, end, cat) or (start, end, cat, subtype) spans."""
    spans = []

    def add(s, e, cat, subtype):
        if return_ph_subtype:
            spans.append((s, e, cat, subtype))
        else:
            spans.append((s, e, cat))

    for pattern, subtype in (
        (SECRET_FIN_RX, "PH_FINTECH_SECRET"),
        (BEARER_RX, "PH_BEARER_TOKEN"),
        (WEBHOOK_RX, "PH_WEBHOOK_SECRET"),
        (RECOVERY_RX, "PH_RECOVERY_CODE"),
    ):
        for m in pattern.finditer(text):
            add(m.start(1), m.end(1), "SECRET", subtype)

    # 1. PH Mobile & Landline (NTC)
    for m in PH_MOBILE_RX.finditer(text):
        add(m.start(), m.end(), "PHONE", "PH_MOBILE")
    for m in PH_LANDLINE_RX.finditer(text):
        add(m.start(), m.end(), "PHONE", "PH_LANDLINE")

    # 2. Tagalog/Cebuano/English spoken PH phone numbers
    for m in PH_SPOKEN_PHONE_RX.finditer(text):
        words = re.findall(r"[A-Za-z]+", m.group(0).lower())
        digits = "".join(_PH_DIGIT_WORDS.get(w, "") for w in words)
        if (len(digits) == 11 and digits.startswith("09")) or (len(digits) == 12 and digits.startswith("639")):
            add(m.start(), m.end(), "PHONE", "PH_MOBILE_SPOKEN")

    # 3. LTO Driver's License (unambiguous shape)
    for m in LTO_RX.finditer(text):
        add(m.start(), m.end(), "ID_NUMBER", "PH_LTO_LICENSE")

    # 4. BIR TIN (dashed 12-14 digit or 9-digit with TIN context)
    for m in TIN_DASHED_RX.finditer(text):
        val = m.group(0)
        if _touches_underscore(text, m.start(), m.end()) and not _has_ctx(text, m.start(), m.end(), TIN_CTX_RX):
            continue
        if len(val) >= 15 or _has_ctx(text, m.start(), m.end(), TIN_CTX_RX):
            add(m.start(), m.end(), "ID_NUMBER", "PH_TIN")

    # 5. SSS (dashed XX-XXXXXXX-X — require context if embedded in underscore filename like San_Miguel_Branch_12-3456789-0.xlsx)
    for m in SSS_DASHED_RX.finditer(text):
        if _touches_underscore(text, m.start(), m.end()) and not _has_ctx(text, m.start(), m.end(), SSS_CTX_RX):
            continue
        add(m.start(), m.end(), "ID_NUMBER", "PH_SSS")

    # 6. PhilHealth PIN (dashed XX-XXXXXXXXX-X — require context if touching underscore)
    for m in PHILHEALTH_DASHED_RX.finditer(text):
        if _touches_underscore(text, m.start(), m.end()) and not _has_ctx(text, m.start(), m.end(), PHILHEALTH_CTX_RX):
            continue
        add(m.start(), m.end(), "ID_NUMBER", "PH_PHILHEALTH")

    # 7. UMID CRN (dashed XXXX-XXXXXXX-X — require context if touching underscore)
    for m in UMID_DASHED_RX.finditer(text):
        if _touches_underscore(text, m.start(), m.end()) and not _has_ctx(text, m.start(), m.end(), UMID_CTX_RX):
            continue
        add(m.start(), m.end(), "ID_NUMBER", "PH_UMID")

    # 8. Pag-IBIG MID (XXXX-XXXX-XXXX, context-gated to avoid generic 12-digit codes)
    for m in PAGIBIG_DASHED_RX.finditer(text):
        if _has_ctx(text, m.start(), m.end(), PAGIBIG_CTX_RX):
            add(m.start(), m.end(), "ID_NUMBER", "PH_PAGIBIG")

    # 9. PhilSys PCN (XXXX-XXXX-XXXX-XXXX, context-gated so it doesn't collide with cards)
    for m in PHILSYS_PCN_RX.finditer(text):
        if _has_ctx(text, m.start(), m.end(), PHILSYS_CTX_RX):
            add(m.start(), m.end(), "ID_NUMBER", "PH_PHILSYS")

    # 10. DFA PH Passport (context-gated)
    for m in PH_PASSPORT_RX.finditer(text):
        if _has_ctx(text, m.start(), m.end(), PASSPORT_CTX_RX):
            add(m.start(), m.end(), "ID_NUMBER", "PH_PASSPORT")

    # 11. Context-gated undashed/bare PH IDs (TIN, SSS, PhilHealth, Pag-IBIG, PhilSys, UMID, PRC)
    for m in BARE_NUM_RX.finditer(text):
        raw = m.group(1)
        digits = re.sub(r"[\- ]", "", raw)
        s, e = m.start(1), m.end(1)
        if len(digits) in (9, 12, 14) and _has_ctx(text, s, e, TIN_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_TIN")
        elif len(digits) == 10 and _has_ctx(text, s, e, SSS_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_SSS")
        elif len(digits) == 12 and _has_ctx(text, s, e, PHILHEALTH_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_PHILHEALTH")
        elif len(digits) == 12 and _has_ctx(text, s, e, PAGIBIG_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_PAGIBIG")
        elif len(digits) in (12, 16) and _has_ctx(text, s, e, PHILSYS_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_PHILSYS")
        elif len(digits) == 12 and _has_ctx(text, s, e, UMID_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_UMID")
        elif len(digits) == 7 and _has_ctx(text, s, e, PRC_CTX_RX, 25):
            add(s, e, "ID_NUMBER", "PH_PRC")

    # 11b. Context-gated OCR-corrupted IDs (unicode hyphens, O->0, I/l->1, wrapped single newline)
    for m in OCR_ID_RX.finditer(text):
        raw = m.group(1)
        s, e = m.start(1), m.end(1)
        # Only run when corruption is actually present (non-ASCII hyphen, O/I/l, or newline)
        if raw.count("\n") > 1:
            continue
        if not re.search(r"[\u2010-\u2015\u2212OoIl\n]", raw):
            continue
        norm = _normalize_ocr_digits(raw)
        digits = re.sub(r"[^0-9]", "", norm)
        if not digits:
            continue
        if len(digits) == 12 and _has_before_ctx(text, s, PHILHEALTH_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_PHILHEALTH")
        elif len(digits) == 10 and _has_before_ctx(text, s, SSS_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_SSS")
        elif len(digits) in (9, 12, 14) and _has_before_ctx(text, s, TIN_CTX_RX, 30):
            add(s, e, "ID_NUMBER", "PH_TIN")

    # 11c. Tab-separated spreadsheet header-aligned IDs
    for s, e, cat, subtype in _detect_tabular_id_spans(text):
        add(s, e, cat, subtype)

    # 11d. Strictly context-gated Date of Birth (DOB)
    for lm in PH_DOB_LABEL_RX.finditer(text):
        dm = PH_DOB_DATE_RX.match(text, lm.end())
        if dm:
            add(dm.start(), dm.end(), "DOB", "PH_DOB")

    # 12. Deterministic PH Residential Address cues
    for m in PH_RESIDENTIAL_ADDR_RX.finditer(text):
        val = m.group(0).strip(" ,.;:")
        if len(val) >= 8:
            add(m.start(), m.start() + len(val), "ADDRESS", "PH_RESIDENTIAL_ADDRESS")

    return spans
