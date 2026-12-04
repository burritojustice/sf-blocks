# Curbs, live from SFMTA

https://burritojustice.github.io/sf-blocks/curbs/

A test page for SFMTA's Digital Curb API (CDS 1.1): as you move the map, it loads the curb zones in view through the [CORS gateway](../gateway/) and colors each one by its main rule on a weekday at noon (driveway, red, bus zone, crosswalk, yellow, white, blue, metered, time limit or permit, motorcycle, unrestricted parking). Hover a zone for its rules. Satellite and street grid buttons, and All / None for the legend, which gives each kind's length and share of the zones in view.

- **Zones:** asked for in cells of 0.004°; the API stops at 500 zones per answer, so a full cell is split in four and asked again.
- **Rules:** one request per rule, two at a time, retried up to 5 times with a growing wait, since SFMTA rate-limits and sometimes answers "not found". `50396405-…` is on almost every zone and never loads, so it's skipped.
- **Street grid:** our streets from `data/streets.json`. Each zone is matched to the nearest street within 25 m running the same way (within 30°) and to a side, named by compass from the street toward the curb. Hover a street for each side's share of each kind (with "no zone" for the rest of its length) and its parking spaces.
- **Saved rules:** `data/curbs/policies.json` is read first, so only rules not in it are asked for live.
- **Link:** the map's position is kept in the link (`#zoom/lat/lon`). `?gateway=<address>` uses another gateway.

This is for checking the data; the citywide curb layer is planned in #108.
