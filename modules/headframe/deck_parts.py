"""The small parts of a slide of « Stratégie » (deck.py): a number written for a person, a text cut between two words, a cell, a list."""
import re
from decimal import ROUND_HALF_UP, Decimal

SYMBOL = {"CAD": "$", "USD": "$", "EUR": "€", "CHF": "CHF", "GBP": "£"}


class Numbers:
    """12500.5 -> « 12 501 » in French, « 12,501 » in English."""

    def __init__(self, lang, currency):
        self.en, self.symbol = lang == "en", SYMBOL[currency]

    def num(self, v, digits=1):
        if v is None:
            return "—"
        text = "{:,.{}f}".format(Decimal(repr(abs(v))).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP), digits)  # a half goes up, as in the browser
        if digits:
            text = text.rstrip("0").rstrip(".")
        text = text if self.en else text.replace(",", "\u202f").replace(".", ",")
        return ("−" if v < 0 and text.strip("0,. ") else "") + text

    def hours(self, v):
        return "—" if v is None else self.num(v, 0 if abs(v) >= 100 else 1) + "\u00a0h"

    def money(self, v, digits=0):
        if v is None:
            return "—"
        if self.en:
            return ("−" if self.num(v, digits).startswith("−") else "") + self.symbol + ("\u00a0" if len(self.symbol) > 1 else "") + self.num(abs(v), digits)
        return self.num(v, digits) + "\u00a0" + self.symbol

    def percent(self, v):
        return "—" if v is None else self.num(v, 0) + ("%" if self.en else "\u00a0%")


# small words that announce the next one: a sentence cut after them reads as a mistake (« … un poste, ou une… »)
HANGING = re.compile(r"(?:[ ,;:.(]+(?:à|au|aux|avec|ce|dans|de|des|du|en|et|la|le|les|leur|leurs|ne|ou|où|par|pour|que|qui|sa|sans|se|ses|son|sous|sur|un|une|"
                     r"a|an|and|for|in|of|on|or|the|to|with))+$", re.I)


def _cut(text, limit=110):
    """The text on one line, cut between two words when it is too long, and never after a word that announces another."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    head = text[:limit - 1]
    head = head[:head.rfind(" ")] if " " in head[limit // 2:] and text[limit - 1] != " " else head
    return HANGING.sub("", head.rstrip(" ,;:.(")).rstrip(" ,;:.(") + "…"


def _tile(label, value, sub="", tone=""):
    return {"label": label, "value": value, "sub": sub, "tone": tone}


def _cell(text, tone="", code="", num=False, sub=""):
    return {"text": text, "tone": tone, "code": code, "num": num, "sub": sub}


def _more(rows, shown):
    """What a slide has no room for is counted, never left out in silence."""
    return [{"type": "more", "count": len(rows) - shown}] if len(rows) > shown else []


def _list(title, items, shown):
    return [{"type": "list", "title": title, "items": items[:shown]}] + _more(items, shown) if items else []
