import re, hashlib

ALIASES = {
    "andrew cuomo": ["andrew cuomo", "cuomo"],
    "zohran momdani": ["zohran momdani", "momdani"],
}

def _clean(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9\s|:/-]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def normalize_name(s: str) -> str:
    s = _clean(s)
    return s

def canonical_candidate(s: str) -> str:
    s = normalize_name(s)
    for canon, aliases in ALIASES.items():
        if s in aliases:
            return canon
    return s

def normalize_office(s: str) -> str:
    s = normalize_name(s)
    s = s.replace("mayoral", "mayor")
    return s

def canonical_event_key(jurisdiction: str, office: str, year: str, resolution_source: str) -> str:
    j = normalize_name(jurisdiction)
    o = normalize_office(office)
    y = normalize_name(year)
    r = normalize_name(resolution_source)
    return f"{j}|{o}|{y}|winner_cert|{r}"

def fingerprint_rules(*parts: str) -> str:
    cleaned = " ".join([_clean(p) for p in parts if p])
    return hashlib.sha256(cleaned.encode()).hexdigest()
