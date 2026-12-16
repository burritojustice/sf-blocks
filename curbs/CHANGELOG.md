# Curbs page changelog

Newest first. sf-blocks' own `CHANGELOG.md` has these too, by sf-blocks version.

## 2026-12-16 (curbs-node-col)
- Fix: the page loads again. The week-table change dropped the corner colors that the intersection squares use, so the map stopped with "NODE_COL is not defined" and nothing showed.

## 2026-12-14 (curb-rules-week)
- A curb's rules as a week (#218): hovering shows today and the next three days from now; the pinned card shows the whole week, days across and time bands down, with meter rates, time limits ("2 hr · S ok" where a permit area is exempt), loading, street cleaning and no parking. A meter and a time limit at the same times merge into one cell; other same-priority conflicts are marked * with a note. The list of rules is folded below.
- Intersection dots and squares are all one size (fully daylighted ones were smaller); a little bigger in Follow mode.

## 2026-12-14 (curb-node-card)
- Intersection cards show the CNN, put the key on one line ("Key: ◐ partly ✕ parking to corner"), and say when the city's list has the corner's continental crosswalks as undetermined.
- Corner curb is placed by the street's own line, so a roadway that bends away (Guerrero below Cesar Chavez) no longer shows its outer curb on the median side, and long zones land on the right side (Guerrero & 18th).
- At big intersections where every side's curb starts far out (Market & Castro & 17th, Market & Noe & 16th), the corner's curb is looked for further out, up to 45 m.

## 2026-12-12 (curb-node-straight)
- Divided streets pair up even when their roadways splay up to 80° at the corner (Dolores & 17th's north side, 64°), and a street that carries on across the corner is drawn straight through it, so the roadways no longer veer off at an angle (Dolores & 19th).

## 2026-12-11 (curb-follow-keep)
- Follow comes back on by itself when Safari reloads the page within 30 minutes of the last location fix.
- While following, the screen is kept awake (where the browser allows it), since a sleeping phone is the usual way Safari throws a tab away.
- Live curbs keep only the cells near the view (36 on phones, 80 on computers), so walking or riding with Follow no longer piles up zones until the page runs out of memory.
- While following, the zone end marks are worked out at most every 5 seconds.

## 2026-12-11 (curb-node-circles)
- Intersection drawings show the intersection as a small circle with each street starting at its edge. A divided street's two roadways (Dolores, Guerrero south of Cesar Chavez, Market here and there) are drawn side by side with the median between, not angled in to a point. Pairs need the street of each leg, which comes with the next Curb facts run; until then nothing pairs.

## 2026-12-11 (curb-zone-ids)
- Zones are named by the first 8 characters of SFMTA's id, not 6 (3,229 zones shared their first 6). Older 6-character links still open the zone. Takes effect after the next Curb facts run.

## 2026-12-10 (curb-node-edges)
- Intersection circles and squares have a dark edge, so the shapes are easier to tell apart; a little bigger in Follow mode.

## 2026-12-10 (curb-follow-3)
- Follow mode: intersections are all one size (circles and squares alike), and the folded panel drops the strip of curb in view.
- The intersections key shows even when the map never goes idle (the location dot's pulse).

## 2026-12-10 (curb-legend-nodes)
- Street names draw over the zone end marks, one-way arrows and intersections.
- The panel (folded too) has a one-line key for intersections while they show: Corners · all · some · none · continental.
- Hidden option: the word "imagery" in About's Data line (it looks like plain text) switches the Satellite button between Esri and MapTiler's sharper imagery, remembered on this device; `?imagery=maptiler` / `?imagery=esri` in a link does the same.

## 2026-12-10 (curb-pr-num)
- Intersections show by themselves from zoom 15.5, when the curbs start, colored by daylighting (squares for continental crosswalks); the Intersections button turns them off. The separate white continental squares are gone.
- RPP: one circle per area to zoom 15, then nothing until the per-block circles at 17.
- Street names are black on a white halo, easier to read over the curbs.
- About shows the pull requests in this version (#212) beside the version number.

## 2026-12-10 (curb-version)
- About shows the version (from sf-blocks' VERSION) with a link to what's new, and links to the map at burritojustice.github.io/sf-blocks/curbs.
- RPP: one circle per area up to zoom 17, then one per block (they started at 15 before); no plain block letters in between.
- Zone end marks stay thin and white until zoom 18.5, dark after.
- Continental crosswalk squares are a little bigger, with a darker edge.

## 2026-12-10 (curb-ends)
- Zone ends are marked: a thin white mark across the curb from zoom 15.5 to 17.5, a dark one from 17.5 (round caps hid where one zone stops and the next starts). Saved tiles' cuts at tile edges are left out.
- Saved curbs start as wide as the street summary lines they replace (2.2 px at zoom 15.5).
- Continental crosswalks show as small white squares from zoom 15 without the Intersections button.
- Driveways are a lighter gray (#ADB5BD), easier to tell from red.
- Per-block RPP dots and labels wait until zoom 17.
- The 2026 curb tracing is labeled "USGS 2026".

## 2026-12-10 (curb-follow-2)
- Follow mode's street card is short: a pie of the whole street, a bar of your side (the curb to your right, in the order you pass it, with a tick where you are, when live curbs are loaded) with what's coming up, and the corner ahead (continental crosswalks, daylighting).
- One-way streets get one small arrow mid-block from zoom 16.5; intersection drawings get a small chevron on one-way legs (in or out).
- The picked street is a wide dark dashed line, not blue (blue is close to no-limit parking).
- Crosswalks are tan (#A47148), easier to tell from parking.
- Intersections with continental crosswalks are squares with a light gray edge.
- Phones: the panel stops short of the map buttons; saved curbs are thicker at zoom 15.5–17; the folded line is shorter ("Miles of curb in view · 60 spaces").

## 2026-12-10 (curb-legend-tidy)
- The folded strip's icons sit in one row, with every number under them; white (passenger) zones get 🚕.
- Changes is its own fold in the panel, below Map controls (and Live curbs), with the count beside its name.
- Intersection card key: "parking to corner", and no "approach" row.

## 2026-12-09 (curb-corners-2)
- **Follow** moves the map with you again (the locate button let go of the map after the first move); dragging the map pauses it until you tap 🚶.
- **Intersections** button (in the panel): dots at every intersection from zoom 13, red when no approach is daylighted, orange for some or partly, green for all; a dark ring means continental (zebra) crosswalks. Click one for its card.
- Intersection cards say whether the corner has continental crosswalks, and the year they went in (DataSF g9zy-srvv).
- The card's key sits under the corner drawing, with "About daylighting (AB 413)" beside it.
- Phones: the open panel scrolls as a whole, so Map controls and About can be read to the end; taps on the intersection card (About included) no longer close it (no hover popups on touch screens).
- In Streets, the folded panel says what the strip counts: "Feet (or Miles) of curb in view, by kind · 119 parking spaces".
- The folded strip's numbers share one unit: feet while the longest is under 1,000 ft, then miles to one decimal (meters under 1,000 m, then km).

## 2026-12-09 (curb-follow)
- **Follow** (🚶, under the locate button): tracks your location at zoom 17 and shows the card for the intersection you're at (within about 70 ft), else the street you're on, keeping the map clear of the card.
- The intersection card is shorter: the counts sit beside the corner drawing, and what daylighting means is folded under "About daylighting".

## 2026-12-09 (curb-infobar-short)
- The areas bar is shorter: "Driveway curb cuts by ZIP code", "Footprint of permit parking per person, by supervisor district" (no "Showing the", no "curbs from zoom 15"; the note at zoom 15 still says when curbs take over).

## 2026-12-09 (curb-area-infobar)
- By areas: the bar at the top says what the colors show and stays up below zoom 15: "Showing driveway curb cuts by ZIP code", "Showing the footprint of permit parking per person, by supervisor district". On phones the folded panel says it instead.

## 2026-12-09 (curb-about-links)
- About links the README and the data notes, credits the map to Burrito Justice with a link to the repo, and is brought up to date (street hover from 13, intersections, RPP circles, footprint).

## 2026-12-09 (curb-partial-daylight)
- Intersections: shorter red at a corner (3 ft or more of the first 10 ft of straight curb) counts as **partly daylighted**, drawn ◐ on the corner and counted on the card ("Daylighted: 4 of 6 approaches, 2 partly").
- Picking an area keeps the zoom when it fits in the open part of the map, and zooms out just enough when it doesn't; the move eases over about a second.
- District 4 and other areas with far-off pieces center on their land (the Farallons were pulling District 4 into the ocean).

## 2026-12-09 (curb-daylight-fix)
- Daylighting counts the first 10 ft of straight curb, not 20. SFMTA's zones start after the corner's curve, which is part of AB 413's 20 ft from the crosswalk; corners SFMTA has daylighted with 13-15 ft of red (Pine & Larkin, Sutter & Franklin) were showing as not daylighted.

## 2026-12-08 (curb-fold-areas)
- Folded panel: Streets | Areas sits beside the title. With areas on, phones get a line saying what's shown ("Street parking spaces per home · analysis neighborhoods"; tap it to open the panel), computers get small menus for the area set, measure, ratio and kind. The color key sits under either.

## 2026-12-08 (curb-local-context)
- Area totals start from the area itself: its land for footprint ("Japantown covers 77 acres; 3.1 acres of it (4.0%) is on-street parking"), its curb for length ("3.1 mi of on-street parking along its 5.7 mi of curb (56%)"), its size for spaces. Then the share of the city, and the mix of kinds beside the city's ("citywide it's 61%, 30% and 8%").

## 2026-12-08 (curb-pan-area)
- Picking an area pans it to the middle of the open part of the map at the same zoom, so the next area is a tap away.
- On phones, the area card's Per home / Per person / Total line moves to the bottom, and the card says "scroll for more" while there's more below.

## 2026-12-08 (curb-mobile-2)
- Pinned area card on phones: Per home…, Spaces… and the kind are menus on one row; the sentence sits beside the pie; no spread bar.
- Picking an area (on the map or in the list) fits it in full, clear of the panel and the card.
- The folded panel has a small Streets | Areas switch, and the area color key while By areas is on.
- Lengths in area cards: "on-street parking along the curb", "driveway curb cuts", and miles to one decimal.

## 2026-12-08 (curb-note-fix)
- Notes in the zoom bar (hard curblines on, switching from areas to curbs) now show at zoom 17 and in; the bar used to hide itself there.

## 2026-12-08 (curb-hardlines-toast)
- When the hard curblines come on at zoom 18, the bar says so and that they can be turned off in Map controls.
- The SFMTA 2016 and SFCTA 2026 buttons show their colors (black and magenta dots).

## 2026-12-08 (curb-hardlines-18)
- From zoom 18, the SFMTA 2016 and SFCTA 2026 hard curblines come on by themselves, in Compare (until you use their buttons).
- In Compare they're fine dots, so they don't look like the basemap's dashed street lines.

## 2026-12-08 (curb-history)
- Changes keep a history: each Curb facts run saves that pull's changes in `data/curbs/history/`. A menu next to Changes picks the last pull, the last 4 pulls or all of them; a curb that changed more than once shows its latest change.
- A curb's card lists its changes in our pulls ("Changed in the 2026-12-07 pull: Yellow: loading → White: passengers").
- SFMTA's last-updated date is labeled "SFMTA's date": it often doesn't move when a curb's rules change. The changes list shows the pull that caught each change ("Seen").

## 2026-12-08 (curb-changes-2)
- Changes: **Kind | Rules | Both**. Kind (the default) shows new and gone curbs, a different kind, or moved; Rules shows the same kind with new rules.
- Changes: **List** opens a table (change, where, length, SFMTA's date), biggest news first. Clicking a row goes to that curb; it also downloads as CSV.
- Picking By areas while zoomed in past 15 says to zoom out.

## 2026-12-08 (curb-mobile-card)
- On phones, a pinned area card shows the pie and the three-measure table (no hover there).
- Pinned area cards have a kind menu next to Spaces | Length | Footprint, so the kind can be picked without opening the panel.
- The zoom bar fades a few seconds after it changes. On phones it spans the width and hides while a card is pinned.

## 2026-12-08 (curb-corners)
- **Intersections** hover and pin (zoom 15 and in; the link keeps `?node=`). The card shows how many approaches are daylighted under AB 413, and a small drawing of the corner with the curb nearest it on each side in its color (approach sides thick, ✕ where parking reaches the crosswalk). It also lists the curb within 100 ft of the corner (red, crosswalk zones, bus zones, driveway cuts, loading, parking spaces) and the citywide share.

## 2026-12-08 (curb-changes)
- **Changes** row in Map controls: curbs new, changed or gone since the pull before. It draws a green halo on new curbs, orange on changed ones and dashed red where a curb is gone, with dots below zoom 15. **Next ›** goes to each change in turn, **Blink** blinks them, and hovering one says what changed (e.g. "Changed: Yellow: loading → Metered (new rules)").
- RPP: no hover outline; the letters and circles stay.

## 2026-12-08 (curb-areas-9)
- By streets / By areas is a full-width switch, each side with a line saying what it shows. In By areas, the area set and kind menus sit under it beside 🔍, units sit on the Spaces | Length | Footprint row, and Mix | Bars on the Per home … Total row.
- Area cards list No parking (length and footprint) in place of accessible and motorcycle spaces, which still count in the street parking total.
- RPP: one circle per area from zoom 13 to 15 (with Blocks off), then a circle per block. Hovering an RPP area outlines it in its color.

## 2026-12-08 (curb-areas-8)
- The area hover card has a pie by kind beside the figure, the figure's other two measures in small type, a table of spaces, length and footprint for each kind, and "click to pin". The pinned card keeps the buttons and bars.
- "Area" (the measure) is now **Footprint**: Spaces | Length | Footprint.
- Lengths and footprints of 10 or more are whole numbers in the sentences. Totals and % land add driveways ("Another 13 acres go to driveway curb cuts", "There are also 13 mi of driveway curb cuts (5,174 driveways)").
- Search finds corners: "27th and Sanchez", "33rd & Santiago", "Mission at 16th", "Fell / Divisadero".

## 2026-12-08 (curb-rpp-circles)
- RPP: Blocks starts off, and circled letters show from zoom 13 (in place of one letter per area). With Blocks on, circles still start at 17.
- The bar at the top no longer repeats the zoom ("now 13.0"); it's under the zoom buttons.

## 2026-12-07 (curb-areas-7)
- Reloading with areas on hides RPP right away. Before, it stayed under the areas until you switched views.
- "By area" is now **By areas**.
- Street names from the basemap draw above the curb and street lines. RPP letters still sit on top.
- Area totals say "53.3 acres of on-street parking".

## 2026-12-07 (curb-fixes-safari)
- Safari: zooming past 15.5 no longer throws. The saved-curbs file server answered Safari's cache checks with 412; it now answers 304 (deployed). The page also skips drawing curbs until its layers exist.
- Area totals say "acres of land in street parking", not "of ground".

## 2026-12-07 (curb-areas-6)
- Area cards say "street parking", compare as "about 1.5x the city average of 2.5%", and compare totals in the same unit ("7% of the city's 755 acres").
- A pinned area card sits bottom right and has its own Per home / Per person / % land / Total buttons.
- Parks, the Presidio and the islands are left out of per-home and per-person figures in every area set, census tracts included.
- The bar at the top says what's drawn at each zoom and mode, and notes the switch from areas to curbs at zoom 15.
- Saved curbs get wider with a dark edge on hover again.
- Area list values no longer wrap.

## 2026-12-07 (curb-areas-5)
- The area card follows the figure picked (per home, per person, % land, total) and the kind: its sentence, a large figure with rank, city, median and mean, and the other three figures in a line.
- "In view" is now **By streets**. In By area, the area menu sits next to the buttons, units move to the Spaces | Length | Area row, and CSV moves to the right of the status line.
- The default set is labeled **Analysis neighborhoods**.
- By area: area colors, hover and cards stop at zoom 15; street hover and street-side lines take over there.

## 2026-12-07 (curb-areas-4)
- From zoom 13 to 14, each street is one centerline in its most common kind of curb (dashed with the second); street sides from 14 to 15.5.
- Streets hover and pin from zoom 13 (14 in By area).
- RPP **Circles** button. With Blocks off, the letters sit in circles from zoom 15.
- The zoom level shows under the zoom buttons, with a location button below.
- The zoom notice no longer mentions live curbs.

## 2026-12-07 (curb-areas-3)
- By area: **Total** next to Per home / Per person / % land, for plain counts.
- By area: a **kind** menu after Mix | Bars (All parking, Free, Permit, Paid, Accessible/motorcycle, Driveways, No parking). One kind shows its own totals or ratios as bars in its curb color, and the map uses that color. RPP areas map in grays.
- By area turns the RPP layers off, and puts them back as they were when you leave it.
- Lincoln Park, McLaren Park and the Presidio don't count homes or people either.
- The area sentences say "than average" and name the city's average, so "more driveways" can't read as "the most". "It has almost no permit parking or driveways." replaces the old, wrong phrasing.
- From zoom 13 to 15.5, each street side is a line in its most common kind of curb, dashed with the second kind when that's at least a quarter of the side.

## 2026-12-07 (#169)
- Golden Gate Park and Treasure Island don't count homes or people: no per-home or per-person figures or sentence for them, and they stay out of the city's spread (their land still counts).
- Names: "The Bayview", but "Bayview Hunters Point" and "Hunters Point" as written.

## 2026-12-07 (#168)
- **By area** (next to In view): the curb census for neighborhoods, supervisor districts, census tracts, ZIP codes, RPP areas, Planning and SF Find neighborhoods.
  - **Spaces, Length or Area** (curb length × 8 ft, SF Planning's standard stall width), **per home, per person or % of land**.
  - The map colors each area; the list shows them as **Bars** on one scale with the city's median and mean drawn down the column (min and max in the header), or as each area's **Mix** of free, permit and paid. Areas with few homes (parks, islands) go last and gray, outside the city's spread. **CSV** downloads the table.
  - Hover or tap an area for its **card**: a sentence comparing it with the rest of SF ("The Sunset has about 1.8 times the city's parking spaces per home (0.88 vs. 0.49). It has a lot more free parking and more driveways, but less permit and metered parking than the rest of SF."), bars by kind with Spaces · Length · Area, and where it falls among the city's areas per home, per person and by share of land. Click to pin; the link keeps it (`?area=<set>:<name>`).
  - RPP colors step aside while areas show.

## 2026-12-07 (#162)
- **Click or tap a saved curb** (from zoom 16) to pin it: the card shows its kind, length, spaces, rules and when SFMTA last updated it, and the link keeps it (`?zone=` with the zone id's first 6 characters), so it can be sent.
- **Live curbs are a button, not a prompt.** Saved curbs show by default; **⟳ Live curbs** (from zoom 17 on a computer, 16.5 on a phone) switches to live curbs from SFMTA, and back.
- Map controls and About take less room folded. On a phone, Map controls starts folded, and both stay in sight under the legend, which scrolls on its own.
- About is a bulleted list.

## 2026-12-06 (#161)
- Clicking a kind's name picks it again (only this kind, then all but it) when the saved curbs are showing; it only looked at live curbs.
- The layer rows fold under **Map controls**, and its triangle and About's are full size (22 px in a 32 px target), like the panel's.

## 2026-12-06 (#160)
- **Address search lands on the building.** Addresses come from the city's address list (sf-blocks' search index): the real point, its block and lot, and its street block, whose curb card is pinned. Numbers the list doesn't have fall back to the block's address range, drawn as a soft blur and said to be an estimate. Fixes #142.

## 2026-12-06 (#159)
- **What's changed since the saved pull.** With live curbs on, each one in view is compared with its saved copy: **new** (not in the pull), **changed** (other rules, moved more than 3 m, or SFMTA updated it since), or **gone** (in the pull, not live). A toast says how many ("4 differ from 2026-12-05: 1 new, 2 changed, 1 gone") with **Show them** (zooms to them and blinks), **Blink** and OK; changed curbs get a halo (yellow new, orange changed, red dashed gone) and their popup says what changed. **Blink changes** stays next to ⟳ Live curbs in view.

## 2026-12-06 (#156)
- Called **SF Curbs & Parking**.
- Live curbs are offered, not loaded: at zoom 17 a prompt says when the saved curbs are from and asks whether to load the latest from SFMTA ("Always" remembers it). **⟳ Live curbs in view** does the same, and asks again for the curbs in view once live. Without live curbs, the saved ones stay drawn and counted at every zoom.
- Saved curbs hover from zoom 16: kind, length, spaces, when SFMTA last updated it ("Updated 2017-07-04 (9.5 years ago)") and its rules. Live curbs show when they were updated too. The status line says how old the saved pull is.
- Legend: All · None on the left, units and 🔍 on the right. The layer rows fold under one line ("Map · RPP · Hard curblines · Live curbs"); the row labels are **Map** (Satellite, Street lines, Painted curbs), RPP and Hard curblines, which fits on one line, with SFCTA's share of the city ("SFCTA 2026 · 27%").
- Fold triangles point right when folded and down when open.

## 2026-12-06 (#154)
- Live curbs load from zoom 17 (was 16.5); saved curbs from the weekly pull draw from 15.5 to 17 (was 12 to 16.5). Below 17 the legend and street hover still use the pull's facts.
- RPP blocks and plain block letters run to 17; letters in circles from 17.
- On a phone, tapping the map folds the panel.

## 2026-12-06 (#152)
- **Saved curbs when zoomed out.** From zoom 12 to 16.5 the page draws every curb zone from the weekly pull (tiles), colored the same way, and the legend counts the curb and spaces in view from the pull's facts by street side. Street hover shows the saved facts too ("From the 2026-12-05 pull"). Live curbs still take over from 16.5.
- The Curbs button hides the saved curbs as well.

## 2026-12-05 (#149)
- **Hard curblines: SFMTA 2016 · SFCTA 2026 (partial) · Compare.** The curblines draw as thin, solid gray lines under the curb zones, as in Block Party. Compare draws them dashed in their own colors (SFMTA 2016 black, SFCTA magenta) on top of the zones, and turns both on if neither is.

## 2026-12-05 (#147)
- The open panel puts the legend first, right under the title: units, 🔍 Find, All / None, then the colors and counts.
- Search folds behind the 🔍 Find button (it opens with the cursor in the box).
- The status line moves under the legend, smaller; the intro sentence moves into About.

## 2026-12-05 (#146)
- The folded color bar shows the curb length in view under each emoji: 470’ or 0.4mi, or 140m or 1.2km with metric units.

## 2026-12-05 (#144)
- The page is called **SF Curbs**.
- The zoom notice says "Zoom in to 16.5 to draw curbs".
- The panel's fold arrow is bigger and darker, with a larger tap target.

## 2026-12-05 (#140)
- The status line stays on one line ("7,258 zones · 16 areas · 793 rules loading"), so the buttons under it don't jump as the counts change. Hover it for the full text if it's cut off.

## 2026-12-04 (#139)
- The street grid shows only main streets (freeways, highways, arterials, collectors) below zoom 12; side streets join from 12.
- Streets hover and pin from zoom 14, not at every zoom.
- About is up to date on the zoom levels.

## 2026-12-04 (#138)
- A **Curbs** button (next to Street grid) hides or shows the curb lines. The counts, the color bar and the street stats stay.

## 2026-12-04 (#137)
- One letter per permit area until zoom 15, then each block's letter (no circle) until 16.5, then in circles once the curbs load at 16.5.
- The filled blocks run to 16.5 too, so they hand straight over to the curbs.
- Letters grow a little with each zoom level.

## 2026-12-04 (#136)
- Permit letters step with the zoom: one per area until zoom 14 (one level past where the blocks start), then each block's letter on its color from 14 to 16, then the letter in a colored circle once the blocks give way to curbs. The Letters button covers all of them; Areas and Blocks turn the colors on and off.

## 2026-12-04 (#134)
- The folded panel's color bar has an emoji under each kind wide enough to hold one (8% of the bar): 🅿️ no limit, ⏳ time limit, 🔠 permit area, 🏠 driveway, 🚫 red, 💲 metered, 🚌 bus, 🦓 crosswalk, and a few more.
- Time-limited curb in a residential permit area gets its own darker green in the bar, apart from plain time limits.

## 2026-12-04 (#133)
- The loading toast is one line ("SFMTA busy, retrying" when it is); the error counts are behind the i button, with "not found" and network errors counted on their own.
- The panel folds to one line with a bar of the curb colors in view; phones start folded.

## 2026-12-04 (#132)
- Compare: SFMTA's 2016 Curbs and Islands (black, dashed) and SFCTA's 2026 curb tracing (magenta, partial) over the zones.

## 2026-12-04 (#131)
- Click a curb or a street to pin its card on the right; the link keeps it (`?zone=` / `?cnn=`).
- Legend: clicking a kind's name shows only it, again all but it, as in Block Party's map key.
- RPP areas (below zoom 13) and RPP blocks (13 to 16) in SFMTA's colors, with Letters, Blocks and Areas buttons.
- The hover card is a little see-through; the visit's request counts moved behind an **i** button; the footnote is folded into About; ft · mi, All and None are on their own row.

## 2026-12-04 (#130)
- Driveways are counted as curb cuts (touching pieces joined, a wide one as two) instead of SFMTA's space count on them, which is 0 for most: "11 driveways" in the street hover and the legend.
- Address search asks which street when the number is on both ("383 27th": 27th St or 27th Ave).

## 2026-12-04 (#129)
- Street hover: "about N parking spaces", "+N across driveways" (with a tooltip saying what it is), and each figure kept on one line.
- README: a section on how zones and spaces are counted.

## 2026-12-04 (#128)
- Address search: an address or a street, from our streets' address ranges, with a pin where the range puts the address.

## 2026-12-04 (#127)
- Parking spaces are estimated from length: pieces of the same kind that touch are joined into runs on each side of a street, one car per run of 3.8 m or more and one per 6.1 m after that. SFMTA's own counts round each short piece down to 0 (33rd Ave, Quintara to Rivera: 1 space before, 43 now). Metered runs keep SFMTA's count.

## 2026-12-04 (#126)
- Curbs load from zoom 16.5 (was 16) and hover from zoom 17 (was 16).
- This visit's request count, 429s and gateway retries under the status line.
- README: a table of what happens at each zoom.

## 2026-12-04 (#125)
- RPP areas button (on by default): each block lettered with its residential permit area, in SFMTA's color.

## 2026-12-04 (#124)
- The zoom notice names level 16 and shows the current zoom.
- The loading toast is see-through, and it goes away when a few items have been stuck for 8 seconds; the status line keeps the count ("waiting on SFMTA").
- Fixed: the loading toast could stay on screen after everything had loaded.

## 2026-12-04 (#121)
- Curbs load from zoom 16 again, two areas at a time, to ask SFMTA for less.
- A loading toast with how many areas and rules are left, and how many 429s or other errors came back while loading.

## 2026-12-04 (#118)
- Units: imperial by default (zones in feet, streets in feet and yards, totals in miles), with a button for metric.
- The curb under the pointer gets wider with a dark edge; curb hover starts at zoom 16 (streets at any zoom).
- Bikeshare is its own kind (pink), apart from "Parking, no limit".
- Residential permit (RPP) areas in the zone popup and on each side in the street hover.
- Rounded line ends; shorter intro text.

## 2026-12-04 (#117)
- Driveways on a side of a block where everything else is red (or crosswalk) don't count as parking spaces: the west side of Tiffany Ave, alleys like Comerford St. The street hover says "driveways not counted" there.
- Thinner color underlines in the street hover.

## 2026-12-04 (#116)
- Legend: **Spaces** replaces the zone count: SFMTA's `num_spaces` for the part of each zone in view, on parking kinds and driveways. Loading, bus, red and crosswalk show "–". Sorting by it works as before.
- Street hover: driveway spaces are listed on their own ("across driveways"), and accessible spaces count as parking.
- New README (what a zone is, the kinds, the legend, streets, how it loads) and this changelog.

## 2026-12-04 (#115)
- Curbs load from zoom 15 again.
- Legend: a zone count, a total row, sorted by length by default, and click a header to sort by it (again to flip).

## 2026-12-04 (#114)
- Street hover: each kind's text is underlined in its curb color.
- 🚗 favicon.

## 2026-12-04 (#113)
- Legend counts exactly the part of each zone inside the map view (clipped at the edges); before, it added the whole length of every zone whose first point was in view. Header, total row, fixed columns, shorter labels, "<1%".
- Street hover: a whole-street bar above each side's.
- Curbs load from zoom 16, with a "Zoom in" notice below that.

## 2026-12-04 (#111)
- Satellite view.
- Legend: All / None buttons and each kind's share.
- Street grid: zones matched to a CNN and a side (north, east, south, west); hovering a street shows each side's share of each kind and its parking spaces.
- Rule popups say whether a rule is waiting, being retried or not found, and update as rules arrive.
- `data/curbs/policies.json`: a saved copy of 5,589 rules, read first so far fewer are asked for live.

## 2026-12-04 (#110)
- First version, with the CORS gateway: zones loaded live as the map moves, cells split past the API's 500-zone cap, rules fetched two at a time with retries, zones colored by their main rule on a weekday at noon, rules on hover.
