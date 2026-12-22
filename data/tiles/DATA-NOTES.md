# Map layers: what we've learned

Notes on the city datasets we build into `data/tiles/` and `data/facts/`: businesses, street trees, Planning's parcels and the rest. Each item says what we do about it. Add to this when the data surprises you. The Assessor's roll has its own notes in [../assessor/DATA-NOTES.md](../assessor/DATA-NOTES.md).

## Businesses (Registered Business Locations, `g8m3-pdis`)

1. **"Open" means no end date.** We keep locations with no location or business end date (about 128,000 rows; the same set as Active Business Locations).
2. **Many addresses share one point.** 1601 and 1603 Church St; every suite in an office building; mailbox stores like 548 Market St with 250 addresses. About half of all business addresses shared a point with another, so one dot hid the rest. Layers with `"stack": true` merge them into one feature that counts them all.
3. **Industry is self-reported and sometimes wrong.** The NAICS code is filled for 79% of businesses. We sort them into food & drink (by license or NAICS 722), retail (44–45), services (81) and everything else, and the apps say the kinds come from self-reported codes.
4. **Most registrations aren't storefronts.** Landlords registering rentals (NAICS 5311, 11,821 in SF) and other non-storefront owners are listed in the reviewed `business_kinds.json`. Block Party hides them until "Show all registrations".
5. **Owner names and mailing addresses are public**, and they're how organizers reach neighbors, so we keep them: on cards and in exports, never as map labels, and PRs name companies only.

## Street trees

6. **Species names include placeholders and non-trees**, like "To Be Determine" and "Stump (use Grinder)". We show them as given.

## Planning's parcels (Land Use with Active Parcel Information)

7. **Condo buildings are stacked copies of one shape, one per unit.** See [../assessor/DATA-NOTES.md](../assessor/DATA-NOTES.md) item 4. Apps draw one parcel per `mapblklot`; #243 is about removing the copies here.

## Layers keyed by street

8. **Some datasets give one point per CNN**, not where the thing is (utility excavation permits). We draw each row as the street it's on (`geometry: {cnn}`; see ADDING-DATA.md).

## Historic

9. **The 1906 fire area is one outline with no fields that mean anything** (`fire_1906`, DataSF `ff3a-iqhv`: `fid_1906_f`, `fid_export`, `id`, `id_1`, `multigeom` are all 0 or −1, and the page names no source map or date of drawing). It covers about 4 square miles: Van Ness and Franklin on the west, 20th Street and Dolores in the Mission. We draw it as published; `../layers/fire_1906_blocks.geojson` measures it against today's assessor blocks, so a block that's half in the outline is a block the outline cuts, not a block that half burned. Blocks that didn't exist in 1906 (fill along the waterfront, Mission Bay) can show as burned when the line runs over them.
