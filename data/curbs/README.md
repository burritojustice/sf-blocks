# Curbs

- `policies.json`: SFMTA's curb rules (Digital Curb API, `/streets/curbs/policies/{id}`), trimmed to priority, rules and time spans. The curbs page (`curbs/`) reads it first so it only asks SFMTA for rules not here. The weekly **Curb pull** Action refreshes it with a pull request.

The full weekly pull, as published, is in the R2 bucket `sf-blocks-raw`, under `curbs/<date>/` and `curbs/latest/`:

| File | What |
|---|---|
| `zones.json.gz` | Every curb zone in the city (about 366,000), as the API sends it |
| `policies.json.gz` | Every rule the zones name, by id (`null` if SFMTA never found it) |
| `meters.csv.gz` | DataSF Parking Meters (8vzz-qzz9), as published |
| `manifest.json` | When, counts, requests, retries, and what failed |

`scripts/pull_curbs.py` does the pull (standard library only). The zones endpoint stops at 500 zones per answer, so it asks in 0.01° squares and splits any full one in four. See #108.
