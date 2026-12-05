from __future__ import annotations

import re
from typing import Any

from jobagg.config import load_config

US_ONLY_PATTERNS = [
    re.compile(r"\bus\s*only\b", re.I),
    re.compile(r"\busa\s*only\b", re.I),
    re.compile(r"\bunited states only\b", re.I),
    re.compile(r"\bmust be (?:a )?us (?:citizen|resident)\b", re.I),
    re.compile(r"\bauthorized to work in the (?:us|u\.s\.|united states)\b", re.I),
    re.compile(r"\bus remote\b", re.I),  # never worldwide
    re.compile(r"\bnorth america only\b", re.I),
]

EU_EMEA_PATTERNS = [
    re.compile(r"\bemea\b", re.I),
    re.compile(r"\beu\s*only\b", re.I),
    re.compile(r"\beurope\s*only\b", re.I),
    re.compile(r"\beu remote\b", re.I),
    re.compile(r"\beuropean (?:union|economic area)\b", re.I),
    re.compile(r"\bcet\b", re.I),
    re.compile(r"\bwithin (?:the )?eu\b", re.I),
]

WORLDWIDE_PATTERNS = [
    re.compile(r"\bworldwide\b", re.I),
    re.compile(r"\banywhere\b", re.I),
    re.compile(r"\bglobal(?:ly)?\s+remote\b", re.I),
    re.compile(r"\bwork from anywhere\b", re.I),
]

INTL_CONTRACTOR_PATTERNS = [
    re.compile(r"\binternational contractor\b", re.I),
    re.compile(r"\bcontractor (?:from )?any (?:country|location)\b", re.I),
    re.compile(r"\bb2b\s+(?:contract|worldwide)\b", re.I),
    re.compile(r"\beor\b", re.I),
    re.compile(r"\bemployer of record\b", re.I),
]

COUNTRY_RESTRICTED_PATTERNS = [
    re.compile(r"\buk only\b", re.I),
    re.compile(r"\bcanada only\b", re.I),
    re.compile(r"\blatam only\b", re.I),
    re.compile(r"\b(?:must be located in|based in) [A-Z][a-z]+(?: only)?\b"),
]


def _vietnam_in_list(items: list[str] | None, config: dict[str, Any]) -> bool:
    if not items:
        return False
    codes = {c.lower() for c in config.get("countries", {}).get("home_country_codes", ["VN", "Vietnam"])}
    codes.add("vietnam")
    codes.add("vn")
    for item in items:
        if str(item).strip().lower() in codes:
            return True
    return False


def classify_geo(
    *,
    location_text: str = "",
    restriction_list: list[str] | None = None,
    description: str = "",
    config: dict[str, Any] | None = None,
) -> tuple[str, str, bool]:
    """
    Returns (geo_class, detail, vietnam_listed).
    """
    config = config or load_config()
    blob = " ".join(filter(None, [location_text, description]))
    vietnam_listed = _vietnam_in_list(restriction_list, config)

    # Structured: empty restrictions on Himalayas-style APIs => worldwide
    if restriction_list is not None:
        if len(restriction_list) == 0:
            return "worldwide", "empty locationRestrictions", vietnam_listed
        if vietnam_listed:
            return "worldwide", "Vietnam listed in restrictions", True
        # Named countries without Vietnam
        joined = ", ".join(restriction_list)
        lower_joined = joined.lower()
        if any(p.search(lower_joined) for p in US_ONLY_PATTERNS) or re.search(
            r"\b(united states|usa|us)\b", lower_joined
        ) and "canada" not in lower_joined:
            return "us_only", joined, False
        if any(x in lower_joined for x in ("europe", "emea", "eu")):
            return "emea_europe", joined, False
        return "country_restricted", joined, False

    text = blob.lower()

    if any(p.search(text) for p in US_ONLY_PATTERNS):
        return "us_only", "US-only heuristics", vietnam_listed
    if any(p.search(text) for p in EU_EMEA_PATTERNS):
        return "emea_europe", "EMEA/Europe heuristics", vietnam_listed
    if any(p.search(text) for p in COUNTRY_RESTRICTED_PATTERNS):
        return "country_restricted", "country-only phrase", vietnam_listed
    if any(p.search(text) for p in INTL_CONTRACTOR_PATTERNS):
        return "international_contractor", "contractor/B2B international", vietnam_listed
    if any(p.search(text) for p in WORLDWIDE_PATTERNS):
        return "worldwide", "worldwide keywords", vietnam_listed

    if not text.strip():
        return "unknown", "no geo data", vietnam_listed

    # Any explicit country list mention without worldwide
    if re.search(r"\bonly\b", text) and not vietnam_listed:
        if "vietnam" not in text and "vn" not in text.split():
            return "country_restricted", "restricted geography in text", False

    return "unknown", "unclassified", vietnam_listed


def workable_from_vietnam(geo_class: str, vietnam_listed: bool) -> bool:
    if vietnam_listed:
        return True
    if geo_class in ("worldwide", "international_contractor"):
        return True
    if geo_class in ("us_only", "country_restricted"):
        return False
    if geo_class in ("emea_europe", "unknown"):
        return None  # type: ignore[return-value]  # needs check
    return None