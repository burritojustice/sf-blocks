// sf-blocks files: serves big built files (map tiles) from the R2 bucket sf-blocks-raw, so they don't go into
// git every week. Only names matching FILES are served, read-only, with Range requests (PMTiles needs them)
// and CORS for the sites that use them. Deployed as the Worker "sf-blocks-files" with an R2 binding RAW to
// sf-blocks-raw; see files/README.md.
const FILES = /^(curbs\/(latest|\d{4}-\d{2}-\d{2})\/[a-z0-9_]+\.pmtiles|assessor\/build\/(latest|\d{4}-\d{2}-\d{2})\/(assessor_lots\.pmtiles|blocks\/[0-9A-Z]{4,6}\.json))$/;
const ORIGINS = [/^https:\/\/burritojustice\.github\.io$/, /^https:\/\/civic-joy-fund\.github\.io$/, /^http:\/\/localhost(:\d+)?$/, /^http:\/\/127\.0\.0\.1(:\d+)?$/];

function cors(req, h = new Headers()) {
  const o = req.headers.get('Origin');
  if (o && ORIGINS.some(r => r.test(o))) {
    h.set('Access-Control-Allow-Origin', o);
    h.set('Vary', 'Origin');
    h.set('Access-Control-Allow-Headers', 'Range, If-Match, If-None-Match');
    h.set('Access-Control-Expose-Headers', 'ETag, Content-Range, Content-Length, Accept-Ranges');
    h.set('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS');
  }
  return h;
}

export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(req) });
    if (req.method !== 'GET' && req.method !== 'HEAD') return new Response('Read only', { status: 405, headers: cors(req) });
    const key = decodeURIComponent(new URL(req.url).pathname.slice(1));
    if (!FILES.test(key)) return new Response('Not here', { status: 404, headers: cors(req) });
    // Only If-Match goes to R2 as a condition (412 when the file changed under a reader). If-None-Match and
    // If-Modified-Since are a browser revalidating its cache (Safari does it on Range requests): those get 304
    // when nothing changed, never 412.
    const ifMatch = req.headers.get('If-Match'), cond = new Headers(); if (ifMatch) cond.set('If-Match', ifMatch);
    const obj = await env.RAW.get(key, { range: req.headers, onlyIf: cond });
    if (!obj) return new Response('Not found', { status: 404, headers: cors(req) });
    const h = cors(req);
    obj.writeHttpMetadata(h);
    h.set('ETag', obj.httpEtag);
    h.set('Accept-Ranges', 'bytes');
    h.set('Cache-Control', key.includes('/latest/') ? 'public, max-age=3600' : 'public, max-age=604800, immutable');
    if (!('body' in obj)) return new Response(null, { status: 412, headers: h });   // If-Match failed
    const inm = req.headers.get('If-None-Match'), bare = t => t.trim().replace(/^W\//, '');
    if (inm && inm.split(',').some(t => t.trim() === '*' || bare(t) === bare(obj.httpEtag))) return new Response(null, { status: 304, headers: h });
    let status = 200;
    if (obj.range && req.headers.has('Range')) {
      const r = obj.range, offset = 'suffix' in r ? obj.size - r.suffix : r.offset || 0, length = 'suffix' in r ? r.suffix : r.length ?? obj.size - offset;
      h.set('Content-Range', `bytes ${offset}-${offset + length - 1}/${obj.size}`);
      h.set('Content-Length', String(length));
      status = 206;
    } else h.set('Content-Length', String(obj.size));
    return new Response(req.method === 'HEAD' ? null : obj.body, { status, headers: h });
  },
};
