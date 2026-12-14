# Curbs

- `facts_sides.json`, `facts_blocks.json`: curb length and parking spaces by kind for each side of each street (CNN) and each assessor block, from the latest weekly pull, built by `scripts/build_curb_facts.py` with the curbs page's rules (kind at a weekday noon, the space estimate). The **Curb facts** Action rebuilds them with a pull request after each complete pull.
  - Both start with `pulled`, `built`, `units` (lengths in meters), `kinds` and counts. Then `sides`: `{cnn: {north|east|south|west: {k, n, rpp?, blk?}}}`, or `blocks`: `{block_num: {k, n, rpp?, cnns}}`.
  - `k` is kind → `[curb length in m, spaces]`, biggest first. `permit` is time-limited curb in a residential permit area, split out of `limited`. `n` is the number of curb zones, `rpp` the permit areas their rules name, `blk` the assessor block a side mostly fronts, `cnns` the streets around a block.
  - A zone goes to the nearest street within 25 m running the same way, on the side it's on; and to the assessor block 6 m past the curb (or the nearest within 15 m). Blocks nest in neighborhoods, tracts and districts, so they're the unit to roll up from.
- **Curb census**, from the same build:
  - `census/city.json`: citywide totals (spaces, free, permit, paid, other, driveways, curb and no-parking meters, homes, people), the pull date, and which tables were made.
  - `census/<set>.csv`: one row per area of a boundary set (`analysis_neighborhoods`, `supervisor_districts`, `census_tracts`, `zip_codes`, `rpp_areas`, `sf_find_neighborhoods`, `planning_neighborhoods`): `area, blocks, spaces, free, permit, paid, other, driveways, curb_m, no_parking_m, free_m, permit_m, paid_m, other_m, driveways_m, no_parking_share, homes, people, spaces_per_home, land_m2` (the `_m` columns are curb length by kind; `land_m2` is the area's land from the 2020 census blocks' `aland20`, water left out, for the share of land in curb parking at 8 ft wide). Each assessor block counts in the area its middle is in; homes and people are the 2020 census blocks' (`housing20`, `pop20`), each in the area its middle is in.
  - `blocks.csv`: one row per assessor block with `lat, lon` (its middle) and the same numbers, plus `rpp`. Load it in Joiner and pick **Total** of a column to roll it into any of Joiner's areas.
  - Spaces are parking only (free: no limit; permit: time-limited, mostly in permit areas; paid: metered; other: accessible and motorcycle). Driveways are counted on their own: each is one car for its own household. No parking is red, bus, crosswalk, loading and bikeshare curb. Angled and 90° parking are still counted as parallel (#141).
- `curb_zones.pmtiles` (in R2 next to the pull, not here: about 24 MB a week): every zone, classified, layer `zones`, zooms 12–16: `k` kind (with `permit` split out), `sp` spaces, `len` its length in meters (the tile pieces are clipped), `i` the first 6 characters of the zone id, `u` when SFMTA last updated it (YYYYMMDD), `ps` its rule set.
- `policy_sets.json`: the rule sets the tiles' `ps` points to, each a zone's `curb_policy_ids` (without the base policy); the rules themselves are in `policies.json`.
- `census/city.json` also has `sfcta`: SFCTA's traced curb (km) and its share of the curb SFMTA has zones on. The curbs page draws it below zoom 16.5, through the sf-blocks-files Worker (`files/`).
- `policies.json`: SFMTA's curb rules (Digital Curb API, `/streets/curbs/policies/{id}`), trimmed to priority, rules and time spans. The curbs page (`curbs/`) reads it first so it only asks SFMTA for rules not here. The weekly **Curb pull** Action refreshes it with a pull request.

The full weekly pull, as published, is in the R2 bucket `sf-blocks-raw`, under `curbs/<date>/` and `curbs/latest/`:

| File | What |
|---|---|
| `zones.json.gz` | Every curb zone in the city (about 366,000), as the API sends it |
| `policies.json.gz` | Every rule the zones name, by id (`null` if SFMTA never found it) |
| `meters.csv.gz` | DataSF Parking Meters (8vzz-qzz9), as published |
| `manifest.json` | When, counts, requests, retries, and what failed |

`scripts/pull_curbs.py` does the pull (standard library only). The zones endpoint stops at 500 zones per answer, so it asks in 0.01° squares and splits any full one in four. See #108.
- `changes.geojson`: curbs new, gone or changed since the pull before (`s`: new, changed, gone; `k` kind now, or before for gone; `k0` kind before; `why`: kind, rules, moved; `i` zone id, first 6; `u` SFMTA's last update). Written by `build_curb_facts.py --prev-zones`, which the Curb facts Action passes the newest earlier dated pull in R2.
- `facts_nodes.json`: intersections (two or more street names; freeways, ramps and paper streets left out), keyed by node CNN: `ll`, `name`, `legs` ([bearing out from the corner, left side, right side, street as an index into `name`]; each side [kind filling most of the first 10 ft of straight curb from the corner, 1 if an approach, 1 if daylighted, 0.5 if partly (3 ft or more)]), `a` approaches, `dl` daylighted approaches, `pd` partly daylighted, `xw` crosswalk zones within 30 m, `k` kind → [m, spaces] within 30 m, `cc` continental crosswalks (install year, or 1; -1 where the city's list says undetermined; from `data/tiles/continental_crosswalks.geojson`); `totals` citywide.
- `history/`: one `<pulled>.geojson` per pull (that pull's changes; rules-only changes keep only their ends) and `index.json` (pulls with counts). Written with `changes.geojson`; kept, so the page can show changes over several pulls.
