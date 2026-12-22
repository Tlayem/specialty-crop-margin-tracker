# The Specialty Crop Margin Tracker

**Status: v1.0.0, released 21 December 2026. Rebuilt every Monday from USDA AMS Market News.**

Weekly shipping-point to terminal-market price spreads for 12 fresh fruits and vegetables
(lettuce split into iceberg and romaine, 13 series), matched product line by product line
and rebuilt every Monday from USDA AMS Specialty Crops Market News.

- Live site: https://tlayem.github.io/specialty-crop-margin-tracker/
- Dataset: `data/processed/spreads_weekly.csv` (see `docs/CODEBOOK.md`)
- Archived release: Zenodo, DOI [10.5281/zenodo.25510875](https://doi.org/10.5281/zenodo.25510875)

## What it answers

For a given product (for example Florida round tomatoes in 25 lb cartons), how far apart are
the f.o.b. price at the shipping point and the wholesale price on city terminal markets, and
how is that gap moving? The spread is reported in dollars per package, as a share of the
terminal price, and as a markup ratio, for all terminal markets combined or one city at a time.

## Method in one paragraph

Quotes come from the My Market News (MARS) API, report by report: 23 U.S. shipping-point
price reports and 36 U.S. terminal-market price reports (12 cities), from 1 January 2024. A quote's
price is the midpoint of the "mostly" range, or of the low–high range when no "mostly" range
is given. Quotes are matched on commodity, variety, package, origin (state or country),
growing environment and organic status, and within that on item size. Each level's weekly price for a size is the
median across report days (and across terminal cities for the combined view); only sizes
quoted at both levels that week are kept, and the line price is the mean across those sizes.
Spread = terminal − f.o.b.; spread share = spread ÷ terminal; markup = terminal ÷ f.o.b.
Details and limits: `docs/BUILD_SPEC.md`, `docs/LIMITATIONS.md`.

## Run it

```bash
pip install -r requirements.txt
export MARS_API_KEY=...            # free key from mymarketnews.ams.usda.gov
python code/01_discover.py         # choose the reports (config/reports.json) + schema report
python code/02_fetch.py --full     # every report-month since 2024-01 (incremental after)
python code/03_build.py            # matching and weekly spreads
python code/04_qa.py               # QA report; exits non-zero on a hard failure
python code/05_site.py             # site/data/*.json  (add --final only after verification)
python -m http.server -d site 8000
```

Tests: `python tests/test_real_sample.py` checks the parser against two real MARS responses
(Miami, 18 Dec 2026); `bash tests/run_fixture.sh` runs the whole pipeline on synthetic data in
a throwaway copy (never touches this repository's data).

The weekly job is `.github/workflows/rebuild.yml`: it runs the five steps every Monday,
commits the updated data, and deploys `site/` to GitHub Pages. It needs the repository
secret `MARS_API_KEY`. Setting the repository variable `SITE_FINAL` to `true` removes the
DRAFT banner.

## Repository

```
code/      01_discover.py  02_fetch.py  03_build.py  04_qa.py  05_site.py  common.py
config/    commodities.json (series and name patterns), reports.json (reports fetched)
data/      normalized/<level>/<report>/<YYYY-MM>.csv.gz, processed/, raw/PROVENANCE.txt
site/      index.html and data/*.json (the GitHub Pages site)
docs/      BUILD_SPEC, CODEBOOK, LIMITATIONS, VERIFY_CHECKLIST, PUBLISH_GUIDE, NEXT_STEPS
tests/     test_real_sample.py + data/ (real Miami responses), make_fixture.py, run_fixture.sh
```

## Sources

USDA Agricultural Marketing Service, Specialty Crops Market News, via the My Market News API
v1.2 (https://mymarketnews.ams.usda.gov/mymarketnews-api), endpoint
`/reports/<id>/Report%20Details`; the reports used are listed in `config/reports.json`.
U.S. Government work (public domain). Every fetched report-month is logged in
`data/raw/PROVENANCE.txt`.

## Licence and citation

Code: MIT (`LICENSE`). Derived data: CC BY 4.0 (`LICENSE-DATA.md`).

Adesiyan, T. F. (2026). *The Specialty Crop Margin Tracker* (Version 1.0.0) [Interactive data
resource]. https://tlayem.github.io/specialty-crop-margin-tracker/

Maintainer: Taiwo Fausiyat Adesiyan (ORCID 0000-0002-2023-3624), Middle Tennessee State
University, Murfreesboro, Tennessee, USA. Not an official USDA product.
