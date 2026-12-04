# Curbs, live from SFMTA

https://burritojustice.github.io/sf-blocks/curbs/

A map for checking SFMTA's Digital Curb data. As you move the map, it loads the curb zones in view from SFMTA's Digital Curb API, through our [CORS gateway](../gateway/), and colors each one by its main rule. Hover a curb for its rules, or a street for what's along each side. The citywide curb layer for our other maps is planned in #108; this page is for seeing what the data looks like first.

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

A zone's popup, and each side in the street hover, names the **residential permit (RPP) areas** its rules name ("residential permit z" is area Z). The **RPP areas** button letters each block with its area, in the color SFMTA's RPP map uses (from sf-blocks' `data/layers/rpp_labels.geojson`, built from DataSF's RPP parcels), from zoom 13.

## The legend

The legend counts the curb zones **in the map view**. Each zone is clipped at the edges of the map and only the part inside counts. Curb with no zone isn't counted.

- **Spaces:** an estimate, from the zones' lengths. SFMTA counts each zone's spaces on its own, rounding down, and splits curbs into short pieces between driveways (on 33rd Ave in the Outer Sunset, 3 to 4 m driveways with 4 to 5 m of curb between them, each counted 0). So on each side of a street, pieces of the same kind that touch (within 1.5 m) are joined into runs, and a run of 3.8 m or more holds one car, plus one per 6.1 m (about 20 ft) after that: floor((length + 1) / 6.1), at least 1. Metered runs keep SFMTA's count (one per meter). Driveways keep SFMTA's count. Zones not matched to a street keep SFMTA's count. Counted on parking kinds (metered, time limit or permit, unrestricted, motorcycle, accessible) and on driveways; loading, bus, red and crosswalk zones show "–".
- **Length:** meters of curb in view.
- **Share:** that kind's part of all the zone length in view.

It sorts by length, longest first. Click a header to sort by that column, and again to flip it. The boxes turn kinds on and off; All and None turn them all on or off.

## Address search

The box at the top takes an address ("1500 Mission St") or a street ("33rd Ave", "mission"). It uses our street blocks' address ranges (`lf_fadd`, `lf_toadd`, `rt_fadd`, `rt_toadd` in `data/streets.json`): the block whose range on the side with the same odd or even numbers holds the number, and the point that far along it, with a pin. It's where the range puts the address, not the building itself. Abbreviations and spelled-out names both work (Street / St, Avenue / Ave, 3rd / 03RD), and the box suggests street names as you type. A street alone fits the map to all of it.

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
  | any | Streets hover with their stats (for the zones loaded so far) |
  | 13 and in | RPP area letters on each block |
  | under 16.5 | Curbs already loaded stay drawn; a notice asks to zoom in to 16.5, with the current zoom; the legend says to zoom in |
  | 16.5 and in | Curbs in view load, and the legend counts them. On a laptop screen that's about 1.6 × 1.1 km |
  | 17 and in | Hovering a curb shows its rules (the curb gets wider) |

  Zoom 16 drew too many 429s from SFMTA, and curbs are too thin to point at below 17.
- **Counts:** under the status line, this visit's requests to SFMTA, how many came back 429 (asked to slow down) or with other errors, and how many more times the gateway retried before answering (it tries up to 3 times on 429s and "not found").
- **Loading toast:** while areas or rules are on their way (the first load, or after moving somewhere new), a see-through toast at the bottom says how many are left, and how many times SFMTA asked us to slow down (429) or answered with another error since the toast appeared. When only a few are left and nothing has arrived for 8 seconds (SFMTA can hold one rule for a long time), the toast goes and the status line keeps the count, marked "waiting on SFMTA". Zones are asked for two at a time.
- **Zoom notice:** below zoom 16.5 a notice says to zoom in to level 16.5, with the current zoom.
- **Rules:** `data/curbs/policies.json`, a saved copy, is read first, and only rules not in it are asked for live, two at a time, retried up to 7 times with a growing wait, since SFMTA rate-limits (429) and sometimes answers "not found". Popups say whether a rule is waiting, being retried or not found, and fill in as rules arrive. One rule, `50396405-…`, is on almost every zone and never loads, so it's skipped.
- **Gateway:** the gateway caches zones for an hour and rules for a day, so the next person to look gets them quickly.
- **Link:** the map's position is kept in the link (`#zoom/lat/lon`). `?gateway=<address>` uses another gateway.
- **Basemap:** Protomaps white with the creek fix and highway shields hidden, or Esri satellite imagery.

## Credits

Curb data: SFMTA Digital Curb. Streets: sf-blocks, from DataSF. Basemap © OpenStreetMap contributors, Protomaps; imagery © Esri.

See [CHANGELOG.md](CHANGELOG.md) for how the page got here.
