"""Shared paths, the MARS API client and field normalisation for the Specialty Crop Margin Tracker.

The MARS API returns one JSON record per quote. Field names are not published in one place,
so every field the pipeline needs is looked up through an alias list (FIELD_ALIASES). If a
required field is missing, the run stops and points to data/raw/schema_report.md, which
01_discover.py writes from a live call.
"""

import datetime as dt
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
RAW = ROOT / "data" / "raw"
NORM = ROOT / "data" / "normalized"
PROC = ROOT / "data" / "processed"
SITE = ROOT / "site"

API_BASE = "https://marsapi.ams.usda.gov/services/v1.2"
LEVELS = {
    # level id: MARS market_types label, display label
    "shipping": ("Shipping Point", "Shipping point"),
    "terminal": ("Terminal", "Terminal market"),
}

# Confirmed against live MARS responses on 20 Dec 2026 (reports 2311 terminal, 2396 shipping
# point): terminal reports use variety/package/environment/origin; shipping-point reports use
# var/pkg/env and have no origin field (the place is in district or commodity_comments).
FIELD_ALIASES = {
    "report_date": ["report_date", "report_end_date", "published_date", "reportDate"],
    "commodity": ["commodity", "commodity_name"],
    "variety": ["variety", "var"],
    "package": ["package", "pkg", "package_type"],
    "origin": ["origin", "origin_state", "state_of_origin", "origin_name"],
    "district": ["district", "origin_district", "growing_area"],
    "comments": ["commodity_comments"],
    "item_size": ["item_size", "size"],
    "organic": ["organic", "organic_flag"],
    "env": ["environment", "env"],
    "quality": ["quality"],
    "appearance": ["appearance", "appear"],
    "condition": ["condition", "cond"],
    "unit_sales": ["unit_sales"],
    "grade": ["grade"],
    "storage": ["storage"],
    "low": ["low_price", "price_low", "low"],
    "high": ["high_price", "price_high", "high"],
    "mostly_low": ["mostly_low_price", "mostly_low"],
    "mostly_high": ["mostly_high_price", "mostly_high"],
    "market": ["market_location_name", "market_location_city", "market_name", "market", "city_name"],
    "slug": ["slug_name", "slug_id", "report_slug"],
}
REQUIRED = ["report_date", "commodity", "package", "low", "high"]

NORM_COLUMNS = ["date", "series", "commodity", "variety", "package", "origin", "env", "item_size",
                "organic", "grade", "storage", "low", "high", "mostly_low", "mostly_high", "mid",
                "market", "slug"]

US_STATES = {
    "ALABAMA": "AL", "ALASKA": "AK", "ARIZONA": "AZ", "ARKANSAS": "AR", "CALIFORNIA": "CA",
    "COLORADO": "CO", "CONNECTICUT": "CT", "DELAWARE": "DE", "FLORIDA": "FL", "GEORGIA": "GA",
    "HAWAII": "HI", "IDAHO": "ID", "ILLINOIS": "IL", "INDIANA": "IN", "IOWA": "IA", "KANSAS": "KS",
    "KENTUCKY": "KY", "LOUISIANA": "LA", "MAINE": "ME", "MARYLAND": "MD", "MASSACHUSETTS": "MA",
    "MICHIGAN": "MI", "MINNESOTA": "MN", "MISSISSIPPI": "MS", "MISSOURI": "MO", "MONTANA": "MT",
    "NEBRASKA": "NE", "NEVADA": "NV", "NEW HAMPSHIRE": "NH", "NEW JERSEY": "NJ", "NEW MEXICO": "NM",
    "NEW YORK": "NY", "NORTH CAROLINA": "NC", "NORTH DAKOTA": "ND", "OHIO": "OH", "OKLAHOMA": "OK",
    "OREGON": "OR", "PENNSYLVANIA": "PA", "RHODE ISLAND": "RI", "SOUTH CAROLINA": "SC",
    "SOUTH DAKOTA": "SD", "TENNESSEE": "TN", "TEXAS": "TX", "UTAH": "UT", "VERMONT": "VT",
    "VIRGINIA": "VA", "WASHINGTON": "WA", "WEST VIRGINIA": "WV", "WISCONSIN": "WI", "WYOMING": "WY",
    "PUERTO RICO": "PR",
}
STATE_CODES = set(US_STATES.values())
# Two-letter origin codes used on terminal reports that do not collide with a state code.
# (CO is Colorado, never Colombia; GA is Georgia.) Unlisted codes are kept as written and
# listed in the QA report.
COUNTRY_CODES = {"MX": "Mexico", "CL": "Chile", "PE": "Peru", "GU": "Guatemala",
                 "HN": "Honduras", "CR": "Costa Rica", "NZ": "New Zealand", "EC": "Ecuador",
                 "CN": "Canada", "SA": "South Africa"}
# Place names seen in MARS origins that are not a state or country name
PLACE_ALIASES = {"LONG ISLAND": "NY", "UNITED STATES": "US"}

COUNTRIES = ["MEXICO", "CANADA", "CHILE", "PERU", "GUATEMALA", "COSTA RICA", "HONDURAS",
             "COLOMBIA", "ECUADOR", "NEW ZEALAND", "ARGENTINA", "SOUTH AFRICA", "MOROCCO",
             "DOMINICAN REPUBLIC", "NETHERLANDS", "SPAIN", "ISRAEL", "BRAZIL", "AUSTRALIA",
             "NICARAGUA", "JAMAICA", "BELGIUM", "FRANCE", "CHINA", "FIJI", "PANAMA", "BELIZE",
             "EL SALVADOR", "ITALY", "URUGUAY", "JAPAN", "KOREA", "INDIA", "EGYPT", "TURKEY",
             "PORTUGAL", "GREECE", "TAIWAN", "THAILAND", "VIETNAM", "PHILIPPINES", "HAITI"]


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, obj, compact=False):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        p.write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    else:
        p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def mars_date(d):
    return d.strftime("%m/%d/%Y")


# --------------------------------------------------------------------------- API client

class MarsClient:
    """Minimal MARS client. Auth is HTTP basic with the API key as user name, empty password.

    Endpoints used (both confirmed live on 20 Dec 2026):
      /reports                                   catalogue of every report
      /reports/<slug_id>/Report%20Details?q=report_date=MM/DD/YYYY:MM/DD/YYYY
    With MARS_FIXTURE set to a directory, the client serves synthetic records from
    <dir>/reports.json and <dir>/<slug_id>.json instead (tests only, never the live site).
    """

    def __init__(self, key=None, fixture=None, pause=0.4):
        self.key = key or os.environ.get("MARS_API_KEY", "")
        self.fixture = fixture or os.environ.get("MARS_FIXTURE", "")
        self.pause = pause
        if not self.fixture and not self.key:
            raise SystemExit("MARS_API_KEY is not set (and MARS_FIXTURE is not set).")

    def _get(self, path, params=None):
        import requests
        url = f"{API_BASE}/{path}"
        for attempt in range(6):
            try:
                r = requests.get(url, params=params, auth=(self.key, ""), timeout=180)
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code == 200:
                time.sleep(self.pause)
                return r.json(), r.url
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            raise SystemExit(f"MARS returned HTTP {r.status_code} for {r.url}: {r.text[:300]}")
        raise SystemExit(f"MARS query failed after retries: {url} {params}")

    def reports(self):
        if self.fixture:
            return json.loads((Path(self.fixture) / "reports.json").read_text())
        data, _ = self._get("reports")
        return data

    def details(self, slug_id, start, end):
        """Every price row of one report between two dates (inclusive)."""
        q = f"report_date={mars_date(start)}:{mars_date(end)}"
        path = f"reports/{slug_id}/Report%20Details"
        if self.fixture:
            f = Path(self.fixture) / f"{slug_id}.json"
            rows = json.loads(f.read_text()) if f.exists() else []
            rows = [r for r in rows if start <= parse_date(r["report_date"]) <= end]
            return rows, f"{API_BASE}/{path}?q={q}"
        data, url = self._get(path, {"q": q})
        rows = extract_results(data)
        stats = data.get("stats", {}) if isinstance(data, dict) else {}
        total, got = stats.get("totalRows"), stats.get("returnedRows")
        if total and got and total > got and end > start:
            # more rows than one call returns: split the range in two
            mid = start + (end - start) // 2
            a, _ = self.details(slug_id, start, mid)
            b, _ = self.details(slug_id, mid + dt.timedelta(days=1), end)
            rows = a + b
        return rows, url


def extract_results(payload):
    """MARS wraps records differently by endpoint; accept the shapes seen in the wild."""
    if isinstance(payload, list):
        # some endpoints return [ {..section.., results:[...]}, ... ]
        if payload and isinstance(payload[0], dict) and "results" in payload[0]:
            out = []
            for sec in payload:
                out.extend(sec.get("results") or [])
            return out
        return payload
    if isinstance(payload, dict):
        for k in ("results", "data", "records"):
            if isinstance(payload.get(k), list):
                return payload[k]
    return []


# --------------------------------------------------------------------------- normalisation

def resolve_fields(records):
    """Map our field names to the keys present in the records."""
    keys = set()
    for r in records[:2000]:
        keys.update(r.keys())
    lower = {k.lower(): k for k in keys}
    found = {}
    for f, aliases in FIELD_ALIASES.items():
        for a in aliases:
            if a.lower() in lower:
                found[f] = lower[a.lower()]
                break
    return found, sorted(keys)


def parse_date(v):
    if v is None or v == "":
        return None
    s = str(v).strip()[:10]
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def to_float(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if v == v else None
    s = str(v).strip().replace("$", "").replace(",", "")
    if s in ("", "N/A", "NA", "U", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def clean_text(v):
    if v is None:
        return ""
    s = re.sub(r"\s+", " ", str(v)).strip().lower()
    return "" if s in ("n/a", "na", "none", "null") else s


def to_organic(v):
    s = clean_text(v)
    return s in ("y", "yes", "true", "1", "organic")


def _recognise(raw):
    s = re.sub(r"\s+", " ", str(raw or "")).strip().upper()
    if not s or s == "N/A":
        return ""
    if s in STATE_CODES:
        return s
    if s in US_STATES:
        return US_STATES[s]
    if s in COUNTRY_CODES:
        return COUNTRY_CODES[s]
    for c in sorted(COUNTRIES, key=len, reverse=True):
        if re.search(rf"\b{c}\b", s):
            return c.title()
    # longest names first, so "WEST VIRGINIA" wins over "VIRGINIA"
    for name in sorted(US_STATES, key=len, reverse=True):
        if re.search(rf"\b{name}\b", s):
            return US_STATES[name]
    return ""


def norm_origin(origin, district="", comments=""):
    """Origin to a U.S. state code, a combined code such as AZ-CA, or a country name.

    Terminal reports give `origin` ("Florida", "Mexico", "Arizona-California"). Shipping-point
    reports have no origin field: the place is in `district` ("SALINAS-WATSONVILLE CALIFORNIA",
    "PERU IMPORTS - PORTS OF ENTRY SOUTH FLORIDA") or, for mixed import districts, in the first
    sentence of `commodity_comments` ("DOMINICAN REPUBLIC. Via Air.").
    """
    o = re.sub(r"\s+", " ", str(origin or "")).strip()
    if o.upper() in ("N/A", "NONE", "NULL"):
        o = ""   # MARS sometimes writes the word "None" for a missing origin
    if o.upper() in PLACE_ALIASES:
        return PLACE_ALIASES[o.upper()]
    if o:
        expand = lambda p: re.sub(r"^(N|S|W)\.? ", lambda m: {"N": "NORTH ", "S": "SOUTH ", "W": "WEST "}[m.group(1)], p.upper())
        parts = [expand(p.strip()) for p in o.split("-")]
        if len(parts) > 1 and all(p in US_STATES for p in parts):
            return "-".join(US_STATES[p] for p in parts)
        hit = _recognise(o)
        return hit or (o.title() if len(o) > 2 else o.upper())
    d = str(district or "")
    if d and "IMPORTS" in d.upper() and "PORTS OF ENTRY" in d.upper():
        # "<REGION> IMPORTS - PORTS OF ENTRY <US PLACE>": the origin is before IMPORTS
        hit = _recognise(d.upper().split("IMPORTS")[0])
        if not hit:
            hit = _recognise(str(comments or "").split(".")[0])
        return hit
    return _recognise(d) or _recognise(str(comments or "").split(".")[0])


def norm_size(v):
    s = clean_text(v)
    s = re.sub(r"\b(size|film wrapped|wrapped)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


def midpoint(low, high, mlow, mhigh):
    if mlow is not None and mhigh is not None:
        return (mlow + mhigh) / 2.0
    if mlow is not None and mhigh is None:
        return mlow
    if low is not None and high is not None:
        return (low + high) / 2.0
    return low if low is not None else high


def series_matcher(cfg):
    """Function: MARS commodity name -> tracker series id (or None)."""
    pats = [(c["id"], [re.compile(p, re.I) for p in c["patterns"]]) for c in cfg["commodities"]]
    cache = {}

    def match(name):
        if name not in cache:
            cache[name] = next((cid for cid, ps in pats if any(p.search(name) for p in ps)), None)
        return cache[name]
    return match


def normalize(records, level, match=None):
    """Records -> list of dicts with NORM_COLUMNS, keeping only tracked commodities.

    Rows are dropped when they carry no usable price, a per-unit price (unit_sales such as
    PER LB or PER JAR), or a quality, appearance or condition note (premium or off lots that
    sit beside the standard quote).
    """
    if not records:
        return []
    fmap, keys = resolve_fields(records)
    missing = [f for f in REQUIRED if f not in fmap]
    if missing:
        raise SystemExit(
            f"[{level}] MARS records lack required fields {missing}. Keys seen: {keys}. "
            "Add the right names to FIELD_ALIASES in code/common.py (see data/raw/schema_report.md).")
    g = lambda r, f: r.get(fmap[f]) if f in fmap else None
    out = []
    for r in records:
        name = str(g(r, "commodity") or "").strip()
        series = match(name) if match else ""
        if match and not series:
            continue
        if any(clean_text(g(r, f)) for f in ("quality", "appearance", "condition", "unit_sales")):
            continue
        d = parse_date(g(r, "report_date"))
        if d is None:
            continue
        low, high = to_float(g(r, "low")), to_float(g(r, "high"))
        ml, mh = to_float(g(r, "mostly_low")), to_float(g(r, "mostly_high"))
        mid = midpoint(low, high, ml, mh)
        if mid is None or mid <= 0:
            continue
        out.append({
            "date": d.isoformat(), "series": series, "commodity": name,
            "variety": clean_text(g(r, "variety")),
            "package": clean_text(g(r, "package")),
            "origin": norm_origin(g(r, "origin"), g(r, "district"), g(r, "comments")),
            "env": clean_text(g(r, "env")),
            "item_size": norm_size(g(r, "item_size")),
            "organic": to_organic(g(r, "organic")),
            "grade": clean_text(g(r, "grade")),
            "storage": clean_text(g(r, "storage")),
            "low": low, "high": high, "mostly_low": ml, "mostly_high": mh,
            "mid": round(mid, 4),
            "market": (str(g(r, "market") or "").strip() if level == "terminal" else ""),
            "slug": str(g(r, "slug") or ""),
        })
    return out


def month_ranges(start, end):
    """Yield (first_day, last_day) for each calendar month touching [start, end]."""
    cur = dt.date(start.year, start.month, 1)
    while cur <= end:
        nxt = dt.date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
        yield max(cur, start), min(nxt - dt.timedelta(days=1), end)
        cur = nxt
