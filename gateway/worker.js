// CORS gateway: a Cloudflare Worker that lets our pages read APIs and sites that don't send CORS
// headers. Ask for https://<worker>/<host>/<path>?<query>; it fetches https://<host>/<path>?<query>,
// caches the answer and adds Access-Control-Allow-Origin for our own sites.
// Not an open proxy: only the hosts and paths in HOSTS, only GET and HEAD. See README.md.

const HOSTS = {
    // SFMTA Digital Curb (CDS 1.1). Zones change rarely; rules sometimes answer "not found" at random.
    'services.sfmta.com': { paths: [/^\/streets\/curbs\/(zones|policies|areas|spaces|objects)(\/[\w-]+)?\/?$/], ttl: 3600, ttlFor: [[/\/policies\//, 86400]], retry: { status: [404, 429, 500, 502, 503, 504], times: 3 } },
    // Who's On First Spelunker: descendant lists, their facets, and summaries (Descender).
    'spelunker.whosonfirst.org': { paths: [/^\/id\/\d+(\/descendants(\/facets)?|\/spr)?\/?$/], ttl: 86400 },
};

// Browsers on these origins get the CORS header. Requests with no Origin (scripts, curl) are answered too.
const ORIGINS = [
    /^https:\/\/burritojustice\.github\.io$/,
    /^https:\/\/civic-joy-fund\.github\.io$/,
    /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/,
];

const UA = 'sf-blocks CORS gateway (+https://github.com/burritojustice/sf-blocks/tree/main/gateway)';

function cors(origin) {
    const h = { 'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS', 'Access-Control-Allow-Headers': 'Accept, Content-Type', 'Access-Control-Max-Age': '86400', 'Access-Control-Expose-Headers': 'X-Gateway-Cache, X-Gateway-Tries', Vary: 'Origin' };
    if (origin && ORIGINS.some(r => r.test(origin))) h['Access-Control-Allow-Origin'] = origin;
    return h;
}

function say(status, text, origin) {
    return new Response(text + '\n', { status, headers: { ...cors(origin), 'Content-Type': 'text/plain; charset=utf-8' } });
}

const wait = ms => new Promise(r => setTimeout(r, ms));

export default {
    async fetch(request, env, ctx) {
        const origin = request.headers.get('Origin');
        if (origin && !ORIGINS.some(r => r.test(origin))) return say(403, 'origin not allowed', origin);
        if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(origin) });
        if (request.method !== 'GET' && request.method !== 'HEAD') return say(405, 'GET and HEAD only', origin);

        const url = new URL(request.url);
        if (url.pathname === '/' || url.pathname === '') {
            return say(200, 'CORS gateway. Hosts: ' + Object.keys(HOSTS).join(', ') + '. Ask for /<host>/<path>?<query>.', origin);
        }
        const m = url.pathname.match(/^\/([a-z0-9.-]+)(\/.*)?$/i);
        const host = m && m[1].toLowerCase(), path = (m && m[2]) || '/';
        const rule = host && HOSTS[host];
        if (!rule) return say(404, 'host not allowed', origin);
        if (!rule.paths.some(r => r.test(path))) return say(404, 'path not allowed', origin);

        const target = 'https://' + host + path + url.search;
        const ttl = ((rule.ttlFor || []).find(([r]) => r.test(path)) || [, rule.ttl])[1];
        const cache = caches.default, key = new Request(target, { method: 'GET' });
        let res = await cache.match(key), how = 'HIT', tries = 0;
        if (!res) {
            how = 'MISS';
            const times = rule.retry ? rule.retry.times : 1;
            for (tries = 1; ; tries++) {
                res = await fetch(target, { headers: { 'User-Agent': UA, Accept: request.headers.get('Accept') || '*/*' } });
                if (!rule.retry || !rule.retry.status.includes(res.status) || tries >= times) break;
                const after = +res.headers.get('Retry-After');
                await wait(res.status === 429 ? Math.min((after || 2) * 1000, 8000) : 400 * tries);
            }
            if (res.ok) {
                const keep = new Response(res.body, res);
                keep.headers.set('Cache-Control', 'public, max-age=' + ttl);
                ['Set-Cookie', 'Access-Control-Allow-Origin'].forEach(h => keep.headers.delete(h));
                ctx.waitUntil(cache.put(key, keep.clone()));
                res = keep;
            }
        }
        const headers = new Headers(cors(origin));
        headers.set('Content-Type', res.headers.get('Content-Type') || 'application/octet-stream');
        headers.set('Cache-Control', 'public, max-age=' + Math.min(ttl, 3600));
        headers.set('X-Gateway-Cache', how);
        if (tries) headers.set('X-Gateway-Tries', String(tries));
        return new Response(request.method === 'HEAD' ? null : res.body, { status: res.status, headers });
    },
};
