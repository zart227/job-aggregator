from __future__ import annotations

import re
from typing import Any

CURRENCY_SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "₽": "RUB"}

RANGE_RE = re.compile(
    r"(?P<cur>[$€£]|USD|EUR|GBP)\s*(?P<min>[\d.,]+)\s*(?:[-–to]+)\s*(?P<max>[\d.,]+)\s*(?:k\b)?"
    r"|(?P<single_cur>[$€£]|USD|EUR|GBP)\s*(?P<single>[\d.,]+)\s*(?:k\b)?",
    re.I,
)

PERIOD_RE = re.compile(r"\b(per hour|/hr|hourly|per year|/year|annual|monthly)\b", re.I)
GROSS_NET_RE = re.compile(r"\b(gross|net|before tax|after tax)\b", re.I)


def _parse_amount(s: str) -> float | None:
    s = s.replace(",", "").strip()
    try:
        v = float(s)
        if v < 1000 and "." not in s:
            v *= 1000
        return v
    except ValueError:
        return None


def parse_salary(text: str | dict | None, undisclosed_label: str = "Не раскрыта") -> dict[str, Any]:
    if isinstance(text, dict):
        for key in ("display", "title", "value", "amount"):
            if text.get(key):
                text = str(text[key])
                break
        else:
            text = str(text)
    if not text or not str(text).strip():
        return {"display": undisclosed_label, "currency": None, "gross_net": None}
    text = str(text)

    gross_net = None
    gn = GROSS_NET_RE.search(text)
    if gn:
        gross_net = gn.group(1).lower()

    m = RANGE_RE.search(text)
    if m:
        cur_token = m.group("cur") or m.group("single_cur") or ""
        cur = CURRENCY_SYMBOLS.get(cur_token, cur_token.upper() if cur_token else None)
        if m.group("min") and m.group("max"):
            lo, hi = _parse_amount(m.group("min")), _parse_amount(m.group("max"))
            display = f"{cur or ''} {lo}-{hi}".strip()
        else:
            amt = _parse_amount(m.group("single") or "")
            display = f"{cur or ''} {amt}".strip()
        period = PERIOD_RE.search(text)
        if period:
            display += f" ({period.group(1).lower()})"
        return {"display": display, "currency": cur, "gross_net": gross_net}

    if re.search(r"\d", text):
        return {"display": text.strip()[:200], "currency": None, "gross_net": gross_net}

    return {"display": undisclosed_label, "currency": None, "gross_net": None}