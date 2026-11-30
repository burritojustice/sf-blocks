# Matcher

https://burritojustice.github.io/sf-blocks/matcher/

Match free-text street descriptions (Mission between 1st and Fremont), intersections (Geary and 27th) as well as polygons to San Francisco blocks (CNNs) in the browser. Drop in a CSV, Excel workbook or GeoJSON, paste a link or rows, check the results on a map, fix the ones that need it, and save a CSV, GeoJSON or Excel file.

It runs sf-blocks' own `scripts/match_blocks.py` and `scripts/match_polygons.py` with [Pyodide](https://pyodide.org), so its answers are the command line's answers. Files stay in the browser.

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

**Spelling:** when the matcher reads a misspelled street ("Mision" as Mission), the Results card offers to fix the spelling in the person's own column too, in everything Matcher saves.

**Save to Google Sheet** appears when the file came from Google Drive as a Sheet. It writes a new tab named after the original ("Intersections matched"), with the same rows as Save CSV; if that tab exists, it asks before replacing it. The other choice adds Matcher's columns (`Matcher: CNN`, `Matcher: type`, street, from, to, confidence, notes) to the right of the original tab, one row per row. Before writing, it reads the tab again and changes nothing if the header, the number of rows or the matched columns differ from what was loaded. Saving again reuses those columns.

**Parcels** come from `data/Land_Use_with_Active_Parcel_Information.pmtiles` (PMTiles 4.5.0 reads it): drawn from zoom 15 with the Parcels button and while picking parcels in the fix bar, and decoded at zoom 15 (`ParcelTiles`, `decodeMVT`, the same reader as Block Party's) to list the lots inside polygons. A lot is inside when the middle of its outline is. Rows get `parcels` / `parcel_addresses`; polygon rows of `type` parcel add `blklot`, `landuse` and `homes`. Testing needs a server that answers range requests.

**Points and places:** the fix bar's **Point** drops a point anywhere, and **Place** searches parks, schools, city-owned land and landmarks (`data/layers/lands.geojson`, `schools.geojson`, `data/search/landmarks.json`). A row with no match gets a "Maybe <place>" button when its text names one ("Dolores Park" → Mission Dolores Park). Either one gives the row `type` point or place, its WKT (a point, or the place's outline), the nearest block in `nearby_cnns`, and confidence manual. The matcher itself never returns these, so Matcher's own results still match the command line's.

**Learning:** rows fixed on the map can be shared as test cases (`tests/corrections/`, see its README). A point or place fix goes in as "no match", since the right answer for the street matcher is that it isn't a street.

**Open in Joiner** and **Open in Block Party** pass the results on. Joiner is on the same site, so Matcher opens it, waits for it to start, and hands it the results GeoJSON with `window.Joiner.loadFile`, as if the file had been dropped there; from another site (a local copy, say) it saves the GeoJSON for you to drop instead. Block Party gets the matched blocks and intersections in its link (`#cnn=…`). `?joiner=<url>` and `?blockparty=<url>` point the buttons at other copies.

## Airtable

**Open from Airtable** takes a personal access token, then a base, table and view (or a pasted Airtable link), and loads the records as rows. **Fields to read** lists every field: text fields (text, long text, formulas, lookups, choices) are ticked to start with, and the rest (email, phone, money, dates, files…) aren't; All, None and Text fields set them all at once, and the choice is remembered for that table in this browser. Linked-record fields are left out (they'd come through as record ids). The token stays in the browser tab (sessionStorage) and goes only to api.airtable.com.

Make the token at https://airtable.com/create/tokens with `data.records:read`, `data.records:write`, `schema.bases:read` and `schema.bases:write`, and add the bases to it.

**Save to Airtable** writes a geo table, the same shape as the Block Party 2025 and 2026 geo tables:

- One row per place (a cell naming two blocks makes two rows), linked to the record it came from. Nothing else from the source table is copied.
- `Location` (the primary field), the link, `review`, `source_text` (the whole description read), `matched_text`, `part` / `parts`, Matcher's columns (`type`, `cnn`, `nearby_cnns`, streets, addresses, `supervisor_district`, `nhood`, `wkt`, `confidence`, `method`, `notes`), `latitude` / `longitude` (the middle of the block, or the corner) and `matched_by` (Matcher and sf-blocks versions, and the date).
- **Write to** a new table (named "<table> geo"; Airtable adds the link field to the source table too) or an existing one. Matcher adds any field an existing table is missing, including the link.
- **review:** Matcher sets *Matched* (high confidence) or *Needs review* (everything else), and *Fixed* or *Can't place* for rows fixed on the map. A person sets *OK*, *Fixed* or *Can't place* after checking.
- **Saving again:** records already in the geo table are left alone, or, if asked, their rows are replaced, except those a person marked OK, Fixed or Can't place.

Point Airmapper at the geo table to map it, and use an Airtable record review page filtered to *Needs review* to work through the rest.

OAuth, so people can sign in to Airtable instead of making a token, is planned. It needs a small server, because Airtable doesn't let a browser trade the sign-in code for a token.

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
