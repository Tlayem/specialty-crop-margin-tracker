# Limitations

1. **A gross margin, not profit.** Shipping-point prices are f.o.b. (freight excluded);
   terminal prices are delivered wholesale prices from first receivers. The spread therefore
   bundles freight, handling, shrink, ripening/repacking and the receiver's margin.
2. **Reported prices, not transactions.** Market News prices are reporter-observed ranges, not
   volume-weighted transaction prices. The "mostly" midpoint is a convention, not a mean.
3. **Timing.** Shipping-point and terminal quotes are gathered separately. Weekly aggregation
   lines them up by calendar week, not by the load that moved between them; in a fast market
   part of the spread is timing.
4. **Label matching is exact.** A line matches only when variety, package, origin, growing
   environment, organic status and grade agree after light normalisation. Wording differences (e.g. "cartons 2 layer" vs
   "2 layer cartons") stop a match rather than create a wrong one, so coverage is
   conservative and lines can drop in and out.
5. **Which shipping points exist.** The shipping-point side is only as wide as the Market News
   offices that publish shipping-point price reports (23 reports from 12 offices in Dec 2026).
   A series with no shipping-point report for an origin has no line for it; QA section 2 shows
   which series are thin.
6. **Left-out quotes.** Terminal quotes carrying a quality, appearance or condition note
   ("Fine Appearance", "Fair Quality") and per-unit prices are dropped so they do not mix with
   standard quotes. Ripeness or colour notes (MARS `properties`) are not used to split lines.
7. **Origin codes.** Terminal reports mostly write origins out in full ("Florida", "Mexico"); a combined
   origin such as "Arizona-California" is kept as AZ-CA. Any two-letter codes are read as U.S. states first. Only
   country codes that do not clash with a state are translated (MX, CL, PE, GU, HN, CR, NZ,
   EC, CN, SA); others, and any unrecognised labels, are listed in the QA report.
8. **Size mix.** Line prices average the sizes quoted at both levels that week with equal
   weight. When the set of matched sizes changes, the line price can move without any price
   changing.
9. **Pooled terminals.** "All terminals" takes the median across cities, so it shifts when a
   city stops quoting a line in a week. City views avoid this but are thinner.
10. **Sparse and seasonal lines.** Quiet weeks rest on few quotes (counts are in the dataset);
   seasonal origins leave gaps, which the charts show as breaks.
11. **Revisions.** The two most recent months are refetched every week to pick up corrections;
   older months are frozen unless a full refresh is run.
12. **Coverage window.** Starts 2024-01-01, after terminal data moved to My Market News; the
    tracker does not use the retired Market News Portal archive.
13. **Stale shipping-point quotes.** Some shipping-point lines (New York and Michigan apples
    late in the storage season) repeat the same f.o.b. range for weeks while terminal prices
    move, which produces weeks where the terminal price sits well below f.o.b. They are kept,
    and QA section 4 lists them.
14. **Multi-state shipping districts.** The Appalachian apple district (MD, PA, VA, WV) cannot
    be tied to one state, so those quotes do not match terminal quotes that name a state.
15. **District labels can cover more than one state.** The Columbia Basin onion district takes
    in Umatilla County, Oregon, as well as Washington; Market News reports it as Washington
    on the terminal side, so the line is labelled WA.
16. **Ripening between the two levels.** Florida mature-green tomatoes are shipped green and
    ripened after they leave the shipping point, so the terminal quote is for a different stage
    of the product. Their spread can be close to zero or negative in some weeks, and this is
    what the reports show, not an error.
17. **Repacked produce.** Terminal quotes for repacked onions and potatoes carry no origin, so
    they cannot be matched to a shipping point and are left out of the spreads.
