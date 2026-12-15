# sf-blocks: notes for Claude

The **main copy** of San Francisco's map data: boundaries, aliases, city layers, street blocks, public reference lists, and the scripts that build them. Joiner and Block Party (burritojustice is the primary home of both; civic-joy-fund runs its own copies) and burritojustice/sf-striping load files **live** from this repo's GitHub Pages site and keep a **backup copy** each, stamped with the sf-blocks version. Other cities would get their own repo with the same layout. Read `README.md` for the data format and definitions, and `CHANGELOG.md` for history.

## Working rules

- **Ship as a PR:** make a branch, commit, push it, and open the PR (`gh api repos/burritojustice/sf-blocks/pulls -f head=<branch> -f base=main ...`; GraphQL is blocked here).
- **PRs always target `main`:** when a change builds on an unmerged PR, branch from that PR's branch, open the new PR against `main`, and say "Includes #NN". Never target another PR's branch: GitHub can merge a stacked PR into its parent branch after that branch has gone to `main`, stranding it (this happened in Block Party).
- **Check a PR is still open before pushing to its branch** (`gh api repos/burritojustice/sf-blocks/pulls/<n> --jq .merged_at`). A commit pushed after the merge never reaches `main`, and editing the closed PR hides it. If it was merged, branch from `main`, cherry-pick, and open a new PR.
- **Version every change, after the merge:** a PR adds `changes/<branch>.md` (one `- ` line per change, in plain words) and never edits `VERSION` or `CHANGELOG.md`. The Stamp version action (`scripts/stamp_version.py`, on `main`) sets `VERSION` (date style, `2026.10.23`) and `version.json` (with the merged PR numbers), moves the notes into `CHANGELOG.md` and stamps the first line of each script changed since the last version. Docs-only changes don't need a note.
- **Issue updates go at the top too:** when a comment on an issue settles a plan or adds a significant finding, add a dated line to an **Updates** note at the top of the issue body, linking the comment, so the issue reads right without the whole thread.
- **Change here first:** then copy the files into Block Party (and other users) with their "Copied from burritojustice/sf-blocks <version>" header, and open a PR there too.
- **Dates are YYYY-MM-DD:** `build_data.py`'s `ymd()` normalizes both the API's and the Export's date formats.
- **Standard library only:** the Python scripts use no other packages, so anyone can run them.
- **Keep streets.json the full build:** the committed file is the `--slopes --areas` build. Don't replace it with a plain build that drops those fields.

## Layout

- `region.json`: what an app needs to open the region (home view, bbox, basemap keys, paths).
- `data/boundaries/`: polygons to join to; `index.json` manifest, `sources.json` build config (copied from Joiner's `config/layers.json`; its `tab` and label fields are Joiner display settings).
- `data/aliases.json`: the one list of other names for areas, by boundary set id. Don't add aliases anywhere else.
- `data/layers/`: city points, lines and polygons; built by `build_layers.py` from `data/uploads/`.
- `data/uploads/`: raw downloads and exports, dated names, never edited by hand.
- `reference/`: public contact lists only (published by the city or the organization). Never private contacts.
- `data/tiles/`: map layers built by `scripts/build_tiles.py` from `sources.json` and `sources/<id>.json` (one file per newer layer) (`.pmtiles` when big, else `.geojson`), each with `<id>.stats.json` (numbers, dates, category counts) and the manifest `index.json`. `business_kinds.json` is the reviewed list of non-storefront owners. Two entries there are built elsewhere and listed by `scripts/index_prebuilt.py` (`prebuilt: true`, paths relative to `data/tiles/`): `parcels` and `osm_ways`. Rerun it after rebuilding either file.
- `data/search/`: the Address / Places search index from `scripts/build_search.py` (businesses with NAICS, addresses by street in shards by first character, landmarks, NAICS titles). Points are integers off `x0`/`y0` in `index.json` (÷ `scale`). Rebuild with Rebuild data → Search index.
- `data/facts/`: per-CNN card facts from `scripts/build_facts.py` (stdlib PMTiles + vector tile reader; about 7 minutes). Rules mirror Block Party's `Parcels.compute`, `Tiles.compute`, `Areas.census` and `Areas.of`, so change them together; check a few CNNs against the app's cards after a change. Text is indexed into `strings`; `lots.json` holds the big columns (lot ids, census blocks) in the same row order. Rebuild data rebuilds it (Street facts, and after street_trees / businesses / census_blocks / district builds). Not intersections.
- `data/georef/`: georeferences for scanned maps, one folder per map: `control_points.csv` (scan pixels ↔ lon/lat), `names.csv` read off the map, `annotation.json` (Allmaps). `build_layers.py` places the names (`georef()`, affine). The 1853 Coast Survey chart is fitted to street intersections; see `docs/shoreline.md`. `shoreline_ties.csv` holds tie points from digitized shoreline sheets to the chart; `build_layers.py` bends each sheet with 10+ ties onto them (`bend_sheets()`, a stdlib thin-plate spline) after `SHORE_SHIFT`.
- `data/osm/`: OpenStreetMap `highway=*` ways in the city from `scripts/build_osm.py` (Rebuild data → OSM ways: Geofabrik norcal → `osmium extract` with the SF outline from `bay_area_counties` → `osmium tags-filter w/highway` → the script → tippecanoe). Pieces split where ways meet, ids `w<way>:n<a>-n<b>`, `cnns` when 2+ of 9 samples are within 12 m and 30° of a city street (roads only). `gaps/<way % 16>.json`: the unmatched pieces with coords ×1e6, first point then differences. ODbL: credit "© OpenStreetMap contributors" wherever it shows.
- **Enrich (data we add to a city dataset):** a layer's `enrich` in its entry (elevation, nearest `cnn`, `areas`, an `extra` CSV by id) runs in `build_tiles.py`'s `Enricher` on every build, so a refresh from DataSF keeps it; the raw download stays as published. Store measurements in meters (`units` in the manifest, e.g. `{"elev_m": "m"}`); apps convert to feet for display. Elevation reuses `build_data.Elevation` (Terrarium z15, `.tile-cache/`, cached by the Action).
- **Contact data:** city-published registries (Active Business Locations, SF Planning's group list) are public and are kept, owner names and mailing addresses included, because they're how organizers reach neighbors. They show on cards and in exports, never as map labels, and reports in PRs name companies only, not people.
- Live URLs: `https://burritojustice.github.io/sf-blocks/<path>`. Moving or renaming a file breaks live links, so add the new path and keep the old one until the apps are updated.

## Scripts

- **Adding data:** follow `ADDING-DATA.md`. Three Actions, each calling the shared `build-data.yml`: **Add a map layer** (one pass: `build_tiles.py --profile --add` writes `data/tiles/sources/<id>.json` with suggested fields, categories and CNN geometry, then builds it), **Add areas** (`scripts/add_boundary_set.py`) and **Rebuild data** (a map layer, areas, search index, OSM ways, street facts). Editing a layer's entry on a PR rebuilds it (`rebuild-on-edit.yml`, via `build_tiles.py --changed-since`), and `check.yml` fails when a layer the PR adds or edits isn't built from its current entry (`--check --require`, using the `source` hash in `index.json`). The builder starts `check.yml` by dispatch after its push, since action pushes don't trigger workflows. `.github/workflows/check.yml` validates every PR. This sandbox can't reach DataSF; the Action can, so for a new dataset either have John run the Action or ask him for the export.

- **`scripts/build_data.py`** turns `data/sf_streets.csv` and `data/sf_intersections.csv` into `data/streets.json`.
  - A missing CSV is downloaded from DataSF's API; `--download` refreshes them. Column names are read case-insensitively, so manual Exports work too.
  - `--slopes` samples Terrarium DEM tiles (cached in `.tile-cache/`) for `slope_avg` / `slope_max`.
  - `--areas` tags each block with `hood_analysis|sffind|planning|realtor|wof` from `data/boundaries/`, checking at 25/50/75% along the block. A block on a boundary gets "; "-joined names, most-covered first.
  - Optional fields are appended after `geom`. Read fields by `SEG_FIELDS.index(...)`, never by position.
- **`scripts/profile_assessor.py`** (#233): `pull DIR` downloads every year of the Assessor's secured roll (`wv5m-vpq2`, about 211k lots a year since 2007) and Parcels – Active and Retired (`acdm-wktn`); `profile DIR` writes `report.md` / `report.json` (columns, codes, numbers, joins to our parcels tiles, a size trial for per-block history files). The **Assessor profile** Action runs both, keeps the downloads in R2 `sf-blocks-raw/assessor/`, and posts the report on the issue.
- **`scripts/match_blocks.py`**: free-text block descriptions in a CSV to CNNs.
- **`scripts/test_matcher.py`**: runs the fixes people made in Matcher (`tests/corrections/*.csv`) through match_blocks.py. Run it after changing the matcher; `--failing` lists what it still gets wrong, `--update` records the new baseline once a change makes more pass. The PR check fails if a case that passed now fails.
- **`scripts/match_polygons.py`**: polygons in GeoJSON to the blocks and intersections inside them. Narrow strips list blocks running along them; wider areas list blocks fully or partly inside. It also retries medians and falls back to the nearest block.
- **`matcher/`** is the web page for both matchers. Its notes are in `matcher/CLAUDE.md`, and its user guide in `matcher/README.md`. Keep `match_rows`, `match_features`, `manual` and `suggest_columns` (called by `matcher/worker.js`) working, standard library only, on Python 3.12.

## Data

- **`data/boundaries/`** is built by `scripts/get_layers.py` from `sources.json` (ported from Joiner's `get_layers.mjs`, which is retired; for the same input it writes the same bytes). It sorts the way JavaScript's `Intl.Collator('en', {numeric: true})` does and writes numbers the way `JSON.stringify` does, so keep those helpers if you change it. DataSF is blocked from Claude's sandbox: rebuild from exports with `--file <id>=<path>`.
- **The CSV's `nhood`** is DPW's realtor-style neighborhood. `analysis_neighborhood` is the city's own assignment, and boundary streets can sit on either side.

## Curbs (#108)

- **What:** `curbs/index.html` is the SF Curbs & Parking map (one file, MapLibre). User docs in `curbs/README.md`, its changelog in `curbs/CHANGELOG.md` (add an entry for every curbs change, as well as `changes/<branch>.md`), and what we've learned about SFMTA's data in `curbs/DATA-NOTES.md` (add to it when the data surprises you). The intersection drawings (build in `write_nodes`, drawing in `nodeUnits` / `nodeSVG`) are described in `curbs/DIAGRAMS.md`; keep it current when either changes.
- **Data flow:** **Curb pull** (`curb-pull.yml`, weekly, `scripts/pull_curbs.py`) pulls SFMTA's zones and rules into R2 `sf-blocks-raw/curbs/<date>/` and `latest/` (4.5 hours; carries on in a new run; opens a PR for `data/curbs/policies.json`). **Curb facts** (`curb-facts.yml`, `scripts/build_curb_facts.py`) builds `data/curbs/` (facts by street side and block, census by area, intersections, changes and history) and `curb_zones.pmtiles` to R2, then opens a data PR. John merges; re-run Curb facts after a build change.
- **Serving:** the tiles come from the Worker **sf-blocks-files** (`files/worker.js`, R2 binding `RAW`); deploy with the Cloudflare API (`PUT /accounts/{id}/workers/scripts/sf-blocks-files`, keep the binding). Live zones go through the CORS gateway (`gateway/`).
- **From this sandbox:** `services.sfmta.com` answers curl, so a zone or rule can be checked live. R2 objects can be listed through the Cloudflare tool, but it can't return gzipped files; use the Action to read pulls.
- **Testing:** headless Playwright scripts in the scratchpad (not committed): serve the repo on port 8766 with a range-capable server, route the CDN libraries to local copies, stub the Protomaps style, and pass `?tiles=` a local copy of `curb_zones.pmtiles`. `--use-gl=swiftshader`.
- **Words:** "Footprint" is curb length × 8 ft; "areas" are places (neighborhoods, districts, tracts, ZIPs, RPP areas); "on-street parking", not "parking". Exclude parks, the Presidio and the islands from per-home and per-person figures (`NO_RESIDENTS`).

## Branch previews (Cloudflare)

`wrangler.jsonc` serves the repo as static files (`.assetsignore` leaves out `.git` and the like), and Workers Builds runs `npx wrangler preview` for each branch, posting a check on its PR. GitHub Pages is still the live site that the apps read. A preview's address isn't burritojustice.github.io, so the Protomaps key, the CORS gateway and Google Drive may need it added. Files over 25 MiB can't be served this way.

## Gotchas

- **Network from Claude's sandbox:** DataSF, Protomaps and jsDelivr are blocked here even when allowed in claude.ai settings, and the Terrarium S3 bucket too, so `--download` and `--slopes` hang there. Ask John for the CSVs, or run `--areas` alone and merge the new fields into the existing slopes `streets.json`.
- **Shallow clones:** the fetch refspec only covers `main`. After pushing a branch, run `git config --add remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'` and `git branch -u origin/<branch>`.
