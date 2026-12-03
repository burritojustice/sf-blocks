# sf-blocks

The building blocks of a city map for San Francisco: boundaries, city layers, street blocks, public contact lists, and the scripts that build them. Apps like Joiner and Block Party load what they need from here.

Used by:

- **Joiner** (burritojustice/joiner, civic-joy-fund/joiner): joins spreadsheets to boundaries
- **Block Party** (burritojustice/block-party, civic-joy-fund/block-party): find a block, its CNN and what's around it
- [burritojustice/sf-striping](https://github.com/burritojustice/sf-striping): SFMTA striping diagrams mapped to blocks

Another city can start its own repo with the same layout (nyc-blocks, london-blocks…) and point the apps at it.

## How apps use it

- **Live:** apps load files from this repo's GitHub Pages site, `https://burritojustice.github.io/sf-blocks/<path>` (GitHub Pages allows loading from any site). An update here reaches every app.
- **Backup:** each app also keeps a copy of the files it uses, and loads its copy if the live file can't be reached. Copied files start with, or sit next to, the sf-blocks version they came from (`VERSION`).
- `region.json` says what an app needs to open this region: its name, home view, bounding box, basemap keys, and where each kind of data is.

## Files

| Path | What it is |
|---|---|
| `region.json` | Name, home view, bbox, basemap keys, and paths to everything below |
| `data/boundaries/` | Polygons to join to: districts, ZIPs, five neighborhood sets, tracts, Cultural Districts, Bay Area counties and ZIPs, precincts and the districts made from them. `index.json` lists them; `sources.json` says where each comes from and how names match |
| `data/aliases.json` | Other names people use for areas ("South Bayshore" → Bayview, "Calle 24" → Calle 24 Latino Cultural District), by boundary set or layer ("Sunset Dunes" → the city land still called GREAT HIGHWAY). One list for every app and script |
| `data/layers/` | City layers drawn on maps: schools, fire and police stations, health care (points); Muni, bike network, Slow Streets, the 1850–1857 shoreline surveys (lines); city-owned lands, water in 1850–52 (polygons) |
| `data/osm/` | OpenStreetMap ways in the city (streets, paths, bike paths, stairs, sidewalks) as pieces with ids and the CNNs they run along: `ways.pmtiles`, `gaps/` (pieces along no city street) and `index.json`. Built by `scripts/build_osm.py` through Actions → Rebuild data → OSM ways. © OpenStreetMap contributors, ODbL |
| `data/search/` | Search index for Address / Places search: businesses (name, owner, address, NAICS), every address with its point, lot and CNN, landmarks, and NAICS titles. Built by `scripts/build_search.py` |
| `data/facts/` | Facts per street block (CNN), worked out the way the apps' cards do: `streets.json` (lots, homes, land use, zoning, trees, businesses, people, districts) and `lots.json` (each block's lot ids and census blocks). Built by `scripts/build_facts.py` from the parcels, tiles and boundaries here |
| `data/Land_Use_with_Active_Parcel_Information.pmtiles` | Parcels with land use, as vector tiles (24 MB) |
| `data/uploads/` | Raw downloads and exports the layers and boundaries are built from, with their dates in the names. `wof/` is Who's On First, the source of the WOF neighbourhoods |
| `data/sf_streets.csv` | DataSF export: Streets – Active and Retired |
| `data/sf_intersections.csv` | DataSF export: List of Intersections only |
| `data/streets.json` | Compact data built from the two CSVs (~2.5 MB, ~650 KB gzipped); what the maps load |
| `reference/` | Public contact lists: SF Planning's neighborhood groups, Cultural Districts |
| `scripts/build_data.py` | CSVs → `data/streets.json` |
| `scripts/build_layers.py` | `data/uploads/` → `data/layers/` |
| `scripts/add_boundary_set.py` | Adds or refreshes one boundary set in one step (what the Add areas Action runs) |
| `scripts/stamp_version.py` | After a merge, sets `VERSION` and moves the notes in `changes/` into `CHANGELOG.md` (the Stamp version Action) |
| `scripts/get_layers.py` | DataSF (or a local export) → `data/boundaries/` and its `index.json` |
| `scripts/build_neighborhood_groups.py` | SF Planning's list → `reference/neighborhood-groups/neighborhood_groups.json` |
| `matcher/` | **Matcher**, the web page for the two matchers below: https://burritojustice.github.io/sf-blocks/matcher/ |
| `scripts/match_blocks.py` | Matches free-text locations to blocks; also a library used by sf-striping |
| `scripts/match_polygons.py` | Polygons (GeoJSON) → the blocks and intersections inside them |
| `wof-descender/` | **Descender**: the descendants of any Who's On First place (SF neighbourhoods, Arizona counties, London boroughs) with their shapes, as GeoJSON or CSV with WKT. A script, `descender.py`, and a web page: https://burritojustice.github.io/sf-blocks/wof-descender/ |
| `docs/apps-and-data.md` | What's in this repo, how Joiner, Block Party and sf-striping use it, Airtable, and the roadmap, with a diagram |
| `VERSION` | Date-style version of the data and code, e.g. `2026.10.27` |

### Rebuilding the boundaries

To add a new set or refresh one, see **[ADDING-DATA.md](ADDING-DATA.md)**: GitHub Actions (Add a map layer, Add areas, Rebuild data) do it from a DataSF link or an uploaded file and open a pull request, no command line needed.


`data/boundaries/sources.json` lists each set: its DataSF dataset (or local files, or another set to dissolve), join key, fields to keep and matching rules. `scripts/get_layers.py` downloads and cleans them into `data/boundaries/<id>.geojson` and writes the manifest `index.json`, which the apps read:

```
python3 scripts/get_layers.py                       # every set
python3 scripts/get_layers.py census_tracts         # one set
python3 scripts/get_layers.py assessor_blocks       # lots joined into assessor blocks (downloads 228k lots)
python3 scripts/get_layers.py --file cultural_districts=data/uploads/Cultural_Districts_20261025.geojson
python3 scripts/get_layers.py --check               # validate what's there
```

A set dissolved from another (US House, State Senate, Assembly and BART districts from the precincts) is rebuilt from the precincts already in `data/boundaries/`, so rebuild `election_precincts` first. Who's on First comes from `data/uploads/wof/`. Other names for areas go in `data/aliases.json`, not in `sources.json`.

## Data sources

From DataSF:

- **Streets – Active and Retired** → `data/sf_streets.csv`
  https://data.sf.gov/Geographic-Locations-and-Boundaries/Streets-Active-and-Retired/3psu-pn9h/about_data
- **List of Intersections only** → `data/sf_intersections.csv`
  https://data.sf.gov/Geographic-Locations-and-Boundaries/List-of-Intersections-only/sw2d-qfup/about_data

Both CSVs are committed so the build works right away. If one is missing, `build_data.py` downloads it from DataSF's API (`https://data.sf.gov/resource/<id>.csv`); `python3 scripts/build_data.py --download` refreshes both before building. A manual Export from the pages above also works: save it under the name shown. The dataset ids and pages are also listed at the top of the script.

The GeoJSON version of the streets dataset isn't needed; the CSV has the same geometry as WKT.

### Historic shoreline and water

The 1850s shoreline (`data/layers/shoreline.geojson`), the water areas built from it (`shoreline_water.geojson`) and the names on the 1853 chart (`chart_1853.geojson`) are described in [docs/shoreline.md](docs/shoreline.md): the sources, the sheet we move (`SHORE_SHIFT`), how the lines are closed into water areas, and how the 1853 chart is fitted to today's street intersections (`data/georef/uscs-1853/`).

## streets.json

One row per street segment (active and retired), with: CNN, street name, from and to cross streets, left and right address ranges, from and to intersection CNNs, layer, active and accepted flags, neighborhood, analysis neighborhood, supervisor district, ZIP, one-way, class code, date dropped, and geometry. Coordinates are stored as integers (degrees × 100,000, about 1 m) and delta-encoded. Strings are stored once in a shared table.

It also lists every intersection: its CNN, coordinates, and the streets that meet there.

**CNNs:** an intersection's CNN is the same number the streets file uses for segment ends (`f_node_cnn` / `t_node_cnn`), and no CNN is both a segment and an intersection, so one CNN field can hold either.

### How the intersections file is used

`build_data.py` reads `sf_intersections.csv` for the list of streets meeting at each intersection; coordinates come from the street segments, since the CSV has none. For about 615 of the ~9,800 intersections it names a street that no segment touches at that corner. Without the CSV, the build prints a warning and uses names from the segments; everything still works without those extra names.

Not used yet: the `theOrder` column (the city's order of cross streets along each street).

### Neighborhoods (optional)

`python3 scripts/build_data.py --areas` adds one field per neighborhood set: `hood_analysis`, `hood_sffind`, `hood_planning`, `hood_realtor`, `hood_wof`, from the boundary files in `data/boundaries/`. Each is checked at 25%, 50%, and 75% along the block, so a block on a boundary gets both names ("Mission; Castro/Upper Market", most-covered first). The streets file's own `nhood` is the city's assignment to its realtor-style neighborhoods, and `analysis_neighborhood` its Analysis Neighborhood; both stay as they are.

Use `--slopes --areas` together for the full file.

### Slopes (optional)

`python3 scripts/build_data.py --slopes` adds two fields to every segment: `slope_avg` (start-to-end grade) and `slope_max` (steepest quarter), both unsigned percent × 10, or -1 if unknown. They come from AWS Terrarium elevation tiles at zoom 15 (about 10 m resolution in SF), sampled at five points along the block. The tiles download once into `.tile-cache/`. Block Party uses these for its "flat to moderate" filter.

## Dead ends and one-way streets

Not stored; worked out from the data when it's loaded:

- **Dead end:** an end of a drivable segment where no other drivable street meets it. Paper streets and pedestrian paths don't count as a way through, which matters because the city often continues a street past its last driveable block as a paper segment (20th St past Noe, Cumberland St past Church). A segment's `f_st`/`t_st` repeating its own street name is a hint but not reliable: of about 500 such segments only ~120 are dead ends. About 36 ends touch another street's line with no intersection between them (Comerford St meets Church and Sanchez with no shared corner; several private streets around Stonestown and Sunnyside); Block Party treats an end within 1.5 m of another drivable, non-freeway street as open, and uses that street's name where the city's is a placeholder like "START: 1-99 BLOCK".
- **One-way:** `oneway` = `F` means traffic runs from the `f_st` end to the `t_st` end, `T` the reverse, `B` both ways. The geometry doesn't always run from `f_st` to `t_st`, so compare the line's ends to the from-intersection's location before deciding which way the arrow points.

## The matcher

`scripts/match_blocks.py` turns descriptions into blocks:

- "Sanchez between 27th St and Duncan", "Ford St between 17th/18th, Sanchez and Noe"
- "100 block of Winfield", "600 - 700 block of Shotwell"
- "300 Otsego Ave"
- "Haight and Masonic" (an intersection)
- "along Leland Avenue in Visitacion Valley. The site will span about three blocks, from Bayshore Boulevard to Peabody Street": the street named before "from … to"
- corners people name that don't quite exist: "Market & Embarcadero" is Market & Steuart (`NEAR_CORNERS` in `match_blocks.py`; more in issue #92)
- "Grant Ave@California St Grant Ave@Clay St … Grant Ave@Pacific Ave" (corners on one street, even run together): the street from the first corner to the last
- a short street on its own ("Coventry Court"), and several blocks in one description ("Tenderloin on Eddy from Mason to Larkin, Mission on Valencia from 15th to 24th, …"); a piece naming a street and only one cross street ("on Lane to Oakdale") comes back as that corner, marked low

Cross streets are checked against the streets that actually meet the named street, so misspellings and missing suffixes usually resolve. It also handles streets with gaps in the city data (matched by position along the street), directional names ("South Van Ness", "West Portal"), and intersections recorded as two nearby points.

Run on a CSV:

```
python3 scripts/match_blocks.py applications.csv                       # writes applications_matched.csv
python3 scripts/match_blocks.py applications.csv --column "Location"   # a different column
python3 scripts/match_blocks.py intersections.csv --street Street --cross Cross   # names already in two columns
python3 scripts/match_blocks.py anything.csv --suggest                           # which columns hold streets or locations?
```

When the street and cross street are already separate columns, `--street` and `--cross` name them. One cross street ("Hayes", "Octavia") is matched as an intersection; two in the cross column ("Sansome", "Bush and Sutter") as the block between them. `--cross2` names a column with a second cross street.

Output adds: `type` (block or intersection), `cnn`, `nearby_cnns` (for intersections), street, cross streets, address range, supervisor district, neighborhood, `wkt` (LINESTRING / POINT), `confidence` (high / medium / low / none), `method`, `notes`, and `long`, for a long string of blocks rather than one place: `ride` (a bike ride or walk, like "family bike ride" or "community ride through"; a bike parade is a ride), `parade` (a parade, procession or march, like "annual parade down 24th" or "pride march along Market") or `open street` (a long block party like Sunday Streets or an open streets day). Matcher's buttons set it by hand. A description naming several blocks becomes several rows.

As a library (how sf-striping uses it): `Streets(*load("data/streets.json"))`, then `try_between`, `match_cross`, `candidates`, `intersection`, and `between`. To match many rows, `match_rows(st, rows, describer(...))` streams them: it yields each row's results as it goes, which is what the command line and Matcher both use.

Standard library only; no installs.

## Matcher (the web page)

[Matcher](https://burritojustice.github.io/sf-blocks/matcher/) runs the same two scripts in the browser, so anyone can match a file without installing Python:

- **Load** a file from Google Drive (a Google Sheet or a file stored there, through Google's picker), a CSV, an Excel workbook (.xlsx or .xls; it opens on the sheet with the most rows), a GeoJSON file, a link (Google Sheets shared to anyone with the link, DataSF datasets, any CSV or GeoJSON link the site allows other pages to load), or rows pasted in.
- **Polygons:** the table lists them before matching. Delete the ones you don't need, keep some as plain polygons with no matching, and choose blocks only or blocks and intersections.
- **Pick what to match:** one column that describes each location, or street and cross street columns. Matcher reads the first 80 rows of each column, suggests which hold street names or locations, and labels each column with what it found (the same check as `--suggest`). GeoJSON with polygons matches the blocks and intersections inside each polygon.
- **Map or Satellite:** switch the background to check a match against the street itself. On Satellite the labels turn white with a dark outline, and matched lines get a white edge.
- **Check and fix:** the map and table color each row by confidence, with the ones that need a look first. **Fix** is step 3 in the left column; it stays at the top while you work (scroll up for steps 1 and 2). Picking another row, or another Fix or Maybe, with changes you didn't use asks whether to save them, and Match asks before starting over when there are fixes. It lets you click blocks or intersections on the map (a click adds one, another click takes it out), pick a point, or pick a park, school, city land, landmark or business (business listings show when you type a name), or mark a row as no match. A row with no match whose text names a place (or a business by its full name) gets a **Maybe …** button, which opens Fix zoomed to that place so you can check it before using it. Drag a column's header in the table to move it (kept for next time; Reset columns puts them back). A row whose text names several places, like a Sunday Streets route, is split into parts (row 3 becomes 3.1, 3.2 …), and the results say how many. Rows at exactly the same place get a count on the map and a ×N by their row number; hovering the count lists them, and clicking it steps through them. Under each row's Fix button, **✓** marks a row you checked and found right (it leaves Needs a look and is saved to Airtable as `OK`), and **?** marks one someone needs to confirm (it stays in Needs a look and is saved as `Needs confirmation`); both have their own chips. In Fix, a point or place picked while blocks are selected keeps the blocks, and Use selection asks whether to add it as another part of the row (row 11 becomes 11.1 and 11.2) or keep only one; blocks picked for a row that's a place ask the same. **Clear** takes out everything picked. While a row is being fixed its old lines are hidden, so only what's picked shows. Every row's parcels are drawn in its color (outlined, and white-edged on Satellite) and light up on hover like lines. In Fix, pick **One place**, **🚲 Ride**, **🚩 Parade** or **🎈 Open street**, saved in the `long` column: rides are drawn dashed with bikes, parades dotted with flags, open streets in long dashes with balloons. Drag the divider above the table up or down to resize it (kept for next time; double-click it to reset). Fixed rows say `method: manual`. For polygons, Fix adds or removes blocks and intersections, and the table lists each polygon's parts with a Remove button.
- **Save** a CSV with the same columns the command line writes, GeoJSON, or Excel.

Nothing is uploaded: the file stays in the browser, and the matching runs there with [Pyodide](https://pyodide.org) (Python compiled for the browser). The page loads `scripts/match_blocks.py`, `scripts/match_polygons.py` and `data/streets.json` from this site, so a change to a script reaches Matcher as soon as it's merged. The first visit downloads Python (about 10 MB, cached after that); 4,000 rows take about 10 seconds.

## Updating

1. Download fresh exports from DataSF into `data/` with the same names.
2. `python3 scripts/build_data.py`
3. Bump `VERSION`, update the version in the header line of both scripts, and add a CHANGELOG entry.
4. Copy the changed files into the projects that use them: `data/streets.json`, and `scripts/build_data.py` / `scripts/match_blocks.py` where they have them, updating their header lines to the new version.

## Matching polygons

`scripts/match_polygons.py` takes a GeoJSON file of polygons (drawn in Felt, Selecter, etc.) and lists the blocks and intersections inside each one:

```
python3 scripts/match_polygons.py projects.geojson      # writes projects_cnns.csv and projects_cnns.geojson next to it
python3 scripts/match_polygons.py projects.geojson --no-intersections      # blocks only
```

- **Street strips** (narrower than 35 m, or at least 4 times as long as wide and under 60 m): blocks running along the strip, with half the block inside or an inside stretch covering half the strip. Cross streets that only cut across are left out; their corners are in the intersection list. `full` = 90%+ of the block inside, otherwise `partial`.
- **Areas** (anything wider): blocks in any direction, `full` at 90%+, `partial` from 10%.
- **Intersections**: corners inside the polygon or within 3 m of its edge. Corners where only one block meets are marked `end`.
- **Medians**: a strip with no blocks inside is matched again counting 10 m around it, which catches medians and planting strips between the two sides of a divided street (noted in the `note` column).
- **Off the grid**: a polygon with nothing inside (a parcel, stairs, a plaza) gets the nearest block within 40 m, status `nearest`.
- Felt's text labels (`"felt:type": "Text"`) are skipped.

Thresholds are flags: `--thin-m`, `--max-strip-m`, `--min-partial`, `--near-m`. Standard library only.
