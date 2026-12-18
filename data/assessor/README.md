# Assessor summaries

From the Assessor's secured property tax roll ([DataSF wv5m-vpq2](https://data.sf.gov/Housing-and-Buildings/Assessor-Historical-Secured-Property-Tax-Rolls/wv5m-vpq2/about_data)), roll years 2007 on, built by `scripts/build_assessor.py` (the **Assessor build** Action). See #233.

- `blocks.json`: by assessor block (`mapblklot` minus the lot).
- `areas.json`: by analysis neighborhood and supervisor district (from the roll's own columns), plus the whole city.
- `stats.json`: when it was built, the roll years, counts, the fields in the lot tiles, and where the big files are.

Each summary has:

| Field | What |
|---|---|
| `lots` | roll lots (each condo unit is a lot) |
| `outlines` | parcel outlines (`mapblklot`) they make |
| `res_lots` | lots used as homes (use code `SRES` or `MRES`) |
| `units` | units the roll lists |
| `built_median` | median year built of the homes; `built_pre1906` how many were built before 1906 |
| `land_psf` | total assessed land value over total lot area, for taxable outlines with both (lot area is the outline measured on our parcels tiles) |
| `land_psf_median`, `land_psf_recent_median` | the middle outline's land value per square foot, all and recent; a few very large lots can't pull these the way they pull the totals |
| `land_psf_recent`, `recent_sold` | the same, for outlines sold in the last 5 sale years, which are nearer market value (Prop 13 keeps the others near their last sale price); and how many there were |
| `sales` | sales recorded, by year, for the last 10 years |
| `nontaxable` | non-taxable lots (government, some nonprofits) |
| `built_dec` | buildings by decade built: one per outline, the most common year built among its lots (`"1900": 64`). The roll often uses 1900 for "old" |
| `sales_dec`, `sales_yr` | sales by decade, and by year for the last 20 years: each lot's, so every condo unit's sale counts. Before 2007 only each lot's latest sale is known, so older decades undercount; the last year or two run low because recording lags |
| `adds_yr` | building work by year, last 20 years: outlines whose building grew by 10% and 200 sq ft or more, or gained a story, read year to year from 2008 |
| `new_yr` | outlines whose lots all first appear after 2007, by that year: condo maps and splits, usually new buildings |
| `hox_share` | share of home lots with a homeowner's exemption, to the nearest 10%. Only where there are at least 10 home lots, and never per lot. The exemption has to be claimed, so it undercounts owners who live there |

The big files are in R2, served by the **sf-blocks-files** Worker (`https://sf-blocks-files.hubgit-534.workers.dev/`):

- `assessor/build/latest/assessor_lots.pmtiles`: layer `lots`, one feature per outline, with `use`, `cls` (property class), `yb`, `units`, `stories`, `bldg` and `lot` (sq ft), `land` and `impr` (assessed value), `lpsf` (land value per sq ft), `sold` (latest sale year), `n` (lots on the outline) and `ntax`, plus the outline's `landuse` and `parcelsactiveandretired_zoning_code` from our parcels tiles, so apps can filter by them.
- `assessor/build/latest/blocks/<block>.json`: every lot on the block, every roll year. A field that never changed is one value; otherwise it's a list by year over the lot's `y` range. Also `addr` (cleaned from the roll's packed field) and `sales` (every sale date seen), and `m`, the outline it belongs to, when that isn't the lot itself.
