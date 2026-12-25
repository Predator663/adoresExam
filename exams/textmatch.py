"""Forgiving comparison of typed blank answers. Mirrored in frontend/lib/textmatch.ts: change both together.

"Domino." == "domino", “ice-cream” == "Ice cream", "x = 5." == "x=5", "1,500" == "1500".
Signs, decimals, brackets and factorials in maths answers keep their meaning."""
import re
import unicodedata
from decimal import Decimal

_SWAP = str.maketrans({"’": "'", "‘": "'", "´": "'", "`": "'", "“": '"', "”": '"', "«": '"', "»": '"', "–": "-", "—": "-", "‐": "-",
                       "‑": "-", "−": "-", "×": "*", "÷": "/", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""})
_SUPER = re.compile("[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_MATHS = re.compile(r"[0-9=+*/^<>%√π|_°]|^-|(?<![^\W\d_])[^\W\d_]\s*[-!']|-\s*[^\W\d_](?![^\W\d_])|\(.*,.*\)")
_NUMBER = re.compile(r"[+-]?(\d{1,3}(,\d{3})+(\.\d+)?|\d+([.,]\d+)?|\.\d+)$")


_SPELL = dict(p.split("=") for p in "colour=color colours=colors centre=center centres=centers metre=meter metres=meters litre=liter litres=liters fibre=fiber neighbour=neighbor labour=labor favour=favor honour=honor behaviour=behavior vapour=vapor harbour=harbor theatre=theater defence=defense programme=program grey=gray sulphur=sulfur aluminium=aluminum haemoglobin=hemoglobin oesophagus=esophagus foetus=fetus travelling=traveling travelled=traveled modelling=modeling analyse=analyze catalyse=catalyze".split())
_SPELL.update({s + e: s[:-1] + "z" + e for s in "organis recognis realis summaris memoris fertilis oxidis crystallis neutralis ionis magnetis vaporis minimis maximis civilis colonis industrialis".split() for e in ("e", "es", "ed", "ing", "ation")})
_ONES, _TENS, _ORD = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), "twenty thirty forty fifty sixty seventy eighty ninety".split(), "first second third fourth fifth sixth seventh eighth ninth tenth".split()
_CONTRACT = ((r"\bwon't\b", "will not"), (r"\bshan't\b", "shall not"), (r"\bcan't\b|\bcan not\b", "cannot"), (r"n't\b", " not"),
             (r"'re\b", " are"), (r"'ve\b", " have"), (r"'ll\b", " will"), (r"'m\b", " am"))


def _number(words):
    """"one hundred and five" -> 105; None if it is not a number written in words."""
    total = part = 0
    for w in words:
        if w in _ONES:
            part += _ONES.index(w)
        elif w in _TENS:
            part += 20 + 10 * _TENS.index(w)
        elif w == "hundred" and part:
            part *= 100
        elif w == "thousand" and part:
            total, part = total + part * 1000, 0
        elif w != "and":
            return None
    return total + part if words and words[0] != "and" and words[-1] != "and" else None


def _base(s, case_sensitive):
    s = _SUPER.sub(lambda m: "^" + unicodedata.normalize("NFKC", m.group()), str(s))  # x² stays x^2, not x2
    s = " ".join(unicodedata.normalize("NFKC", s).translate(_SWAP).split())
    return s if case_sensitive else s.casefold()


def keys(s, case_sensitive=False):
    """Every form of an answer that should count as the same."""
    s = _base(s, case_sensitive)
    t = (s.strip("\"' ") or s) if s[:1] in ("\"", "'") else s
    if len(t) > 1 and t[-1] in ".,;:?" and t[-2] != ".":
        t = t[:-1].rstrip("\"' ") or t
    if not t:
        return {t}
    if _MATHS.search(t):
        t = re.sub(r"(?<!\d) | (?!\d)", "", t)  # keeps the space in "3 1/2"
        if _NUMBER.match(t):
            n = t.replace(",", "") if re.search(r",\d{3}(?!\d)", t) or t.count(",") > 1 else t.replace(",", ".")
            return {"#" + format(Decimal(n).normalize(), "f")}
        return {t}
    plain = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c))
    for pattern, full in _CONTRACT:
        plain = re.sub(pattern, full, plain, flags=re.I)
    plain = plain.replace("&", " and ")
    out = set()
    for joiner in (" ", ""):
        w = re.sub(r"[-/]", joiner, plain)
        w = "".join(c for c in w if not unicodedata.category(c).startswith("P")).split()
        if len(w) > 1 and w[0].casefold() in ("a", "an", "the"):
            w = w[1:]
        w = [_SPELL.get(x, x) for x in w]
        n = _number([x.lower() for x in w])
        low = " ".join(w).lower()
        if low in _ORD:
            out.add(f"{_ORD.index(low) + 1}" + ("st", "nd", "rd", "th")[min(_ORD.index(low), 3)])
        out.add(" ".join(w) if n is None else f"#{n}")
    out.discard("")
    return out or {t}  # an answer that IS punctuation ("?" or ",") is compared as typed


def _close(a, b):
    """Teacher chose "forgive small slips": plural endings, a leading "to", or one wrong/missing/swapped letter in a long word."""
    def stem(s):
        s = re.sub(r"^to ", "", s)
        return re.sub(r"ies$", "y", s) if s.endswith("ies") else re.sub(r"(?:(?<=[sxz])|(?<=[cs]h))es$|(?<!s)s$", "", s)
    a, b = stem(a), stem(b)
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1 or a.startswith("#") or b.startswith("#") or _MATHS.search(a + " " + b):
        return False
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:] or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def matches(given, accepted, case_sensitive=False, exact=False, lenient=False):
    if exact:  # only extra spaces (and capitals, unless required) are forgiven
        g = _base(given, case_sensitive)
        return any(g == _base(a, case_sensitive) for a in accepted)
    g = keys(given, case_sensitive)
    other = [keys(a, case_sensitive) for a in accepted]
    return any(g & k for k in other) or (lenient and any(_close(x, y) for k in other for x in g for y in k))
