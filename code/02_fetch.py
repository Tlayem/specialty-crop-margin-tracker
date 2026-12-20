#!/usr/bin/env python3
"""Step 2: fetch every chosen report, one report-month at a time, keeping tracked commodities.

Writes data/normalized/<level>/<slug_name>/<YYYY-MM>.csv.gz and appends one line per file to
data/raw/PROVENANCE.txt. Months already on disk are skipped except the most recent
--refresh-months (default 2), because Market News revises recent reports; --full refetches
everything. Months after a discontinued report's last issue are not requested.
"""

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io

from common import (CONFIG, NORM, RAW, NORM_COLUMNS, MarsClient, load_json, month_ranges,
                    normalize, series_matcher)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--end", default=None, help="YYYY-MM-DD (default: today)")
    ap.add_argument("--refresh-months", type=int, default=2)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated slug names, for testing")
    a = ap.parse_args()

    cfg = load_json(CONFIG / "commodities.json")
    reports = load_json(CONFIG / "reports.json")
    if not reports:
        raise SystemExit("config/reports.json missing: run 01_discover.py first")
    match = series_matcher(cfg)
    start = dt.date.fromisoformat(cfg["window_start"])
    end = dt.date.fromisoformat(a.end) if a.end else dt.date.today()
    months = list(month_ranges(start, end))
    fresh = {m[0].strftime("%Y-%m") for m in months[-a.refresh_months:]}
    only = set(filter(None, a.only.split(",")))
    client = MarsClient()
    RAW.mkdir(parents=True, exist_ok=True)
    prov = open(RAW / "PROVENANCE.txt", "a", encoding="utf-8")
    today = dt.date.today().isoformat()
    n_files = n_rows = n_calls = 0

    for rep in reports:
        if only and rep["slug_name"] not in only:
            continue
        last = dt.date.fromisoformat(rep["last_report_date"])
        for ms, me in months:
            if ms > last:
                break
            tag = ms.strftime("%Y-%m")
            path = NORM / rep["level"] / rep["slug_name"] / f"{tag}.csv.gz"
            if path.exists() and not a.full and tag not in fresh:
                continue
            recs, url = client.details(rep["slug_id"], ms, me)
            n_calls += 1
            rows = normalize(recs, rep["level"], match)
            rows.sort(key=lambda r: (r["date"], r["series"], r["variety"], r["package"],
                                     r["origin"], r["item_size"], r["mid"]))
            buf = io.StringIO()
            w = csv.DictWriter(buf, fieldnames=NORM_COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
            data = buf.getvalue().encode("utf-8")
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "wb") as fh:          # mtime=0: identical data, identical bytes
                with gzip.GzipFile(fileobj=fh, mode="wb", mtime=0) as gz:
                    gz.write(data)
            prov.write(f"{today} | {rep['level']}/{rep['slug_name']}/{tag}.csv.gz | "
                       f"{len(recs)} rows fetched, {len(rows)} kept | "
                       f"sha256(csv):{hashlib.sha256(data).hexdigest()} | {url}\n")
            n_files += 1
            n_rows += len(rows)
            print(f"{rep['level']:9s} {rep['slug_name']:10s} {tag}: {len(recs):6d} fetched {len(rows):6d} kept",
                  flush=True)
    prov.close()
    print(f"{n_calls} API calls, {n_files} report-months written, {n_rows:,} tracked quotes")


if __name__ == "__main__":
    main()
