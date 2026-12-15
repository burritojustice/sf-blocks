# SF Curbs

https://burritojustice.github.io/sf-blocks/curbs/

A map for checking SFMTA's Digital Curb data. As you move the map, it loads the curb zones in view from SFMTA's Digital Curb API, through our [CORS gateway](../gateway/), and colors each one by its main rule. Hover a curb for its rules, or a street for what's along each side. It also shows the curb by area (spaces, curb length and footprint per home, per person or by share of land), intersections with AB 413 daylighting, and what changed between weekly pulls (#108). What we've learned about the data, and its problems, is in [DATA-NOTES.md](DATA-NOTES.md).

## What a zone is

SFMTA's Digital Curb follows the open [Curb Data Specification](https://github.com/openmobilityfoundation/curb-data-specification) (CDS 1.1). Its unit is the **curb zone**: a stretch of curb, on one side of a street, where the same set of rules applies from end to end. The rules can still change by time of day, but they're the same everywhere along the zone. A new zone starts wherever any rule changes: at a driveway, a red tip, a bus stop, the end of a meter run.

Each zone has:

- a line along the curb itself (`geometry`). The page draws SFMTA's lines as they are; it doesn't place them. They run about 5.7 m (median) from our street centerlines, so the two sides stay apart.
- the rules that apply there (`curb_policy_ids`), each fetched on its own from `/policies/{id}`.
- the street and cross streets it's between (`street_name`, `cross_street_start_name`, `cross_street_end_name`).
- its length (`length`), in meters. It matches the zone's own line within 10% for about 80% of zones, but the rest are off, some by kilometers, so the page measures the line instead.
- SFMTA's count of spaces (`num_spaces`). It looks length-based, about one per 5.75 m, and is often 0 on short zones.

A zone isn't a block side or a parking space. One side of a block usually has several zones (9 to 12 on the side of Church St we tested), and a parking zone can hold several cars. Zones run from about 1 m to over 100 m long, with a median of about 4 m, because every driveway is its own zone. Citywide there are about 366,000 zones covering about 2,700 km of curb.

## The kinds of curb

**A zone's week:** hovering a curb shows what applies from now on, today first and the next three days; its pinned card shows the whole week as a table (days across, time bands down; meter rates, time limits with the permit areas exempt, loading, street cleaning 🧹, no parking). The highest priority wins at each time; two different rules at the same priority are marked `*`. The rules as SFMTA lists them are folded below.

Each zone is colored by its main rule **on a weekday at noon**. When a zone has several rules, the first kind in this list wins:

| Kind | From the rules |
|---|---|
| Driveway | No parking all day, purpose "driveway" |
| Red: no parking | No parking or no stopping all day |
| Crosswalk | No parking all day, purpose "crosswalk" |
| Bus zone | Loading for transit vehicles |
| Yellow: loading | Loading for commercial vehicles or trucks |
| White: passengers | Loading for passengers |
| Blue: accessible | Parking or loading for disabled or accessible use |
| Metered | Parking with a rate on a weekday at noon |
| Time limit / permit | Parking with a maximum stay or for a residential permit area |
| Motorcycle | Parking for motorcycles |
| Bikeshare | Parking for bikeshare (Bay Wheels stations in the street) |
| Parking, no limit | Parking with no rate, limit or permit |
| Rules not loaded | None of the zone's rules has arrived yet |

A part-time no-parking rule with no user classes is read as **street sweeping**: it doesn't change the color, and the zone's popup says "Street sweeping too".

Every driveway in the city has the same rule (no parking, all day, purpose "driveway"), so the data can't tell a driveway a household can park across from one that's signed "No parking, driveway". So the page uses its surroundings: **when everything else on that side of the block is red** (red or crosswalk, with at least some red), its driveways are taken as not parking, and their spaces aren't counted. That covers the west side of Tiffany Ave and alleys like Comerford St; citywide it's about 1,575 of the 19,865 block sides with driveways. The street hover says "driveways not counted" on those sides.

SFMTA's data has no colors; the page picks them, following the city's curb paint where there is one (red, yellow, white, blue).

A zone's popup, and each side in the street hover, names the **residential permit (RPP) areas** its rules name ("residential permit z" is area Z). Three **RPP** buttons: **Areas** draws the whole permit areas (streets filled in, from sf-blocks' `rpp_areas`) in SFMTA's colors below zoom 13; **Blocks** draws them block by block (`rpp_blocks`) from zoom 13 to 16; **Letters** letters each block with its area, in the color SFMTA's RPP map uses (from sf-blocks' `data/layers/rpp_labels.geojson`, built from DataSF's RPP parcels), from zoom 13. **Circles** puts letters in circles of their area's color. With Blocks off (the default): one letter per area below 13, one circle per area from 13 to 15 (at the middle of its biggest piece), then a circle per block. With Blocks on, circles start at 17. Off, the letters stay plain.

## Zones and spaces: what's counted

**Zones** are SFMTA's: one per stretch of curb with the same rules, counted as SFMTA publishes them. A street's zone count mostly says how broken up its curb is (every driveway is a zone), not how much parking it has.

**Parking spaces** are our estimate, because SFMTA's own count (`num_spaces`) is made for each zone on its own and rounded down. Curbs are cut into short pieces between driveways, so on a block like 33rd Ave in the Outer Sunset (3 to 4 m driveways with 4 to 5 m of curb between them) SFMTA counts most pieces as 0 spaces, though a car parks in each gap. So, on each side of a street:

1. Each zone is matched to a street (CNN) and a side, and placed along the street.
2. Zones of the same parking kind that touch (within 1.5 m) are joined into one stretch.
3. A stretch of **3.8 m or more holds one car**, and one more per **6.1 m** (about 20 ft) after that: floor((length + 1) / 6.1), at least 1. (3.8 m rather than 4, since SFMTA's whole-meter pieces measure a hair under 4 m on the map.)
4. **Metered** stretches keep SFMTA's count instead, which is one per meter.
5. The stretch's spaces are shared back to its zones by length, so a zone half in the map view counts half.

Parking kinds: metered, time limit or permit, unrestricted, motorcycle, accessible. Loading, bus, red and crosswalk zones have no spaces ("–").

**Driveways** ("11 driveways" in the street hover; the legend's Spaces for Driveway) are counted from the driveway zones: on each side, touching driveway pieces are joined, and each joined stretch is one driveway, or more for a wide one (one per 4.5 m, rounded: a 9 m pair of neighbors' driveways counts as two). In San Francisco a household can park across its own driveway, so each driveway is one more car for that house; they're listed apart and not added to the parking spaces. SFMTA's own space count on driveways is 0 for 80% of them, so it isn't used. On a side of a block where everything else is red (or crosswalk), driveways count 0: the west side of Tiffany Ave, alleys like Comerford St.

Zones not matched to a street (about 2%) keep SFMTA's count. The street hover says "about" for that reason: it's an estimate from lengths, not a count of painted or signed spaces.

## The legend

The legend counts the curb zones **in the map view**. Each zone is clipped at the edges of the map and only the part inside counts. Curb with no zone isn't counted.

- **Spaces:** our estimate of parking spaces in view (see [Zones and spaces](#zones-and-spaces-whats-counted)); "–" for kinds that aren't parking. For Driveway it's the number of driveways in view, which the total row leaves out.
- **Length:** meters of curb in view.
- **Share:** that kind's part of all the zone length in view.

It sorts by length, longest first. Click a header to sort by that column, and again to flip it. The boxes turn kinds on and off; All and None turn them all on or off. Clicking a kind's **name** works like Block Party's map key: the first click shows only that kind, the same one again shows all but it, and clicking another toggles that one.

## By area

**By areas** (next to **By streets** at the top of the legend, with the area menu beside it; units move to the Spaces · Length · Footprint row and **CSV** to the status line) turns the legend into the curb census for a set of areas, from sf-blocks' `data/curbs/census/<set>.csv` and `city.json` (built weekly by **Curb facts**; see `data/curbs/README.md`).

- **Areas:** analysis neighborhoods (the city's 41, the default), supervisor districts, census tracts, ZIP codes, RPP areas, Planning neighborhoods and SF Find neighborhoods. Boundaries from `data/boundaries/<set>.geojson`.
- **Spaces · Length · Footprint:** parking spaces (free, permit, paid and accessible or motorcycle; not driveways), the curb they take, or the ground they take: curb length × 8 ft, the standard stall width in SF Planning Code section 155.
- **Per home · Per person · % land · Total:** homes and people from the 2020 census blocks; land from their `aland20`, water left out. **Total** shows the plain counts.
- **Kind** (the menu after Mix | Bars): All parking, or one kind (Free, Permit, Paid, Accessible/motorcycle, Driveways, No parking). One kind shows its own figures as bars in its curb color, and the map uses a ramp from white to that color. No parking has no spaces, so it counts length.
- **Bars:** every area on one scale, split by free, permit and paid, with the city's median (solid) and mean (dashed) drawn down the column; the header gives median, mean, min and max with the areas' names. **Mix** shows each area's split at full width. Areas with fewer than 500 homes (100 for tracts) go last and gray for per-home and per-person figures, and stay out of the scale and the city's spread. Parks, the Presidio and the islands don't count their homes or people at all, in every area set (Golden Gate, Lincoln and McLaren Parks, Candlestick Point SRA, the Presidio, Treasure and Yerba Buena Islands, and census tracts 601, 9802, 9803, 9804.01 and 9809) (`NO_RESIDENTS`): no per-home or per-person figures, sentence or homes line on their cards; their land still counts.
- **Map:** areas colored by the same figure in five steps (quintiles of the counted areas): orange for all parking, the kind's color for one kind, grays for RPP areas. The RPP buttons turn off (and come back as they were) while areas show.
- **Card** (hover, or tap and pin; a pinned card sits bottom right with its own Per home / Per person / % land / Total buttons; the link keeps it as `?area=<set>:<name>`): leads with the figure picked above the list (per home, per person, % land or total, for the kind picked): a sentence against the city's average (or, for totals, its rank and share of the city), the figure in large type with where it falls among the areas (rank, city, median, mean), the other three figures in a line, then bars by kind (Spaces · Length · Footprint).
- **Zoom:** crossing zoom 15 says so in the bar at the top ("Switching from Bernal Heights to painted curbs at zoom 15"); area colors, hover and cards stop at zoom 15, where one area fills the view; street hover and the street-side lines take over from there.
- **Sentences:** always against the city's average per home. An opening line about spaces per home ("about 1.8 times the city's average parking spaces per home (0.88, against 0.49 for the city)", "fewer … than the city average", "close to the city average"), then "Per home, it has … than average, but …" for the kinds that differ, then "It has almost no …" and "Its … is about average." Ratios to the city per home: 2.5× and up "a lot more", 1.4× "more", 1.15× "somewhat more", within about 13% "about average", then "somewhat less", "less", "a lot less" (driveways: "far fewer"), and 8% or under "almost no". Parking is a mass noun (less); driveways are counted (fewer). Names come from `data/names.json`: "The" (capitalized) or none, and a short spoken form ("Castro/Upper Market" → "The Castro"; "Bayview" → "The Bayview", but "Bayview Hunters Point" and "Hunters Point" as written).
- **CSV:** the table with spaces, lengths, parking area, homes, people, land and the per-home, per-person and land figures.

## Address search

**🔍** opens a box that takes an address ("1500 Mission St", "905A Valencia") or a street ("33rd Ave", "mission").

- **Addresses** come from sf-blocks' search index (`data/search/`, built from the city's address list): one point per address, with its block and lot and its street block (CNN). The page loads the one file for that street's first letter when you search. It flies to the point, draws a pin, says the block and lot and which block of the street it's on, and pins that street block's curb card.
- **Numbers the list doesn't have** fall back to the street blocks' address ranges (`lf_fadd`, `lf_toadd`, `rt_fadd`, `rt_toadd` in `data/streets.json`): the block whose range on the same odd or even side holds the number, and the point that far along it, drawn as a soft blur and said to be an estimate.
- When the number is on more than one street with that name and no St or Ave was typed ("383 27th": 27th St and 27th Ave), it asks which. Abbreviations and spelled-out names both work (Street / St, Avenue / Ave, 3rd / 03RD), and the box suggests street names as you type. A street alone fits the map to all of it.

## Comparing curb lines

From zoom 18 both hard curblines come on by themselves in Compare (fine dots: SFMTA 2016 black, USGS 2026 magenta), until one of their buttons is used; then they stay as set.


**Hard curblines** draws the curb itself under SFMTA's zones, as thin gray lines, loaded the first time they're turned on; **Compare** draws them dashed in their own colors on top:

- **SFMTA 2016** (black when comparing): SFMTA's Curbs and Islands on DataSF ([emxt-b6yg](https://data.sf.gov/d/emxt-b6yg)), from sf-blocks' `data/tiles/curbs.pmtiles`.
- **USGS 2026** (magenta when comparing; the button shows how much of the city it covers): USGS's curb tracing, partial and in progress, unofficial (the northwest of the city so far), from sf-blocks' `data/layers/sfcta_curbs.geojson`. It's built from `data/uploads/SFCTA curbs 2026 partial.geojson` by `build_layers.py sfcta_curbs`: each traced block outline becomes a line, straight runs are thinned to within 5 cm, and the "outside" shape keeps only its curb stretches. SFCTA updates it often, so it stays GeoJSON for now, and the **Rebuild SFCTA curbs** Action rebuilds the layer whenever a new copy of the file is uploaded (to a pull request or straight to `main`, same file name). It can be tiled once it settles.

In a first check in the inner Richmond (Clement St around 6th Ave, 427 zones), SFMTA's zone lines were a median 0.11 m from USGS's tracing (90% within 0.28 m) and 0.13 m from the 2016 curbs (90% within 0.71 m), none more than 3 m from either.

## Pinning and links

A click on a curb or a street pins its card on the right (the curb or street is outlined in blue), and puts it in the link: `?zone=<SFMTA zone id>` or `?cnn=<CNN>`. Opening such a link pins it again and goes there. Click somewhere else on the map, or ×, to unpin. The hover card is a little see-through, so you can see what's under it.

## On phones

The panel folds to one line: "Curbs", the zone count (or the saved pull's date), and a thin bar of the kinds of curb in view, each in its color and as wide as its share, like Joiner's folded SF Layers key. Tap it to open the full panel. Phones start folded, computers open; the choice is remembered. On a phone, tapping the map folds it.

## Units

Imperial by default: curb zones in feet, streets in feet and yards, totals in miles (feet under a tenth of a mile). The **ft · mi** button switches to meters and kilometers, and the choice is remembered in the browser.

## Streets

The dashed lines are our streets (CNNs) from `data/streets.json`. Each zone is matched to the nearest street within 25 m running the same way (within 30°), and to a side named by compass from the street toward the curb: north, east, south or west. About 98% of zones match; the rest are too far from a centerline or at an angle to it.

Hovering a curb works from zoom 17 (the curb under the pointer gets wider, with a dark edge); hovering a street works at any zoom. Hover a street for a bar for the whole street and one for each side: each kind's share of the side's length, "no zone" for the rest, and the parking spaces. Each kind's text is underlined in its curb color.

## How it loads

- **Zones:** asked for in squares of 0.004°. The API stops at 500 zones per answer with no paging, so a full square is split in four and asked again.
- **Zoom:** what happens when:

  | Zoom | What happens |
  |---|---|
  | any | Main streets draw; unless live curbs are on, the legend counts the curb in view from the weekly pull's facts by street side |
  | 12 and in | Side streets draw too |
  | 13 and in (14 in By area, so areas still hover) | Streets hover with their stats (saved facts, or live zones when live curbs are on); click a street to pin it |
  | under 13 | Whole RPP areas, in SFMTA's colors |
  | 13 to 17 | RPP areas block by block |
  | under 15 | One RPP letter per area; then one per block, in a colored circle from 17 |
  | 13 to 14 | Each street as one centerline in its most common kind of curb (both sides together), dashed with the second kind when that's at least a quarter (hidden while By area shows) |
  | 14 to 15.5 | Each street side as a line beside the centerline in its most common kind of curb by length, dashed with the second kind when that's at least a quarter of the side (from the weekly pull's facts; hidden while By area shows) |
  | 15.5 and in | Saved curbs from the weekly pull, drawn from tiles (`curb_zones.pmtiles` through the sf-blocks-files Worker); a notice says so, with the pull date |
  | 16 and in | Hovering or tapping a saved curb shows its kind, length, spaces, when SFMTA last updated it, and its rules; clicking pins it, and the link keeps it (`?zone=` with the zone id's first 6 characters) |
  | 17 and in (16.5 on a phone) | **⟳ Live curbs** switches to live curbs from SFMTA, loaded as you move, and back to the saved ones; while live, curbs that differ from the saved pull (by zone id, rule set, ends, update date) get a halo that can blink, and a toast counts them |

  Zoom 16 drew too many 429s from SFMTA, and curbs are too thin to point at below 17.
- **Counts:** the **i** button next to the status line shows (with SFMTA's random "not found" answers for rules counted on their own) this visit's requests to SFMTA, how many came back 429 (asked to slow down) or with other errors, and how many more times the gateway retried before answering (it tries up to 3 times on 429s and "not found").
- **Loading toast:** one line at the bottom while areas or rules are on their way (the first load, or after moving somewhere new): "Loading curbs: 10 areas · 939 rules", with "SFMTA busy, retrying" when SFMTA is sending 429s or errors. The counts of each are behind the **i** button. When only a few are left and nothing has arrived for 8 seconds (SFMTA can hold one rule for a long time), the toast goes and the status line keeps the count, marked "waiting on SFMTA". Zones are asked for two at a time.
- **Follow** (🚶 under the locate button, mainly for phones): tracks your location (zoom 17) and pins the card for the intersection you're at (within 22 m, kept until 33 m), else the street you're on (within 30 m); the map's camera keeps your dot clear of the card.
- **Intersections** (hover from zoom 15, click to pin; `?node=<cnn>`): from `data/curbs/facts_nodes.json`. Daylighting follows AB 413 (no parking within 20 ft of the approach side of a crosswalk, marked or not): for each street into the corner, the approach side is the right of traffic coming in (both sides of a one-way toward the corner, neither of one going away). An approach counts as daylighted when red curb, crosswalk, bus zone or driveway fills 80% of the first 10 ft of straight curb: SFMTA's zones start after the corner's curve, which takes up about 10 ft of the 20 ft from the crosswalk (SFMTA's own daylighting paints 13-20 ft of red there). Less, but 3 ft or more, counts as partly daylighted (◐). SFMTA's curb data has no daylighting flag, so this is worked out from where the curb is. The card also lists the curb within 100 ft of the corner by kind. The **Intersections** button shows them all from zoom 13, colored by daylighting (red none, orange some or partly, green all), as squares with a light gray edge where there are continental crosswalks (DataSF g9zy-srvv, `cc` in the facts: the install year, or 1). The panel has a one-line key for them while they show. How the corner drawings are made: [DIAGRAMS.md](DIAGRAMS.md). One-way streets get a small arrow mid-block from zoom 16.5, and one-way legs a chevron in the corner drawing. **Follow** (🚶, phones) moves the map with you and pins the street or intersection you're at; on a street the card shows a pie of the whole street, your side (the curb to your right, from the direction you're moving) in the order you'll pass it, and the corner ahead.
- **Changes** (Map controls): curbs new, changed or gone since the pull before, from `data/curbs/changes.geojson` (the Curb facts build compares this pull's zones with the last dated pull in R2: new and gone by zone id; changed when the kind, the rules or an end (by more than 2 m) changed). Green halo for new, orange for changed, dashed red for gone, dots below zoom 15; Kind | Rules | Both picks which (Kind, the default: new, gone, a different kind, or moved; Rules: same kind, new rules). A menu picks the last pull, the last 4 or all (from `data/curbs/history/`; a curb that changed more than once shows its latest change), and a curb's card lists its changes in our pulls. List opens a table of them (biggest news first, with the pull that caught each; a row goes to that curb; CSV). SFMTA's own last-updated date often doesn't move when a curb's rules change, so cards label it "SFMTA's date"; Next › visits each, Blink blinks them, hover says what changed. The row only shows once the file exists.
- **Zoom bar** (top of the map, below zoom 17; the zoom itself is under the zoom buttons):
  - By streets: under 13 "Residential permit (RPP) areas · curbs by street from zoom 13" (the RPP part while RPP Areas is on); 13–14 "Streets in their most common curb · each side from zoom 14"; 14–15.5 "Each side in its most common curb · painted curbs from zoom 15.5"; then "Saved curbs from <date>".
  - By areas, under 15: what the colors show, kept on screen ("Driveway curb cuts by ZIP code"; hidden on phones, where the folded panel says it); from 15 as By streets. The zoom level also shows under the zoom buttons, above a location button.
- **Rules:** `data/curbs/policies.json`, a saved copy, is read first, and only rules not in it are asked for live, two at a time, retried up to 7 times with a growing wait, since SFMTA rate-limits (429) and sometimes answers "not found". Popups say whether a rule is waiting, being retried or not found, and fill in as rules arrive. One rule, `50396405-…`, is on almost every zone and never loads, so it's skipped.
- **Gateway:** the gateway caches zones for an hour and rules for a day, so the next person to look gets them quickly.
- **Link:** the map's position is kept in the link (`#zoom/lat/lon`). `?gateway=<address>` uses another gateway.
- **Basemap:** Protomaps white with the creek fix and highway shields hidden, or Esri satellite imagery.

## Credits

Curb data: SFMTA Digital Curb. Streets: sf-blocks, from DataSF. Basemap © OpenStreetMap contributors, Protomaps; imagery © Esri.

See [CHANGELOG.md](CHANGELOG.md) for how the page got here.


**Hidden imagery option:** tap or click the word "imagery" in About's Data line (it isn't styled as a button) to switch the Satellite button between Esri and MapTiler's sharper imagery (Selecter's key); the line then credits the one in use, and the choice is remembered on that device. `?imagery=maptiler` or `?imagery=esri` in a link does the same. There's no button because MapTiler counts every tile against the key's quota.
