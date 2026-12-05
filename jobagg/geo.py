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
    re.compile(r"\bus remote\b", re.I),
    re.compile(r"\bremote\s*[-–]\s*us\b", re.I),
    re.compile(r"\bu\.s\.-based\b", re.I),
    re.compile(r"\bus-based\b", re.I),
    re.compile(r"\bnorth america only\b", re.I),
    re.compile(r"\bmust (?:be )?located in (?:the )?(?:us|u\.s\.|united states)\b", re.I),
    re.compile(r"\beligibility.*(?:us|u\.s\.|united states)\b", re.I),
]

US_EMPLOYMENT_SIGNALS = US_ONLY_PATTERNS + [
    re.compile(r"\bsecurity clearance\b", re.I),
    re.compile(r"\b(?:secret|top secret|ts\/sci)\s+clearance\b", re.I),
    re.compile(r"\bw-2\b", re.I),
    re.compile(r"\b401\s*\(?k\)?\b", re.I),
    re.compile(r"\bhealth (?:insurance|benefits).*(?:us|401)", re.I),
    re.compile(r"\bheadquarters:\s*.*united states\b", re.I),
    re.compile(r"\b(?:must|need to) be in (?:the )?(?:us|u\.s\.)\b", re.I),
    re.compile(r"\b(?:pst|est|cst|mst|pdt|edt)\b", re.I),
    re.compile(r"\bunited states\b", re.I),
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

WORLDWIDE_HIRING_PATTERNS = [
    re.compile(r"\bwork from anywhere\b", re.I),
    re.compile(r"\bhiring (?:worldwide|globally|anywhere)\b", re.I),
    re.compile(r"\bopen to (?:candidates|applicants) (?:from|in) any\b", re.I),
    re.compile(r"\b(?:any|all) countries\b", re.I),
    re.compile(r"\bany country\b", re.I),
    re.compile(r"\bglobal(?:ly)?\s+remote\b", re.I),
    re.compile(r"\blocation:\s*worldwide\b", re.I),
    re.compile(r"\bcandidates (?:may|can) be located anywhere\b", re.I),
    re.compile(r"\bremote(?:\s+|-)worldwide\b", re.I),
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

# Loose "worldwide"/"anywhere" in marketing copy — not valid alone for hiring geo.
MARKETING_WORLDWIDE = re.compile(
    r"\b(?:clients|customers|developers|users|operate|serving|empower\w*|available to)\w* .{0,40}\b(?:worldwide|anywhere)\b",
    re.I,
)

AGGREGATOR_WORLDWIDE_LOC = re.compile(r"^\s*worldwide\s*$", re.I)

SINGLE_COUNTRY_LOC = re.compile(
    r"^\s*(?:remote\s*[-–]?\s*)?"
    r"(ireland|india|germany|poland|uk|united kingdom|france|spain|italy|romania|greece|"
    r"bulgaria|ukraine|turkey|türkiye|lithuania|slovakia|austria|portugal|canada|australia|"
    r"united states|usa|japan|brazil|mexico|netherlands|belgium|sweden|norway|denmark|finland)"
    r"(?:\s*,.*)?\s*$",
    re.I,
)


def _strip_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _vietnam_in_list(items: list[str] | None, config: dict[str, Any]) -> bool:
    if not items:
        return False
    codes = {c.lower() for c in config.get("countries", {}).get("home_country_codes", ["VN", "Vietnam"])}
    codes.update({"vietnam", "vn"})
    for item in items:
        if str(item).strip().lower() in codes:
            return True
    return False


def _has_us_employment_signals(text: str) -> bool:
    return any(p.search(text) for p in US_EMPLOYMENT_SIGNALS)


def _explicit_worldwide_hiring(text: str) -> bool:
    if not text:
        return False
    if MARKETING_WORLDWIDE.search(text) and not any(p.search(text) for p in WORLDWIDE_HIRING_PATTERNS):
        return False
    return any(p.search(text) for p in WORLDWIDE_HIRING_PATTERNS) or (
        re.search(r"\bworldwide\b", text, re.I) is not None
        and re.search(r"\b(?:remote|location|based|eligible|hire|hiring|open)\b", text, re.I) is not None
        and not _has_us_employment_signals(text)
    )


def _classify_location_field(loc: str, description: str) -> tuple[str, str] | None:
    """Geo signal from the source location field (not marketing body text)."""
    if not loc:
        return None
    loc_clean = loc.strip()
    loc_l = loc_clean.lower()

    if AGGREGATOR_WORLDWIDE_LOC.match(loc_clean):
        if _has_us_employment_signals(description):
            return "us_only", "aggregator Worldwide + US employment signals"
        return "unknown", "aggregator Worldwide without hiring confirmation"

    if any(p.search(loc_l) for p in US_ONLY_PATTERNS) or loc_l in ("united states", "usa", "us"):
        return "us_only", f"location field: {loc_clean[:80]}"

    if any(p.search(loc_l) for p in EU_EMEA_PATTERNS):
        return "emea_europe", f"location field: {loc_clean[:80]}"

    m = SINGLE_COUNTRY_LOC.match(loc_clean)
    if m:
        country = m.group(1).lower()
        if country in ("united states", "usa"):
            return "us_only", f"location field country: {country}"
        if country in ("uk", "united kingdom") or "europe" in loc_l:
            return "emea_europe", f"location field: {loc_clean[:80]}"
        return "country_restricted", f"location field country: {loc_clean[:80]}"

    if _explicit_worldwide_hiring(loc_clean):
        return "worldwide", f"location field: {loc_clean[:80]}"

    if len(loc_clean) < 120 and "," in loc_clean and not _has_us_employment_signals(loc_clean):
        parts = [p.strip() for p in loc_clean.split(",") if p.strip()]
        if len(parts) >= 3:
            return "country_restricted", f"location field country list ({len(parts)} countries)"

    return None


EU_CITY_MARKERS = (
    "munich",
    "münchen",
    "berlin",
    "london",
    "paris",
    "amsterdam",
    "dublin",
    "prague",
    "vienna",
    "wien",
    "zurich",
    "hamburg",
    "frankfurt",
    "cologne",
    "madrid",
    "barcelona",
    "milan",
    "rome",
    "brussels",
    "stockholm",
    "copenhagen",
    "oslo",
    "helsinki",
    "warsaw",
    "krakow",
    "lisbon",
)


def classify_arbeitnow_geo(
    location_text: str,
    source_remote: bool | None,
) -> tuple[str, str, bool] | None:
    """Arbeitnow: never infer worldwide from marketing; use remote flag + location."""
    if source_remote is False:
        return "country_restricted", "arbeitnow on-site only", False
    if source_remote is not True:
        return None
    loc_raw = (location_text or "").strip()
    loc = loc_raw.lower()
    if not loc or loc in ("remote", "fully remote", "remote europe"):
        return "unknown", "arbeitnow remote without location detail", False
    if any(x in loc for x in ("london", "united kingdom", " uk", "england")):
        return "emea_europe", f"arbeitnow remote: {loc_raw}", False
    if any(x in loc for x in ("emea", "europe", "eu")):
        return "emea_europe", f"arbeitnow remote: {loc_raw}", False
    if any(city in loc for city in EU_CITY_MARKERS):
        return "country_restricted", f"arbeitnow remote in {loc_raw}", False
    return "country_restricted", f"arbeitnow remote: {loc_raw}", False


def classify_geo(
    *,
    location_text: str = "",
    restriction_list: list[str] | None = None,
    description: str = "",
    config: dict[str, Any] | None = None,
    sources: list[str] | None = None,
    source_remote: bool | None = None,
) -> tuple[str, str, bool]:
    """
    Returns (geo_class, detail, vietnam_listed).
    Default is Unknown unless there is explicit worldwide/international evidence.
    """
    config = config or load_config()
    loc = _strip_html(location_text)
    desc = _strip_html(description)
    full = f"{loc} {desc}".strip()
    vietnam_listed = _vietnam_in_list(restriction_list, config)

    if sources and "arbeitnow" in sources:
        arbeit = classify_arbeitnow_geo(location_text or loc, source_remote)
        if arbeit is not None:
            return arbeit[0], arbeit[1], arbeit[2]

    if restriction_list is not None:
        if len(restriction_list) == 0:
            return "unknown", "empty locationRestrictions", vietnam_listed
        if vietnam_listed:
            return "worldwide", "Vietnam listed in restrictions", True
        joined = ", ".join(restriction_list)
        lower_joined = joined.lower()
        if any(p.search(lower_joined) for p in US_ONLY_PATTERNS) or (
            re.search(r"\b(united states|usa|us)\b", lower_joined) and "canada" not in lower_joined
        ):
            return "us_only", joined, False
        if any(x in lower_joined for x in ("europe", "emea", "eu")):
            return "emea_europe", joined, False
        return "country_restricted", joined, False

    if _has_us_employment_signals(full):
        return "us_only", "US employment/location signals", vietnam_listed

    loc_result = _classify_location_field(loc, desc)
    if loc_result:
        geo, detail = loc_result
        return geo, detail, vietnam_listed

    if any(p.search(full) for p in US_ONLY_PATTERNS):
        return "us_only", "US-only heuristics", vietnam_listed
    if any(p.search(full) for p in EU_EMEA_PATTERNS):
        return "emea_europe", "EMEA/Europe heuristics", vietnam_listed
    if any(p.search(full) for p in COUNTRY_RESTRICTED_PATTERNS):
        return "country_restricted", "country-only phrase", vietnam_listed
    if any(p.search(full) for p in INTL_CONTRACTOR_PATTERNS):
        return "international_contractor", "contractor/B2B international", vietnam_listed

    if _explicit_worldwide_hiring(loc) or _explicit_worldwide_hiring(desc):
        return "worldwide", "explicit worldwide hiring language", vietnam_listed

    if re.search(r"\bworldwide\b", full, re.I) and not MARKETING_WORLDWIDE.search(full):
        if re.search(r"\b(remote|location|eligible|based)\b.{0,40}\bworldwide\b", full, re.I):
            return "worldwide", "worldwide tied to work location", vietnam_listed

    if not full.strip():
        return "unknown", "no geo data", vietnam_listed

    if re.search(r"\bonly\b", full, re.I) and not vietnam_listed:
        if "vietnam" not in full.lower():
            return "country_restricted", "restricted geography in text", False

    return "unknown", "no explicit worldwide evidence", vietnam_listed


def workable_from_vietnam(geo_class: str, vietnam_listed: bool) -> bool:
    if vietnam_listed:
        return True
    if geo_class in ("worldwide", "international_contractor"):
        return True
    if geo_class in ("us_only", "country_restricted"):
        return False
    if geo_class in ("emea_europe", "unknown"):
        return None  # type: ignore[return-value]
    return None