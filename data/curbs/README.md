# Curbs

- `facts_sides.json`, `facts_blocks.json`: curb length and parking spaces by kind for each side of each street (CNN) and each assessor block, from the latest weekly pull, built by `scripts/build_curb_facts.py` with the curbs page's rules (kind at a weekday noon, the space estimate). The **Curb facts** Action rebuilds them with a pull request after each complete pull.
  - Both start with `pulled`, `built`, `units` (lengths in meters), `kinds` and counts. Then `sides`: `{cnn: {north|east|south|west: {k, n, rpp?, blk?}}}`, or `blocks`: `{block_num: {k, n, rpp?, cnns}}`.
  - `k` is kind → `[curb length in m, spaces]`, biggest first. `permit` is time-limited curb in a residential permit area, split out of `limited`. `n` is the number of curb zones, `rpp` the permit areas their rules name, `blk` the assessor block a side mostly fronts, `cnns` the streets around a block.
  - A zone goes to the nearest street within 25 m running the same way, on the side it's on; and to the assessor block 6 m past the curb (or the nearest within 15 m). Blocks nest in neighborhoods, tracts and districts, so they're the unit to roll up from.
- `curb_zones.pmtiles` (in R2 next to the pull, not here: about 15 MB a week): every zone, classified (`k` kind with `permit` split out, `sp` spaces, `cnn`, `s` side, `b` assessor block), layer `zones`, zooms 12–16. The curbs page draws it below zoom 16.5, through the sf-blocks-files Worker (`files/`).
- `policies.json`: SFMTA's curb rules (Digital Curb API, `/streets/curbs/policies/{id}`), trimmed to priority, rules and time spans. The curbs page (`curbs/`) reads it first so it only asks SFMTA for rules not here. The weekly **Curb pull** Action refreshes it with a pull request.

The full weekly pull, as published, is in the R2 bucket `sf-blocks-raw`, under `curbs/<date>/` and `curbs/latest/`:

| File | What |
|---|---|
| `zones.json.gz` | Every curb zone in the city (about 366,000), as the API sends it |
| `policies.json.gz` | Every rule the zones name, by id (`null` if SFMTA never found it) |
| `meters.csv.gz` | DataSF Parking Meters (8vzz-qzz9), as published |
| `manifest.json` | When, counts, requests, retries, and what failed |

`scripts/pull_curbs.py` does the pull (standard library only). The zones endpoint stops at 500 zones per answer, so it asks in 0.01° squares and splits any full one in four. See #108.
