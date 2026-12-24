# Changelog

## 2026.12.24 (#265)
- Assessor summaries: the spread for homes only (`homes`, `home_value_min` / `median` / `max`, `home_land_psf_min` / `max`): houses and condo units, each on its own. Shows after the next Assessor build.

## 2026.12.23.2 (#262)
- Lot tiles: each parcel gets `num`, its street number from the roll (`1177–1179`; a condo building's most common), so apps can label lots by address.

## 2026.12.23 (#261)
- Assessor summaries by assessor block and area, from the roll pulled 2026-12-15 (#233).

## 2026.12.22.2 (#259, #260)
- Curb rules refreshed from SFMTA's Digital Curb (2026-12-21): 11,687 of 11,734 rules in `data/curbs/policies.json`, for 366,059 zones. The full pull is in R2 (`sf-blocks-raw/curbs/2026-12-21/`).
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-21 curb pull.

## 2026.12.22 (#258)
- **Burned in the fire after the 1906 earthquake** (`fire_1906`): 1 features from 1 rows, 0.0 MB `fire_1906.geojson`; 0 rows outside the region or without a location. Data year: 1906.

## 2026.12.20.5 (#257)
- Assessor blocks: total assessed value, land and structure (`value_total`, `land_total`, `impr_total`), medians per parcel of land, structure, homes, building area, stories, last sale year and lots per outline, and the most common use, so the map can color blocks in the same units as lots.

## 2026.12.20.4 (#256)
- Assessor summaries by assessor block and area, from the roll pulled 2026-12-15 (#233).

## 2026.12.20.3 (#255)
- Assessor blocks: median year built now counts each parcel once, so condo buildings (one lot per unit) no longer pull a block's year toward their own; adds `built_1900`, the parcels giving the 1900 placeholder.

## 2026.12.20.2 (#252)
- Assessor summaries add each block's (and area's) median assessed value per parcel and the range of values and of land value per sq ft (`value_median`, `value_min` / `value_max`, `land_psf_min` / `land_psf_max`), for the assessor blocks map layer.

## 2026.12.20 (#251)
- Assessor summaries by assessor block and area, from the roll pulled 2026-12-15 (#233).

## 2026.12.18.2 (#248)
- Assessor summaries: `outlines` is now `parcels` (the piece of land, `mapblklot`); sales and building work by year from 2007 only (`sales_yr`, `adds_yr`, `new_yr`), year built by decade and by year (`built_dec`, `built_yr`); `sales` (last 10 years) and `sales_dec` are gone.
- `data/assessor/DATA-NOTES.md`: what we've learned about the Assessor's roll (condos, sale dates, placeholder years, building work).
- New parcels are split by why: `newbldg_yr` (new buildings), `condo_yr` (older buildings turned into condos) and `remap_yr` (lots split or renumbered), replacing `new_yr`.

## 2026.12.18 (#247)
- Assessor summaries (`blocks.json`, `areas.json`) add histograms: buildings by decade built, sales by decade and by year (last 20), and building work by year (additions and new lots). Needs an Assessor build run after merging.

## 2026.12.16.3 (#246)
- Curbs: fix the page not loading ("NODE_COL is not defined"), from the week-table change; the corner colors are back.

## 2026.12.16.2 (#245)
- Assessor summaries by assessor block and area, from the roll pulled 2026-12-15 (#233).

## 2026.12.16 (#244)
- Assessor lot tiles keep each outline's land use and zoning code, so the apps can filter and color the Assessor's lots by them (#233).

## 2026.12.15.8 (#242)
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-15 curb pull.

## 2026.12.15.7 (#241)
- Curb rules refreshed from SFMTA's Digital Curb (2026-12-15): 11,664 of 11,714 rules in `data/curbs/policies.json`, for 366,047 zones. The full pull is in R2 (`sf-blocks-raw/curbs/2026-12-15/`).

## 2026.12.15.6 (#240)
- Assessor summaries by assessor block and area, from the roll pulled 2026-12-15 (#233).

## 2026.12.15.5 (#239)
- Assessor build: measure each lot outline once (condo buildings are in the parcels tiles once per unit, so lot areas came out hundreds of times too big), use the measured outline for lot area, and add median land value per sq ft (#233).

## 2026.12.15.4 (#237)
- The Assessor build Action and `scripts/build_assessor.py`: the Assessor's roll as lot tiles and per-block history files (in R2), and summaries by block and area in `data/assessor/` (#233).

## 2026.12.15.3 (#235)
- Assessor profile: R2 uploads no longer fail on big files, the report is posted even when an upload fails, a rerun can reuse an earlier download, and the report shows blanks by year (#233).

## 2026.12.15.2 (#234)
- The Assessor profile Action and `scripts/profile_assessor.py`: download the Assessor's property tax rolls (2007 on) and describe what's in them (#233).

## 2026.12.15 (#232)
- Curbs: a curb's rules shown as a week table (hover: from now; pinned: the whole week), and intersection icons all one size.
- Branch previews on Cloudflare: a `wrangler.jsonc` so Workers Builds can make a preview of each branch.

## 2026.12.14 (#231)
- Curb facts: corner curb placed and measured along each street's own line; big intersections look further out for the corner's curb; continental crosswalks marked undetermined where the city says so.
- Curbs: intersection cards show the CNN, a one-line key, and undetermined continental crosswalks.

## 2026.12.12.4 (#228)
- Curbs: corner drawings pair divided streets up to 80° apart and draw a street straight through the corner.

## 2026.12.12.3 (#227)
- Stamp version lists only pull requests that brought a change note (docs-only ones merged in between are left out).

## 2026.12.12.2 (#225)
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.12 (#223, #224)
- Curbs: Follow survives a page reload, keeps the screen awake, and live curbs drop far-off cells so the page doesn't run out of memory.

## 2026.12.11.2 (#222)
- Curb facts: each intersection leg records its street (an index into the corner's names).
- Curbs: intersection drawings use a circle, and draw a divided street's two roadways side by side.

## 2026.12.11 (#220)
- Curb facts names zones by 8 characters of their id (was 6, which 3,229 zones shared) and logs any that still clash; the curbs map reads either length.

## 2026.12.10.9 (#217)
- Curbs: dark edges on intersection circles and squares, bigger in Follow mode.

## 2026.12.10.8 (#215)
- Curbs: in Follow mode, intersections are one size and the folded panel drops the strip.

## 2026.12.10.7 (#214)
- Curbs: street names on top, an intersections key in the panel, and a hidden MapTiler imagery option.

## 2026.12.10.6 (#213)
- Stamping writes version.json (the version and the pull requests merged into it); CHANGELOG headings list them.
- Curbs: intersections by default from zoom 15.5, RPP area circles only to 15, black street names, PR numbers in About.

## 2026.12.10.5
- Curbs: the version in About; RPP block circles from zoom 17; end marks white to 18.5.

## 2026.12.10.4
- Curbs: zone ends marked, continental crosswalks from zoom 15, lighter driveways, RPP per block from zoom 17, the 2026 tracing renamed USGS 2026.

## 2026.12.10.3
- Curbs: a shorter Follow card (pie, your side, the corner ahead), one-way arrows, a dark dashed picked street, tan crosswalks, square continental intersections, and phone layout fixes.

## 2026.12.10.2
- Curbs: the folded strip's icons line up in one row; Changes is its own fold below Map controls.

## 2026.12.10
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.09.12
- Curbs: an Intersections button colors every intersection by daylighting, with continental crosswalks marked; intersection cards list continental crosswalks and their year.
- Curb facts: `facts_nodes.json` gets `cc` (continental crosswalks' install year, or 1) and a citywide count.
- Curbs on phones: the open panel scrolls, and taps on the intersection card no longer close it. The folded strip uses one unit.
- Curbs Follow mode moves the map with you again.
- Curbs: the folded Streets panel has a line saying what the strip counts.

## 2026.12.09.11
- Curbs page: Follow mode (the card for the street or intersection you're at) and a shorter intersection card.

## 2026.12.09.10
- Curbs page: shorter areas bar ("Driveway curb cuts by ZIP code").

## 2026.12.09.9
- Curbs page: About links the README and data notes, and credits the map.
- Curbs page: a lasting "Showing … by …" bar while areas show.

## 2026.12.09.8
- Curb facts: partly daylighted approaches (3 ft or more of clear curb at the corner).
- Curbs page: ◐ for partly daylighted corners, areas kept at their zoom when they fit (else fit) with a smoother move, and District 4 centered on land.

## 2026.12.09.7
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.09.6
- Curb facts: daylighting counts the first 10 ft of straight curb (the corner's curve is the rest of AB 413's 20 ft), so corners with SFMTA's usual 13-20 ft of red count.

## 2026.12.09.5
- Curbs page: folded panel with Streets | Areas beside the title and, for areas, what's shown (a line on phones, menus on computers) above the key.

## 2026.12.09.4
- Curbs page: area totals in the area's own terms (land, curb) and the mix of kinds against the city's.

## 2026.12.09.3
- Curbs page: picked areas pan into view at the same zoom, and phone area cards put the ratio line last with a "scroll for more" hint.

## 2026.12.09.2
- Curbs page: phone area cards with menus and the sentence beside the pie, areas fit in full when picked, a Streets | Areas switch and color key in the folded panel, and length wording and rounding.

## 2026.12.09
- Curbs page: zoom bar notes show at zoom 17 and in (the hard curblines note was hidden).

## 2026.12.08.16
- Curbs page: a note when the hard curblines come on at zoom 18, and their colors on their buttons.

## 2026.12.08.15
- Curbs page: hard curblines on by themselves from zoom 18, in Compare, drawn as fine dots.

## 2026.12.08.14
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.08.13
- Curb facts: `data/curbs/history/`, each pull's changes kept, with an index.
- Curbs page: changes over the last pull, last 4 or all, each curb's change history in its card, and "SFMTA's date" in place of "Updated".

## 2026.12.08.12
- Curb facts: changes.geojson carries SFMTA's street and cross streets for each change.
- Curbs page: Kind | Rules | Both for changes, a List table of them (go to, CSV), and a note to zoom out when By areas is picked zoomed in.

## 2026.12.08.11
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.08.10
- Curbs page: pie and table in pinned area cards on phones, a kind menu in pinned area cards, and a zoom bar that fades and stays out of the way of cards on phones.

## 2026.12.08.9
- Curb facts: `facts_nodes.json`, the curb at each intersection and AB 413 daylighting by approach.
- Curbs page: intersection hover and pinned cards.

## 2026.12.08.8
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.08.7
- Curb facts: `changes.geojson`, the curbs new, changed or gone since the pull before (`build_curb_facts.py --prev-zones`; the Action finds the pull before in R2).
- Curbs page: a Changes row (halos, Next ›, Blink, hover) and no RPP hover outline.

## 2026.12.08.6
- Curbs page: a full-width By streets / By areas switch with the controls regrouped, No parking in area cards, one RPP circle per area at zoom 13–15, and RPP area outlines on hover.

## 2026.12.08.5
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-07 curb pull.

## 2026.12.08.4
- Curb rules refreshed from SFMTA's Digital Curb (2026-12-07): 14,560 of 17,511 rules in `data/curbs/policies.json`, for 366,052 zones. The full pull is in R2 (`sf-blocks-raw/curbs/2026-12-07/`).

## 2026.12.08.3
- Curbs page: RPP Blocks off by default with circled letters from zoom 13, and no zoom number in the top bar.
- Curbs page: area hover card with a pie and a three-measure table, "Footprint" for the parking area measure, rounded sentences with driveways added, and corner search ("27th and Sanchez").

## 2026.12.08.2
- Curbs page: RPP hidden on reload with areas on, "By areas", basemap street names above the curb lines, and "acres of on-street parking".

## 2026.12.08
- Curbs page: fixes for Safari past zoom 15.5 (the saved-curbs Worker returns 304 for cache checks instead of 412; deployed), and "acres of land" in area totals.

## 2026.12.07.8
- Curbs page: area card wording (street parking, 1.5x the city average, totals in like units), pinned card bottom right with ratio buttons, parks left out in every area set, a zoom bar for each zoom and mode, saved-curb hover highlight, and no wrapping in the area list.

## 2026.12.07.7
- Curbs page: area cards that follow the figure and kind picked, By streets / By area layout changes, Analysis neighborhoods named as the default, and areas handing over to streets at zoom 15.

## 2026.12.07.6
- Curbs page: top-kind street centerlines at zoom 13–14, street hover from 13, an RPP Circles button (circles from 15 with Blocks off), zoom level and location buttons, and a quieter zoom notice.

## 2026.12.07.5
- Curbs page, By area: Total counts, a kind menu with kind-colored maps, RPP layers off while areas show, three more parks without residents, and clearer sentences against the city average.
- Curbs page: from zoom 13 to 15.5, street sides colored by their top kind of curb, dashed with the second.

## 2026.12.07.4
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-05 curb pull.

## 2026.12.07.3
- **Sidewalk widths (2014)** (`sidewalk_widths`): 16,174 features from 16,174 rows, 0.5 MB `sidewalk_widths.pmtiles`; 0 rows outside the region or without a location. Data year: 2014.
- Curbs page: **By area**, the curb census by neighborhood, district, tract, ZIP or RPP area: spaces, length or area (8 ft wide), per home, per person or % of land, as a map, bars with the city's median and mean, and a card with a sentence comparing each area to SF. CSV download.
- Curb census tables get curb length by kind (`free_m` … `driveways_m`) and land (`land_m2`, from the census blocks' `aland20`); `city.json` gets them too.
- `data/names.json`: how to say area names in sentences ("The" or none, and short forms), checked by John (#167).
- Curbs page: Golden Gate Park and Treasure Island don't count homes or people in By area; names.json: The Bayview, Bayview Hunters Point, Hunters Point.

## 2026.12.07.2
- **Continental crosswalks** (`continental_crosswalks`): 9,676 features from 9,678 rows, 4.5 MB `continental_crosswalks.geojson`; 0 rows outside the region or without a location. Data year: current. Drawn as streets by CNN; 41 rows with a CNN that isn't in streets.json (kept at their own point when they have one).

## 2026.12.07
- Curbs page: click or tap saved curbs to pin them (in the link); live curbs by a toggle button (17, or 16.5 on phones); tighter folds; Map controls in sight on phones; About as a list. Tiles carry each zone's length.

## 2026.12.06.15
- Curbs page: clicking kind names works with saved curbs again; Map controls and About get full-size fold triangles.

## 2026.12.06.14
- Curbs page: address search uses the city's address points (block and lot, street block), with the address-range estimate as a soft fallback (#142).

## 2026.12.06.13
- Curbs page: with live curbs on, curbs that differ from the saved pull (new, changed, gone) get a halo that can blink, and a toast counts them.

## 2026.12.06.12
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-05 curb pull.

## 2026.12.06.11
- Curbs page: SF Curbs & Parking; live curbs offered by a prompt and a button at zoom 17 instead of loading on their own; saved curbs hover from 16 with rules and update dates; reorganized legend and layer rows. Curb facts adds zone ids, update dates and rule sets to the tiles (policy_sets.json) and SFCTA's share to the census.

## 2026.12.06.10
- Curb facts by street side and assessor block, and the curb census by area, from the 2026-12-05 curb pull.

## 2026.12.06.9
- Curbs page: live curbs from zoom 17, saved curbs 15.5 to 17, RPP blocks and letters follow; a tap on the map folds the panel on phones.

## 2026.12.06.8
- Curb census: the Curb facts build also writes `data/curbs/blocks.csv` (one row per assessor block, with a point, for Joiner) and `data/curbs/census/<set>.csv` for neighborhoods, supervisor districts, tracts, ZIPs, permit areas and more (spaces by kind, driveways, curb, homes, people, spaces per home), plus `census/city.json`.

## 2026.12.06.7
- Curbs: saved curbs from the weekly pull (tiles in R2 via the new sf-blocks-files Worker, and facts by street side) drawn and counted from zoom 12 to 16.5; Curb facts now builds the tiles.

## 2026.12.06.6
- Curb facts by street side and assessor block, from the 2026-12-05 curb pull.

## 2026.12.06.5
- Curb facts: `scripts/build_curb_facts.py` turns the weekly curb pull into curb length and parking spaces by kind for each street side (`data/curbs/facts_sides.json`) and assessor block (`data/curbs/facts_blocks.json`), with the curbs page's rules. A new **Curb facts** Action builds them from R2 as a pull request, started by Curb pull after each complete pull.

## 2026.12.06.4
- Curbs page: hard curblines (SFMTA 2016, SFCTA 2026 partial) draw thin gray under the zones; a Compare button draws them dashed in their own colors on top.

## 2026.12.06.3
- Curb rules refreshed from SFMTA's Digital Curb (2026-12-05): 14,701 of 17,654 rules in `data/curbs/policies.json`, for 366,041 zones. The full pull is in R2 (`sf-blocks-raw/curbs/2026-12-05/`).

## 2026.12.06.2
- Curbs page: legend first in the open panel; search folds behind a Find button; status under the legend.

## 2026.12.06
- Curbs page: the folded color bar shows curb length under each emoji (470’ / 0.4mi, or m / km).

## 2026.12.05.14
- Curb pull: a rule SFMTA answers "not found" gets one retry, then counts as missing (it's asked again next run), so the rules SFMTA doesn't have no longer use up the run.

## 2026.12.05.13
- Curbs page: titled SF Curbs, "Zoom in to 16.5 to draw curbs", bigger fold arrow.

## 2026.12.05.12
- Curbs page: the status line stays on one line, so the buttons under it don't jump.

## 2026.12.05.11
- Curb pull: a zone box that never answers no longer stops the run before the upload (the pull counts as partial and the next run carries on), and rules SFMTA didn't find last time are asked for after the new ones, with one retry each, so they don't use up the run.

## 2026.12.05.10
- Curbs page: side streets draw from zoom 12 (main streets always); street hover and pin from zoom 14.

## 2026.12.05.9
- Curbs page: a Curbs button hides or shows the curb lines, keeping the counts and stats.

## 2026.12.05.8
- Curbs page: permit letters per area to zoom 15, per block to 16.5, circled from 16.5, a little bigger at each level; filled blocks run to 16.5.

## 2026.12.05.7
- Curbs page: permit-area letters per area to zoom 14, per block without circles from 14 to 16, in circles from 16.

## 2026.12.05.6
- Curb pull: stops asking for rules at a time budget, saves what it has and starts another run that carries on, so the first full pull (about 17,600 rules) finishes over two or three runs instead of timing out and losing everything. Starts from the repo's 5,589 rules when R2 has no earlier pull, re-asks a slice of saved rules each week to catch changes, and opens the pull request only when a pull is complete.

## 2026.12.05.5
- Curbs page: emoji under the folded panel's color bar (🅿️ ⏳ 🔠 🏠 🚫 💲 🚌 🦓), with permit-area curb split from plain time limits.

## 2026.12.05.4
- New **Curb pull** Action (weekly, and by hand): `scripts/pull_curbs.py` pulls every SFMTA Digital Curb zone and rule in the city and DataSF's parking meters, as published, into the R2 bucket `sf-blocks-raw` (`curbs/<date>/` and `curbs/latest/`), and opens a pull request refreshing `data/curbs/policies.json`. Needs the R2 secrets and variable described in the workflow.

## 2026.12.05.3
- Curbs page: a one-line loading toast (details behind the i button), and a panel that folds to one line with a bar of the curb colors in view, folded by default on phones.

## 2026.12.05.2
- New layer **sfcta_curbs**: SFCTA's 2026 curb tracing (partial, in progress, unofficial) as lines, built from `data/uploads/SFCTA curbs 2026 partial.geojson` by `build_layers.py sfcta_curbs` (2.1 MB; stays GeoJSON while it changes). In `data/layers/index.json`, so it shows in Joiner's SF Layers.
- Curbs page: a Compare row draws SFMTA's 2016 Curbs and Islands and SFCTA's 2026 tracing over the curb zones.
- New **Rebuild SFCTA curbs** Action: when a new copy of `data/uploads/SFCTA curbs 2026 partial.geojson` is uploaded (to a pull request or to main), it rebuilds `data/layers/sfcta_curbs.geojson` and commits it.

## 2026.12.05
- Curbs page: click a curb or a street to pin its card (kept in the link as ?zone= or ?cnn=); pick kinds by clicking their names, as in Block Party; RPP areas and blocks in SFMTA's colors at city and neighborhood zooms; see-through hover card; request counts behind an i button; About fold; tidier button rows.

## 2026.12.04.20
- Curbs page: driveways are counted as curb cuts (one per driveway, a wide one as two) in the street hover and legend, and left out of the legend's parking total; address search asks which street when the number is on both (27th St or 27th Ave).

## 2026.12.04.19
- Curbs page: the street hover says "about N parking spaces" and "+N across driveways" (tooltips explain both) and keeps each figure on one line; the README explains how zones and spaces are counted.

## 2026.12.04.18
- Curbs page: address search (an address or a street), placed from our street blocks' address ranges, with a pin.

## 2026.12.04.17
- Curbs page: parking spaces are estimated from length, joining touching pieces of the same kind on each side of a street (one car per 3.8 m or more, one per 6.1 m after that), since SFMTA rounds each short piece between driveways down to 0.

## 2026.12.04.16
- Curbs page: curbs load from zoom 16.5 and hover from zoom 17; this visit's requests, 429s and gateway retries show under the status line; the README has a table of what happens at each zoom.

## 2026.12.04.15
- Curbs page: an RPP areas button (on by default) letters each block with its residential permit area, in SFMTA's color, from `data/layers/rpp_labels.geojson`.

## 2026.12.04.14
- Curbs page: the zoom notice names level 16 and shows the current zoom; the loading toast is see-through and steps aside (count kept on the status line) when a few items are stuck; fixed the toast staying up after loading.

## 2026.12.04.13
- RPP areas get each area's color from SFMTA's RPP map (`color`, e.g. Z `#FFB5A8`, X `#FFFF00`), on `rpp_areas` and `rpp_blocks` (`get_layers.py`: new `lookup` option).
- New layer **rpp_labels**: a point in the middle of each piece of each area's block (2,395), with the area letter and color, so maps can letter the areas without loading the shapes; `draw: 'label'` in `data/layers/index.json`.

## 2026.12.04.12
- New boundary sets from DataSF's Residential Parking Permit Eligibility Parcels (i886-hxz9): **rpp_blocks** (2,039 shapes, one per permit area per assessor block, merged from the lots) and **rpp_areas** (the 32 permit areas, A to EE, with the streets between their blocks filled in, so each area is one shape to count things in). Both in the Other menu, and in `data/layers/index.json` so they show in Joiner's SF Layers.
- `get_layers.py`: `dissolveKeep` keeps other fields that are the same across each `dissolveBy` group; `closeGaps` (with `dissolve`) fills the gaps between areas built from lots, up to about twice its `meters`.
- `build_layers.py`: `data/layers/index.json` can list a boundary set (`path` to `data/boundaries/`).

## 2026.12.04.11
- Curbs page: curbs load from zoom 16 (two areas at a time) to ask SFMTA for less, and a loading toast shows how many areas and rules are left and any 429s or other errors.

## 2026.12.04.10
- Curbs page: imperial units by default with a metric switch; a wider highlight on the curb under the pointer, with curb hover from zoom 16; bikeshare as its own kind; residential permit (RPP) areas in popups and the street hover; rounded line ends.

## 2026.12.04.9
- Curbs page: driveways on a side of a block where everything else is red (or crosswalk) don't count as parking spaces (the west side of Tiffany Ave, alleys like Comerford St); thinner color underlines in the street hover.

## 2026.12.04.8
- Curbs page: the legend's zone count is now **Spaces** (SFMTA's spaces for the part of each zone in view, on parking kinds and driveways); the street hover lists driveway spaces on their own. New `curbs/README.md` (what a zone is, the kinds, the legend, streets, how it loads) and `curbs/CHANGELOG.md`.

## 2026.12.04.7
- Curbs page: curbs load from zoom 15 again; the legend adds a count of zones in view, sorts by length by default, and sorts by any column when its header is clicked (again to flip).

## 2026.12.04.6
- Curbs page: in the street hover, each kind's text is underlined in its curb color; 🚗 favicon.

## 2026.12.04.5
- Curbs page: the legend now counts exactly the part of each curb zone inside the map view (clipped at its edges), with a total row and aligned columns; hovering a street shows the whole street as well as each side; curbs load from zoom 16, with a "Zoom in" notice over the map below that.

## 2026.12.04.4
- Curbs page: satellite view, All / None buttons and shares in the legend, and our street grid: each zone is matched to a CNN and side (north, south, east or west), and hovering a street shows each side's share of each kind and its parking spaces. Rule popups now say whether a rule is waiting, being retried or not found, and update as rules arrive.
- New `data/curbs/policies.json`: a saved copy of 5,589 SFMTA curb rules (of about 17,000), trimmed to priority, rules and times, so the curbs page only asks SFMTA for the rest. Replaced by the weekly curb pull (#108).

## 2026.12.04.3
- New CORS gateway (`gateway/`), a Cloudflare Worker at https://cors.hubgit-534.workers.dev that lets our pages read listed APIs that don't send CORS headers: SFMTA's Digital Curb and the WOF Spelunker for now.
- New test page `curbs/`: SFMTA's curb zones loaded live through the gateway as you move the map, colored by their main rule, with the rules on hover.

## 2026.12.04.2
- Descender's hosted page now works: its Spelunker proxy is deployed as a Cloudflare Worker (https://wof-descender.hubgit-534.workers.dev), named in `wof-descender/descender.json`.

## 2026.12.04
- Shoreline: a fourth NOAA survey, CA37B05 (sheet T-00663, 1857): the north and ocean shore from Lands End to Fort Mason, the Crissy Field lagoon and Marin, drawn with the 1857 survey. It lines up with the other surveys within a few meters, so it isn't moved. It isn't used for the water areas.

## 2026.12.03.3
- Matcher: opening an Airtable table that has a geo table says where it stands (how many records are matched, when they were last saved, how many rows are checked or still to check, how many records are new or were edited since); a table with none says it's new data.
- Matcher: Confirmed Location is picked as the column to match whenever a table has it.
- Matcher: the table shows the important columns under the same names and in the same order for every table (Project, Confirmed Location, Name, Org, Description), with the Airtable field name on hover; Block Party applications get "<street> Block Party" as their Project.
- Matcher: the status badge stays at the left beside Fix when the table scrolls sideways.
- Matcher's README is now a step-by-step guide, with the review values, the geo table and our bases; the main README links to it.
- Matcher: linked-record fields from Airtable come through as the names of the records they link to (Green Infrastructure's Organizations and Lead Advocates, say), instead of being left out.
- Matcher: Confirmed Location is picked only when at least half the rows have it filled in, so a new, empty field doesn't get matched.

## 2026.12.03.2
- Matcher: ✓ and ? buttons under each row's Fix. ✓ (OK) takes a row off Needs a look; ? (Needs confirmation) keeps it there for someone to check. Save to Airtable writes them to `review`, and re-runs leave those rows alone like OK, Fixed and Can't place.
- Matcher: picking a place or a point in Fix no longer drops the blocks already picked. Use selection asks whether to add it as another part of the row (11 becomes 11.1 and 11.2) or keep only one, and blocks picked for a row that's a place ask the same.
- Matcher: a Clear button in Fix takes out everything picked.
- Matcher: every row's parcels are drawn in its color with an outline (white-edged on Satellite) and light up on hover; a row being fixed hides its old lines; a row naming only a street is saved as "<street> (which block?)".
- match_blocks.py: "the Sunset", "Sunset District", "the Outer Sunset" and Sunset Dunes no longer read as Sunset Blvd, and a longer note naming one street ("planned for Irving street, though …") says which street instead of nothing.
- Matcher and match_blocks.py: the `ride` and `parade` columns are now one `long` column, with `ride`, `parade` or `open street` (a long block party like Sunday Streets, found from "Sunday Streets", "open streets" or "car-free day"). Fix has One place / Ride / Parade / Open street, and Save to Airtable writes `long` as a single select.

## 2026.12.03
- Matcher: drag the divider between the map and the table to make the table taller or shorter (arrow keys work on it too; double-click resets). The height is kept for next time.
- Matcher and match_blocks.py: a new `parade` column, like `ride`, for parades, processions and marches along many blocks. Descriptions like "parade down 24th" or "pride march along Market" fill it; a bike parade stays a ride. Fix has One place / Ride / Parade buttons, parades are drawn dotted with flags, and Save to Airtable adds a `parade` checkbox.

## 2026.12.02
- **Parcels (land use)** and **OpenStreetMap paths and streets** are listed in `data/tiles/index.json`, so Joiner's SF Layers shows them like the other map layers (Show and Count, with land use and kind as chips in Block Party's colors). The files don't move: the entries point at `data/Land_Use_with_Active_Parcel_Information.pmtiles` and `data/osm/ways.pmtiles`.
- New `scripts/index_prebuilt.py` writes those entries and their `parcels.stats.json` / `osm_ways.stats.json` (category counts read from the tiles: 154,183 lots, 135,426 OSM pieces). Run it again after either file is rebuilt; `build_tiles.py` keeps entries it didn't build.

## 2026.12.01.6
- **Street sweeping** (`street_sweeping`): 37,856 features from 37,856 rows, 2.4 MB `street_sweeping.pmtiles`; 22 rows outside the region or without a location. Data year: current.

## 2026.12.01.5
- New boundary sets from the Who's on First files already in `data/uploads/wof/`: **WOF Macrohoods** (`wof_macrohoods`, 4: Downtown and its neighbors) and **WOF Microhoods** (`wof_microhoods`, 94, current and unverified, with each one's parent neighbourhood on hover). Both sit in Joiner's Neighborhood tab.
- `get_layers.py`: `"keepFirst": true` on a set skips a name that comes again in a later file. Microhoods use it for Little Saigon, which is in both the current and the unverified files as two different places; the current one is kept.

## 2026.12.01.4
- Matcher page: with a token already in the tab, a spinner says what's loading ("Loading your Airtable bases…", "Loading the tables and views in CJF Grants…") while the menus fill in; the base, table and view used last time are picked again.
- Matcher page: matching goes one row at a time, naming each row and counting the places found; a row that takes more than a second shows its seconds and length, and slow rows are listed in the browser console.
- Matcher: "ride", "walk", "route", "parade", "event", "see", "meet" and similar everyday words are never read as misspelled streets ("See ride description" was Ridge Ct).
- Matcher page: while fixing, clicking an intersection, a point or a place when two or more blocks are picked asks before replacing them.

## 2026.12.01.3
- 1857 chart: John's hand-placed points (corners, street ties, hilltops, ties to the 1857 shoreline) saved in `data/georef/uscs-1857/hand_points.csv`, with where each sits on the scan and its real-world position.
- `data/georef/hilltops.csv`: 14 summits from USGS elevation, for checking the chart fits.
- `tools/georef/1857/`: the scripts and match map used for the 1857 georeference, so the work can be picked up again.
- `docs/shoreline.md`: how to keep the sources independent when lining them up, and which way to bend T-sheets and charts.

## 2026.12.01.2
- Matcher: "from A to B" uses a street named earlier with "along" or "on" when nothing comes right before it ("along Leland Avenue … from Bayshore Boulevard to Peabody Street" is Leland, three blocks).
- Matcher: corners people name that don't exist are read as the corner they mean. "Market & Embarcadero" is Market & Steuart (`NEAR_CORNERS`; issue #92 tracks more).
- Matcher: a new `ride` column: `yes` when the text clearly describes a bike ride across many blocks. In Matcher, Fix has a "This is a ride across the city" box; rides are drawn dashed with bikes, shown in the table, and saved to Airtable as a `ride` checkbox.
- Matcher page: Maybe also suggests a business when a row with no match names one in full.
- Matcher page: matching names the row it's reading, a few at a time, and counts the places found so far, then says when it's drawing the map.

## 2026.12.01
- Aliases: `data/aliases.json` takes layer ids too; `lands` gives "Sunset Dunes" for the city land still listed as GREAT HIGHWAY (id 579). Matcher's place search and Maybe use it.
- Matcher page: Fix stays in the left column as step 3 while nothing is being fixed, so Match isn't the next button down.
- Matcher page: picking another row, or another Fix or Maybe, with a fix you didn't use asks to save it, drop it or keep fixing; Match asks before starting over when there are fixes.
- Matcher page: place search also finds businesses (the city's registry, without contractors, ATMs, landlords and other owners that aren't a place to go) when you type a name.
- Matcher page: loading counts and names each step (Airtable records and pages, the street list in MB, looking through the columns, what it found).
- Matcher page: matched lines get a white edge on Satellite; the token shows as "patXXXX…" with Forget this beside it; new tagline.

## 2026.11.30.11
- Matcher page: Fix is now step 3 in the left column and stays at the top while you fix (Results becomes step 4; steps 1 and 2 are above if you scroll up).
- Matcher page: the button says how many rows or polygons it will match ("Match 83 rows"), and a long example no longer pushes it off the page (the example box scrolls).
- Matcher page: narrower table columns, and a new default order: Project title, Description, Notes, Organization, Name, then Matched as, CNN and Type.

## 2026.11.30.10
- Matcher page: drag a column header to move the column (kept in this browser; Reset columns puts them back). Project title now comes after Description, and CNN and Type after Name.
- Matcher page: the results say how many rows were split into several locations (Sunday Streets → 5).
- Matcher page: the Fix panel sits on the left of the map with its buttons underneath, and is narrower.
- Matcher page: the "Loaded …" message stays up until you Match; messages are narrower and centered over the map.
- Matcher page: the Airtable panel lines up, shows the token id on its own line, and folds the paste-a-link box away. Fixes the dark box left by the ×N chip's class name.

## 2026.11.30.9
- Matcher: "from A to B" and "between A and B" no longer take in the block past each end ("Mission St, Cesar Chavez to 17th", Valencia 15th to 24th, Eddy from Mason; also short stubs past one end, like Post St past Hyde).
- Matcher: a description listing several events separated by commas finds each one ("Tenderloin on Eddy …, Mission on Valencia …, Excelsior on Mission …"); a piece with one cross street ("on Lane to Oakdale") comes back as that corner, marked low, to check.
- Matcher: corners listed with "@" on one street ("Grant Ave@California St Grant Ave@Clay St …", even with the line breaks gone) match as that street from the first corner to the last.
- Matcher page: Fix adds a block with a click and takes it out with another click (no shift-click).
- Matcher page: "Maybe …" opens Fix zoomed to the place, with it picked but not used until Use selection.
- Matcher page: rows at exactly the same place get a count on the map and ×N in the table; hover lists them, clicking steps through them.
- Matcher page: on Satellite the map labels turn white with a dark outline.
- Matcher page: the Airtable panel shows which token is in use (its id, before the dot).

## 2026.11.30.8
- Matcher: a long stretch ("Harrison St between 24th and 16th", 1.8 km) is medium with a "long stretch" note, not low; only stretches over 5 km are low.
- Matcher: "3-block set up" and "4-block party" aren't read as 3rd or 4th St, month and weekday names aren't fuzzy-matched to streets ("March" isn't Arch St), and "2100-block of Mission" reads as the 2100 block.
- Matcher's table: Fix is the first column and stays put when the table scrolls sideways; long values wrap, and a long CNN list shows its first 8 and a count.
- Matcher's map: hovering a table row lights up its blocks; the hover popup starts with the row's organization, name and project title when the file has those columns.
- Matcher's fix: Point drops a point anywhere, and Place searches parks, schools, city land and landmarks. Rows with no match get a "Maybe <place>" button when their text names one.
- Matcher's Airtable panel: Fields to read lists every field to tick or untick (text fields to start with), remembered per table.

## 2026.11.30.7
- Marsh areas are a list (`MARSH_AREAS`), ready for Crissy Field and the Islais / Du Vrees Creek marsh; Mission Bay is the first.
- Shoreline lines inside a marsh area are tagged with their role (`marsh`: `edge` or `water`, with `marsh_area` and `marsh_with`), so apps color every marsh the same way: green marsh edge, blue water's edge (`roles` in the layer index).
- Survey colors move off blue and green: 1850–52 violet, 1853 orange, 1857 dark red.

## 2026.11.30.6
- Matcher: **Open from Airtable** loads a table or view with a personal access token (contact fields aren't read unless you tick them).
- Matcher: **Save to Airtable** writes a geo table, one row per place linked to its record, with a review field (Matched, Needs review, OK, Fixed, Can't place). Saving again leaves records already there alone, or replaces their rows except the ones a person checked.

## 2026.11.30.5
- The 1857 Coast Survey chart is georeferenced to 338 street corners and Mission Dolores (3.7 m RMS), with an Allmaps annotation for map tiles. The matching scripts are in `tools/georef/`.

## 2026.11.30.4
- `shoreline_marsh` also has the 1850–52 and 1853 water with Mission Bay cut out, so see-through water (Block Party over satellite) isn't stacked three deep in the bay.

## 2026.11.30.3
- Piers and wharves show as land in the 1850–52 water too, not just 1853 and 1857 (10 of them; the Market Street wharf among them).
- Piers drawn in pieces (side, end, side) are joined before they're spliced into the shore, and may stop up to 25 m short of it: 5 more piers in 1853 and 1857 show as land.
- Water and marsh rings are wound the GeoJSON way, so piers drawn as rings out in the water no longer show as water (7 in 1857, one in 1853).

## 2026.11.30.2
- New layer `shoreline_marsh`: Mission Bay's marsh in the 1850s, the space between the 1850–52 shore and the 1853 shore from Steamboat Point to Pt. San Quentin, with the 1853 open water to draw over it.
- Shoreline lines inside Mission Bay are tagged `mission_bay`, so apps can show both surveys' shores there together.

## 2026.11.30
- The 1850–52 bay sheet is bent onto 208 tie points John picked from the bent line to the 1853 chart, along Mission Lagoon, Mission Creek and the Mission Bay marsh (77 more on 2026-11-27 and 14 on 2026-11-29). The line there moves a few meters onto the chart's edges.
- The 1853 shoreline is bent onto the 1853 chart too, from 13 ties: NOAA's tracing of it sat about 48 m east of the chart.
- The 1853 water area copes with a tiny loop where the bent shore folds over itself (at the foot of Market Street), instead of being left out.
- The tie list has a `how` column: straight across the line or matched to a feature.

## 2026.11.26
- The 1850–52 bay sheet (T-00352) is now bent onto the 1853 chart after its 60 m move, using the tie points John picked between the line and the chart (`data/georef/shoreline_ties.csv`). North Beach and the Mission Creek marsh move 25–60 m south, onto the chart. The bent line passes within about 2 m of the ties (median). The water areas are rebuilt to match.
- `docs/shoreline.md` links NOAA's InPort records for the three surveys, sums up how NOAA made the lines, and explains what is aligned to what.

## 2026.11.25
- The 1853 chart's georeference has three more control points in the Mission (16th Street at Guerrero, Mission and Folsom). Before, the fit was anchored only north of Townsend and was 15–20 m off there. The names on the chart move slightly to match.

## 2026.11.24
- New layer **Names on the 1853 chart** (`chart_1853`): 20 wharves, points, rocks and shoals named on the U.S. Coast Survey's 1853 chart (Laws, Cunningham's, Broadway, Pacific, Central and Market Street wharves, Clark's Point, Rincon Point, Steamboat Point, Mission Rock, the Wreck of the Tonquin…). They're placed with a georeference fitted to 146 of today's street intersections (3.3 m RMS), kept in `data/georef/uscs-1853/` with an Allmaps annotation for tiles.
- New `docs/shoreline.md`: where the shoreline comes from, the 60 m move of the 1850–52 bay sheet, how the water areas are built, and how to check the alignment with intersections.

## 2026.11.23.3
- The 1850–52 shoreline's bay sheet (T-00352, North Beach to Hunters Point) is moved 60 m north and 6 m east, where the 1853 and 1857 surveys put the same piers, beach and Rincon Point. It was digitized out of place. Near North Beach, where it meets the next sheet, the move eases off so the shore stays joined. The water areas are rebuilt to match. The raw download is unchanged.

## 2026.11.23.2
- Water in 1853 and 1857 (`data/layers/shoreline_water.geojson`): the two waterfront surveys, from every line they have (wharves, marsh edges and piers included, sheet edges not), closed with a box to the north and east. Piers show as land and marsh islands as holes, and 1857 includes Islais Creek. The layer is now "Water in the 1850s", one area per survey.

## 2026.11.23
- Water in 1850–52 (`data/layers/shoreline_water.geojson`): the 1850–52 shoreline survey closed into a polygon of the water between the old shore and the bay and ocean, marked `draw: "water"` so apps paint it in the basemap's water color under the roads. Filled land shows as water. The 1853 and 1857 surveys cover only part of the shore and get no polygon.
- Three sea level rise map layers from DataSF: 24″ rise with a 100-year storm (`esku-ejgv`), 66″ rise with a 100-year storm (`6ann-usi8`), and the 108″ inundation vulnerability zone edge (`92e4-7ptg`, lines).
- **Sea level rise 24″ + 100-year storm** (`sea_level_rise_24in`): 7 features from 7 rows, 1.3 MB `sea_level_rise_24in.pmtiles`; 0 rows outside the region or without a location. Data year: 2020 (BCDC Adapting to Rising Tides).
- **Sea level rise 66″ + 100-year storm** (`sea_level_rise_66in`): 1 features from 1 rows, 1.6 MB `sea_level_rise_66in.geojson`; 0 rows outside the region or without a location. Data year: 2020 (BCDC Adapting to Rising Tides).
- **Sea level rise 108″ vulnerability zone (line)** (`sea_level_rise_108in_line`): 1,005 features from 1,005 rows, 0.2 MB `sea_level_rise_108in_line.pmtiles`; 0 rows outside the region or without a location. Data year: 2014 (SFPUC; 2010 ground, 2010–11 LiDAR).

## 2026.11.20.4
- **Storm Drains** (`storm_drains`): 23,907 features from 23,907 rows, 0.6 MB `storm_drains.pmtiles`; 0 rows outside the region or without a location. Data year: current.
- **Map layers can be enriched, and keep it through refreshes.** A layer's entry can now say `enrich`: `elevation` (ground height in meters from the Terrarium tiles Block Party uses for slopes), `cnn` (the nearest street block), `areas` (the district, neighborhood or any boundary set each feature is in) and `extra` (hand-made columns in a CSV beside the source, joined by id). They're added on every build, so rebuilding from DataSF keeps them, and the raw download stays as the city published it. The manifest says which fields are in meters (`units`), so the apps can show feet or meters.
- **Storm drains get `elev_m`:** 23,907 drains from −2.3 m on the waterfront to 259 m near Twin Peaks (median 40 m). Their `drain_type` and `system_use` are categories now (for chips and colors), and the State Plane `point_x` / `point_y` copies are gone.
- The Action keeps the elevation tiles between runs.

## 2026.11.20.3
- **High Injury Network** (`high_injury_network`): 5,917 features from 5,917 rows, 2.6 MB `high_injury_network.geojson`; 0 rows outside the region or without a location. Data year: current.

## 2026.11.20.2
- **Storm Drains** (`storm_drains`): 23,907 features from 23,907 rows, 1.0 MB `storm_drains.pmtiles`; 0 rows outside the region or without a location. Data year: current.

## 2026.11.20
- **Bus Stops** (`bus_stops`): 3,260 features from 3,260 rows, 1.6 MB `bus_stops.geojson`; 0 rows outside the region or without a location. Data year: current.

## 2026.11.19
- **Shoreline 1850–1857: the missing pieces are back.** NOAA marks two kinds of line "User Added Line" (class Cartographic limit): the edges of each map sheet, and short pieces joining two shoreline lines where the digitized survey has a break. The build dropped both; now it keeps the joining pieces (43 of them, all under 100 m, each meeting shoreline at both ends) as kind "Joining line", and leaves out only the sheet edges (12: long, or loose at one end). Two loose stubs in 1853 near Treat Ave and 17th St are a real gap between sheets in the source and stay out.

## 2026.11.18.7
- **Adding data is three Actions instead of one** (#51): **Add a map layer** (a DataSF dataset, an id, a year), **Add areas** (boundaries to count by) and **Rebuild data** (a map layer or areas by id, the search index, the OSM ways, the street facts). Each asks only for what it needs. The old "Add or refresh data" is now the shared builder they call (`build-data.yml`).
- **A new map layer is built in one run.** The action suggests the fields, the categories (text fields with a few repeating values) and, for points keyed by `cnn`, drawing the streets; writes that as the layer's own file, `data/tiles/sources/<id>.json`; builds it; and opens a pull request with the build report, the field report and preview links (Joiner and Block Party reading the branch).
- **Editing a layer's entry on a pull request rebuilds it** by itself (`rebuild-on-edit.yml`), and the **Check data** check fails when a layer the pull request adds or edits isn't built from its current entry (`index.json` keeps a fingerprint of the entry it was built from, `source`). Layers listed but never built (storm drains, bus stops, High Injury Network, excavation permits) are warnings until someone rebuilds them.
- **No more version conflicts:** pull requests add a note in `changes/<name>.md` instead of editing `VERSION` and `CHANGELOG.md`. After the merge, the **Stamp version** action (`scripts/stamp_version.py`) sets `VERSION`, moves the notes into `CHANGELOG.md` and stamps the changed scripts' first lines. New map layers each get their own file under `data/tiles/sources/`, so they don't conflict in `sources.json` either.
- `build_tiles.py`: `--changed-since <commit>` lists the layers added or edited; `--check --require <ids>`.
- **Large Utility Excavation Permits** (`utility_excavation_permits`): 2,511 features from 2,702 rows, 2.0 MB `utility_excavation_permits.geojson`; 0 rows outside the region or without a location. Data year: current. Drawn as streets by CNN; 0 rows with a CNN that isn't in streets.json (kept at their own point when they have one).

## 2026.11.18.6
- **Map layers keyed by street** (#52): `build_tiles.py` can draw a dataset as streets instead of points. `"geometry": {"cnn": "cnn"}` in `sources.json` gives each row its street's line from `data/streets.json` (an intersection's CNN gives the corner's point; `{"cnns": "<field>"}` takes a list of CNNs as one MultiLineString). `"stack_by_cnn": {"keep": [...]}` makes one feature per street: `n` rows, the most common value of each `keep` field, `n_<value>` for the first one, and every row in `items`. Rows whose CNN isn't in `streets.json` keep their own point and are counted in the report and in the manifest (`cnn_missing`). The manifest marks these layers `"join": "cnn"`.
- The utility excavation permits are set up this way (by `permit_status`, `permit_purpose` and `agent`). They still need the Action run to build.

## 2026.11.18.5
- **Shoreline 1850–1857** (`data/layers/shoreline.geojson`): San Francisco's shoreline from three NOAA Office of Coast Survey historical surveys (T-sheets), as one layer with a `survey` field: `1850–52` (register CA37A02), `1853` (CA37B07) and `1857` (CA37B08). 417 lines, with `kind` in plain words (mean high water, marsh or swamp edge, man-made, wharf or quay…), `year`, `sheet` (the T-sheet number) and `register`. The lines that are only the edge of a map sheet ("User Added Line", cartographic limit) are left out. The three exports are kept as they came in `data/uploads/shoreline/`.
- `data/layers/index.json` entries now have `categories` (the category field's values with counts) and, for the shoreline, `colors` (one per survey), so apps can show and color the categories.
- `build_layers.py` builds only the layers you name (`python3 scripts/build_layers.py shoreline`), and can build a layer from a folder of files.

## 2026.11.18.4
- **`data/layers/index.json`:** a list of the small map layers (Muni, bike network, Slow Streets, schools, stations, health, city lands), with each one's label, file, geometry, feature count, fields, the field to split it by and its DataSF source. Apps can now list these the same way as `data/tiles/index.json`, without knowing them; Joiner's new Layers menu reads both. `build_layers.py` writes it after every build, and `--index` writes only the list.

## 2026.11.18.3
- Proposed map layer `utility_excavation_permits` (fields to review)

## 2026.11.18
- Proposed map layer `high_injury_network` (fields to review)

## 2026.11.17
- **Descender** (new, `wof-descender/`): the descendants of any Who's On First place, with their shapes, as GeoJSON and as CSV with WKT. Works for neighbourhoods in SF, counties in Arizona, boroughs in London and so on.
  - `descender.py` (standard library) takes a WOF id or a Spelunker Descendants link. It has the Spelunker's filters (placetype, one or more; country; iscurrent; isdeprecated) and `--facets` for counts. It walks every page and downloads each record from data.whosonfirst.org. Fields: status, parent, the ancestors in between with names (macrohood, borough…), dates, label point, area and links. A general version of Joiner's SF-only `get_wof.mjs`.
  - The web page (`index.html`) does the same in the browser: filters with counts, results on the standard map (Protomaps white, creek fix, satellite), a list, and Download GeoJSON / CSV (WKT). For the same choices its files are byte-for-byte the script's.
  - The Spelunker doesn't let other sites read its descendant pages, so the page reads them through `descender.py --serve` on your own computer, or through the Cloudflare Worker in `proxy/` once it's deployed and named in `descender.json`.

## 2026.11.13.8
- Proposed map layer `bus_stops` (fields to review)

## 2026.11.13
- Proposed map layer `storm_drains` (fields to review)

## 2026.11.12
- **`matcher/google-drive.js`:** `createSheet()` also returns the new sheet's tabs with their ids, which Block Party's project sheets use to link to each tab.
- `VERSION` held two lines after #38 and #39 merged; it's one again.

## 2026.11.11.8
- **`matcher/google-drive.js`:** `createSheet(title, tabs)` makes a new Google Sheet in the person's Drive (still only the drive.file permission), for Block Party's Save to Google Sheets. Nothing else changes.
## 2026.11.11.7
- **Street facts** (new, `scripts/build_facts.py`, standard library): what each street block's card shows, worked out ahead of time so apps don't have to read tiles and boundaries for every card. One row per CNN (17,176), built from files already here and matching Block Party's cards exactly on the blocks checked (Valencia, Holloway, …):
  - `data/facts/streets.json` (1.8 MB, 0.47 MB gzipped): lots, homes, land use and zoning (parcels within 14 m, or 25 m on the same street); street trees by name; businesses (storefronts shown, addresses, and those hidden as not storefronts, by kind); people and homes from the 2020 census blocks; and the Supervisor, Assembly, State Senate, US House, BART, CBD, Cultural and Historic districts.
  - `data/facts/lots.json` (1.9 MB, 0.38 MB gzipped): each block's lot ids and census blocks, for growing a selection and for exports, so apps load it only then.
  - Intersections aren't in it: their cards add up half of each street, which apps still do from the tiles.
- `region.json` has `facts` pointing at both files.
- **"Add or refresh data" → Kind: Street facts** rebuilds them. They also rebuild by themselves after a Map layer build of street trees or businesses, or a Boundary set build of census blocks or a district set. Takes about 7 minutes.

## 2026.11.11.6
- **OSM ways** (2026-11-10): 135,428 pieces from 65,763 ways; 94,219 run along no city street (`data/osm/ways.pmtiles`, `data/osm/gaps/`). © OpenStreetMap contributors, ODbL.

## 2026.11.11
- **OSM ways** (new, `scripts/build_osm.py`, standard library): OpenStreetMap's streets, alleys, paths, bike paths, stairs, sidewalks and crosswalks in San Francisco, split where they meet, each piece with a lasting id (`w<way>:n<first node>-n<last node>`) and the CNNs of the city street it runs along, if any. For picking paths the city's street file doesn't have (Golden Gate Park, SF State, the Presidio) and separated bike paths (O'Shaughnessy).
  - Writes `data/osm/ways.pmtiles` (every piece, each its own feature with its id; sidewalks from zoom 15), `data/osm/gaps/<way id % 16>.json` (the pieces that run along no city street, by id, so an app can draw a picked one) and `data/osm/index.json`.
  - **"Add or refresh data" → Kind: OSM ways** builds it: downloads Geofabrik's Northern California extract, clips it to the city with osmium, keeps `highway=*` ways (sidewalks included), runs the script and tippecanoe, and reports counts by kind, how many run along a city street, sizes with and without sidewalks, and gap pieces in Golden Gate Park, SF State, along O'Shaughnessy and in the Presidio.
  - Data © OpenStreetMap contributors, under the ODbL; the derived files are too.

## 2026.11.10
- **Search index** (`data/search/`, new) for the apps' Address / Places search, built by the new `scripts/build_search.py` (standard library):
  - `businesses.json`: 100,485 open business locations in the city (DataSF `g8m3-pdis`, 2026-11-10): name, owner when it differs, address, self-reported NAICS code, kind (from `business_kinds.json`, so non-storefronts can rank last) and the point.
  - `addresses/<first character>.json`: 224,348 addresses on 2,066 streets from the Enterprise Addressing System (`3mea-di5p`, 2026-11-09), each with its point, lot and CNN. Split by the street name's first character so an app loads only the street it needs (`index.json` maps each street to its file).
  - `landmarks.json`: 186 named places from the same list (City Hall, …).
  - `naics.json`: the 2022 NAICS titles (2,129 codes, 2 to 6 digits), so "restaurants" can find NAICS 7225. The workbook is kept as `data/uploads/naics_2022_codes.xlsx`.
- `region.json` has `search` pointing at `data/search/index.json`.
- **"Add or refresh data" can rebuild it:** Kind **Search index**.

## 2026.11.08.2
- **Businesses tiles rebuilt** with the per-category counts from 2026.11.08.1: 42,862 addresses from 101,038 registrations in the region (DataSF `g8m3-pdis`, 2026-11-08).
- **"Add or refresh data" fixed for map layers:** it asked for tippecanoe tag 2.82.0, which doesn't exist (the project's tags stop at 2.79.0 though its code says 2.82.0). It now fetches that exact commit (`4f26211`), the same build used here.

## 2026.11.08.1
- **Businesses: counts by category on each dot.** `scripts/build_tiles.py` has a new group option, `counts`. With `"counts": "cat"` (now on for businesses), each address carries `n_food`, `n_retail`, `n_services`, `n_other` (all registrations) and `shown_food` … `shown_other` (storefronts), added up when addresses are stacked on one point. The overview zooms keep them too (an overview field ending in `*` takes every field it starts). Block Party uses them to size and show a dot by the categories you've picked, so two restaurants among 50 offices shrink to a small food dot. **The businesses tiles need a rebuild to get the new fields:** run "Add or refresh data" (Kind: Map layer, id `businesses`), or wait for the next refresh.

## 2026.11.07.5
- **Matcher: parcels.** SF Planning's parcels (the same pmtiles file Block Party uses, 2023 land use and zoning):
  - **Parcels** button on the map: lot lines from zoom 15.
  - **Pick parcels when fixing:** the fix bar has Streets | Parcels. Click lots to add them to a row (new `parcels` and `parcel_addresses` columns, kept alongside the block or intersection) or to a polygon, or click again to take them out. Hovering shows the address, land use and homes.
  - **List the parcels in each polygon:** a checkbox under "List for each polygon". Each lot whose middle is inside becomes a row with `type` parcel, its `blklot`, address, `landuse` and `homes`, and the polygon's GeoJSON gets a `parcels` list. In the polygon's details, parcels can be removed like blocks.
  - The selected row's or polygon's parcels are tinted on the map.

## 2026.11.07.4
- **Matcher learns from fixes.** After you fix rows on the map, the Results card offers **Share with sf-blocks**, which opens GitHub with your fixes as a new file in `tests/corrections/` to propose, or **Save fixes**. Only the location text and the CNNs go in.
- **`scripts/test_matcher.py`** runs every fix through `match_blocks.py`: how many it gets right, `--failing` for the ones it still gets wrong (the to-do list for the matcher), `--update` to record a new baseline. The pull-request check now runs it too, so a change that breaks a fix it used to get right fails the check.
- `tests/corrections/2026-11-07-examples.csv` starts it off with today's cases (Mt Vernon, Embarcadero, Octavai, Mision, and "near school", which it still gets wrong).

## 2026.11.07.3
- **Column guessing (`--suggest`, and Matcher's column notes) no longer takes a notes column for locations.** A lone street name no longer counts as a location ("near school" was finding School Alley), and short values count against a column, so "busy", "red zone" and "near BART" don't add up to "locations 100%". Real location columns score the same as before.

## 2026.11.07.2
- **match_blocks.py reads "Mt", "Ft" and "Pt" as Mount, Fort and Point** at the start of a street name, like "St" for Saint. "Cayuga and Mt Vernon" was matching Vernon St (which doesn't meet Cayuga) instead of Mount Vernon Ave.
- **"Embarcadero" is The Embarcadero** without a spelling note or lower confidence.
- **A misspelled cross street is looked for among the streets that cross the other one,** so "Hayes & Octavai" finds Hayes and Octavia (medium confidence, with a note). In a 4,000-row test, 19 rows that had no match or only a street now match an intersection; nothing else changed.
- **Matcher: Save to Google Sheet.** For a Sheet opened from Google Drive: a new tab with the results (asks before replacing one from an earlier save), or Matcher's columns added to the original tab after checking the tab still lines up with what was loaded.
- **Matcher: fix misspellings in your own columns.** When the matcher read "Mision" as Mission, the Results card offers to fix the spelling in your column too, in every save.
- **Matcher: fixing a row on the map shows street names,** because the lines are now drawn under the basemap's labels and the results fade while you pick. The fix bar says what the row will change to ("Change to CNN 22091000, Cayuga Ave and Mount Vernon Ave").
- **Matcher: the table shows the rest of your columns** after Matcher's own ("Your columns" turns them off).
- Matcher: the column menu opens wider so more sample values show; the avatar is in the top left; Open in Block Party passes intersections too; new description.

## 2026.11.07
- **Matcher: column menus show what's in each column.** Each entry has the column's name and number, what the matcher thinks is in it ("street names 100%"), and a few sample values in smaller type.
- **Matcher: the real header row is found** when a sheet has a title or note above it, instead of naming the columns "column 1, column 2…".
- **Matcher: Open in Joiner and Open in Block Party.** Joiner gets the results as if the GeoJSON had been dropped on it; Block Party opens with the matched blocks selected.
- "One column describes each location" is now "Location info is in one column", to match "Street and cross street are in separate columns".
- Matcher README: the Google setup steps now include what got sign-in working: one app name, no logo, a home page that loads, and nothing submitted for verification.

## 2026.11.06.4
- **Matcher: Open from Google Drive is turned on** for burritojustice.github.io (`matcher/google.json` has the Google Cloud values).
- **Matcher README: the Google setup steps match today's Google Cloud console.** Sign-in settings are now under Google Auth Platform (Branding, Audience, Data Access, Clients); the API key is under APIs & Services › Credentials. Adds the `https://docs.google.com/*` website the key needs for the picker, how to tell the project number from the project ID, and a table of common errors.
- **Assessor blocks** (`assessor_blocks`, 5,413): the city's assessor blocks, made by joining the active lots in DataSF's Parcels – Active and Retired (`acdm-wktn`, 227,969 lots) by `block_num`. Each block has `block_num` ("0587", "2494A") and `parts` (how many lots). They're tighter than census blocks and match how lots are numbered (`mapblklot` starts with the block). 67 blocks whose lots leave gaps too wide to close stay as their separate lots; blocks split by an alley are two shapes. About 3.4 MB.
- **`get_layers.py` can narrow and page a download, and dissolve a set by its own field.** In `sources.json`, `select` and `where` (SoQL) narrow the download, which then comes in pages of 50,000. `dissolveBy` joins the downloaded features by one of their fields. Lots join with their own dissolve: coordinates snapped to about 10 cm, edges split where a neighbor's corner touches them, condos stacked on one footprint counted once, small gaps closed, holes under 2,000 m² dropped, and outlines simplified to 0.4 m. `--file` takes several files joined with commas. The precinct dissolve is unchanged.

## 2026.11.06.3
- **Matcher's icon is now four big puzzle pieces:** three teal and one magenta, filling the whole icon, with see-through gaps so it works on light and dark tab bars. The roads are gone. The phone home-screen icon puts it on white.
- **Browsers pick up icon changes.** The icon links carry a version (`favicon.svg?v=7`), so browsers fetch the new icon instead of showing the one they saved. Bump it whenever the icon changes.

## 2026.11.06.2
- **Matcher has an icon.** Four puzzle pieces fitted together over two crossing streets, with the fourth piece in yellow: blocks fitting into the street grid. `matcher/favicon.svg` for browser tabs, 16 and 32 px PNGs for browsers without SVG icons, and a 180 px `apple-touch-icon.png` for phone home screens.

## 2026.11.06
- **Matcher: Open from Google Drive.** Google's own file picker: pick a Google Sheet (every tab comes in, and the Sheet menu picks the one with the most rows) or a CSV, Excel or GeoJSON file stored in Drive. It asks only for permission to open the files you pick. It needs a one-time Google Cloud setup; the values go in `matcher/google.json`, and the steps are in `matcher/README.md`. `matcher/google-drive.js` is self-contained so Joiner and Block Party can copy it.
- **Matcher: Satellite.** A Map / Satellite switch on the map (Esri World Imagery under the street labels). It remembers your choice.
- **Matcher: remove single blocks and intersections from a polygon.** Click a matched polygon in the table to list its blocks and intersections; click one to see it on the map, Remove to take it out, or Remove all intersections. Fix on the map now adds or removes intersections too, not just blocks.
- **Matcher: Start over** clears everything without reloading the page. After a file loads, the Load card shrinks to one line (the file name, Load another, Start over), and the sidebar scrolls so each new step is in view down to its buttons, Save included.

## 2026.11.05.4
- **Matcher: choose the polygons before matching.** After a GeoJSON loads, the table lists its polygons with their areas. Select them with the checkboxes or by clicking on the map, then **Delete selected** (Bring back undoes it), **Keep as polygons** (saved as they are, with no matching), or **Match these**.
- **Matcher: blocks only, or blocks and intersections.** A choice under "List for each polygon". The command line has the same choice: `match_polygons.py --no-intersections`.
- **Matcher: "Just a polygon".** After matching, Fix on a polygon offers Just a polygon, for shapes that aren't about streets; Change the polygon list goes back to the list. Kept polygons are saved with their own properties, `shape: polygon only`, and no blocks.

## 2026.11.05.3
- **Matcher suggests the columns.** After a file loads, it looks through the first 80 rows of every column for street names, pairs of street names ("Bush and Sutter") and locations it can match, then picks the columns and labels each one ("Corridor · street names 100%", "Where is it · locations 90%"). Headers don't have to say "Street" or "Location". A column you've already picked is left alone.
- **Matcher: clicking a polygon before Match no longer clears the map.**
- **Matcher:** the note when Safari 18 falls back to the older Python is now a quiet console message.
- **`match_blocks.py --suggest`** prints the same column report and suggestion for a CSV. New library functions `column_report()` and `suggest_columns()`; matching itself is unchanged (byte-identical on 4,000 test rows).

## 2026.11.05.2
- **Matcher works on Safari 18.** Pyodide 314 crashes while starting there ("Out of bounds memory access"); Safari 26, Chrome and Firefox are fine. When Python fails to start, Matcher now starts again with Pyodide 0.27 (Python 3.12), which gives the same results; tested identical to the command line. If neither starts, it says to update the browser or try Chrome or Firefox.

## 2026.11.05.1
- **Matcher** (`matcher/`, at https://burritojustice.github.io/sf-blocks/matcher/): a web page that runs `match_blocks.py` and `match_polygons.py` in the browser with Pyodide. Drop in a CSV, Excel workbook or GeoJSON, paste a link or rows, pick the columns, and see the results on a map and in a table, with the rows that need a look first. Fix a row by clicking the right block or intersection, or mark it as no match; for polygons, add or remove blocks. Save as CSV (the command line's columns), GeoJSON or Excel. Files never leave the browser.
- **`match_blocks.py` streams:** `match_rows()` matches one row at a time and yields its results, and the command line writes each row as it's matched instead of reading the whole file first. `manual()` gives the output columns for blocks or intersections picked by hand. Output is byte-identical to before.
- **`match_polygons.py` streams too:** `match_features()` yields each polygon's rows and feature; output is byte-identical.
- **About 4 times faster:** the fuzzy spelling search skips street names too long or short to pass its cutoff, and looks each spelling up once. Same answers: 4,000 test rows go from 21.5 s to 4.9 s with identical output.

## 2026.11.05
- **`match_blocks.py` reads streets from two columns:** `--street Street --cross Cross` for a CSV where the street and cross street are already split out. One cross street is matched as an intersection ("Hayes" / "Octavia"); two ("Sansome" / "Bush and Sutter") as the block between them, and `--cross2` takes the second from its own column. Spelling fixes work as before ("Divisdero" → Divisadero). The free-text `--column` mode is unchanged.

## 2026.11.04.1
- **Businesses stacked by point:** the city puts many addresses on the same point (1601 and 1603 Church St; every suite of an office building; mailbox stores like 548 Market St with 250 addresses). About half of all business addresses shared a point with another, so one dot hid the others. With `"stack": true` in a layer's `group`, groups on the same point become one feature: `n`, `shown`, color and label cover them all (storefronts first, then by street number), `addresses` counts the addresses, and each item in `items` carries its own `address`. Points with one address are unchanged.

## 2026.11.04
- **Businesses from Registered Business Locations** (`g8m3-pdis`), limited to open locations (no location or business end date): the same 127,981 rows as Active Business Locations, plus what that view leaves out:
  - **Industry:** each business's self-reported NAICS code (`naics`, filled for 79%) and its sector (`sector`: Retail, Real estate and rental, Professional services…).
  - **Category** (`cat`): food & drink (by license or NAICS 722), retail (44–45), services (81: hair, nails, repair, laundry…), or everything else. Each address point is colored by its most storefront-like business: food, then retail, services, other. In SF: 8,556 food, 4,700 retail, 5,953 services, 81,704 other.
  - **Mailing city and ZIP** (`mail_place`), when the mailing address isn't the business's own.
- **Landlords by industry:** `business_kinds.json` gains `naics`: every business coded 5311 (lessors of real estate: people and companies registering rentals, 11,821 in SF) gets the kind "property", hidden in Block Party until "Show all registrations".
- `build_tiles.py`: a layer can have a `where` filter for its download, `empty_with`, and fields joined with `+`.

## 2026.11.03.2
- **Business names on each address point:** `name` (the first storefront's business name) and `name_all` (the first of any), so the apps can label addresses on the map without reading the `items` list. `businesses.pmtiles` is 5.5 MB (was 4.6).
- **No personal names as labels:** a business name is used for a label only when it reads as a company (Inc, LLC, Co…) or differs from the owner's name. A sole proprietor's or landlord's own name ("Anne Perkins" for owner "Perkins Anne M") is left off the map; it stays on cards and in exports. In a Mission tile, 1,030 of 1,308 points get a label. A few bare personal names still get through (a stylist's name under a salon's registration, say).
- The placeholder business name "Same As Ownership" is dropped, like "N/A".

## 2026.11.03
- **Map layers** in `data/tiles/`, built by the new `scripts/build_tiles.py` from `data/tiles/sources.json`, and listed in `region.json` as `tiles`:
  - **Street trees** (`street_trees.pmtiles`, 4.8 MB): 138,778 trees with species, genus, trunk diameter, status, planted date, site, caretaker, CNN and address. Current.
  - **Businesses** (`businesses.pmtiles`, 4.6 MB): 100,913 businesses at 69,727 addresses, grouped by address, with business name, owner, mailing address, license, start date, and a food / licensed / other category. Owners that aren't storefronts are labelled from `business_kinds.json`. Current.
  - **Curbs and islands** (`curbs.pmtiles`, 2.7 MB, zooms 13–17): 7,195 lines. 2016.
  - **Building footprints** (`buildings.pmtiles`, 8.3 MB): 177,023 buildings with id, block and lot, height, ground level and peak, in metres. 2016, heights from 2010 LiDAR.
  - Each has a stats file: numbers and dates (min, max, mean, median, std dev, quantile breaks, dates by year) and category counts.
- **"Add or refresh data"** (was "Add or refresh a boundary set"): a Kind choice, Boundary set or Map layer. A new map layer's first run proposes its fields (field report and a draft entry in `sources.json`), and a second run on the branch builds it; big raw downloads are archived as releases. tippecanoe is built once and cached.
- **Contact data:** city-published registries are kept, owner names and mailing addresses included (see CLAUDE.md and ADDING-DATA.md).

## 2026.11.02.2
- **Density breaks:** the census sets' `choropleth` has `breaks` (5,000 · 10,000 · 20,000 · 40,000 · 80,000 · 160,000 people per sq mi). Each class doubles the one before (a log scale), and Joiner and Block Party both use them, so the same block gets the same color in both.
- **The Add action checks its own pull request.** GitHub doesn't run other workflows on a pull request an action opened, so "Check data" never ran on them (it showed as failed with no steps). The action now runs the same checks before it opens the pull request, and the report says they passed.

## 2026.11.02
- **Census blocks 2020** (`census_blocks`, DataSF p2fw-hsrv): 5,986 blocks with population (`pop20`), housing units (`housing20`), land area (`aland20`, m²) and people per square mile (`density`). Block and tract ids have their leading zeros back (`060750101011001`, tract `010101`), so they match other census data by GEOID.
- **Census tracts** now carry `pop20`, `housing20`, `aland20` and `density`, summed from the blocks (both total 873,965 people).
- `get_layers.py` can add fields to a set, set in `sources.json`: `pad` (zero-pad ids), `numbers` (keep counts as numbers), `rollup` (sum another set's fields, like blocks into tracts) and `derive` (one field divided by another, like density). `choropleth` tells the apps which field to color a set by, and how. See ADDING-DATA.md.
- `add_boundary_set.py` keeps up to 12 fields (was 6) and skips shape sizes, label points and load times, so counts like `housing20` aren't left out.

## 2026.10.30
- Added boundary set `community_benefit_district` (Community Benefit Districts): 16 areas named by `community_benefit_district`, from DataSF [c28a-f6gs](https://data.sf.gov/d/c28a-f6gs). Raw copy: `data/uploads/Community_Benefits_Districts_20261030.geojson`.

## 2026.10.28.2
- Added boundary set `historic_districts` (Historic Districts): 199 areas named by `name_1`, from DataSF [63x5-g3m4](https://data.sf.gov/d/63x5-g3m4). Raw copy: `data/uploads/Historic_Districts_20261028.geojson`.

## 2026.10.28
- **[ADDING-DATA.md](ADDING-DATA.md):** what goes where, and how to add or refresh a boundary set three ways (from DataSF in the browser, from an uploaded file, or the command line), what to check, what happens in Joiner and Block Party after merging, and what isn't automated yet.
- **"Add or refresh a boundary set" Action** and `scripts/add_boundary_set.py`: give it a set id and a DataSF dataset (id or page link) or a file in `data/uploads/`. It saves the raw download in `data/uploads/`, picks the field that names each area (or uses the one you give), joins pieces that share a name, adds the set to `sources.json`, builds it, bumps the version, and opens a pull request with the fields, counts and a Joiner link that reads the branch. A refresh that changes nothing does nothing.
- **"Check data" Action** on every pull request: JSON files parse and `get_layers.py --check` passes.

## 2026.10.27.2
- New `scripts/get_layers.py` builds `data/boundaries/` from `sources.json`: a standard-library Python port of Joiner's `get_layers.mjs` (v42), including JoinKit's dissolve for the districts made from precincts. Built from the same input, all 16 sets and `index.json` come out byte-for-byte the same as the Node script's; rebuilding each committed set from itself gives the same file back. Joiner's copy of the script is retired.
- `sources.json`: Who's on First is read from `data/uploads/wof/`. The boundary files and `index.json` are unchanged; the next rebuild drops the Cultural Districts aliases still inside `index.json` (they're in `data/aliases.json`).

## 2026.10.27
sf-blocks becomes the San Francisco data repo for Joiner and Block Party, not just the street blocks. Nothing existing moved or changed; everything here is added.

- `data/boundaries/`: all 16 of Joiner's boundary sets (was 5), with Joiner's manifest `index.json` and its build config as `sources.json`. Adds supervisor districts, ZIPs, census tracts, Cultural Districts, Bay Area counties and ZIPs, election precincts, and US House, State Senate, Assembly and BART districts.
- `data/aliases.json`: other names for areas, in one place. Block Party's neighborhood aliases and Joiner's Cultural District aliases.
- `data/layers/` and `scripts/build_layers.py`: Block Party's map layers (schools, stations, health care, Muni, bike, Slow Streets, city lands) and the script that builds them, now reading raw downloads from `data/uploads/` (Block Party's top-level `layers/`). Rebuilt files are byte-identical to Block Party's.
- `data/Land_Use_with_Active_Parcel_Information.pmtiles`, from Block Party.
- `data/uploads/`: the raw downloads, the Cultural Districts export (2026-10-25), and Who's On First's SF data from Joiner.
- `reference/`: SF Planning's neighborhood group list and `scripts/build_neighborhood_groups.py` from Block Party (now reading `data/aliases.json` and writing `reference/neighborhood-groups/neighborhood_groups.json`), and the Cultural Districts contacts template from Joiner.
- `region.json`: name, home view, bbox, basemap keys and paths, for apps opening this region.
- `.nojekyll`, so GitHub Pages serves every file as is.

## 2026.10.23
- `build_data.py --areas` tags every segment with the neighborhoods it falls in from each boundary set in `data/boundaries/`: `hood_analysis` (Analysis Neighborhoods), `hood_sffind` (SF Find), `hood_planning` (Planning Neighborhood Groups), `hood_realtor` (Realtor), `hood_wof` (Who's on First). Each is checked at 25%, 50%, and 75% along the block; a block on a boundary gets both names, most-covered first, joined with "; ". Boundary files are copied from civic-joy-fund/joiner; a missing one is skipped. About 16,000 of 16,400 active blocks agree with the streets file's own `analysis_neighborhood`; the rest are boundary streets the city assigned to the other side.

## 2026.10.22
- New `scripts/match_polygons.py`: lists the blocks and intersections inside each polygon of a GeoJSON file. Street strips (narrow, or long and up to 60 m wide) list the blocks running along them and leave out cross streets; wider areas list blocks fully or partly inside. Strips with nothing inside retry 10 m around the outline (medians between divided roadways), and polygons off the street grid get the nearest block within 40 m. Writes a CSV (one row per polygon and CNN) and a GeoJSON copy of the polygons with `block_cnns`, `partial_cnns`, `intersection_cnns`, and `nearest_cnn`.

## 2026.10.11
- `build_data.py` downloads `data/sf_streets.csv` and `data/sf_intersections.csv` from DataSF's API when they're missing; `--download` refreshes them. The dataset names, ids, and pages are listed at the top of the script. Column names are read case-insensitively, so a manual Export from the dataset page works too. Output is unchanged for the same data, except dates.
- Dates are stored as YYYY-MM-DD (`date_dropped`, `data_as_of`), whichever way the CSV wrote them. The API writes `2013-11-07T00:00:00.000` and the site's Export writes `11/07/2013`, which would otherwise show up as-is on Block Party's "Retired" pill.

## 2026.10.08
- `build_data.py --slopes`: adds `slope_avg` and `slope_max` (percent × 10, -1 if unknown) to every segment in `streets.json`, from AWS Terrarium elevation tiles at zoom 15 sampled at five points along the block, the same way Block Party's profile chart does. Downloads about 250 tiles once into `.tile-cache/` (git-ignored). Without the flag, the output is unchanged.

## 2026.10.06
First version as its own repo, split out of civic-joy-fund/block-party.

- `streets.json`: segments and intersections from DataSF Streets – Active and Retired and List of Intersections only (data as of the exports in `data/`).
- `match_blocks.py`:
  - Between-cross-streets, block number, address, intersection, and street-only matching, with confidence and notes.
  - Cross streets checked against every street meeting at an intersection, not just the one named on each segment.
  - Streets with gaps in the city data match by position along the street.
  - Intersection points within 15 m of each other are treated as one.
  - Directional names ("South Van Ness", "West Portal") and exact names starting with common words ("Front St") resolve.
  - Intersections return the intersection CNN and a POINT, with touching blocks in `nearby_cnns`.
