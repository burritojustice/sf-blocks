#!/usr/bin/env python3
# sf-blocks 2026.12.04.13: master copy, ported from civic-joy-fund/joiner's scripts/get_layers.mjs (v42).
"""Build the boundary sets in data/boundaries/ from DataSF (or local files) for Joiner, Block Party and
anything else that joins to San Francisco's areas.

    python3 scripts/get_layers.py                      all layers in data/boundaries/sources.json
    python3 scripts/get_layers.py zip_codes ...        just these layers
    python3 scripts/get_layers.py --file zip_codes=~/Downloads/SF_ZIP_Codes.geojson
                                                       use a file you exported instead of downloading
    python3 scripts/get_layers.py --check              re-validate the files already in data/boundaries

Each layer in sources.json comes from one of:
  dataset      a DataSF (Socrata) dataset id, downloaded as GeoJSON from the portal
  localFiles   GeoJSON files already in this repo (Who's on First, in data/uploads/wof/); with "keepFirst",
               a name that comes again in a later file is skipped (current WOF records before unverified)
  dissolve     another layer's features merged by a shared property ({from, by}: precincts into districts)

With a dataset, "select" and "where" (SoQL) narrow the download, which then comes in pages of 50,000
(active parcels: 228k), and "dissolveBy" merges the downloaded features by one of their own fields before
cleaning (parcels into assessor blocks), keeping any "dissolveKeep" fields from the first feature of each group. --file can stand in for the download (one file, or several
joined with commas).

Cleaning: keeps only the configured properties, sets feature.id to the join key, rounds coordinates
(6 decimals, about 10 cm), merges duplicate keys into one MultiPolygon when the layer allows it, and
sorts features by key so reruns produce small diffs. Dates like 2022-01-01T00:00:00.000 become
2022-01-01.

bbox: the FeatureCollection's "bbox" covers only polygon parts that touch mainlandBbox, so fitting the
map to a layer doesn't zoom out to the Farallones (part of District 4 and one census tract). The full
extent is kept as "extent". Regional layers use their whole extent.

Writes data/boundaries/<id>.geojson (one feature per line) and the manifest data/boundaries/index.json,
which the apps read. Output is byte-for-byte what get_layers.mjs wrote for the same input, apart from
the "retrieved" date and the manifest's _doc line. Standard library only.
"""
import json, math, re, sys, unicodedata, urllib.parse, urllib.request
from datetime import date
from functools import cmp_to_key
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'boundaries'
CONFIG_FILE = OUT / 'sources.json'
SODA_LIMIT = 50000


def die(msg):
    print('error: ' + msg, file=sys.stderr)
    sys.exit(1)


# ── JSON written the way JavaScript's JSON.stringify writes it ──────────────────────────────────────
# Python and JavaScript both print the shortest float that reads back the same, but differ on whole
# numbers (-122.0 vs -122) and exponents (1e-05 vs 0.00001), so numbers are formatted here.

def js_num(x):
    if isinstance(x, bool):
        return 'true' if x else 'false'
    if isinstance(x, int):
        return str(x)
    if not math.isfinite(x):
        return 'null'
    if x == 0:
        return '0'
    if x.is_integer() and abs(x) < 1e21:
        return str(int(x))
    r = repr(x)
    if 'e' not in r:
        return r
    mant, exp = r.split('e')
    exp = int(exp)
    if -7 <= exp < 21:                       # JS uses plain notation here; Python switched to e-notation
        sign = '-' if mant.startswith('-') else ''
        digits = mant.lstrip('-').replace('.', '')
        point = 1 + exp                      # position of the decimal point within digits
        if point <= 0:
            s = '0.' + '0' * -point + digits
        elif point >= len(digits):
            s = digits + '0' * (point - len(digits))
        else:
            s = digits[:point] + '.' + digits[point:]
        return sign + s
    return f"{mant}e{'+' if exp > 0 else '-'}{abs(exp)}"


def js_str(v):
    """String(v) in JavaScript"""
    if v is None:
        return 'null'
    if isinstance(v, (bool, int, float)):
        return js_num(v)
    return str(v)


def stringify(v, indent=None, _level=0):
    if v is None:
        return 'null'
    if isinstance(v, (bool, int, float)):
        return js_num(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, (list, tuple)):
        if not v:
            return '[]'
        items = [stringify(x, indent, _level + 1) for x in v]
    elif isinstance(v, dict):
        if not v:
            return '{}'
        items = [json.dumps(str(k), ensure_ascii=False) + (': ' if indent else ':') + stringify(x, indent, _level + 1)
                 for k, x in v.items()]
    else:
        raise TypeError(type(v))
    o, c = ('[', ']') if isinstance(v, (list, tuple)) else ('{', '}')
    if not indent:
        return o + ','.join(items) + c
    pad, inner = ' ' * indent * _level, ' ' * indent * (_level + 1)
    return o + '\n' + ',\n'.join(inner + i for i in items) + '\n' + pad + c


def js_len(s):
    """String length in UTF-16 code units, as JavaScript counts it"""
    return len(s.encode('utf-16-le')) // 2


# ── sort order: Intl.Collator('en', {numeric: true}) ────────────────────────────────────────────────
# ICU's root order: spaces, then punctuation, symbols, digits (compared as numbers), letters. Case and
# accents only break ties ('base' sensitivity ignores them entirely).
PUNCT = "_-,;:!?.'\"()[]{}@*/\\&#%`^+<=>|~$"


def _units(s):
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch.isdigit():
            j = i
            while j < len(s) and s[j].isdigit():
                j += 1
            out.append((3, int(s[i:j]), ''))
            i = j
            continue
        base = ''.join(c for c in unicodedata.normalize('NFD', ch) if not unicodedata.combining(c))
        if ch.isspace():
            out.append((0, 0, ch))
        elif base.isalpha():
            out.append((4, 0, base.casefold()))
        elif ch in PUNCT:
            out.append((1, PUNCT.index(ch), ''))
        else:
            out.append((2, ord(ch), ''))
        i += 1
    return out


def _ties(s):
    """what 'variant' sensitivity compares once the base letters and numbers are equal: accents, then
    case (lowercase first). Leading zeros never count ("09" and "9" are equal; input order stays)."""
    accents, case = [], []
    for ch in re.sub(r'\d+', '', s):
        accents.append(''.join(c for c in unicodedata.normalize('NFD', ch) if unicodedata.combining(c)))
        case.append(ch.isupper())
    return accents, case


def collate(a, b, tiebreak):
    ua, ub = _units(a), _units(b)
    if ua != ub:
        return -1 if ua < ub else 1
    if not tiebreak or a == b:
        return 0
    ta, tb = _ties(a), _ties(b)
    return 0 if ta == tb else -1 if ta < tb else 1


natural_key = cmp_to_key(lambda a, b: collate(a, b, False))    # sensitivity: 'base', as get_layers.mjs
locale_key = cmp_to_key(lambda a, b: collate(a, b, True))      # localeCompare, as JoinKit's dissolve


# ── geometry helpers ────────────────────────────────────────────────────────────────────────────────
def jround(n, p):
    """Math.round(n * 10^p) / 10^p (halves round up, as in JavaScript)"""
    f = 10 ** p
    return math.floor(n * f + 0.5) / f


def clean_ring(ring, p):
    out = []
    for c in ring:
        pt = [jround(c[0], p), jround(c[1], p)]
        if not out or out[-1][0] != pt[0] or out[-1][1] != pt[1]:
            out.append(pt)
    if out and (out[0][0] != out[-1][0] or out[0][1] != out[-1][1]):
        out.append([out[0][0], out[0][1]])
    return out if len(out) >= 4 else None


def to_polygons(geom, p):
    """always a list of polygons (MultiPolygon coordinates)"""
    if not geom:
        return []
    t = geom.get('type')
    polys = [geom['coordinates']] if t == 'Polygon' else geom['coordinates'] if t == 'MultiPolygon' else None
    if polys is None:
        raise ValueError(f'expected Polygon/MultiPolygon, got {t}')
    out = []
    for rings in polys:
        cleaned = [r for r in (clean_ring(r, p) for r in rings) if r]
        if cleaned:
            out.append(cleaned)
    return out


def empty_bbox():
    return [math.inf, math.inf, -math.inf, -math.inf]


def extend_bbox(b, ring):
    for x, y in ((c[0], c[1]) for c in ring):
        if x < b[0]: b[0] = x
        if y < b[1]: b[1] = y
        if x > b[2]: b[2] = x
        if y > b[3]: b[3] = y
    return b


def intersects(a, b):
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


def bboxes(features, mainland):
    extent, view, offshore = empty_bbox(), empty_bbox(), 0
    for f in features:
        for poly in f['geometry']['coordinates']:
            pb = extend_bbox(empty_bbox(), poly[0])
            extend_bbox(extent, poly[0])
            if intersects(pb, mainland):
                extend_bbox(view, poly[0])
            else:
                offshore += 1
    return extent, (view if math.isfinite(view[0]) else extent), offshore


# ── dissolve: JoinKit 0.3's dissolve, ported ────────────────────────────────────────────────────────
# Shared edges cancel and the rest are chained into rings. Neighbors must share vertices exactly (true
# of files cut from one map); otherwise the group falls back to a MultiPolygon of its members.
def pt_key(p):
    return f'{p[0]:.7f},{p[1]:.7f}'


def signed_area(ring):
    a = 0.0
    for i in range(len(ring) - 1):
        a += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1]
    return a / 2


def polys_of(g):
    if not g:
        return []
    return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates'] if g['type'] == 'MultiPolygon' else []


def ring_contains(ring, x, y):
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi, xj, yj = ring[i][0], ring[i][1], ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def dissolve_geometries(geoms):
    polys = [p for g in geoms for p in polys_of(g)]
    if len(polys) <= 1:
        return {'type': 'Polygon', 'coordinates': polys[0]} if polys else None
    edges = {}
    for poly in polys:
        for r, ring in enumerate(poly):
            rr = ring if (signed_area(ring) > 0) == (r == 0) else ring[::-1]    # outers CCW, holes CW
            for i in range(len(rr) - 1):
                a, b = rr[i], rr[i + 1]
                ka, kb = pt_key(a), pt_key(b)
                if ka == kb:
                    continue
                k = ka + '|' + kb if ka < kb else kb + '|' + ka
                if k in edges:
                    edges[k]['n'] += 1
                else:
                    edges[k] = {'a': a, 'b': b, 'ka': ka, 'kb': kb, 'n': 1}
    left = [e for e in edges.values() if e['n'] == 1]
    starts = {}
    for e in left:
        starts.setdefault(e['ka'], []).append(e)
    used, rings = set(), []
    for e0 in left:
        if id(e0) in used:
            continue
        ring, e, guard = [e0['a']], e0, 0
        while e is not None and id(e) not in used and guard < 1e6:
            guard += 1
            used.add(id(e))
            ring.append(e['b'])
            if e['kb'] == e0['ka']:
                break
            e = next((x for x in starts.get(e['kb'], []) if id(x) not in used), None)
        if pt_key(ring[0]) != pt_key(ring[-1]) or len(ring) < 4:
            return None
        rings.append(ring)
    outers = [[r] for r in rings if signed_area(r) > 0]
    if not outers:
        return None
    for h in (r for r in rings if signed_area(r) <= 0):
        homes = sorted((o for o in outers if ring_contains(o[0], h[0][0], h[0][1])), key=lambda o: abs(signed_area(o[0])))
        if homes:
            homes[0].append(h)
    return {'type': 'Polygon', 'coordinates': outers[0]} if len(outers) == 1 else {'type': 'MultiPolygon', 'coordinates': outers}


def dissolve(fc, prop):
    groups = {}
    for f in fc['features']:
        v = (f.get('properties') or {}).get(prop)
        if v is None or v == '':
            continue
        groups.setdefault(js_str(v), []).append(f)
    features = []
    for k in sorted(groups, key=locale_key):
        fs = groups[k]
        geom = dissolve_geometries([f['geometry'] for f in fs]) or \
            {'type': 'MultiPolygon', 'coordinates': [p for f in fs for p in polys_of(f['geometry'])]}
        features.append({'type': 'Feature', 'id': k, 'properties': {prop: k, 'name': k, 'parts': len(fs)}, 'geometry': geom})
    return {'type': 'FeatureCollection', 'features': features}


def close_gaps(fc, prop, meters=30, cell=4):
    """Fill the streets between a layer's areas ("closeGaps"; built from lots, an area is its blocks with the
    streets left out). Draws every area on a grid of cell-meter squares, grows each one outward up to
    `meters` (neighbors meet in the middle of the street; the first to arrive keeps a square), then shrinks
    the growth back wherever it reached open ground, so outer edges stay where they were and only gaps
    narrower than about twice `meters` fill. The original lots always stay in. Then traces each area's
    outline and simplifies it. One feature per area, Polygon or MultiPolygon."""
    feats = [f for f in fc['features'] if (f.get('properties') or {}).get(prop) not in (None, '')]
    keys = sorted({js_str(f['properties'][prop]) for f in feats}, key=locale_key)
    lab = {k: i + 1 for i, k in enumerate(keys)}
    pts = [pt for f in feats for p in polys_of(f['geometry']) for pt in p[0]]
    lon0, lat0 = min(x for x, _ in pts), min(y for _, y in pts)
    lon1, lat1 = max(x for x, _ in pts), max(y for _, y in pts)
    pad = meters + 3 * cell
    ox, oy = lon0 - pad / M_PER_DEG_X, lat0 - pad / M_PER_DEG_Y
    W = int(((lon1 - ox) * M_PER_DEG_X + pad) / cell) + 2
    H = int(((lat1 - oy) * M_PER_DEG_Y + pad) / cell) + 2
    N = W * H
    g = bytearray(N)
    # draw: each polygon's squares whose centers fall inside it (even-odd across its rings)
    for f in feats:
        L = lab[js_str(f['properties'][prop])]
        for poly in polys_of(f['geometry']):
            rings = [[((x - ox) * M_PER_DEG_X / cell, (y - oy) * M_PER_DEG_Y / cell) for x, y in r] for r in poly]
            ys = [y for _, y in rings[0]]
            for j in range(max(0, int(min(ys))), min(H, int(max(ys)) + 2)):
                yc, xs = j + 0.5, []
                for r in rings:
                    for (x1, y1), (x2, y2) in zip(r, r[1:]):
                        if (y1 > yc) != (y2 > yc):
                            xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
                xs.sort()
                row = j * W
                for a, b in zip(xs[::2], xs[1::2]):
                    for i in range(max(0, math.ceil(a - 0.5)), min(W, math.floor(b - 0.5) + 1)):
                        g[row + i] = L
    orig = bytes(g)
    k = max(1, round(meters / cell))

    def around(c, diag=False):
        i = c % W
        if i: yield c - 1
        if i < W - 1: yield c + 1
        if c >= W: yield c - W
        if c < N - W: yield c + W
        if diag:    # every other step also the corners, for round-ish (octagonal) growth instead of diamonds
            if c >= W and i: yield c - W - 1
            if c >= W and i < W - 1: yield c - W + 1
            if c < N - W and i: yield c + W - 1
            if c < N - W and i < W - 1: yield c + W + 1

    # grow: k steps (4 neighbors, then 8, in turn); the first area to reach a square keeps it
    front = [c for c in range(N) if g[c] and any(not g[d] for d in around(c))]
    for step in range(k):
        nxt = []
        for c in front:
            L = g[c]
            for d in around(c, step % 2 == 1):
                if not g[d]:
                    g[d] = L
                    nxt.append(d)
        front = nxt
    # shrink back: grown squares within k steps of open ground go again
    near = bytearray(N)
    front = [c for c in range(N) if not g[c]]
    for step in range(k):
        nxt = []
        for c in front:
            for d in around(c, step % 2 == 1):
                if g[d] and not near[d]:
                    near[d] = 1
                    nxt.append(d)
        front = nxt
    for c in range(N):
        if near[c] and not orig[c]:
            g[c] = 0
    # trace: each square's sides that face another value, its area on the left, chained into rings
    starts = {}
    for j in range(H):
        row = j * W
        for i in range(W):
            L = g[row + i]
            if not L:
                continue
            s = starts.setdefault(L, {})
            if j == 0 or g[row - W + i] != L: s.setdefault((i, j), []).append((i + 1, j))
            if i == W - 1 or g[row + i + 1] != L: s.setdefault((i + 1, j), []).append((i + 1, j + 1))
            if j == H - 1 or g[row + W + i] != L: s.setdefault((i + 1, j + 1), []).append((i, j + 1))
            if i == 0 or g[row + i - 1] != L: s.setdefault((i, j + 1), []).append((i, j))
    out = []
    for L in sorted(starts):
        s, rings = starts[L], []
        while s:
            a0 = next(iter(s))
            ring, a, prev = [a0], a0, None
            while True:
                ends = s.get(a)
                if not ends:
                    break
                if len(ends) > 1 and prev:
                    # where two parts touch at a corner, turn left, so they come out as separate rings
                    dx, dy = a[0] - prev[0], a[1] - prev[1]
                    ends.sort(key=lambda b: -(dx * (b[1] - a[1]) - dy * (b[0] - a[0])))
                b = ends.pop(0)
                if not ends:
                    del s[a]
                prev, a = a, b
                ring.append(b)
                if b == a0:
                    break
            if len(ring) >= 4 and ring[0] == ring[-1]:
                pts = [ring[i] for i in range(len(ring) - 1)    # drop the points along straight runs
                       if (ring[i][0] - ring[i - 1][0]) * (ring[i + 1][1] - ring[i][1]) != (ring[i][1] - ring[i - 1][1]) * (ring[i + 1][0] - ring[i][0])]
                if len(pts) >= 3:
                    r = [[ox + x * cell / M_PER_DEG_X, oy + y * cell / M_PER_DEG_Y] for x, y in pts]
                    rings.append(simplify_ring(r + [r[0]], cell * 0.75))
        outers = [[r] for r in rings if signed_area(r) > 0 and area_m2(r) >= 400]
        for h in (r for r in rings if signed_area(r) < 0 and area_m2(r) >= HOLE_M2):
            homes = sorted((o for o in outers if ring_contains(o[0], h[0][0], h[0][1])), key=lambda o: abs(signed_area(o[0])))
            if homes:
                homes[0].append(h)
        if not outers:
            continue
        key = keys[L - 1]
        parts = sum(1 for f in feats if js_str(f['properties'][prop]) == key)
        geom = {'type': 'Polygon', 'coordinates': outers[0]} if len(outers) == 1 else {'type': 'MultiPolygon', 'coordinates': outers}
        out.append({'type': 'Feature', 'id': key, 'properties': {prop: key, 'name': key, 'parts': parts}, 'geometry': geom})
    print(f'  closed gaps up to {meters} m on a {cell} m grid ({W} x {H}): {len(out)} areas')
    return {'type': 'FeatureCollection', 'features': out}


# ── one layer ───────────────────────────────────────────────────────────────────────────────────────
def load(layer, cfg, files):
    if layer['id'] in files:
        paths = files[layer['id']]
        gj = {'type': 'FeatureCollection', 'features': []}
        for path in paths:
            print(f'  reading {path}')
            gj['features'] += json.loads(path.read_text(encoding='utf-8'))['features']
        return self_dissolve(layer, gj), 'file:' + ', '.join(p.name for p in paths)
    if layer.get('dissolve'):
        src_id, by = layer['dissolve']['from'], layer['dissolve']['by']
        src = OUT / f'{src_id}.geojson'
        if not src.exists():
            raise RuntimeError(f'build "{src_id}" first (dissolve source)')
        print(f'  dissolving {src_id} by {by}')
        if layer.get('closeGaps'):
            cg = layer['closeGaps']
            return close_gaps(json.loads(src.read_text(encoding='utf-8')), by, cg.get('meters', 30), cg.get('cell', 4)), \
                f"{src_id} merged by {by}, gaps up to {cg.get('meters', 30)} m closed"
        return dissolve(json.loads(src.read_text(encoding='utf-8')), by), f'{src_id} dissolved by {by}'
    if layer.get('localFiles'):
        features = []
        for f in layer['localFiles']:
            print(f'  reading {f}')
            features += json.loads((ROOT / f).read_text(encoding='utf-8'))['features']
        return {'type': 'FeatureCollection', 'features': features}, ' + '.join(layer['localFiles'])
    if layer.get('select') or layer.get('where'):
        # a narrowed download, page by page
        q = {k: layer[k2] for k, k2 in (('$select', 'select'), ('$where', 'where')) if layer.get(k2)}
        gj, offset, first = {'type': 'FeatureCollection', 'features': []}, 0, None
        while True:
            url = f"{cfg['portal']}/resource/{layer['dataset']}.geojson?" + urllib.parse.urlencode(
                {**q, '$order': ':id', '$limit': SODA_LIMIT, '$offset': offset})
            first = first or url
            print(f'  fetching {url}')
            req = urllib.request.Request(url, headers={'Accept': 'application/geo+json, application/json'})
            with urllib.request.urlopen(req, timeout=600) as r:
                page = json.loads(r.read().decode('utf-8'))['features']
            gj['features'] += page
            if len(page) < SODA_LIMIT:
                break
            offset += SODA_LIMIT
        return self_dissolve(layer, gj, paged=True), first
    url = f"{cfg['portal']}/resource/{layer['dataset']}.geojson?$limit={SODA_LIMIT}"
    print(f'  fetching {url}')
    req = urllib.request.Request(url, headers={'Accept': 'application/geo+json, application/json'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode('utf-8')), url


# ── parcels into blocks: like dissolve, but for lots that don't share every vertex ─────────────────
# Coordinates are snapped to SNAP degrees (about 10 cm); an edge that a neighbor's corner touches part way
# along is split there, so shared edges cancel; slivers and small gaps between lots (holes under
# HOLE_M2) go; rings are simplified to SIMPLIFY_M.
SNAP, HOLE_M2, SLIVER_M2, SIMPLIFY_M = 1e-6, 2000, 20, 0.4
GAP = 25   # in SNAP units: about 2.5 m
M_PER_DEG_Y, M_PER_DEG_X = 110540, 111320 * math.cos(math.radians(37.76))


def area_m2(ring):
    return abs(signed_area(ring)) * M_PER_DEG_X * M_PER_DEG_Y


def simplify_ring(ring, tol):
    """Douglas-Peucker in meters, keeping the ring closed"""
    pts = ring[:-1]
    if len(pts) < 4:
        return ring
    sx, sy = M_PER_DEG_X, M_PER_DEG_Y
    keep = [False] * len(pts)
    keep[0] = True
    far = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 * sx * sx + (pts[i][1] - pts[0][1]) ** 2 * sy * sy)
    keep[far] = True
    stack = [(0, far), (far, len(pts))]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        A, B = pts[a], pts[b % len(pts)]
        dx, dy = (B[0] - A[0]) * sx, (B[1] - A[1]) * sy
        L = math.hypot(dx, dy) or 1e-9
        best, bi = -1, -1
        for i in range(a + 1, b):
            px, py = (pts[i][0] - A[0]) * sx, (pts[i][1] - A[1]) * sy
            d = abs(px * dy - py * dx) / L
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    out = [p for p, k in zip(pts, keep) if k]
    return out + [out[0]] if len(out) >= 3 else ring


def dissolve_lots(geoms, gap=None):
    GAP_ = gap or GAP
    snap = lambda p: (round(p[0] / SNAP), round(p[1] / SNAP))
    segs, verts = [], set()
    for poly in (p for g in geoms for p in polys_of(g)):
        for r, ring in enumerate(poly):
            rr = ring if (signed_area(ring) > 0) == (r == 0) else ring[::-1]
            pts = [snap(p) for p in rr]
            for i in range(len(pts) - 1):
                if pts[i] != pts[i + 1]:
                    segs.append((pts[i], pts[i + 1]))
            verts.update(pts)
    # vertices by grid cell, to find the ones lying along an edge
    C = 200
    cells = {}
    for v in verts:
        cells.setdefault((v[0] // C, v[1] // C), []).append(v)
    edges = {}
    for a, b in segs:
        x0, x1, y0, y1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        on = []
        for cx in range(x0 // C, x1 // C + 1):
            for cy in range(y0 // C, y1 // C + 1):
                for v in cells.get((cx, cy), ()):
                    if v == a or v == b or not (x0 - 1 <= v[0] <= x1 + 1 and y0 - 1 <= v[1] <= y1 + 1):
                        continue
                    t = ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / L2
                    if 0 < t < 1 and abs((v[0] - a[0]) * dy - (v[1] - a[1]) * dx) / math.sqrt(L2) <= 1.5:
                        on.append((t, v))
        chain = [a] + [v for _, v in sorted(on)] + [b]
        for p, q in zip(chain, chain[1:]):
            if p != q:
                edges[(p, q)] = 1
    # an edge between two lots runs both ways and cancels; the same edge twice the same way (condos stacked
    # on one footprint) counts once
    left = [e for e in edges if (e[1], e[0]) not in edges]
    starts, scells = {}, {}
    for e in left:
        starts.setdefault(e[0], []).append(e)
    for v in set(starts) | {e[1] for e in left}:
        scells.setdefault((v[0] // C, v[1] // C), []).append(v)
    # walk the edges; whenever the walk comes back to a vertex already on it, that loop is a ring (outlines
    # that touch themselves at a corner make several)
    used, rings = set(), []
    for e0 in left:
        if e0 in used:
            continue
        path, at, e = [e0[0]], {e0[0]: 0}, e0
        while e is not None:
            used.add(e)
            v = e[1]
            if v in at:
                i = at[v]
                loop = path[i:] + [v]
                if len(loop) >= 4:
                    rings.append([[x * SNAP, y * SNAP] for x, y in loop])
                for w in path[i + 1:]:
                    del at[w]
                path = path[:i + 1]
            else:
                at[v] = len(path)
                path.append(v)
            e = next((x for x in starts.get(v, []) if x not in used), None)
            if e is None:
                # a small gap between lots: carry on from the nearest open edge, or close back onto the path
                best, bd = None, GAP_ * GAP_
                reach = GAP_ // C + 1
                for cx in range(v[0] // C - reach, v[0] // C + reach + 1):
                    for cy in range(v[1] // C - reach, v[1] // C + reach + 1):
                        for w in scells.get((cx, cy), ()):
                            d = (w[0] - v[0]) ** 2 + (w[1] - v[1]) ** 2
                            if w != v and d < bd and (w in at or any(x not in used for x in starts.get(w, ()))):
                                best, bd = w, d
                if best is None:
                    break
                if best in at:
                    i = at[best]
                    loop = path[i:] + [best]
                    if len(loop) >= 4:
                        rings.append([[x * SNAP, y * SNAP] for x, y in loop])
                    for w in path[i + 1:]:
                        del at[w]
                    path = path[:i + 1]
                else:
                    at[best] = len(path)
                    path.append(best)
                e = next((x for x in starts.get(best, []) if x not in used), None)
    outers = [[r] for r in rings if signed_area(r) > 0 and area_m2(r) >= SLIVER_M2]
    if not outers:
        return None
    # a ring inside another (a lot drawn over its neighbor) adds nothing
    outers.sort(key=lambda o: -abs(signed_area(o[0])))
    outers = [o for i, o in enumerate(outers) if not any(ring_contains(b[0], o[0][0][0], o[0][0][1]) for b in outers[:i])]
    for h in (r for r in rings if signed_area(r) <= 0 and area_m2(r) >= HOLE_M2):
        homes = sorted((o for o in outers if ring_contains(o[0], h[0][0], h[0][1])), key=lambda o: abs(signed_area(o[0])))
        if homes:
            homes[0].append(h)
    outers = [[simplify_ring(r, SIMPLIFY_M) for r in poly] for poly in outers]
    outers.sort(key=lambda o: -abs(signed_area(o[0])))
    return {'type': 'Polygon', 'coordinates': outers[0]} if len(outers) == 1 else {'type': 'MultiPolygon', 'coordinates': outers}


def self_dissolve(layer, gj, paged=False):
    """merge the features by one of their own fields ("dissolveBy"), e.g. parcels into assessor blocks"""
    if paged:
        gj['_paged'] = True
    by = layer.get('dissolveBy')
    if not by:
        return gj
    print(f"  dissolving {len(gj['features'])} features by {by}")
    groups = {}
    for f in gj['features']:
        v = (f.get('properties') or {}).get(by)
        if v not in (None, ''):
            groups.setdefault(js_str(v), []).append(f)
    out, fallback = {'type': 'FeatureCollection', 'features': []}, []
    for k in sorted(groups, key=locale_key):
        fs = groups[k]
        gs = [f['geometry'] for f in fs]
        # wider gaps on a second try; the lots themselves (each footprint once) if that fails too
        geom = dissolve_lots(gs) or dissolve_lots(gs, gap=GAP * 4)
        if not geom:
            seen, polys = set(), []
            for p in (p for g in gs for p in polys_of(g)):
                fp = json.dumps(p[0])
                if fp not in seen:
                    seen.add(fp)
                    polys.append(p)
            geom = {'type': 'MultiPolygon', 'coordinates': polys} if polys else None
            fallback.append(k)
        if geom:
            props = {by: k, 'name': k, 'parts': len(fs)}
            for extra in layer.get('dissolveKeep') or []:      # fields that are the same across the group
                props[extra] = (fs[0].get('properties') or {}).get(extra)
            out['features'].append({'type': 'Feature', 'id': k, 'properties': props, 'geometry': geom})
    out['_paged'] = True
    if fallback:
        print(f"  ! {len(fallback)} kept as their lots (gaps too wide to join): {' '.join(fallback[:12])}{' …' if len(fallback) > 12 else ''}")
    return out


DATE_T = re.compile(r'^(\d{4}-\d\d-\d\d)T00:00:00(\.000)?$')


def clean(layer, gj, cfg):
    if not isinstance(gj, dict) or gj.get('type') != 'FeatureCollection' or not isinstance(gj.get('features'), list):
        raise ValueError('not a GeoJSON FeatureCollection')
    if len(gj['features']) >= SODA_LIMIT and not gj.get('_paged'):
        print(f"  ! {len(gj['features'])} features — hit the download limit, data may be cut off")
    p = cfg.get('precision', 6)
    by_key, warnings = {}, []
    for f in gj['features']:
        props = pad_fields(layer, f.get('properties') or {})
        raw = props.get(layer['key'])
        key = '' if raw is None else js_str(raw).strip()
        if not key:
            warnings.append(f'dropped a feature with no "{layer["key"]}"')
            continue
        polys = to_polygons(f.get('geometry'), p)
        if not polys:
            warnings.append(f'dropped "{key}": empty geometry')
            continue
        if key in by_key:
            if layer.get('keepFirst'):   # a later file repeats a name (WOF unverified vs current): keep the first
                warnings.append(f'skipped a second "{key}" (keepFirst)')
                continue
            if not layer.get('mergeByKey'):
                raise ValueError(f'duplicate key "{key}" — set "mergeByKey": true if parts should be combined')
            by_key[key]['geometry']['coordinates'].extend(polys)
            by_key[key]['_parts'] += 1
            continue
        kept = {}
        for k in layer['keep']:
            v = props.get(k)
            if v is not None and v != '':
                kept[k] = DATE_T.sub(r'\1', v.strip()) if isinstance(v, str) else v
                if k in layer.get('numbers', ()):
                    kept[k] = as_number(kept[k])
        by_key[key] = {'type': 'Feature', 'id': key, 'properties': kept,
                       'geometry': {'type': 'MultiPolygon', 'coordinates': polys}, '_parts': 1}
    merged = [f"{f['id']}×{f['_parts']}" for f in by_key.values() if f['_parts'] > 1]
    features = [{k: v for k, v in f.items() if k != '_parts'} for f in sorted(by_key.values(), key=lambda f: natural_key(f['id']))]
    if layer.get('expectCount') and len(features) != layer['expectCount']:
        warnings.append(f"expected {layer['expectCount']} features, got {len(features)}")
    return features, merged, warnings


# ── fields added to a set (all optional, set in sources.json) ──────────────────────────────────────
#   "pad":     {"geoid20": 15}            digits zero-padded back to their width (ids that went through a
#                                         spreadsheet or a number column lose their leading zeros)
#   "numbers": ["pop20", "housing20"]     kept as numbers, not text ("15.0" → 15)
#   "rollup":  {"from": "census_blocks", "by": "tractce20", "to": "tractce", "sum": ["pop20", ...]}
#              sums another set's fields over its features whose "by" equals this feature's "to" (blocks
#              into tracts). The other set is read as built, so it must come earlier in sources.json.
#   "derive":  {"density": {"divide": ["pop20", "aland20"], "times": 2589988.11, "round": 0}}
#              a new field from two others (here people per square mile: land area is in m²); left out
#              where the divisor is 0 or missing
# Data from another source joined by a key (school enrollment, say) would be one more step here.
def as_number(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return int(f) if f.is_integer() else f


def pad_fields(layer, props):
    if not layer.get('pad'):
        return props
    props = dict(props)
    for k, width in layer['pad'].items():
        v = props.get(k)
        if v is None or v == '':
            continue
        t = js_str(v).strip()
        if re.fullmatch(r'\d+(\.0+)?', t):
            props[k] = t.split('.')[0].zfill(width)
    return props


def add_fields(layer, features):
    roll = layer.get('rollup')
    if roll:
        src = json.loads((OUT / f"{roll['from']}.geojson").read_text(encoding='utf-8'))
        sums = {}
        for f in src['features']:
            k = js_str(f['properties'].get(roll['by'], '')).strip()
            acc = sums.setdefault(k, {n: 0 for n in roll['sum']})
            for n in roll['sum']:
                acc[n] += as_number(f['properties'].get(n, 0)) or 0
        for f in features:
            got = sums.get(js_str(f['properties'].get(roll['to'], '')).strip())
            if got:
                f['properties'].update({n: as_number(round(v, 6)) for n, v in got.items()})
    for name, d in (layer.get('lookup') or {}).items():     # a field looked up from another's value
        for f in features:
            v = d['values'].get(js_str(f['properties'].get(d['from'], '')))
            if v is not None:
                f['properties'][name] = v
    for name, d in (layer.get('derive') or {}).items():
        a, b = d['divide']
        for f in features:
            x, y = as_number(f['properties'].get(a)), as_number(f['properties'].get(b))
            if isinstance(x, (int, float)) and isinstance(y, (int, float)) and y:
                v = x / y * d.get('times', 1)
                f['properties'][name] = as_number(round(v, d['round'])) if 'round' in d else v
    return features


def serialize(fc):
    """one feature per line: readable diffs, still compact"""
    head = {k: v for k, v in fc.items() if k != 'features'}
    return stringify(head)[:-1] + ',"features":[\n' + ',\n'.join(stringify(f) for f in fc['features']) + '\n]}\n'


def manifest_entry(layer, fc, nbytes, source):
    e = {'id': layer['id'], 'label': layer['label']}
    if layer.get('short'): e['short'] = layer['short']
    e['tab'] = layer.get('tab')
    if layer.get('default'): e['default'] = True
    e.update(file=f"{layer['id']}.geojson", key=layer['key'], name=layer.get('name'))
    for k in ('nameTemplate', 'labelTemplate', 'labelExtras'):
        if layer.get(k): e[k] = layer[k]
    if layer.get('match'): e['match'] = layer['match']
    if layer.get('regional'): e['regional'] = True
    if layer.get('dissolve'): e['dissolve'] = layer['dissolve']
    if layer.get('closeGaps'): e['closeGaps'] = layer['closeGaps']
    if layer.get('dissolveBy'): e['dissolveBy'] = layer['dissolveBy']
    if layer.get('choropleth'): e['choropleth'] = layer['choropleth']
    e.update(count=len(fc['features']), bbox=fc['bbox'], extent=fc['extent'], bytes=nbytes)
    if layer.get('dataset'): e['dataset'] = layer['dataset']
    e.update(page=layer.get('page'), source=source, retrieved=date.today().isoformat())
    return {k: v for k, v in e.items() if not (k in ('tab', 'name', 'page') and v is None)}


def process_layer(layer, cfg, files):
    print(f"{layer['id']} ({layer.get('dataset') or 'local files'})")
    gj, source = load(layer, cfg, files)
    features, merged, warnings = clean(layer, gj, cfg)
    features = add_fields(layer, features)
    extent, view, offshore = bboxes(features, [-180, -90, 180, 90] if layer.get('regional') else cfg['mainlandBbox'])
    fc = {'type': 'FeatureCollection', 'name': layer['id'], 'bbox': [jround(n, 5) for n in view],
          'extent': [jround(n, 5) for n in extent], 'features': features}
    text = serialize(fc)
    (OUT / f"{layer['id']}.geojson").write_text(text, encoding='utf-8')
    n = js_len(text)
    print(f"  → data/boundaries/{layer['id']}.geojson  {len(features)} features, {n / 1024:.0f} kB"
          + (f", merged {' '.join(merged)}" if merged else '') + (f', {offshore} offshore part(s) outside bbox' if offshore else ''))
    for w in warnings:
        print('  ! ' + w)
    return manifest_entry(layer, fc, n, source)


def check(layer):
    f = OUT / f"{layer['id']}.geojson"
    if not f.exists():
        print(f"{layer['id']}: missing — run without --check")
        return False
    fc = json.loads(f.read_text(encoding='utf-8'))
    ids = [x['id'] for x in fc['features']]
    problems = []
    if len(set(ids)) != len(ids): problems.append('duplicate feature ids')
    if any(x['properties'].get(layer['key']) is None for x in fc['features']): problems.append(f'features missing "{layer["key"]}"')
    if layer.get('expectCount') and len(ids) != layer['expectCount']: problems.append(f"expected {layer['expectCount']}, got {len(ids)}")
    print(f"{layer['id']}: {len(ids)} features" + (' — ' + '; '.join(problems) if problems else ' ok'))
    return not problems


def main(argv):
    cfg = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
    files, only, check_only = {}, [], False
    it = iter(argv)
    for a in it:
        if a == '--check':
            check_only = True
        elif a == '--file':
            ident, _, p = (next(it, '') or '').partition('=')
            if not ident or not p:
                die('--file needs <layer-id>=<path>')
            files[ident] = [Path(x).expanduser() for x in p.split(',')]
        elif a in ('-h', '--help'):
            print(__doc__)
            return 0
        else:
            only.append(a)
    known = {l['id'] for l in cfg['layers']}
    for ident in only + list(files):
        if ident not in known:
            die(f'unknown layer "{ident}" — see data/boundaries/sources.json')
    named = set(only) | set(files)
    selected = [l for l in cfg['layers'] if not named or l['id'] in named]

    if check_only:
        return 0 if all([check(l) for l in selected]) else 1

    OUT.mkdir(parents=True, exist_ok=True)
    index_file = OUT / 'index.json'
    index = json.loads(index_file.read_text(encoding='utf-8')) if index_file.exists() else {'layers': []}
    entries = {e['id']: e for e in index['layers']}
    failed = 0
    for layer in selected:
        try:
            entries[layer['id']] = process_layer(layer, cfg, files)
        except Exception as e:   # one bad layer shouldn't stop the rest
            failed += 1
            print(f"  ✗ {layer['id']}: {e}", file=sys.stderr)
    out = {'_doc': 'Written by scripts/get_layers.py — do not edit by hand.', 'portal': cfg['portal'],
           'layers': [entries[l['id']] for l in cfg['layers'] if l['id'] in entries]}
    index_file.write_text(stringify(out, indent=2) + '\n', encoding='utf-8')
    print(f"\nwrote data/boundaries/index.json ({len(out['layers'])} layers)" + (f', {failed} failed' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
