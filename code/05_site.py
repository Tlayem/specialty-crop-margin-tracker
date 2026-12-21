#!/usr/bin/env python3
"""Step 5: write the JSON the static site reads (site/data/).

The site shows a product line only when it has at least MIN_WEEKS matched weeks across all
terminal cities, and a single city's series only when that city has MIN_WEEKS too. The full
dataset (every matched line-week) stays in data/processed/spreads_weekly.csv.

  --final   remove the DRAFT banner (only after the verification checklist is done)
"""

import argparse
import shutil

import pandas as pd

from common import CONFIG, PROC, SITE, load_json, write_json

ALL = "All terminals"
KEYS = ["variety", "package", "origin", "env", "organic", "grade"]
MIN_WEEKS = 8


def key(r):
    return "|".join([r["variety"], r["package"], r["origin"], r["env"],
                     "organic" if r["organic"] else "conv", r["grade"]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()

    cfg = load_json(CONFIG / "commodities.json")
    stats = load_json(PROC / "stats.json")
    df = pd.read_csv(PROC / "spreads_weekly.csv", keep_default_na=False,
                     dtype={"variety": str, "package": str, "origin": str, "env": str, "grade": str,
                            "market": str})
    df["organic"] = df["organic"].astype(str).str.lower().eq("true")
    df["key"] = df.apply(key, axis=1)
    latest = stats["latest_week"]

    out_dir = SITE / "data"
    if (out_dir / "series").exists():
        shutil.rmtree(out_dir / "series")
    summary = []
    for c in cfg["commodities"]:
        s = df[df["series"] == c["id"]]
        lines, data = [], {}
        for k, g in s.groupby("key"):
            allg = g[g["market"] == ALL].sort_values("week")
            if allg["week"].nunique() < MIN_WEEKS:
                continue
            first = g.iloc[0]
            markets = {}
            for mkt, gm in g.groupby("market"):
                if gm["week"].nunique() < MIN_WEEKS:
                    continue
                gm = gm.sort_values("week")
                markets[mkt] = [[w, f, t, int(n)] for w, f, t, n in
                                zip(gm["week"], gm["fob"], gm["terminal"], gm["n_sizes"])]
            data[k] = markets
            lines.append({"key": k, "variety": first["variety"], "package": first["package"],
                          "origin": first["origin"], "env": first["env"], "organic": bool(first["organic"]),
                          "grade": first["grade"],
                          "weeks": int(allg["week"].nunique()), "last_week": allg["week"].iloc[-1],
                          "markets": sorted(m for m in markets if m != ALL)})
        lines.sort(key=lambda l: (-l["weeks"], l["key"]))
        hk = stats["headline_lines"].get(c["id"])
        if hk not in data and lines:
            hk = lines[0]["key"]
        write_json(out_dir / "series" / f"{c['id']}.json",
                   {"id": c["id"], "label": c["label"], "headline": hk, "lines": lines, "data": data},
                   compact=True)
        row = {"id": c["id"], "label": c["label"], "n_lines": len(lines), "headline": hk}
        if hk:
            ser = data[hk][ALL]
            last = ser[-1]
            row.update({"week": last[0], "fob": last[1], "terminal": last[2],
                        "spread": round(last[2] - last[1], 2),
                        "share": round((last[2] - last[1]) / last[2], 4),
                        "stale": last[0] != latest,
                        "spark": [[w, round((t - f) / t, 4)] for w, f, t, _ in ser[-26:]]})
            prior = [x for x in ser if x[0] <= (pd.Timestamp(last[0]) - pd.Timedelta(weeks=4)).date().isoformat()]
            if prior:
                p = prior[-1]
                row["share_4wk_ago"] = round((p[2] - p[1]) / p[2], 4)
        summary.append(row)

    meta = {k: stats[k] for k in ("fixture", "built_utc", "window_start", "first_week", "latest_week",
                                  "n_series_with_data", "n_lines_matched", "n_terminal_markets",
                                  "n_quotes_shipping", "n_quotes_terminal", "median_latest_spread_share")}
    meta["draft"] = not a.final
    meta["min_weeks"] = MIN_WEEKS
    write_json(out_dir / "meta.json", meta)
    write_json(out_dir / "summary.json", summary, compact=True)
    print(f"site data: {len(summary)} series, draft={meta['draft']}, fixture={meta['fixture']}")


if __name__ == "__main__":
    main()
