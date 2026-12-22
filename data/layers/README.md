# data/layers/

City layers that apps draw on the map (Block Party's Layers menu). Each is trimmed to the fields the map uses, with coordinates rounded to 5 decimals (about 1 m), and records its source dataset and the file it was built from.

| File | Kind | Source (DataSF) | Built from, in `../uploads/` |
|---|---|---|---|
| `schools.geojson` | points | [Schools](https://data.sf.gov/Economy-and-Community/Schools/7e7j-59qk/about_data) `7e7j-59qk` | `sf_schools.geojson` (has hand-added `short_name` and elevation, so never re-downloaded) |
| `stations.geojson` | points | [City-owned Facilities: Fire and Police](https://data.sf.gov/City-Infrastructure/City-owned-Facilities-Fire-and-Police/wt27-4jim/about_data) `wt27-4jim` | `SFFD_SFPD_stations.csv` |
| `health.geojson` | points | [Health Care Facilities](https://data.sf.gov/Health-and-Social-Services/Health-Care-Facilities/jhsu-2pka/about_data) `jhsu-2pka` | `sf_health_care_facilities.csv` |
| `muni.geojson` | lines | [Muni Simple Routes](https://data.sf.gov/Transportation/Muni-Simple-Routes/9exe-acju/about_data) `9exe-acju` | `muni_lines.geojson` |
| `bike.geojson` | lines | [MTA Bike Network Linear Features](https://data.sf.gov/Transportation/MTA-Bike-Network-Linear-Features/ygmz-vaxd/about_data) `ygmz-vaxd` | `sf_bike_lanes.geojson` |
| `slow.geojson` | lines | [Slow Streets](https://data.sf.gov/Transportation/Slow-Streets/hkz3-itiu/about_data) `hkz3-itiu` | `Slow_Streets_20261012.geojson` |
| `lands.geojson` | polygons | [City Lands](https://data.sf.gov/City-Infrastructure/City-Lands/gtnh-hgvs/about_data) `gtnh-hgvs` | `City_Lands_20261013.geojson` |
| `fire_1906_blocks.geojson` | polygons | [Areas Damaged by Fire Following 1906 Earthquake](https://data.sf.gov/d/ff3a-iqhv) `ff3a-iqhv`, through the map layer `../tiles/fire_1906.geojson` | the assessor blocks in `../boundaries/assessor_blocks.geojson` with 5% or more of their area inside the burned area: `share` (0–1) and `burned` (`all` 90%+, `most` 50–90%, `part` 5–50%) |

`index.json` lists them for apps (label, file, geometry, fields, the field to split by, source), in the same shape as `../tiles/index.json`.

## Rebuilding

`python3 scripts/build_layers.py` finds each source in `../uploads/` by its dataset title, taking the newest date stamp, and rebuilds all seven, then `index.json`. `--index` rewrites only `index.json`. `--download` fetches fresh copies from DataSF first (except schools). The dataset list is `SOURCES` at the top of the script.

## Shoreline 1850–1857

`shoreline.geojson` is built from `../uploads/shoreline/`, one GeoJSON per NOAA historical survey (T-sheet), exported through Selecter from NOAA's shapefiles ([NOAA historical surveys](https://shoreline.noaa.gov/t-sheets.html)). The survey comes from the register number in each file's name (`CA37A02` → 1850–52, `CA37B07` → 1853, `CA37B08` → 1857). To add a survey, put its export there with its register number in the name, add the number to `SHORE_SURVEY` in `build_layers.py` (and a color in `LAYER_INFO`), and run `python3 scripts/build_layers.py shoreline`.

