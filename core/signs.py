"""Signs that a number cannot lose (0.7.3, D-F-054): superscripts, subscripts, minus, « ≠ », fractions, Greek letters.

for_pdf(text)              what the fonts of a PDF can write (Helvetica, cp1252) without changing what it says: « 10⁶ » -> « 10^6 », never « 106 »
script(text, side, before) a run that Word or HTML raises or lowers, in Unicode: 10 + « -3 » raised -> « 10⁻³ », « max » lowered -> « _max »

One function for every PDF of the platform (pages, documents, Diamond, plans): no writer has its own table. What has no sign and no safe
way to say it stays « ? », which shows that something is missing.
"""
import re
import unicodedata

SUPER = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ", "0123456789+-=()ni"))
SUB = dict(zip("₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ", "0123456789+-=()aehijklmnoprstuvx"))
GREEK = dict(zip("αβγδεζηθικλνξοπρςστυφχψωϑϕϵ", "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda nu xi omicron pi rho sigma sigma tau upsilon phi chi psi "
                 "omega theta phi epsilon".split()))
GREEK.update({k.upper(): v.capitalize() for k, v in list(GREEK.items()) if len(k.upper()) == 1 and k not in "ςϑϕϵω"})  # Ω is the Ohm of the table below
NAMES = dict(GREEK, **{"∑": "sum", "∫": "int", "∇": "nabla", "∠": "angle", "∝": "prop.", "∈": "in", "∉": "not in", "∞": "inf"})  # written as words, apart from what touches them
REPLACE = {
    "→": "->", "➜": "->", "←": "<-", "↔": "<->", "⇒": "=>", "⇔": "<=>", "≤": "<=", "≥": ">=", "⩽": "<=", "⩾": ">=", "≪": "<<", "≫": ">>", "≠": "!=", "≢": "!=", "≡": "==",
    "≈": "~", "∼": "~", "≃": "~", "≅": "~", "∂": "d",
    "−": "-", "‐": "-", "‑": "-", "‒": "-", "⁃": "-", "―": "—", "\u00ad": "", "∓": "-/+", "×": "x", "∗": "*", "⋅": "·", "∙": "·", "∕": "/", "⁄": "/", "∥": "//",
    "′": "'", "″": '"', "‴": "'''", "⌀": "Ø", "∅": "Ø", "Ω": "Ohm", "Ω": "Ohm", "µ": "u", "μ": "u", "ħ": "h", "Ł": "L", "ł": "l", "Đ": "D", "đ": "d", "ı": "i",
    "◆": "*", "★": "*", "☆": "*", "✓": "v", "✔": "v", "✕": "x", "✗": "x", "✘": "x", "☐": "[ ]", "☑": "[x]", "☒": "[x]", "⚠": "(!)", "⇩": "", "⇧": "", "↺": "", "↶": "", "▾": "",
    "\u202f": " ", "\u2009": " ", "\u200b": "", "\u200c": "", "\u200d": "", "\u2060": "", "\ufeff": "", "\ufe0e": "", "\ufe0f": ""}

_RAISED, _LOWERED = re.compile("[{}]+".format("".join(SUPER))), re.compile("(.?)([{}]+)".format("".join(SUB)), re.S)
_FRACTION = re.compile("(\\d?)([⅐⅑⅒⅓⅔⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞↉])")
_ROOT = re.compile(r"([√∛])\s*(?:(\w+(?:[.,]\d+)?)|(?=(\()))?")
_NAMES, _OHM = re.compile("[{}]+".format("".join(NAMES))), re.compile("[ΩΩ](?=[^\\W\\d])")
_ORDINAL, _TITLE = re.compile(r"(?i)^(er|ers|re|res|e|es|ème|èmes|eme|emes|nd|nde|nds|st|rd|th|o|os|a)$"), re.compile(r"^(me|mes|lle|lles|gr|r)$")


def _mark(text, sign):
    """« 6 » -> « ^6 », « -3 » -> « ^-3 », « n+1 » -> « ^(n+1) »: one mark for the whole run."""
    return sign + (text if re.match(r"^[-+]?\w+$", text) else "({})".format(text.strip("()") if text[:1] == "(" and text[-1:] == ")" else text))


def _raised(m):
    run = m.group(0)
    return run if set(run) <= set("¹²³") else _mark("".join(SUPER[c] for c in run), "^")


def _lowered(m):
    before, text = m.group(1), "".join(SUB[c] for c in m.group(2))
    return before + (text if text.isdigit() and not before.isdigit() else _mark(text, "_"))  # CO2, H2O, x1, but 10_2


def _root(m):
    name = "sqrt" if m.group(1) == "√" else "cbrt"
    return name if m.group(3) else "{}({})".format(name, m.group(2)) if m.group(2) else name


def _names(m):
    """« ΔT » -> « Delta T », « 2πr² » -> « 2 pi r² », « σ₁ » -> « sigma1 »."""
    before, after = m.string[m.start() - 1:m.start()], m.string[m.end():m.end() + 1]
    return (" " if before.isalnum() else "") + " ".join(NAMES[c] for c in m.group(0)) + (" " if after.isalnum() and after not in SUB and after not in "¹²³" else "")


def for_pdf(text):
    text = str(text)
    if text.isascii():
        return text
    text = _RAISED.sub(_raised, text)
    text = _FRACTION.sub(lambda m: m.group(1) + (" " if m.group(1) else "") + unicodedata.normalize("NFKC", m.group(2)).replace("⁄", "/"), text)
    text = _NAMES.sub(_names, _OHM.sub("Ohm ", _ROOT.sub(_root, text)))
    text = _LOWERED.sub(_lowered, text)
    out = []
    for ch in text:
        ch = REPLACE.get(ch, ch)
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            out.append(_closest(ch))
    return "".join(out)


def _closest(ch):
    """The letter under an accent the font has not (« ő » -> « o »), « not » before a sign that is struck through, or « ? »."""
    parts = unicodedata.normalize("NFKD", ch)
    struck = "\u0338" in parts
    kept = "".join(REPLACE.get(c, c) for c in parts if not unicodedata.combining(c)).encode("cp1252", "ignore").decode("cp1252")
    return ("!" + kept if struck else kept) if kept else "?"


def script(text, side, before=""):
    """The text of a run that is raised (side « sup ») or lowered (« sub »), once its position is gone; `before` = what it follows."""
    core = text.strip()
    table = {v: k for k, v in (SUPER if side == "sup" else {k: v for k, v in SUB.items() if not v.isalpha()}).items()}
    plain = core.replace("−", "-").replace("–", "-").replace("‑", "-")
    if core and all(c in table for c in plain):
        new = "".join(table[c] for c in plain)
    elif not any(c.isalnum() for c in core):
        return text  # a mark of its own: °, ®, *
    elif side == "sup" and (core.upper() == "TM" or (before[-1:].isdigit() or before[-1:].lower() in ("n", "")) and _ORDINAL.match(core) or before[-1:] in ("M", "D") and _TITLE.match(core)):
        return text  # 1er, 2e, 3rd, no, Mme, Dr: read as they are
    else:
        new = _mark(plain, "^" if side == "sup" else "_")
    return text.replace(core, new, 1)
