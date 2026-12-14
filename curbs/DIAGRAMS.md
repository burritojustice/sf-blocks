# Intersection diagrams

The curbs map's intersection card has a small drawing of the corner: the streets that meet there, the curb nearest the corner on each side of each street, which way traffic comes in, and whether each approach is daylighted under AB 413. This page explains what the drawing shows and how it's made.

## What it shows

- **The intersection** is a small gray circle. Each street starts at its edge.
- **Each street** is a gray band. A **divided street** (two one-way roadways with a median, like Dolores or Guerrero south of Cesar Chavez) is drawn as one street: its two roadways side by side with a dashed median between them.
- **The curb on each side**, near the corner, is a short colored line in that curb's color (red, crosswalk tan, bus, driveway, loading, the parking kinds). The color is the kind that fills most of the first 10 ft of straight curb, which is where AB 413's 20 ft begins once the corner's curve is counted.
- **Approach sides are thick**, the others thin and faded. An approach is a side traffic comes from: on a two-way street the left side looking out from the corner (the side cars drive toward the crosswalk on); on a one-way street toward the corner, both sides; one-way away, neither.
- **Marks on an approach that isn't fully daylighted:** ◐ for partly (3 ft or more of clear curb), ✕ for parking up to the corner.
- **A chevron** near the end of a one-way street points in toward the corner or out of it. Two-way streets get none.
- Beside the drawing, the card lists the curb within 100 ft of the corner by kind (length, and driveways or parking spaces), the daylighting count ("5 of 6 approaches, 1 partly"), continental crosswalks with their install year (or "undetermined in the city's data"), and the intersection's CNN.

## Where the data comes from

| Source | What it gives |
|---|---|
| SFMTA curb zones and rules (the weekly **Curb pull**, kept in R2) | each zone's line on the curb, and its rules, which decide its kind |
| `data/streets.json` (DataSF street centerlines, CNNs) | the streets, their corners (`f_node_cnn` / `t_node_cnn`), names and one-way direction |
| `data/tiles/continental_crosswalks.geojson` (DataSF g9zy-srvv) | continental crosswalks by intersection CNN, with the install year |

## How it's made

### 1. The build: `scripts/build_curb_facts.py`, `write_nodes()`

Run by the **Curb facts** GitHub Action (`curb-facts.yml`) after each pull; it writes `data/curbs/facts_nodes.json`. Python standard library only.

1. **Intersections:** every street node where two or more street names meet. Freeways, ramps and paper streets are left out.
2. **Legs:** each street segment that ends at the node. A leg's **bearing** is the direction from the corner to the point 15 m along it (or its far end).
3. **Curb on each side:** zones placed on that segment are split into left and right by which side of the leg's own line they lie on, measured at the nearest point of the street (`leg_at()`), and their distance is measured along the street, not in a straight line from the corner. Until 2026-12-14 both were measured on a straight line from the corner, so on a roadway that bends away (Guerrero below Cesar Chavez) or a long zone, curb could land on the wrong side.

   **Where the corner's curb starts:** the first zone on a side counts if it starts within 25 m of the corner (`FIRST_M`). At a big intersection where every side starts further out (Market & Castro & 17th at 26–31 m, Market & Noe & 16th at 30–40 m), the limit moves out to 12 m past the nearest side's first zone, at most 45 m (`FIRST_MAX_M`); the 100 ft counts move out with it.

   For each side, the curb from where it starts to 10 ft beyond (`DAYLIT_M`) is checked:
   - **daylighted** when red, crosswalk, bus or driveway curb (`CLEAR`) fills 80% of it;
   - **partly** when it covers 3 ft or more (`PARTLY_M`);
   - otherwise not.

   The kind drawn is the biggest clear kind when the side is daylighted, else the biggest kind.
4. **Approach:** from the segment's `oneway` and which end touches the node, as described above.
5. **Counts within 30 m** (`NEAR_M`) of the corner by kind (length and spaces), and crosswalk zones.
6. **Each leg is stored** as `[bearing, left side, right side, street]`. Each side is `[kind, approach 1/0, daylighted 1 / 0.5 / 0]`, and street is an index into the node's `name` list. The node also gets `a` (approaches), `dl` (daylighted), `pd` (partly), `cc` (continental crosswalks: install year, 1 without one, -1 where the city's list says undetermined), `ll` and `k` (the counts).

### 2. The drawing: `curbs/index.html`, `nodeUnits()` and `nodeSVG()`

The browser draws each card's diagram as an inline SVG string, 104 × 104 px, from that one node's record. No drawing library; plain SVG `line`, `circle`, `path` and `text`.

1. **Pairing divided streets** (`nodeUnits`): two legs of the *same street* (same `street` index) whose bearings are within 80° are one divided street. Bearings taken 15 m out splay apart across a median (64° at Dolores & 17th), so the threshold is wide; matching by name keeps it from pairing Market with a cross street at 45°. Closest pairs are taken first.
2. **Straight through:** if the same street has a unit on the far side of the corner within 35° of opposite, both take the axis between them. Without this, Dolores & 19th's north roadways (358° and 324°) averaged to 341° and veered.
3. **Drawing** (`nodeSVG`): the circle (radius 11), then for each unit a band from the circle's edge out to 46. A divided street gets two bands 8.5 px either side of its axis, with the median dashed between. Each band gets its two curb lines (from 2 to 19 px past the edge), the ◐ / ✕ marks and the one-way chevron.

The map itself still shows intersections as dots (colored by daylighting, squares for continental crosswalks). Drawing real intersection shapes and crosswalks on the map waits for the work in #221 and #207.

### Tools

- **Python 3 standard library** for the build (no packages), run in **GitHub Actions**; the pull's raw files come from **Cloudflare R2**.
- **MapLibre GL JS** for the map and **PMTiles** for the saved curb tiles. The diagram itself is hand-built SVG in the page.
- **Headless Chromium with Playwright** for checking cards and diagrams (scripts in the scratchpad, not committed).

## Tried and set aside

- **Two zones per side (2026-12-14).** Drawing each side's first two (or more) zones in order, over the first 40 ft past where the curb starts, on 27 intersections run through the build with live SFMTA zones. Of 210 sides with curb, 169 have a different kind next, but only 52 of those start within the 10 ft that decides daylighting, and many of those start at the same spot as the first zone (a parking zone laid over the red: the overlap problem below), not paint next to paint. It didn't change the daylighting counts and made the small drawing busy, so the card keeps one kind per side. It may still be worth it in a bigger drawing (the export in #230).

## Overlapping and duplicate zones

SFMTA's data has many zones drawn twice over the same curb (#219): about 4,400 zones overlap another for 5 m or more. Some are a long all-day "no parking" zone with the parking zones laid on top; some are copies; most are neighbors that run into each other by a few meters.

**What the diagrams do with them today:**

- **Daylighting test:** the clear kinds are *summed* over the first 10 ft, because zones on one stretch can legitimately overlap (rules for different hours). So overlapping clear zones can add up past what's really there. Two 4 ft red zones on the same 4 ft count as 8 ft, and a long red zone underneath parking can make a side look daylighted when the parking is what's painted.
- **The kind drawn** is the biggest by covered length, so a duplicate doubles a kind's weight.
- **Counts within 100 ft** (and the street cards' totals) add zone lengths and spaces, so duplicates count twice.

**Planned fix:**

- Measure along each curb as intervals and take their **union** per kind, so a stretch counts once.
- Where kinds overlap, decide which applies by the rules (the higher-priority rule at the times that matter; for daylighting, whatever is there at all hours). For the block-long red zones, check whether the zones on top or the one underneath is what's painted.
- Use the zones' `location_references` (curb `ref_id`, `start`, `end`): two zones on the same curb with overlapping ranges are doubles exactly, no geometry needed.

## Exporting a diagram (planned)

The drawing is already an SVG in the page, so export can start from the card:

1. **An Export menu on the intersection card:**
   - **SVG:** the diagram at a larger size with a title (the streets, CNN, the pull date), the key, and the counts, as a standalone file. Vector, editable in Illustrator, Inkscape or Figma.
   - **PNG:** the same SVG drawn onto a canvas at 2× or 3× and saved, for slides and messages.
   - **Data:** the node's record as JSON, or one CSV row per leg and side (street, bearing, side, kind, approach, daylighted).
   - On phones, these go through the share sheet (`navigator.share` with the file) where supported, else a download.
2. **Several at once:** "Export intersections in view" as a ZIP of SVGs plus one CSV, built in the page. Or a Python standard-library port of `nodeSVG()` in the build, writing one SVG per intersection next to `facts_nodes.json` for anyone to link to.
3. **Print:** a sheet of the corners along a route or in an area (for example a Follow walk), each with its counts.
