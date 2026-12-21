#!/usr/bin/env python3
"""Step 1: choose the reports to fetch, and record what MARS actually returns.

Reads the MARS report catalogue (/reports) and keeps U.S. fruit, vegetable and
onion/potato price reports at the two levels:
  shipping point: slug names ending FV110, FV111, FV120, FV121, FV130
  terminal:       slug names ending FV010, FV020, FV030
dropping foreign terminal markets and any report whose last issue is before the window.
Writes
  config/reports.json        the reports 02_fetch.py pulls (with each one's last report date)
  data/raw/schema_report.md  field names seen in the latest issue of one report per level
"""

import datetime as dt
import json
import re

from common import (CONFIG, RAW, LEVELS, MarsClient, extract_results, load_json, parse_date,
                    resolve_fields, series_matcher, write_json)

SUFFIX = {"shipping": re.compile(r"_FV1(10|11|20|21|30)$", re.I),
          "terminal": re.compile(r"_FV0(10|20|30)$", re.I)}
FOREIGN = re.compile(r"United Kingdom|Mexico|Canada|Germany|Japan|France|Bulgaria|Poland|"
                     r"Netherlands", re.I)


def main():
    cfg = load_json(CONFIG / "commodities.json")
    start = dt.date.fromisoformat(cfg["window_start"])
    client = MarsClient()
    catalogue = client.reports()
    chosen = []
    for r in catalogue:
        types = r.get("market_types") or []
        for level, (label, _) in LEVELS.items():
            if label not in types or not SUFFIX[level].search(r.get("slug_name", "")):
                continue
            if FOREIGN.search(r.get("report_title", "")):
                continue
            last = parse_date(r.get("report_date"))
            if last is None or last < start:
                continue
            chosen.append({"level": level, "slug_id": str(r["slug_id"]), "slug_name": r["slug_name"],
                           "title": r["report_title"], "last_report_date": last.isoformat()})
    chosen.sort(key=lambda x: (x["level"], x["slug_name"]))
    write_json(CONFIG / "reports.json", chosen)

    match = series_matcher(cfg)
    lines = ["# MARS schema report\n", f"Generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. "
             f"{len(catalogue)} reports in the catalogue; {len(chosen)} chosen "
             f"({sum(c['level'] == 'shipping' for c in chosen)} shipping point, "
             f"{sum(c['level'] == 'terminal' for c in chosen)} terminal).\n"]
    for level in LEVELS:
        reps = [c for c in chosen if c["level"] == level]
        lines.append(f"\n## {LEVELS[level][1]}\n")
        lines.append("\n".join(f"- {c['slug_id']} {c['slug_name']}: {c['title']} (last {c['last_report_date']})"
                               for c in reps))
        if not reps:
            continue
        probe = max(reps, key=lambda c: c["last_report_date"])
        last = dt.date.fromisoformat(probe["last_report_date"])
        recs, url = client.details(probe["slug_id"], last - dt.timedelta(days=6), last)
        fmap, keys = resolve_fields(recs)
        lines.append(f"\nProbe: {probe['slug_name']}, week to {last} — `{url}` — {len(recs)} rows\n")
        lines.append("| our field | MARS key |\n|---|---|")
        lines += [f"| {f} | `{fmap[f]}` |" for f in sorted(fmap)]
        lines.append("\nAll keys with an example value:\n")
        ex = recs[0] if recs else {}
        lines += [f"- `{k}`: {str(ex.get(k))[:60]!r}" for k in keys]
        names = sorted({str(r.get(fmap.get("commodity", "commodity"), "")) for r in recs})
        lines.append("\nCommodities in this issue (→ tracker series): " +
                     ", ".join(f"{n} (→ {match(n)})" if match(n) else n for n in names))
    # rows whose origin the parser cannot place: show their raw fields, to improve the rules
    from common import normalize
    lines.append("\n## Sample rows with no recognisable origin\n")
    probes = ([c for c in chosen if c["level"] == "terminal" and c["slug_name"].endswith("FV030")][:3] +
              [c for c in chosen if c["level"] == "shipping" and c["slug_name"].endswith("FV110")][:3])
    for c in probes:
        last = dt.date.fromisoformat(c["last_report_date"])
        recs, _ = client.details(c["slug_id"], last - dt.timedelta(days=6), last)
        blank = []
        for r in recs:
            k = normalize([r], c["level"], match)
            if k and not k[0]["origin"]:
                blank.append(r)
            if len(blank) == 3:
                break
        for r in blank:
            show = {k: v for k, v in r.items() if v not in (None, "", "N/A") and k not in
                    ("report_narrative", "report_title", "office_name", "office_city", "office_state")}
            lines.append(f"- {c['slug_name']}: `{json.dumps(show)[:600]}`")
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / "schema_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"chose {len(chosen)} reports; wrote config/reports.json and data/raw/schema_report.md")


if __name__ == "__main__":
    main()
