# Build spec — The Specialty Crop Margin Tracker

PROJECT:   The Specialty Crop Margin Tracker. Archetype: interactive atlas/tool on top of a
           scheduled pipeline (the pipeline output is also a small open dataset).

QUESTION:  For a given fresh fruit or vegetable, how far apart are the price a shipper gets at
           the shipping point (f.o.b.) and the price a wholesaler charges for the same product
           on a city terminal market, and how is that gap moving week to week?

SOURCES:   USDA AMS Specialty Crops Market News via the My Market News (MARS) API v1.2,
           fetched report by report (confirmed live 20 Dec 2026):
             https://marsapi.ams.usda.gov/services/v1.2/reports   (catalogue)
             https://marsapi.ams.usda.gov/services/v1.2/reports/<id>/Report%20Details
               ?q=report_date=MM/DD/YYYY:MM/DD/YYYY
           - Shipping point: U.S. fruit, vegetable and onion/potato reports (slug FV110/111/
             120/121/130), 23 reports from 12 offices on 20 Dec 2026
           - Terminal: U.S. fruit, vegetable and onion/potato reports (FV010/020/030),
             36 reports from 12 cities (San Francisco until it stopped in May 2025)
           Vintage: rebuilt weekly; window 2024-01-01 to the latest report (terminal data moved
           to MMN from Dec 2023). Licence: U.S. Government work, public domain. Free API key
           (MyMarketNews account), stored as the repo secret MARS_API_KEY.

UNIT:      matched product line × week. A product line = commodity × variety × package ×
           origin (state, combined states such as AZ-CA, or country) × growing environment ×
           organic flag. Within a line, quotes are matched on item size too. Quotes with a
           quality, appearance or condition note, or a per-unit price, are left out.

MEASURES:  quote midpoint   = midpoint of the "mostly" range if reported, else of low–high
           level price      = median quote midpoint across report days (and, at terminal level,
                              across the 13 terminal cities, or one city when selected)
           size matching    = only item sizes reported at both levels that week are kept
           line price       = mean across matched sizes (equal weight), so spread below equals
                              the mean of the per-size spreads
           spread ($)       = terminal price − shipping-point price, per package
           spread share (%) = spread ÷ terminal price (the share of the wholesale price that
                              is added between shipping point and terminal market)
           markup ratio     = terminal ÷ shipping-point price

OUTPUTS:   data/normalized/*.csv.gz        compact quote files, one per commodity-month
           data/processed/spreads_weekly.csv  the open dataset behind the site
           data/processed/qa_report.txt, stats.json
           site/  static site (index.html + data/*.json) on GitHub Pages
           .github/workflows/rebuild.yml   weekly rebuild (Mondays) + Pages deploy

VENUES:    GitHub (Tlayem/specialty-crop-margin-tracker) → GitHub Pages → Zenodo DOI via the
           GitHub integration → Future CV "Interactive public resources" line.

VERIFY POINTS (Taiwo):
           1. First live run: schema report (field names MARS actually returns) looks right
           2. QA section 2: the MARS commodity names that fed each of the 13 series
           3. Five spot checks against My Market News reports (named in qa_report.txt)
           4. Spread definition (terminal − f.o.b., size-matched, mean across sizes) and the "mostly"
              midpoint rule
           5. Methods/limitations wording in your own voice

LICENSE:   Code MIT; derived data CC BY 4.0 (source data public domain, USDA AMS).

CHANGE LOG: 20 Dec 2026 — switched from the market-type endpoint (404) to report-by-report
           fetching; field aliases set from real responses (reports 2396 and 2311, 18 Dec 2026).

ASSUMPTIONS (proceeding without confirmation):
           - 12 commodities with lettuce split into iceberg and romaine (13 series)
           - Window starts 2024-01-01; weekly = Monday–Sunday weeks labelled by the Monday
           - Spread excludes freight: shipping-point prices are f.o.b. and terminal prices are
             delivered, so the spread is a gross marketing margin (freight + handling +
             wholesaler margin + shrink), not profit
           - Site starts with a DRAFT banner; built with --final only after your check
