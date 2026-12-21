#!/usr/bin/env python3
"""Step 3: match shipping-point and terminal quotes and compute weekly spreads.

Product line = commodity × variety × package × origin × growing environment × organic × grade. Within a line and week:
  1. each level's price for an item size = median quote midpoint across report days
     (terminal: across all terminal cities for "All terminals", or within one city);
  2. sizes reported at BOTH levels that week are kept (size-matched);
  3. line price = mean across matched sizes, equal weight per size, so that
     spread = terminal − f.o.b. equals the mean of the per-size spreads.
Writes data/processed/spreads_weekly.csv and data/processed/build_log.json.
"""

import datetime as dt
import glob

import pandas as pd

from common import CONFIG, NORM, PROC, load_json, write_json

KEYS = ["series", "variety", "package", "origin", "env", "organic", "grade"]
ALL = "All terminals"


def load_level(level):
    files = sorted(glob.glob(str(NORM / level / "*" / "*.csv.gz")))
    frames = []
    for f in files:
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        if df.empty:
            continue
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["organic"] = df["organic"].astype(str).str.lower().isin(["true", "1"])
    df["date"] = pd.to_datetime(df["date"])
    df["week"] = (df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D")).dt.date
    df["mid"] = pd.to_numeric(df["mid"], errors="coerce")
    return df.dropna(subset=["mid"])


def expand_combined_origins(sp, tm):
    """Terminal reports often give a combined origin ("Arizona-California" -> AZ-CA).
    A shipping-point quote from either state also stands for the combined origin."""
    combos = [o for o in tm["origin"].unique() if "-" in o and all(len(p) == 2 for p in o.split("-"))]
    extra = []
    for combo in combos:
        parts = combo.split("-")
        e = sp[sp["origin"].isin(parts)].copy()
        e["origin"] = combo
        extra.append(e)
    return pd.concat([sp] + extra, ignore_index=True) if extra else sp


def size_level(df, by_market):
    keys = KEYS + ["item_size", "week"] + (["market"] if by_market else [])
    return (df.groupby(keys, as_index=False)
              .agg(price=("mid", "median"), n=("mid", "size")))


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--asof", default=None, help="YYYY-MM-DD; weeks not finished by then are dropped")
    asof = dt.date.fromisoformat(ap.parse_args().asof or dt.date.today().isoformat())
    sp = load_level("shipping")
    tm = load_level("terminal")
    log = {"quotes_shipping": int(len(sp)), "quotes_terminal": int(len(tm))}
    if sp.empty or tm.empty:
        raise SystemExit("no quotes on disk: run 02_fetch.py")
    sp = expand_combined_origins(sp, tm)

    sp_s = size_level(sp, False).rename(columns={"price": "fob", "n": "n_fob"})
    tm_all = size_level(tm, False).assign(market=ALL)
    tm_mkt = size_level(tm[tm["market"] != ""], True)
    tm_s = pd.concat([tm_all, tm_mkt], ignore_index=True).rename(
        columns={"price": "terminal", "n": "n_terminal"})

    m = tm_s.merge(sp_s, on=KEYS + ["item_size", "week"], how="inner")
    m["spread"] = m["terminal"] - m["fob"]
    log["size_weeks_shipping"] = int(len(sp_s))
    log["size_weeks_terminal_all"] = int(len(tm_all))
    log["size_weeks_matched_all"] = int((m["market"] == ALL).sum())

    out = (m.groupby(KEYS + ["market", "week"], as_index=False)
             .agg(fob=("fob", "mean"), terminal=("terminal", "mean"), spread=("spread", "mean"),
                  n_sizes=("item_size", "nunique"), n_fob_quotes=("n_fob", "sum"),
                  n_terminal_quotes=("n_terminal", "sum")))
    # keep complete Monday–Sunday weeks only
    out = out[out["week"].map(lambda w: w + dt.timedelta(days=6) < asof)]
    out["spread_share"] = out["spread"] / out["terminal"]
    out["markup"] = out["terminal"] / out["fob"]
    labels = {c["id"]: c["label"] for c in load_json(CONFIG / "commodities.json")["commodities"]}
    out.insert(1, "commodity", out["series"].map(labels))
    for col in ["fob", "terminal", "spread"]:
        out[col] = out[col].round(2)
    out["spread_share"] = out["spread_share"].round(4)
    out["markup"] = out["markup"].round(3)
    out = out.sort_values(["series", "variety", "package", "origin", "organic", "market", "week"])
    PROC.mkdir(parents=True, exist_ok=True)
    out.to_csv(PROC / "spreads_weekly.csv", index=False)

    # unmatched lines: for the QA report
    sp_lines = sp_s[KEYS].drop_duplicates()
    tm_lines = tm_all[KEYS].drop_duplicates()
    both = sp_lines.merge(tm_lines, on=KEYS)
    log.update({
        "lines_shipping": int(len(sp_lines)), "lines_terminal": int(len(tm_lines)),
        "lines_both_levels": int(len(both)),
        "lines_matched": int(out[out["market"] == ALL][KEYS].drop_duplicates().shape[0]),
        "rows_out": int(len(out)),
        "built_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
    })
    write_json(PROC / "build_log.json", log)
    print(log)


if __name__ == "__main__":
    main()
