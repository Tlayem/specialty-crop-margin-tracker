# Verification checklist — Taiwo completes before v1.0.0

The DRAFT banner stays until every line is ticked. The publish gate
(Claude runs the open-project-build publish gate) checks the mechanical items.

## First live run (GitHub Actions → Weekly rebuild → Run workflow, full refresh ON)
- [ ] 1. Run finished green; the Pages site loads with real data (no TEST BUILD banner)
- [ ] 2. `data/raw/schema_report.md`: the report list looks right, and the field table maps
        every field to a sensible key. (Already checked on two real Miami reports, 20 Dec 2026.)
- [ ] 3. QA report section 2: the MARS commodity names feeding each series are the right ones
        (e.g. tomatoes takes "Tomatoes" only, not "Tomatoes, Plum Type"). To change a series,
        edit its patterns in `config/commodities.json`.
- [ ] 4. `data/processed/qa_report.txt`: 0 failures; every warning read and accepted or fixed;
        section 3 origin labels look right

## Spot checks against My Market News (qa_report.txt section 5)
- [ ] 5. Five series checked by hand: for the week shown, open the shipping-point and terminal
        custom reports for that commodity, variety, package and origin and confirm the
        reported ranges behind the f.o.b. and terminal numbers
        (size-level quotes are in `data/normalized/...`)
- [ ] 6. Two extreme weeks (largest and smallest spread share in the chart) checked the same way
- [ ] 7. One single-city view checked (e.g. Atlanta) for one week

## Judgment calls to own
- [ ] 8. Quote price = "mostly" midpoint, else low–high midpoint
- [ ] 9. Size-matched, equal weight across sizes; median across days and cities
- [ ] 10. Lines shown on the site need ≥ 8 matched weeks (full data keeps all)
- [ ] 11. Lettuce split into iceberg and romaine; series list final for v1.0

## Before it goes public as v1.0.0
- [ ] 12. Methods and limits text on the site and in README read and rewritten in your voice
- [ ] 13. Repository variable `SITE_FINAL` = `true`, workflow re-run, DRAFT banner gone
- [ ] 14. Publish gate passes (after the DOI is in, see PUBLISH_GUIDE step 6)
