import re


def school_dial():
    """The calling code of the current school (Settings). 255 if it cannot be read."""
    try:
        from core.models import SchoolSettings
        return SchoolSettings.load().phone_dial or "255"
    except Exception:
        return "255"


def normalize_phone(raw, dial=None):
    """Tanzania (255): 0712 345 678, 712345678, 255712345678 and +255 712 345 678 all become +255712345678.
    Any other country code: the national number (6 to 12 digits, without the leading 0) is joined to the code.
    A number written with a different country code (+44 ...) is kept as an international number."""
    dial = dial or school_dial()
    if isinstance(raw, float) and raw.is_integer():
        raw = int(raw)  # Excel turns 712345678 into 712345678.0
    text = str(raw or "").strip()
    s = re.sub(r"[^\d+]", "", text)
    plus = s.startswith("+")
    if plus:
        s = s[1:]
    elif s.startswith("00"):
        s, plus = s[2:], True
    if dial == "255":
        if s.startswith("255"):
            rest = s[3:]
        elif s.startswith("0"):
            rest = s[1:]
        else:
            rest = s
        return "+255" + rest if len(rest) == 9 and rest[0] in "67" else None
    if s.startswith(dial):
        rest = s[len(dial):]
    elif plus:
        return "+" + s if 8 <= len(s) <= 15 and s[0] != "0" else None
    elif s.startswith("0"):
        rest = s[1:]
    else:
        rest = s
    return f"+{dial}{rest}" if 6 <= len(rest) <= 12 and rest[0] != "0" else None


def mask(phone):
    p = phone or ""
    if len(p) == 13 and p.startswith("+255"):
        return f"+255 {p[4]}•• ••• {p[-3:]}"
    return f"{p[:4]} ••• {p[-3:]}" if p.startswith("+") and len(p) >= 9 else "•••"
