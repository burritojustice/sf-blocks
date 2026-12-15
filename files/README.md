# sf-blocks files

A Cloudflare Worker, **sf-blocks-files**, that serves big built files from the R2 bucket `sf-blocks-raw` so they don't go into git every week. Live at https://sf-blocks-files.hubgit-534.workers.dev/.

- Only names matching `FILES` in `worker.js` are served: `curbs/latest/*.pmtiles` and `curbs/<date>/*.pmtiles` (the curb zone tiles from the **Curb facts** Action), and `assessor/build/latest/` or `assessor/build/<date>/`: `assessor_lots.pmtiles` and `blocks/<block>.json` (from the **Assessor build** Action, #233). The raw downloads next to them aren't served.
- Read only (GET, HEAD), with Range requests, which PMTiles needs.
- CORS for burritojustice.github.io, civic-joy-fund.github.io and localhost.
- `latest` files are cached an hour, dated ones a week.

Deploy: upload `worker.js` as the module `worker.js` of the Worker `sf-blocks-files`, with an R2 binding `RAW` to `sf-blocks-raw` (Cloudflare dashboard, or the API's `PUT /accounts/{id}/workers/scripts/sf-blocks-files`). The R2 bucket itself stays private. Only `If-Match` is passed to R2 as a condition (412 when the file changed); a browser's `If-None-Match` gets 304 when nothing changed, and `If-Modified-Since` is ignored.
