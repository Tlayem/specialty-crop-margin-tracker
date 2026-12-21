# Codebook

## data/processed/spreads_weekly.csv — one row per product line × terminal view × week

| column | definition |
|---|---|
| series | tracker series id (`config/commodities.json`), e.g. `tomatoes`, `lettuce-iceberg` |
| commodity | series label |
| variety | MARS `variety`, lower-cased, whitespace collapsed; empty if not reported |
| package | MARS `package`, lower-cased, whitespace collapsed |
| origin | two-letter U.S. state code, combined code (e.g. `AZ-CA` from "Arizona-California", `NC-SC` from "N Carolina-S Carolina"), or country name. Terminal: MARS `origin`. Shipping point (no origin field): `district`, or for mixed import districts the first sentence of `commodity_comments`. A shipping-point quote from AZ or CA also counts toward AZ-CA lines. Unrecognised labels kept as written |
| grade | U.S. or Canadian grade as reported (e.g. `u.s. extra fancy`, `u.s. one`); empty when not reported. Part of the line key |
| env | growing environment (MARS `environment` / `env`, e.g. greenhouse); empty when N/A |
| organic | `True` if MARS reports the quote as organic |
| market | `All terminals` (every terminal city pooled) or one terminal market name |
| week | Monday of the Monday–Sunday week (ISO date); only finished weeks |
| fob | shipping-point price, $ per package: mean over matched sizes of the size's median quote midpoint across report days |
| terminal | terminal price, $ per package: same construction (pooled across cities for `All terminals`) |
| spread | terminal − fob, $ per package (= mean of per-size spreads) |
| n_sizes | item sizes quoted at both levels that week (empty size counts as one size) |
| n_fob_quotes | shipping-point quotes behind the row |
| n_terminal_quotes | terminal quotes behind the row |
| spread_share | spread ÷ terminal |
| markup | terminal ÷ fob |

Quote midpoint: (mostly_low + mostly_high) / 2 when both are reported; mostly_low when only it
is; otherwise (low + high) / 2.

## data/normalized/<level>/<report slug>/<YYYY-MM>.csv.gz — one row per kept MARS quote

`date, series, commodity (exact MARS name), variety, package, origin, env, item_size, organic,
grade, storage, low, high, mostly_low, mostly_high, mid, market (terminal only), slug`. Grade is part
of the line key; storage (e.g. controlled atmosphere for apples) is kept for checking only. Text fields are
normalised as above ("N/A" becomes empty; item size loses the words "size" and "film wrapped");
prices are as published. Kept: rows whose commodity matches a series pattern, with a price,
and with no quality/appearance/condition note and no per-unit sale (PER LB, PER JAR).

## Other files

- `data/processed/qa_report.txt` — row counts, coverage by series, unrecognised origins,
  sanity bands, spot checks. Read first.
- `data/processed/stats.json` — every number the site quotes.
- `data/processed/build_log.json` — counts from the matching step.
- `data/raw/schema_report.md` — MARS field names and commodity names seen on the last run.
- `data/raw/PROVENANCE.txt` — one line per fetched commodity-month: date, file, rows, SHA-256
  of the CSV, query URL(s).
- `config/reports.json` — the MARS reports fetched, with each one's last issue date.
