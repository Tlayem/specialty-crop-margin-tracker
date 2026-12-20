#!/usr/bin/env python3
"""Generate SYNTHETIC MARS-shaped records for testing the pipeline and site offline.

Every price here is made up. Field names follow the live MARS layout seen on 20 Dec 2026
(shipping point: var/pkg/env/district, no origin; terminal: variety/package/environment/
origin/market_location_name). Output: tests/fixtures/reports.json (catalogue) and
tests/fixtures/<slug_id>.json (one file per report). Never used for the published site.
"""

import datetime as dt
import json
import math
import random
from pathlib import Path

random.seed(20261219)
OUT = Path(__file__).parent / "fixtures"
START, END = dt.date(2024, 1, 1), dt.date(2026, 12, 18)
CITIES = [("2278", "AJ_FV020", "Atlanta Terminal Market"), ("2291", "HX_FV020", "Chicago Terminal Market"),
          ("2315", "NX_FV020", "New York Terminal Market"), ("2307", "HC_FV020", "Los Angeles Terminal Market"),
          ("2311", "MH_FV020", "Miami Terminal Market")]
SP_REPORT = ("2403", "IX_FV120", "Phoenix Shipping Point Vegetables Prices (IX_FV120)")
# commodity, [(variety, package, origin_sp, district, origin_tm, sizes, fob_base)]
SPEC = [
    ("Tomatoes", [("Vine Ripes", "25 lb cartons loose", "FLORIDA", "SOUTH DISTRICT FLORIDA", "Florida", ["5x6", "6x6"], 16),
                  ("Vine Ripes", "25 lb cartons loose", "MEXICO", "MEXICO CROSSINGS THROUGH NOGALES, ARIZONA", "Mexico", ["6x7"], 14)]),
    ("Lettuce, Iceberg", [("", "cartons", "CALIFORNIA", "SALINAS-WATSONVILLE CALIFORNIA", "CA", ["24s"], 14)]),
    ("Lettuce, Romaine", [("", "cartons", "ARIZONA", "CENTRAL AND WESTERN ARIZONA", "Arizona-California", ["24s"], 15)]),
    ("Potatoes", [("Russet", "50 lb cartons", "IDAHO", "UPPER VALLEY, TWIN FALLS-BURLEY DISTRICT IDAHO", "ID", ["70s", "90s"], 12)]),
    ("Onions Dry", [("Yellow", "50 lb sacks", "WASHINGTON", "COLUMBIA BASIN WASHINGTON", "WA", ["jbo", "med"], 11)]),
    ("Carrots", [("", "cartons 48 1-lb film bags", "CALIFORNIA", "KERN DISTRICT CALIFORNIA", "CA", [""], 17)]),
    ("Broccoli", [("", "cartons bunched 14s", "CALIFORNIA", "SALINAS-WATSONVILLE CALIFORNIA", "CA", [""], 16)]),
    ("Strawberries", [("", "flats 8 1-lb containers with lids", "CALIFORNIA", "OXNARD DISTRICT CALIFORNIA", "CA", ["med-lge"], 13)]),
    ("Apples", [("Gala", "cartons tray pack", "WASHINGTON", "YAKIMA VALLEY AND WENATCHEE DISTRICT WASHINGTON", "WA", ["80s", "88s"], 24)]),
    ("Oranges", [("Navel", "7/10 bushel cartons", "CALIFORNIA", "CENTRAL AND SOUTHERN SAN JOAQUIN VALLEY CALIFORNIA", "CA", ["72s", "88s"], 22)]),
    ("Grapes", [("Red Seedless", "18 lb containers", "CALIFORNIA", "SAN JOAQUIN VALLEY CALIFORNIA", "CA", ["lge"], 21)]),
    ("Avocados", [("Hass", "cartons 2 layer", "MEXICO", "MEXICO CROSSINGS THROUGH TEXAS", "MX", ["48s", "60s"], 38)]),
    ("Watermelons", [("Seedless", "bins per pound", "TEXAS", "LOWER RIO GRANDE VALLEY TEXAS", "TX", ["45s"], 0.22)]),
]


def days(start, end):
    d = start
    while d <= end:
        if d.weekday() in (1, 3):  # Tue and Thu
            yield d
        d += dt.timedelta(days=1)


def rec(d, comm, var, pkg, origin, district, size, price, market=None, slug="", organic="N"):
    spread = price * random.uniform(0.04, 0.10)
    r = {"report_date": d.strftime("%m/%d/%Y"), "commodity": comm, "item_size": size or "N/A",
         "organic": organic, "low_price": f"{price - spread:.2f}", "high_price": f"{price + spread:.2f}",
         "mostly_low_price": f"{price - spread / 2:.2f}", "mostly_high_price": f"{price + spread / 2:.2f}",
         "quality": "N/A", "unit_sales": "N/A", "slug_name": slug,
         "market_tone_comments": "SYNTHETIC TEST DATA"}
    if market:   # terminal layout
        r.update({"market_location_name": market, "variety": var or "N/A", "package": pkg,
                  "environment": "N/A", "origin": origin, "district": "N/A", "appearance": "N/A"})
    else:        # shipping-point layout: no origin field
        r.update({"market_location_name": "Synthetic FOB", "var": var or "N/A", "pkg": pkg,
                  "env": "N/A", "district": district, "appear": "N/A"})
    return r


def main():
    sp, tm = [], {c[0]: [] for c in CITIES}
    for comm, lines in SPEC:
        for var, pkg, osp, dist, otm, sizes, base in lines:
            for d in days(START, END):
                t = (d - START).days / 365.25
                season = 1 + 0.18 * math.sin(2 * math.pi * t + hash(comm) % 6)
                for k, size in enumerate(sizes):
                    if random.random() < 0.12:
                        continue  # not every size is quoted every day
                    fob = base * season * (1 + 0.06 * k) * random.uniform(0.95, 1.05)
                    sp.append(rec(d, comm, var, pkg, osp, dist, size, fob, slug=SP_REPORT[1]))
                    for ci, (sid, slug, city) in enumerate(CITIES):
                        if random.random() < 0.25:
                            continue
                        markup = 1.35 + 0.08 * ci + 0.10 * math.sin(2 * math.pi * t * 2)
                        tm[sid].append(rec(d, comm, var, pkg, otm, "", size,
                                           fob * markup * random.uniform(0.97, 1.03), city, slug))
    OUT.mkdir(exist_ok=True)
    last = END.strftime("%m/%d/%Y")
    cat = [{"slug_id": SP_REPORT[0], "slug_name": SP_REPORT[1], "report_title": SP_REPORT[2],
            "report_date": last, "market_types": ["Shipping Point"]}]
    cat += [{"slug_id": sid, "slug_name": slug, "report_title": f"{city} Vegetables Prices ({slug})",
             "report_date": last, "market_types": ["Terminal"]} for sid, slug, city in CITIES]
    (OUT / "reports.json").write_text(json.dumps(cat))
    (OUT / f"{SP_REPORT[0]}.json").write_text(json.dumps(sp))
    for sid, rows in tm.items():
        (OUT / f"{sid}.json").write_text(json.dumps(rows))
    print(len(sp), sum(len(v) for v in tm.values()))


if __name__ == "__main__":
    main()
