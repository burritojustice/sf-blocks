# Assessor summaries

From the Assessor's secured property tax roll ([DataSF wv5m-vpq2](https://data.sf.gov/Housing-and-Buildings/Assessor-Historical-Secured-Property-Tax-Rolls/wv5m-vpq2/about_data)), roll years 2007 on, built by `scripts/build_assessor.py` (the **Assessor build** Action). See #233.

- `blocks.json`: by assessor block (`mapblklot` minus the lot).
- `areas.json`: by analysis neighborhood and supervisor district (from the roll's own columns), plus the whole city.
- `stats.json`: when it was built, the roll years, counts, the fields in the lot tiles, and where the big files are.

What we've learned about the roll (condos, sale dates, placeholder years and more) is in [DATA-NOTES.md](DATA-NOTES.md).

Each summary has:

| Field | What |
|---|---|
| `lots` | roll lots (each condo unit is a lot) |
| `parcels` | the pieces of land those lots are on (`mapblklot`): a condo building is one parcel with many lots. Called `outlines` before 2026-12-18; see [DATA-NOTES.md](DATA-NOTES.md) |
| `res_lots` | lots used as homes (use code `SRES` or `MRES`) |
| `units` | units the roll lists |
| `built_median` | median year built of the parcels (one year per parcel, so a condo building counts once); `built_pre1906` how many parcels were built before 1906; `built_1900` how many say exactly 1900, often a placeholder (DATA-NOTES 11) |
| `land_psf` | total assessed land value over total lot area, for taxable parcels with both (lot area is the parcel measured on our parcels tiles) |
| `land_psf_median`, `land_psf_recent_median` | the middle parcel's land value per square foot, all and recent; a few very large lots can't pull these the way they pull the totals |
| `land_psf_recent`, `recent_sold` | the same, for parcels sold in the last 5 sale years, which are nearer market value (Prop 13 keeps the others near their last sale price); and how many there were |
| `nontaxable` | non-taxable lots (government, some nonprofits) |
| `value_median`, `value_min`, `value_max` | assessed value (land + building) per taxable parcel, condo units added up: the median and the range |
| `land_median`, `impr_median`, `units_median`, `bldg_median`, `stories_median`, `sold_median`, `n_median` | medians per taxable parcel of the same fields lots.csv has (condo units added up; stories and last sale the highest of the units), so a block can be colored in the same units as its lots |
| `value_total`, `land_total`, `impr_total` | the block's whole assessed value, land and structure: every lot, exempt ones included (they're still assessed) |
| `use_top` | the most common use among the block's parcels |
| `land_psf_min`, `land_psf_max` | the lowest and highest land value per sq ft among the block's taxable parcels |
| `built_dec`, `built_yr` | buildings by decade built and by year built, all the way back: one per parcel, the most common year built among its lots (`"1900": 64`). The roll often uses 1900 for "old" |
| `sales_yr` | sales by year, 2007 on: each lot's, so every condo unit's sale counts. The last year or two run low because recording lags |
| `adds_yr` | building work by year, 2008 on: parcels whose building grew by 10% and 200 sq ft or more, or gained a story |
| `newbldg_yr`, `condo_yr`, `remap_yr` | parcels whose lots all first appear after 2007, by that year and by why: a new building (year built within 3 years of then), an older building turned into condos (condo lots, property class `Z…`), or lots split, merged or renumbered. See [DATA-NOTES.md](DATA-NOTES.md) |
| `hox_share` | share of home lots with a homeowner's exemption, to the nearest 10%. Only where there are at least 10 home lots, and never per lot. The exemption has to be claimed, so it undercounts owners who live there |

The big files are in R2, served by the **sf-blocks-files** Worker (`https://sf-blocks-files.hubgit-534.workers.dev/`):

- `assessor/build/latest/assessor_lots.pmtiles`: layer `lots`, one feature per parcel, with `use`, `cls` (property class), `yb`, `units`, `stories`, `bldg` and `lot` (sq ft), `land` and `impr` (assessed value), `lpsf` (land value per sq ft), `sold` (latest sale year), `n` (lots on the parcel), `ntax` and `num` (the street number, like `1177–1179`, for labels), plus the parcel's `landuse` and `parcelsactiveandretired_zoning_code` from our parcels tiles, so apps can filter by them.
- `assessor/build/latest/blocks/<block>.json`: every lot on the block, every roll year. A field that never changed is one value; otherwise it's a list by year over the lot's `y` range. Also `addr` (cleaned from the roll's packed field) and `sales` (every sale date seen), and `m`, the parcel it's on, when that isn't the lot itself.
