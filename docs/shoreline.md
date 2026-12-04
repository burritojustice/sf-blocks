# Historic shoreline and water

How the 1850s shoreline layers are made: where the lines come from, what we change, how the water areas are built, and how we check the alignment. The build is `scripts/build_layers.py` (`build_shoreline`, `shoreline_water`, `build_chart_1853`).

## Layers

| Layer | File | What it is |
| --- | --- | --- |
| Shoreline 1850–1857 | `data/layers/shoreline.geojson` | The surveyed lines, one feature per line, with `survey` (1850–52, 1853, 1857), `register`, `sheet`, `kind` and `class` |
| Water in the 1850s | `data/layers/shoreline_water.geojson` | One water area per survey, built from those lines. Apps fill it in the basemap's water color (`draw: water`), so land that was water then shows as water |
| Names on the 1853 chart | `data/layers/chart_1853.geojson` | Points for the wharves, points and rocks named on the Coast Survey's 1853 chart, with `name`, `as_printed` and `kind` |

## Sources

**NOAA shoreline surveys (T-sheets).** The lines are the U.S. Coast Survey's topographic sheets, digitized by NOAA ([shoreline.noaa.gov/t-sheets](https://shoreline.noaa.gov/t-sheets.html)) and exported through Selecter, one GeoJSON per survey in `data/uploads/shoreline/`. These downloads stay as published.

| Survey | Register | NOAA record | Sheets | Covers |
| --- | --- | --- | --- | --- |
| 1850–52 | CA37A02 | [InPort 62009](https://www.fisheries.noaa.gov/inport/item/62009) | seven: T-00352 (the bay shore), T-00314, T-00321, T-00334-1, T-00334-2, T-00361, T-00382 | the whole city shore and Marin |
| 1853 | CA37B07 | [InPort 62017](https://www.fisheries.noaa.gov/inport/item/62017) | one, T-00398 | the northeast waterfront, North Beach to Mission Creek |
| 1857 | CA37B08 | [InPort 62018](https://www.fisheries.noaa.gov/inport/item/62018) | one, T-00687 | North Beach and the Presidio to Islais Creek |
| 1857 | CA37B05 | [InPort 62015](https://www.fisheries.noaa.gov/inport/item/62015) ("Revisionary Survey of the Harbor of San Francisco") | one, T-00663 | the north and ocean shore from Lands End to Fort Mason, the Crissy Field lagoon, and Marin across the strait |

CA37B05 came straight from NOAA (`https://nsde.ngs.noaa.gov/downloads/CA37B05.zip`, kept as published in `data/uploads/shoreline/noaa/`) and was converted to GeoJSON with every field as it is, not through Selecter. It's drawn with the 1857 survey but left out of the water areas (`WATER_SKIP`): it doesn't reach the 1857 waterfront's box, so it would only add its rocks as specks of water.

**What NOAA's records say** about how the lines were made (the same for all three):
- They are a vector conversion of the Coast Survey's shoreline manuscripts (the T-sheets). Contractors traced georeferenced scans in ArcScan and edge-matched the sheets of each project, under NOAA's Environmental Data Rescue Program. The tracing is dated 2004 (July, August and September for the three).
- Each survey is a planetable survey: 1850–1852 for CA37A02, 1853 and 1857 for the others.
- Coordinates are NAD83. NOAA says the overall horizontal accuracy "has not been determined"; the records point to project reports and a 1991 *Journal of Coastal Research* article on shoreline error.
- Each set is clipped to its project's neatline, open lines were snapped together, and a "Shoreline/Alongshore Feature Boundary" line was added to close double-lined features such as wharves. The rectangle around each set is for data management, and doesn't mean the whole rectangle was surveyed.
- Attributes use NGS's C-COAST scheme (described in [InPort 60809](https://www.fisheries.noaa.gov/inport/item/60809)). Downloads are at [ngs.noaa.gov/NSDE](https://www.ngs.noaa.gov/NSDE/).
- The CA37A02 record's title calls it Santa Catalina Island, but its extent and data are San Francisco: a slip in the record.

So the lines carry two kinds of error: the 1850s surveyors' own, and how each scan was placed when it was traced in 2004. The 60 m error in T-00352 is the second kind.

Every feature is kept except the sheets' own bounding boxes ("User Added Line" with class Cartographic). That includes wharves, marsh edges, piers and creeks.

**The Coast Survey's printed charts** at 1:10,000, in the [David Rumsey Map Collection](https://www.davidrumsey.com/). These are the published maps compiled from the T-sheets, with the streets, buildings and place names the T-sheets leave out:

- 1853: *City of San Francisco and its Vicinity*, [RUMSEY~8~1~2210~180022](https://www.davidrumsey.com/luna/servlet/detail/RUMSEY~8~1~2210~180022). Rumsey's note says the survey was finished in April 1852, and the city plan came from Eddy's official map. Its IIIF image (6,880 × 9,914 px) is at `https://www.davidrumsey.com/luna/servlet/iiif/RUMSEY~8~1~2210~180022`. A colored copy is on [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:1853_U.S.C.S._Map_of_San_Francisco,_California_%5E_Vicinity_-_Geographicus_-_SanFrancisco3-uscs-1853.jpg).
- 1857: *City of San Francisco and its Vicinity*, first edition, [RUMSEY~8~1~239938~5512085](https://davidrumsey.com/luna/servlet/detail/RUMSEY~8~1~239938~5512085).
- There is no separate 1850 chart. The 1850–52 work went into several issues of the chart as the city grew, which is why the same survey shows different coastlines.

Rumsey's images are © Cartography Associates, shared under a Creative Commons non-commercial license. Credit "David Rumsey Map Collection" wherever they show.

## What we change

### Moving a sheet that was digitized out of place

The 1850–52 bay sheet, **T-00352** (North Beach to Hunters Point), sat about 60 m south of where the 1853 and 1857 surveys put the same piers, the beach south of them and Rincon Point. Every other sheet lined up. It's a digitizing error, not a survey one, so the build moves the whole sheet:

- `SHORE_SHIFT` in `build_layers.py` holds meters east and north for each sheet: T-00352 moves **6 m east and 60 m north**.
- Within 400 m (`SHIFT_EASE_M`) of where the moved sheet meets an unmoved one (at North Beach, against T-00314), the move eases to nothing, so the shore stays joined. That short stretch is a small bend, not a straight move.

**How it was measured:** we tried shifts on a grid and kept the one that puts the most 1850–52 points within 6 m of another survey's line.
- Against 1853, Rincon Point gave 6 m east and 64 m north, with 88% of points matching (19% before the move). The piers gave 59 m north.
- Against 1857, Potrero and Islais gave about 60 m north.

**T-00663 (1857, CA37B05) needs no move.** Matched the same way, its mean high water line sits within a few meters of the other surveys wherever they share a shore (median shift to them, east and north):
- the 1850–52 sheets: Lands End and Point Lobos +3, −5 m; Baker Beach to Fort Point +1, −4 m; Crissy Field to Fort Mason +1, +2 m;
- T-00687 (1857), Crissy Field to Fort Mason: +2, +3 m;
- today's shore (the county outline, simplified to about 20 m) on the rocky stretches: Lands End 0, +2 m; Baker Beach to Fort Point +1, −2 m. (At Crissy Field today's shore is 32 m north: the fill.)

**Checked against the streets:** the 1853 printed chart, fitted to today's street intersections (below), puts its wharves and its Rincon Point shore within about 5–15 m of both the 1853 line and the moved 1850–52 line.

### Bending a sheet onto the 1853 chart

**What is aligned to what:** today's street intersections fix the 1853 chart (below), and each digitized sheet is then tied to the chart directly, never one sheet to another. That way one sheet's error never carries into the next.

The 60 m move fixed T-00352 along the bay front, but not inland: on the same sheet, the Mission Creek marsh and North Beach still sat 25–60 m north of the chart. So after the move, the build bends the sheet:

- **Tie points** are in `data/georef/shoreline_ties.csv`: a spot on the moved 1850–52 line (`lon`, `lat`) and the same feature on the chart (`to_lon`, `to_lat`), with a note and `how` (`across`: dragged straight across the line; `free`: matched to a feature; empty for ties made before the picker had the choice). John picked them in the tie picker, an artifact page that shows the chart under NOAA's lines: 222 so far, 208 on T-00352, 13 on the 1853 sheet T-00398 and one on T-00314 (Fort Mason, as far west as the 1853 chart goes). Ties picked on a bent line are stored as the matching point on the line it was bent from, since the two match vertex for vertex. A few T-00352 ties sit on joining lines, which have no sheet of their own; they count for T-00352.
- **The bend** (`bend_sheets()`) fits a thin-plate spline to a sheet's ties, if it has at least 10 (`BEND_MIN_TIES`), and moves every point of the sheet by it.
  - `BEND_SMOOTH` lets it miss a tie that disagrees with its neighbors, rather than kink.
  - Farther than 300 m from every tie (`BEND_REACH_M`), it holds the value it has at that distance instead of extrapolating. That covers Islais Creek and Hunters Point, south of Pt. San Quentin, which the 1853 chart doesn't reach; they wait for the 1857 chart.
  - Within 150 m of a seam with an unbent sheet (`BEND_EASE_M`), it eases to nothing.
- **How well it fits:** the bent 1850–52 line passes within 2.9 m of its ties (median), 21 m at most. Holding each tie out in turn and predicting it from the others gives 4.7 m (median). The ties that disagree most with their neighbors are on the south edge of Mission Creek, where the marsh and water lines are smooth and close together and good ties are hard to find, and Van Ness, at the edge of the ties beside the seam.
- **Before the bend,** the ties were 30 m off (median): mostly south, and about 20 m west along the waterfront.

**The 1853 sheet, T-00398,** is bent the same way, straight from NOAA's line (no move first). Its 13 ties were 47 m off before the bend, nearly all of it the same 48 m east: NOAA's tracing of this sheet sits that far east of the chart, a digitizing offset like T-00352's. The bent line passes within 0.2 m of its ties; held out in turn, they're predicted to within 2.7 m (median).

T-00314 (the north shore, Fort Mason west) has a single tie, so it isn't bent yet.

### Closing the lines into water areas

A water area is the shore closed into a ring, with the land left out:

- **1850–52** reaches all the way round, so its shore is closed offshore along a frame (`WATER_FRAME`) that runs well out into the bay and the ocean. Its piers are spliced in the same way as below (`_splice_piers()`), so they show as land.
- **1853 and 1857** cover only part of the waterfront, so `_partial_water()` closes each one with a box to the north and east (`PART_NE`):
  - It chains the lines end to end, bridging gaps of up to 150 m (`PART_BRIDGE_M`).
  - Piers and wharves are spliced in, so they show as land (`_splice_piers()`): pieces that meet end to end within 2 m (`PIER_JOIN_M`) are joined first, since a pier is often drawn as side, end and side, and a pier whose two ends come within 25 m of the shore (`PART_SPLICE_M`) replaces the stretch between them, unless it runs along the shore or the ring would cross itself.
  - Loops of up to 8 points where the shore crosses itself are cut out first (`_untangle`): a tight jog the bend and rounding can fold over (one, at the foot of Market Street on the bent 1853 line).
  - The ring is checked so it never crosses itself (`_crossings`).
  - Closed loops out in the water become holes (islands, piers standing on their own); loops on land become ponds.
- Every ring is wound the GeoJSON way (`_wind()`): outer rings counterclockwise, holes clockwise. MapLibre fills a hole that winds the same way as its outer ring, which drew 7 of the 1857 piers and one 1853 pier as water.
  - A few short stubs that touch nothing stay as lines.
- The only real gap is at Mission Creek on the 1853 sheet, about 100 m, where the sheet is cut off.

### Marsh areas (Mission Bay so far)

NOAA's 1850–52 tracing follows the upland edge of Mission Bay and Mission Creek, so its water area takes in the marsh. The 1853 tracing follows the edge of the open water instead. Between Steamboat Point and Pt. San Quentin (where the 1853 chart puts them), the space between the two shores is marsh. Crissy Field and the marsh south and east of Bernal Heights (Islais Creek, Du Vrees Creek) work the same way, with an earlier survey's marsh under a later survey's water; they'll join once they have outlines and a later survey.

- **`MARSH_AREAS`** lists each area: a convex outline, the survey whose water is marsh there, and the later survey whose water is drawn over it. Mission Bay's outline (`MISSION_BAY`) runs straight from Steamboat Point to Pt. San Quentin on its east side.
- **`shoreline_marsh.geojson`** (`marsh_areas()`) holds, for each area, the earlier survey's water inside the outline (`kind` marsh) and the later survey's (`kind` water), clipped with `_clip()` (Sutherland–Hodgman), plus each survey's water with every area it's in cut out (`kind` outside, `_outside()`: the area outside an outline as slices, one per side). Apps draw the water outside, the marsh, then the later water over the marsh, side by side instead of stacked, so they stay see-through over satellite. The layer's `draw` is `marsh`.
- **Shoreline lines inside an area get a role** (`tag_marsh_lines()`): `marsh: edge` for the earlier survey's shore (the marsh's upland edge), `marsh: water` for the later survey's (the open water's edge), with `marsh_area` and `marsh_with` (the two surveys, `|`-joined). Apps color them by role, the same in every area: green for a marsh edge, blue for a water's edge (the index's `roles`). They show both surveys there together, while showing one survey at a time elsewhere. Mission Bay's lines also keep `mission_bay: true` for older Block Party versions.
- **Survey colors stay off blue and green,** which belong to the roles: 1850–52 violet, 1853 orange, 1857 dark red.
- None of NOAA's tracings has marsh edges inside Mission Bay. The 1850–52 tracing's marsh edges are near Fort Mason; the 1857 tracing's are around Potrero Point and Islais Creek.

## The 1853 chart: georeference and names

`data/georef/uscs-1853/` holds:

- `control_points.csv`: 149 street intersections, each with its pixel on Rumsey's scan (`px_x`, `px_y`, full size) and its place today (`lon`, `lat`, from `data/streets.json`).
- `names.csv`: the names read off the chart (`name`, `as_printed`, `kind`, pixel position, `note`). The build places them with an affine fit to the control points.
- `annotation.json`: the same control points as an [Allmaps](https://allmaps.org) georeference annotation, pointing at Rumsey's IIIF image.

**How the control points were found** (scratch scripts, not committed):

1. Start from the georeference Allmaps already had for this scan: four points, at annotations.allmaps.org.
2. For each of about 1,000 intersections in the 1853 city, draw today's streets around it (centerlines from `streets.json`, widened to their real widths: 21 m downtown, 25 m south of Market, 36.6 m for Market) into the scan's pixels.
3. Slide that drawing to where it best matches the chart's street edges, and keep the shift.
4. Fit an affine transformation with RANSAC, then keep the intersections within 10 px. That leaves 146, with **3.3 m RMS**.
5. The 146 all lie north of Townsend. Three more were added by hand from the Mission: 16th Street at Guerrero, Mission and Folsom. Before they were added, the fit was 15–20 m off there.

A second- or third-order fit isn't any better: the chart's city plan lines up with today's streets to about 3 m without any bending.

**Tiles:** Allmaps can warp the scan into map tiles straight from Rumsey's IIIF server, so nothing has to be hosted here:

```
https://allmaps.xyz/{z}/{x}/{y}.png?url=https://burritojustice.github.io/sf-blocks/data/georef/uscs-1853/annotation.json
```

That works as a raster source in MapLibre. Apps can use it as an overlay, credited "David Rumsey Map Collection".

## The 1857 chart: georeference

`data/georef/uscs-1857/` holds `control_points.csv` (338 points) and `annotation.json` (Allmaps), laid out like the 1853 ones. The chart is David Rumsey's scan [RUMSEY~8~1~239938~5512085](https://www.davidrumsey.com/luna/servlet/detail/RUMSEY~8~1~239938~5512085), 11297 × 7822 px at about 0.9 m a pixel, printed with north to the right.

**How the control points were found** (the same steps as 1853; the scripts are in `tools/georef/`, which need numpy and Pillow, unlike the build):

1. Start from the georeference Allmaps already had: 3 points, made in 2022 (`annotations.allmaps.org/images/33bfac893e1eb729`).
2. `match_streets.py`: for each of about 2,900 intersections with 3 or more legs inside the chart, draw today's streets around it into the scan's pixels at their real widths, slide the drawing up to 45 px, and keep the shift that best matches the chart's white street corridors.
3. `fit_affine.py`: an affine fit with RANSAC, keeping matches within 10 px; then a second pass from that fit, searching 15 px, keeping matches within 8 px with a score of 0.2 or more. That leaves 337 intersections, **3.7 m RMS**, 7.1 m at most, but nearly all of them downtown (Chinatown, the Financial District, North Beach, the edge of Nob Hill): 2,417 of the 2,855 intersections tried matched weakly, and South of Market, the Mission, Potrero Hill and the western neighborhoods have almost none in the fit.
4. Mission Dolores (the adobe church, which hasn't moved) was added by eye, as a check on the south: the fit put it within 3 m before it was added.

South of Townsend the chart draws streets as dashed survey lines through plowed fields instead of white corridors, and today's freeways sit where there were none, so the matcher finds little there; matching street edges against the dashed lines didn't help either. **The chart isn't one affine.** South of Market, 66 matches agree among themselves (3.6 m) but not with the downtown fit, and 20 of South of Market's best matches stopped at the edge of the second pass's 15 px search. The two fits put places 9.5–10 m apart across South of Market; out at Mission Dolores and Potrero Point, where neither has points, they're 28 and 50 m apart. The 1853 chart shows the same thing: its 11 points south of Market miss a fit to its 138 points north of Market by 10.2 m on average. Two charts agreeing suggests the offset is in the Coast Survey's drawing (or in how today's streets sit against it), not in the matching. Second- and third-order fits of the downtown points gain under 0.7 m only because those points cover so little ground. It needs more control points south of Market and in the south, and then a fit that can bend (second order, or a thin-plate spline like the shoreline's). There are no control points out at Potrero Point and Islais Creek, where the fit is stretched furthest: check it against the shore there before trusting it to a few meters.

The georeference Allmaps had masks the chart to the land. This one uses the chart's neat line (the ruled border), so the water and the shoreline stay in.

**Tiles:** `https://allmaps.xyz/{z}/{x}/{y}.png?url=https://burritojustice.github.io/sf-blocks/data/georef/uscs-1857/annotation.json`

## Using intersections to check alignment

Street intersections are the best way to check these layers, because the city grid laid out in the late 1840s is mostly still there:

- **The printed charts** show the streets, so they can be fitted to today's intersections, as with the 1853 chart above. Once fitted, a chart shows directly where each digitized shoreline should be.
- **The T-sheet scans** (NOAA's images of the original sheets, not the digitized lines) show some streets and buildings too. Digitizing a few corners from each sheet would measure each sheet's own error, and that is what a rubber-sheet correction needs.
- Do the 1850 and 1857 charts the same way: read their IIIF images, fit them to intersections, and compare. The steps are in the issue.

## Keeping sources independent

Every layer here is lined up through some other layer, so it's easy to go in a circle and end up with layers that agree with each other only because each was fitted to the other. The rule: **a point can steer a fit only if its real-world position came from something other than one of our chart fits.** Everything else can be used to check a fit, but never as a control point.

| Source | Real-world position from | Independent of the chart fits? |
| --- | --- | --- |
| Today's street corners | `streets.json` | Yes, where the street hasn't moved since the 1850s |
| Today's hilltops (`data/georef/hilltops.csv`) | USGS elevation (Terrarium z15) | Yes; good to about 10–20 m, and some summits were graded |
| NOAA's T-sheet lines as published by NOAA | NOAA's georeference of each sheet | Yes; T-00352 was 60 m off, so each sheet can carry its own error |
| `SHORE_SHIFT` | Sheet against sheet | Yes |
| The 1850–52 and 1853 shorelines after `bend_sheets()` | Ties to the 1853 chart | **No**: they carry the 1853 chart's fit |
| 1853 points carried onto the 1857 chart | Both chart fits | **No** |

- **Don't tie one chart to a line that was bent onto another chart.** For the 1857 chart, tie to the unbent 1857 T-sheet line, not the bent 1853 one.
- **A thin-plate spline passes through every point it's given,** so its error at those points says nothing. Measure it on points held out of the fit, by source and by area.
- **Three independent sources can split up the error.** Streets vs T-sheet, streets vs hilltops, and hilltops vs T-sheet, measured in the same area, show how much error belongs to each.
- **Anchoring:** placing a point by dragging it from where the fit put it pulls the placement toward the fit. Where you can, place it by looking at the chart first.

## T-sheets and charts: which way to bend

The printed charts (1853, 1857) were compiled at a smaller scale from the T-sheets and the city surveys, so their shorelines are copies of the sheets' shorelines, engraved again. The two kinds of source are good at different things:

- **A T-sheet's shape** is the field survey itself, so it's the best record of the shore's detail. **Its position** comes from NOAA's georeference and can be off by tens of meters for the whole sheet.
- **A chart's position** can be tied to today's streets, to about 3 m downtown. **Its shape** has been redrawn, and away from the streets it's only as good as the fit.

So neither should be bent onto the other. Each goes to the ground:

1. **Charts:** fit to today's streets, hilltops and other features whose position doesn't depend on another chart.
2. **T-sheets:** keep the sheet's shape and give it only a stiff correction: a shift, or a shift with a small rotation and scale. Solve that correction from ties to independent features (hilltops, any streets or buildings on the sheet), and from the chart only where the chart is itself well tied to the streets.
3. **Compare** the corrected sheet with the chart everywhere else. What's left is the chart's engraving error plus the fit's error, and that's the number to publish, not something to bend away.

The earlier bends of the 1850–52 and 1853 sheets onto the 1853 chart work the other way, sheet to chart, with a flexible bend. They should be redone as stiff corrections once the charts are fitted this way.
