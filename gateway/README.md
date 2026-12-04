# CORS gateway

A Cloudflare Worker that lets our pages read APIs and sites that don't send CORS headers, so a browser on another site can't read them directly.

Live at https://cors.hubgit-534.workers.dev (deployed 2026-12-04).

## Using it

Put the host and path after the gateway's address:

```
https://cors.hubgit-534.workers.dev/<host>/<path>?<query>
```

For example, SFMTA's curb zones for one block:

```
https://cors.hubgit-534.workers.dev/services.sfmta.com/streets/curbs/zones?min_lat=37.758&max_lat=37.759&min_lng=-122.422&max_lng=-122.421
```

## What it lets through

It isn't an open proxy:

- **Hosts and paths:** only those listed in `HOSTS` in `worker.js`. Anything else gets 404.
- **Methods:** GET and HEAD only.
- **Origins:** browsers on burritojustice.github.io, civic-joy-fund.github.io and localhost get the CORS header. Other sites get 403. Requests with no Origin, from scripts or curl, are answered too.

| Host | Paths | Cached for | Notes |
|---|---|---|---|
| `services.sfmta.com` | `/streets/curbs/zones`, `policies`, `areas`, `spaces`, `objects` | 1 hour (rules: 1 day) | Retries up to 3 times on "not found", rate limits (429, waiting as long as SFMTA asks) and server errors, since SFMTA's rules sometimes answer "not found" at random. |
| `spelunker.whosonfirst.org` | `/id/<id>`, `/descendants`, `/descendants/facets`, `/spr` | 1 day | Descender's lists. |

Answers carry `X-Gateway-Cache` (HIT or MISS) and `X-Gateway-Tries`.

## Adding a host

Add an entry to `HOSTS` with its allowed paths (regular expressions), `ttl` in seconds, and optionally `ttlFor` (per-path cache times) and `retry`. Then redeploy the Worker (the `cors` script in the Cloudflare account) with the new `worker.js`. Keep the paths narrow: list only what a page needs.
