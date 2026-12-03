# Matcher

https://burritojustice.github.io/sf-blocks/matcher/

Matcher turns descriptions of places, like "Mission between 1st and Fremont", "Geary and 27th" or a polygon drawn on a map, into San Francisco street blocks and intersections (CNNs). Load a spreadsheet, an Airtable table or a GeoJSON file, check the results on a map, fix the ones that need it, and save them as a file or back to Airtable.

It runs sf-blocks' own `scripts/match_blocks.py` and `scripts/match_polygons.py` in the browser with [Pyodide](https://pyodide.org), so its answers are the command line's answers. Nothing is uploaded: files stay in the browser, and Airtable and Google are reached directly from it.

## Using it

### 1. Load

- **Airtable:** paste a personal access token, then pick a base, table and view, or paste an Airtable link (see [Airtable](#airtable)).
- **Google Drive:** a Google Sheet, or a file stored in Drive, through Google's picker.
- **A file:** CSV, Excel (.xlsx or .xls; it opens on the sheet with the most rows) or GeoJSON.
- **A link:** a Google Sheet shared to anyone with the link, a DataSF dataset, or any CSV or GeoJSON link the site lets other pages read.
- **Paste** rows straight in.

The loading message stays up until you press Match, and it says what Matcher found along the way.

### 2. Choose what to match

- **One column** that describes each location, or **street and cross street columns**. Matcher reads the first 80 rows of each column, suggests the likeliest, and labels each column with what it found ("street names 80%", "locations 65%").
- **Confirmed Location** is picked whenever a table has it filled in for at least half the rows: it's the official location in the Block Party and CJF Grants bases, so Matcher uses it rather than the applicant's own description. A new, mostly empty Confirmed Location is skipped for the best other column.
- **Polygons** (GeoJSON): the table lists them first. Delete the ones you don't need, keep some as plain polygons with no matching, and choose blocks only or blocks and intersections.

### 3. Match

Press **Match N rows**. The first visit downloads Python (about 10 MB, cached after that); 4,000 rows take about 10 seconds. A row naming several places, like a Sunday Streets route, is split into parts (row 3 becomes 3.1, 3.2 …).

### 4. Check and fix

Each row gets a status, shown as a colored badge in the table and the same color on the map:

| Status | Meaning |
|---|---|
| **High** | A clear match, such as "Valencia between 16th and 17th" |
| **Medium** | Probably right, but worth a look: an address, a long stretch, a spelling the matcher corrected |
| **Low** | A guess: only one end named, more than two streets, a corner the text doesn't quite say |
| **No match** | Nothing found, or only a street name with many blocks |
| **Fixed** | Picked by hand in Fix |

**Needs a look** (the first chip) lists the medium, low and no-match rows, plus any marked **?**. Under each row's Fix button:

- **✓ (OK):** you checked it and it's right. It leaves Needs a look, and Save to Airtable writes `OK`.
- **? (Needs confirmation):** someone needs to confirm it. It stays in Needs a look, and Save to Airtable writes `Needs confirmation`.

**Fix** (step 3 in the left column, and it stays at the top while you work) picks the right place on the map:

- **Streets:** click blocks or intersections to add them; click again to take one out. Zoom in to click intersections.
- **Parcels:** click lots to add them, for a parking lot or a building.
- **Point:** drop a point anywhere.
- **Place:** search parks, schools, city land, landmarks and businesses (businesses show when you type a name). Click a picked place again to take it out.
- **Clear** takes out everything picked, to start the row over.
- **One place / 🚲 Ride / 🚩 Parade / 🎈 Open street:** a ride, parade or open street (a long block party like Sunday Streets) is a long string of blocks; it's saved in the `long` column and drawn dashed, dotted or in long dashes.
- **Blocks and a place together:** a row is either blocks or one place, so Use selection asks whether to add the place as another part of the row (row 11 becomes 11.1 and 11.2) or keep only one. Nothing you picked is dropped without asking.
- **No match** marks a row that can't be placed.

While a row is being fixed, its old lines are hidden, so only what's picked shows. Picking another row with changes you didn't use asks whether to keep them, and Match asks before starting over when there are fixes.

A row with no match whose text names a place ("Dolores Park") or a business by its full name gets a **Maybe …** button, which opens Fix zoomed to that place so you can check it before using it.

On the map: **Map** or **Satellite** switches the background (on Satellite, labels turn white and matched lines get a white edge). Hovering a row in the table or a line, dot or parcel on the map lights it up. Rows at exactly the same place get a count; hovering it lists them, and clicking it steps through them.

### 5. Save

- **CSV**, with the same columns the command line writes, **GeoJSON** or **Excel**.
- **Google Sheet**, when the file came from Google Drive (see below).
- **Airtable**, as a geo table linked to the records (see [Airtable](#airtable)).
- **Open in Joiner** or **Open in Block Party** passes the results on.
- The Results card can also fix misspelled streets in your own column ("Mision" → Mission) in everything Matcher saves.

## The table

- **The same columns for every table:** Project, Confirmed Location (or Location, for the column matched), Name, Org, then the description, whatever the table calls them. Block Party's "Are you applying on behalf of an organization…" shows as Org, its "Block you want to party on" as Description, and CJF's "Project Title" as Project. **Hover over a column name** to see its name in Airtable.
- **Block Party applications** have no project title, so Project reads "<street> Block Party", from the first matched street.
- **Fix and the status badge stay at the left** when the table scrolls sideways.
- **Drag a column's header** to move it; the order is kept for next time, and Reset columns puts it back.
- **Drag the divider** above the table to make it taller or shorter (arrow keys work on it too; double-click resets).
- **Search** and the chips filter the rows. **Your columns** shows or hides the file's own columns.

## Airtable

**Open from Airtable** takes a personal access token, then a base, table and view (or a pasted link). Make the token at https://airtable.com/create/tokens with `data.records:read`, `data.records:write`, `schema.bases:read` and `schema.bases:write`, and add the bases to it. The token stays in the browser tab (sessionStorage) and goes only to api.airtable.com.

**Fields to read** lists every field. Text fields (text, long text, formulas, lookups, choices) are ticked to start with, and the rest (email, phone, money, dates, files…) aren't. All, None and Text fields set them all at once, and the choice is remembered for that table in this browser. Linked-record fields are ticked too, and come through as the names of the records they link to (Matcher reads the linked table's primary field), so Green Infrastructure's Organizations and Lead Advocates show as names.

**Where a table stands:** when the table already has a geo table (a table linked to it with "geo" in its name), the loading message says how far it's got, for example:

> Block Party 2026 geo has 110 of these 123 records, last saved 2026-12-01: 80 matched, 20 checked, 10 to check. 13 records are new. 4 were edited since.

"Checked" counts rows a person marked OK, Fixed or Can't place; "to check" counts Needs review and Needs confirmation; "edited since" needs a last-modified field in the table. A table with no geo table, or none of these records in it, says it's new data.

**Save to Airtable** writes a geo table, the same shape as the Block Party 2025 and 2026 geo tables:

- One row per place (a cell naming two blocks makes two rows), linked to the record it came from. Nothing else from the source table is copied.
- `Location` (the primary field), the link, `review`, `source_text` (the whole description read), `matched_text`, `part` / `parts`, Matcher's columns (see below), `latitude` / `longitude` (the middle of the block, or the corner) and `matched_by` (Matcher and sf-blocks versions, and the date).
- **Write to** a new table (named "<table> geo"; Airtable adds the link field to the source table too) or an existing one. Matcher adds any field an existing table is missing, including the link.

**review** says who has looked at a row:

| review | Set by | Re-runs |
|---|---|---|
| Matched | Matcher (high confidence) | replaced |
| Needs review | Matcher (everything else) | replaced |
| Fixed | Fix in Matcher, or a person | kept |
| OK | ✓ in Matcher, or a person | kept |
| Can't place | No match in Fix, or a person | kept |
| Needs confirmation | ? in Matcher, or a person | kept |

**Saving again** to a geo table that already has some of these records asks: leave them and add only the new ones, or replace them. Replace never touches a record if any of its rows is Fixed, OK, Can't place or Needs confirmation, so people's checking survives.

A good routine: open the table (the message says where it stands), Match, work through Needs a look with Fix, ✓ and ?, and Save to Airtable with Replace. Then point Airmapper at the geo table to map it, and use an Airtable record review page filtered to Needs review for anything left.

OAuth, so people can sign in to Airtable instead of making a token, is planned. It needs a small server, because Airtable doesn't let a browser trade the sign-in code for a token.

### Our bases

| Base | Table | Location field | Notes |
|---|---|---|---|
| Block Party Fund 2026 | Block Party Fund 2026 | Confirmed Location | The official location; "Block you want to party on" is the applicant's description |
| CJF Grants | CJF Funding Proposals | Confirmed Location, once filled in | Added 2026-12-03; until it's filled in, Matcher uses Proposed location(s) |
| Green Infrastructure | Projects | none yet | Projects are polygons on the Green SF Now map; their CNNs and parcels will be the official record (see [Geo tables](#geo-tables)) |

## Geo tables

A geo table holds where each record is: one row per place, linked to the record in the source table (an application, a proposal, a project). Matcher writes them, and Airmapper, Block Party, Joiner and the Neighbors base read them.

**The official record is the CNNs and parcel ids.** Blocks and intersections are listed by CNN, and lots by their assessor block-lot (`mapblklot`). Everything else is derived from those and can be rebuilt: WKT, latitude / longitude, supervisor district, neighborhood. Drawn polygons, like Green Infrastructure's Felt outlines, are a useful drawing aid but not the record.

The three bases don't store this the same way yet:

| | Block Party 2026 geo | CJF Funding Proposals geo | Green Infrastructure geo |
|---|---|---|---|
| Blocks and corners | `cnn` | `cnn` | `block_cnns`, `partial_cnns`, `intersection_cnns` |
| Parcels | (none) | `parcels` | `parcels` |
| Geometry | `wkt` | `wkt` | `outline_wkt` (drawn), `elements_wkt` |
| Districts and neighborhoods | `district (matched)`, `neighborhood (matched)` … | `supervisor_district`, `nhood` | `district (matched)`, `neighborhood (matched)` … |

Making them match, with the same field names and the same rollups (`cnns`, `parcels`, `wkt`, `latitude`, `longitude`) on each source table, is planned in [issue #105](https://github.com/burritojustice/sf-blocks/issues/105). Until then, a merged view (like the Neighbors base's multi-source sync) needs a formula or rollup on each side to line the names up.

## Columns Matcher adds

`type` (block, intersection, point, place or parcel), `cnn` (the blocks or corners, separated by ;), `nearby_cnns` (for corners and places: the blocks touching them), `street`, `from_street`, `to_street`, `address_low` / `address_high` / `address_ranges`, `supervisor_district`, `nhood`, `wkt` (WGS84: lines for blocks, points for corners and points, polygons for places), `confidence` (high, medium, low, none, or manual when fixed), `method` (how it was found), `notes` (what the matcher was unsure of) and `long` (ride, parade or open street, for a long string of blocks; empty for one place). Rows with parcels add `parcels` and `parcel_addresses`.

## For developers

| File | What it does |
|---|---|
| `index.html` | The page: Load, What to match, Results, the map and the table |
| `matcher.js` | Reading files and links, guessing columns, sending rows to the worker in batches, the map, the table, fixing on the map, saving |
| `worker.js` | Loads Pyodide and the scripts, and runs `match_rows`, `match_features`, `manual` and `suggest_columns` |
| `google-drive.js` | Signing in to Google, Google's file picker, and reading a Google Sheet or a Drive file. Self-contained, so other pages can copy it |
| `airtable.js` | Reading an Airtable table or view, and writing a geo table back, with a personal access token. Self-contained, like `google-drive.js` |
| `google.json` | Google Drive settings for each site Matcher runs on |
| `matcher.css` | Styles |

Libraries, pinned: MapLibre GL 5.16.0, PapaParse 5.4.1, SheetJS 0.20.3 (from SheetJS's own CDN; the npm copy is out of date), Pyodide 314.0.7, with Pyodide 0.27.7 as the fallback for Safari 18, where 314 crashes while starting.

For testing without the CDN, `?pyodide=<url>/` loads Pyodide from another copy; a comma-separated list tries each in turn.

**Save to Google Sheet** appears when the file came from Google Drive as a Sheet. It writes a new tab named after the original ("Intersections matched"), with the same rows as Save CSV; if that tab exists, it asks before replacing it. The other choice adds Matcher's columns (`Matcher: CNN`, `Matcher: type`, street, from, to, confidence, notes) to the right of the original tab, one row per row. Before writing, it reads the tab again and changes nothing if the header, the number of rows or the matched columns differ from what was loaded. Saving again reuses those columns.

**Parcels** come from `data/Land_Use_with_Active_Parcel_Information.pmtiles` (PMTiles 4.5.0 reads it): drawn from zoom 15 with the Parcels button and while picking parcels in the fix bar, and decoded at zoom 15 (`ParcelTiles`, `decodeMVT`, the same reader as Block Party's) to list the lots inside polygons. A lot is inside when the middle of its outline is. Rows get `parcels` / `parcel_addresses`; polygon rows of `type` parcel add `blklot`, `landuse` and `homes`. Testing needs a server that answers range requests.

**Points and places:** the fix bar's **Point** drops a point anywhere, and **Place** searches parks, schools, city-owned land and landmarks (`data/layers/lands.geojson`, `schools.geojson`, `data/search/landmarks.json`). A row with no match gets a "Maybe <place>" button when its text names one ("Dolores Park" → Mission Dolores Park). Either one gives the row `type` point or place, its WKT (a point, or the place's outline), the nearest block in `nearby_cnns`, and confidence manual. The matcher itself never returns these, so Matcher's own results still match the command line's.

**Learning:** rows fixed on the map can be shared as test cases (`tests/corrections/`, see its README). A point or place fix goes in as "no match", since the right answer for the street matcher is that it isn't a street.

**Open in Joiner** and **Open in Block Party** pass the results on. Joiner is on the same site, so Matcher opens it, waits for it to start, and hands it the results GeoJSON with `window.Joiner.loadFile`, as if the file had been dropped there; from another site (a local copy, say) it saves the GeoJSON for you to drop instead. Block Party gets the matched blocks and intersections in its link (`#cnn=…`). `?joiner=<url>` and `?blockparty=<url>` point the buttons at other copies.

**Column names:** `roleCols()` finds the Project, Confirmed Location, Name, Org and description columns by their names (`WHO`, `LOCATION_RE`, `DESC_RE`), and `tableCols()` shows them under those names and in that order, with the original name in the header's tooltip. `atStatus()` builds the where-it-stands message from the geo table's `review` and `matched_by`.

**Testing:** Playwright doesn't intercept a worker's requests, so serve Pyodide locally and open `matcher/?pyodide=<local url>/`. Airtable is mocked with `page.route` on `api.airtable.com` (answer the CORS preflight). Matcher's saved CSV should equal the command line's output.

## Google Drive

**Open from Google Drive** uses Google's file picker. It asks only for the `drive.file` permission, which lets the page open the files the person picks and nothing else in their Drive. Google treats that as a non-sensitive permission, so the app doesn't need Google's security review. The sign-in lasts up to an hour, stays in that browser tab, and never goes through a server of ours.

It needs three values from a Google Cloud project, one set per site, in `google.json`:

| Value | What it is | Where it comes from |
|---|---|---|
| `clientId` | The OAuth client, for signing in | Google Auth Platform › Clients; ends in `.apps.googleusercontent.com` |
| `apiKey` | The key for Google's file picker | APIs & Services › Credentials; starts with `AIza` |
| `appId` | The project **number** (all digits), not the project ID | Cloud overview › Dashboard, or IAM & Admin › Settings. It's also the digits at the start of the client ID |

They're public, not secrets: they identify the app to Google, and Google only accepts them from the sites listed in the steps below.

### Setting it up

The console has two areas for this. Sign-in settings live in **Google Auth Platform**; turning on APIs and making the key live in **APIs & Services**. The quickest way to any page below is to type its name in the search bar at the top of the console.

1. **Pick or create a project.** Use the project menu at the top left (it may say "My First Project"). The name doesn't matter to Matcher.

2. **Turn on three APIs.** Search for each one, open it, and click **Enable**:
   - Google Picker API
   - Google Drive API
   - Google Sheets API

3. **Google Auth Platform** (search "Google Auth Platform"; the first visit asks you to **Get started**):
   - **Branding:** what people see on the Google sign-in window. Keep it simple, because anything extra here can start Google's brand check, which this app doesn't need:
     - **App name:** one name, such as "sf-blocks tools". Not a list ("Matcher, Joiner, Block Party" was rejected), and it should match the name on the home page.
     - **Support email** and **developer contact email**.
     - **Logo:** leave it off. A logo is what makes Google verify the brand.
     - **App home page:** a page that actually loads and says what the app is, such as `https://burritojustice.github.io/sf-blocks/matcher/`. Not the bare `https://burritojustice.github.io`, which has no page and shows a 404.
     - **Privacy policy / terms of service links:** optional without a logo. If you add a privacy policy, it has to be a different page from the home page, publicly readable, and say what the app does with Google data.
     - **Authorized domains:** `burritojustice.github.io`.
   - **Audience:** **External**. While the status is **Testing**, only the people listed under **Test users** can sign in, so add yourself. When it works, click **Publish app** so anyone can sign in. With only `drive.file`, Google doesn't review the app.
   - **Verification Center:** don't submit anything. If Google lists branding "issues" (home page unresponsive, not registered to you, no privacy policy, name doesn't match), they're about the brand check; fix the name and home page as above, remove the logo, and sign-in works without it.
   - **Data Access › Add or remove scopes:** find `.../auth/drive.file` (Google Drive API: "See, edit, create, and delete only the specific Google Drive files you use with this app"), tick it, and **Update**, then **Save**.
   - **Clients › Create client:** type **Web application**, any name. Under **Authorized JavaScript origins** add `https://burritojustice.github.io` (just the site, no path or trailing slash), plus `http://localhost:8000` if you test locally. Leave **Authorized redirect URIs** empty. **Create**, then copy the **Client ID**.

4. **API key.** Search "Credentials" and open **Credentials (APIs & Services)**; it isn't under Google Auth Platform. Click **+ Create credentials › API key**, then open the new key (or **Edit API key**) and set:
   - **Application restrictions:** **Websites**, with these three entries:
     - `https://burritojustice.github.io/*`
     - `https://docs.google.com/*` (the picker runs in a frame from docs.google.com; without it the picker says the key is invalid)
     - `http://localhost:8000/*` if you test locally
   - **API restrictions:** **Restrict key**, and pick **Google Picker API**.

   **Save** and copy the key. Restrictions can take a few minutes to take effect.

5. **Project number.** Open **Cloud overview › Dashboard** (or **IAM & Admin › Settings**) and copy **Project number**. It's all digits. The **Project ID** (letters, like `project-6899…`) is a different value and won't work.

6. **Put them in `google.json`** under the site and ship it as an sf-blocks release. The same values work for `http://localhost:8000` if you added it in steps 3 and 4:

```json
"https://burritojustice.github.io": { "clientId": "1234567890-abc….apps.googleusercontent.com", "apiKey": "AIza…", "appId": "1234567890" }
```

### If it doesn't work

| What you see | Usually means |
|---|---|
| No **Open from Google Drive** button | `google.json` has no complete entry for this site (all three values, and the site exactly as it appears in the address bar) |
| "Error 400: redirect_uri_mismatch" or "origin_mismatch" in the sign-in window | The site isn't in the client's **Authorized JavaScript origins** |
| Verification Center lists home page, privacy policy or app name issues | A brand check started, usually from a logo. Remove the logo, use one app name and a home page that loads (step 3, Branding) |
| "Access blocked: … has not completed the Google verification process" | The app is in **Testing** and you're not a test user; add yourself or **Publish app** |
| The picker opens but says the API key is invalid | The key's website list is missing the site or `https://docs.google.com/*`, or the Picker API isn't enabled |
| The picker shows files but opening one fails with 403 | The Drive or Sheets API isn't enabled, or `appId` is the project ID instead of the project number |

Another organization running its own copy makes its own project and adds its own site.

Next step, not built yet: writing the matched columns back to the Sheet, to a new tab. That needs the Sheets write permission for the picked file, which `drive.file` already covers.
