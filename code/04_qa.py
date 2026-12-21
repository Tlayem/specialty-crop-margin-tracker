#!/usr/bin/env python3
"""Step 4: QA report and stats file.

Writes data/processed/qa_report.txt (read this before trusting anything) and
data/processed/stats.json (every number the site or README quotes comes from here).
Exits non-zero on a hard failure so the scheduled job never deploys a broken build.
"""

import datetime as dt
import glob
import os
import re
import sys

import pandas as pd

from common import CONFIG, NORM, PROC, STATE_CODES, COUNTRY_CODES, COUNTRIES, load_json, write_json

ALL = "All terminals"
KEYS = ["series", "variety", "package", "origin", "env", "organic", "grade"]
MIN_WEEKS = 8


def line_key(r):
    return "|".join([r["variety"], r["package"], r["origin"], r["env"],
                     "organic" if r["organic"] else "conv", r["grade"]])


def headlines(df):
    """Per series, the line with the most matched weeks (All terminals) in the last 52 weeks."""
    a = df[df["market"] == ALL].copy()
    last = a["week"].max()
    recent = a[a["week"] > last - pd.Timedelta(weeks=52)]
    g = (recent.groupby(KEYS).agg(weeks=("week", "nunique"), q=("n_terminal_quotes", "sum"))
         .reset_index().sort_values(["series", "weeks", "q"], ascending=[True, False, False]))
    return g.groupby("series").head(1)


def main():
    cfg = load_json(CONFIG / "commodities.json")
    # MARS commodity names that fed each series, from the quotes on disk
    names = {}
    for level in ("shipping", "terminal"):
        for f in glob.glob(str(NORM / level / "*" / "*.csv.gz")):
            q = pd.read_csv(f, usecols=["series", "commodity"], keep_default_na=False, dtype=str)
            for (sid, nm), n in q.value_counts().items():
                names.setdefault(sid, {}).setdefault(level, {}).setdefault(nm, 0)
                names[sid][level][nm] += n
    log = load_json(PROC / "build_log.json", {})
    df = pd.read_csv(PROC / "spreads_weekly.csv", keep_default_na=False,
                     dtype={"variety": str, "package": str, "origin": str, "env": str, "grade": str,
                            "market": str})
    df["week"] = pd.to_datetime(df["week"])
    df["organic"] = df["organic"].astype(str).str.lower().eq("true")
    fails, warns, out = [], [], []
    P = out.append
    fixture = bool(os.environ.get("MARS_FIXTURE"))

    P("SPECIALTY CROP MARGIN TRACKER — QA REPORT")
    P(f"Built {log.get('built_utc', '?')} UTC" + ("   *** SYNTHETIC FIXTURE DATA — NOT REAL PRICES ***" if fixture else ""))
    P("")
    P("1. ROW COUNTS")
    for k, v in log.items():
        if k != "built_utc":
            P(f"   {k:28s} {v:>10,}")
    P("")

    P("2. COVERAGE BY SERIES (All terminals)")
    P(f"   {'series':16s} {'MARS names (ship / term)':44s} {'lines':>5s} {'weeks':>5s} {'last week':>10s}")
    a = df[df["market"] == ALL]
    for c in cfg["commodities"]:
        s = a[a["series"] == c["id"]]
        nms = names.get(c["id"], {})
        nm = f"{'/'.join(nms.get('shipping', {})) or '—'} / {'/'.join(nms.get('terminal', {})) or '—'}"
        lines = s[KEYS].drop_duplicates().shape[0]
        weeks = s["week"].nunique()
        last = s["week"].max().date().isoformat() if len(s) else "—"
        P(f"   {c['id']:16s} {nm[:44]:44s} {lines:5d} {weeks:5d} {last:>10s}")
        if not nms.get("shipping") or not nms.get("terminal"):
            warns.append(f"{c['id']}: no quotes at "
                         f"{' and '.join(l for l in ('shipping', 'terminal') if not nms.get(l))} level — "
                         "check its name patterns in config/commodities.json")
        elif lines == 0:
            warns.append(f"{c['id']}: names mapped but no matched product line")
    P("")

    P("3. ORIGINS NOT RECOGNISED AS A STATE CODE OR COUNTRY (kept as written)")
    known = STATE_CODES | set(COUNTRY_CODES.values()) | {c.title() for c in COUNTRIES}
    odd = {}
    for level in ("shipping", "terminal"):
        for f in glob.glob(str(NORM / level / "*" / "*.csv.gz")):
            o = pd.read_csv(f, usecols=["origin"], keep_default_na=False, dtype=str)["origin"]
            o = o[~o.map(lambda v: all(p in known for p in v.split("-")))]
            for v, n in o.value_counts().items():
                odd[(level, v)] = odd.get((level, v), 0) + n
    if odd:
        for (level, v), n in sorted(odd.items(), key=lambda x: -x[1])[:30]:
            P(f"   {level:9s} {v!r:40s} {n:7,} quotes")
        warns.append(f"{len(odd)} unrecognised origin labels (section 3)")
    else:
        P("   none")
    P("")

    P("4. SANITY")
    neg = a[a["spread_share"] < -0.25]
    big = a[a["markup"] > 4]
    P(f"   weeks with spread share < -25% (terminal far below f.o.b.): {len(neg)}")
    P(f"   weeks with markup > 4x: {len(big)}")
    for _, r in pd.concat([neg, big]).head(10).iterrows():
        P(f"     {r['series']} | {r['variety']} | {r['package']} | {r['origin']} | {r['week'].date()}  "
          f"fob {r['fob']}  terminal {r['terminal']}  share {r['spread_share']:.1%}")
    if len(a) and (len(neg) + len(big)) / len(a) > 0.05:
        warns.append("more than 5% of line-weeks fail the sanity bands (section 4)")
    if len(a) == 0:
        fails.append("no matched line-weeks at all")
    if len(a) and a["series"].nunique() < len(cfg["commodities"]) / 2:
        fails.append("fewer than half the series have any matched line")
    P("")

    hl = headlines(df) if len(a) else pd.DataFrame(columns=KEYS)
    latest_week = a["week"].max()
    P("5. SPOT CHECKS — verify these against My Market News (latest week, headline line)")
    spot = []
    for _, h in hl.iterrows():
        s = a[(a[KEYS] == h[KEYS]).all(axis=1)].sort_values("week")
        r = s.iloc[-1]
        spot.append({"series": r["series"], "line": line_key(r), "week": r["week"].date().isoformat(),
                     "fob": r["fob"], "terminal": r["terminal"], "spread": r["spread"],
                     "spread_share": r["spread_share"], "n_sizes": int(r["n_sizes"])})
    for s in spot[:13]:
        P(f"   {s['series']:16s} {s['line'][:48]:48s} wk {s['week']}  f.o.b. ${s['fob']:.2f}  "
          f"terminal ${s['terminal']:.2f}  spread ${s['spread']:.2f} ({s['spread_share']:.1%})")
    P("   How to check: open mymarketnews.ams.usda.gov, Custom Report → Specialty Crops → Shipping Point")
    P("   (and → Terminal), same commodity, variety, package, origin and dates; the size-level")
    P("   prices behind each number are in data/normalized/<level>/<series>/<month>.csv.gz.")
    P("")

    # ---- stats
    def latest_share(h):
        s = a[(a[KEYS] == h[KEYS]).all(axis=1)]
        s = s[s["week"] == latest_week]
        return float(s["spread_share"].iloc[0]) if len(s) else None
    shares = [x for x in (latest_share(h) for _, h in hl.iterrows()) if x is not None]
    stats = {
        "fixture": fixture,
        "built_utc": log.get("built_utc"),
        "window_start": cfg["window_start"],
        "latest_week": latest_week.date().isoformat() if len(a) else None,
        "first_week": a["week"].min().date().isoformat() if len(a) else None,
        "n_series_configured": len(cfg["commodities"]),
        "n_series_with_data": int(a["series"].nunique()),
        "n_lines_matched": int(a[KEYS].drop_duplicates().shape[0]),
        "n_terminal_markets": int(df.loc[df["market"] != ALL, "market"].nunique()),
        "n_quotes_shipping": log.get("quotes_shipping", 0),
        "n_quotes_terminal": log.get("quotes_terminal", 0),
        "n_line_weeks": int(len(a)),
        "median_latest_spread_share": round(float(pd.Series(shares).median()), 4) if shares else None,
        "n_headlines_in_latest_week": len(shares),
        "spot_checks": spot,
        "headline_lines": {r["series"]: line_key(r) for _, r in hl.iterrows()},
        "warnings": warns, "failures": fails,
    }
    write_json(PROC / "stats.json", stats)

    P("6. RESULT")
    for f in fails:
        P(f"   FAIL  {f}")
    for w in warns:
        P(f"   WARN  {w}")
    P(f"   {len(fails)} failures, {len(warns)} warnings")
    (PROC / "qa_report.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[-(len(fails) + len(warns) + 2):]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
