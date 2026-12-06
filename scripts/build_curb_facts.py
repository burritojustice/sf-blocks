#!/usr/bin/env python3
"""Curb facts from a Digital Curb pull: curb length and parking spaces by kind, for each side of each street
(CNN) and for each assessor block, so the curbs page and other tools can show stats without asking SFMTA.

Reads a pull (zones.json.gz and policies.json.gz from scripts/pull_curbs.py, or the repo's trimmed
data/curbs/policies.json), data/streets.json and data/boundaries/assessor_blocks.geojson. Writes
data/curbs/facts_sides.json and data/curbs/facts_blocks.json (formats in data/curbs/README.md). Standard
library only. See #108.

The rules are the curbs page's (curbs/index.html: kindOf, rppOf, placeZone, findNoParkSides,
estimateSpaces), ported line for line, so the two agree; change them together.

  python3 scripts/build_curb_facts.py --zones /tmp/curbs/zones.json.gz --policies /tmp/curbs/policies.json.gz
"""
import argparse, collections, gzip, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_POLICY = '50396405'   # on almost every zone, never loads
ORDER = ['driveway', 'red', 'bus', 'crosswalk', 'yellow', 'white', 'blue', 'metered', 'limited', 'motorcycle',
         'bikeshare', 'parking', 'unknown']
PARKING = {'metered', 'limited', 'parking', 'motorcycle', 'blue'}
KX = 111320 * math.cos(37.76 * math.pi / 180)
KY = 110950
G = 60   # street index cell, meters
DRIVEWAY_M, SPACE_M, MIN_CAR_M, RUN_GAP_M = 4.5, 6.1, 3.8, 1.5
OUT_M = 6     # from a curb zone, this far away from the street to land on the lots it fronts
BLOCK_NEAR_M = 15


def opener(path):
    return gzip.open(path, 'rt') if path.endswith('.gz') else open(path)


def to_m(p):
    return (p[0] * KX, p[1] * KY)


def length(c):
    return sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(c, c[1:]))


# --- rules (curbs/index.html kindOf, rppOf) -------------------------------------------------------------
def all_day(ts):
    return any(t.get('time_of_day_start') == '00:00' and t.get('time_of_day_end') in ('23:59', '24:00')
               and len(t.get('days_of_week') or []) == 7 for t in ts)


def weekday_noon(ts):
    return any(all(d in (t.get('days_of_week') or []) for d in ('tue', 'wed', 'thu'))
               and (t.get('time_of_day_start') or '') <= '12:00' <= (t.get('time_of_day_end') or '') for t in ts)


def kind_of(z, P):
    got, sweep, anyp, waiting = set(), False, False, False
    for pid in z.get('curb_policy_ids') or []:
        if pid.startswith(BASE_POLICY):
            continue
        p = P.get(pid)
        if not p:
            waiting = True
            continue
        anyp = True
        ts = p.get('time_spans') or []
        for r in p.get('rules') or []:
            a, pu = r.get('activity'), r.get('purposes') or []
            uc = [u.lower() for u in r.get('user_classes') or []]
            if a in ('no parking', 'no stopping'):
                if all_day(ts):
                    got.add('driveway' if 'driveway' in pu else 'crosswalk' if 'crosswalk' in pu else 'red')
                elif not uc:
                    sweep = True
            elif a == 'loading':
                if any('transit' in u for u in uc): got.add('bus')
                elif any(u == 'commercial' or 'truck' in u for u in uc): got.add('yellow')
                elif 'passenger' in uc: got.add('white')
                elif any('accessible' in x for x in pu) or any('disab' in u for u in uc): got.add('blue')
                else: got.add('yellow')
            elif a == 'parking':
                if any('disab' in u or 'accessible' in u for u in uc) or any('accessible' in x for x in pu): got.add('blue')
                elif r.get('rate') and weekday_noon(ts): got.add('metered')
                elif 'motorcycle' in uc: got.add('motorcycle')
                elif 'bikeshare' in uc: got.add('bikeshare')
                elif r.get('max_stay') or any('permit' in u for u in uc): got.add('limited')
                else: got.add('parking')
    k = next((c for c in ORDER if c in got), None)
    return (k or ('unknown' if waiting and not anyp else 'parking')), sweep


def rpp_of(z, P):
    out = set()
    for pid in z.get('curb_policy_ids') or []:
        for r in (P.get(pid) or {}).get('rules') or []:
            for u in r.get('user_classes') or []:
                m = re.match(r'residential permit (\w+)$', u, re.I)
                if m:
                    out.add(m.group(1).upper())
    return out


# --- streets (streets.json, as the page reads it) ---------------------------------------------------------
def load_streets(path):
    raw = json.load(open(path))
    S, F = raw['strings'], {f: i for i, f in enumerate(raw['seg_fields'])}
    st, idx = {}, collections.defaultdict(list)
    for r in raw['segs']:
        g, ll, x, y = r[F['geom']], [], 0, 0
        for i in range(0, len(g), 2):
            if i == 0: x, y = g[0], g[1]
            else: x += g[i]; y += g[i + 1]
            ll.append((x / 1e5, y / 1e5))
        if len(ll) < 2:
            continue
        cnn, m = r[F['cnn']], [to_m(p) for p in ll]
        st[cnn] = {'m': m}
        for i in range(1, len(m)):
            (ax, ay), (bx, by) = m[i - 1], m[i]
            for gx in range(math.floor(min(ax, bx) / G) - 1, math.floor(max(ax, bx) / G) + 2):
                for gy in range(math.floor(min(ay, by) / G) - 1, math.floor(max(ay, by) / G) + 2):
                    idx[(gx, gy)].append((cnn, i))
    return st, idx


def place(c, st, idx):
    """(cnn, side, outward unit vector) for a zone's coordinates, or None: the nearest street within 25 m
    running the same way (within 30°); side by compass from the street toward the curb (placeZone)."""
    a, b = to_m(c[0]), to_m(c[-1])
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    hd = math.atan2(b[1] - a[1], b[0] - a[0])
    best = None
    for cnn, i in idx.get((math.floor(mid[0] / G), math.floor(mid[1] / G)), ()):
        (ax, ay), (bx, by) = st[cnn]['m'][i - 1], st[cnn]['m'][i]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = max(0, min(1, ((mid[0] - ax) * dx + (mid[1] - ay) * dy) / L)) if L else 0
        d = math.hypot(ax + t * dx - mid[0], ay + t * dy - mid[1])
        if d > 25:
            continue
        ang = abs(hd - math.atan2(dy, dx)) % math.pi
        ang = min(ang, math.pi - ang)
        score = d + (50 if ang > math.pi / 6 else 0)
        if not best or score < best[0]:
            best = (score, cnn, dx * (mid[1] - ay) - dy * (mid[0] - ax) > 0, -dy, dx)
    if not best or best[0] >= 50:
        return None
    _, cnn, left, nx, ny = best
    if not left:
        nx, ny = -nx, -ny
    deg = (math.degrees(math.atan2(nx, ny)) + 360) % 360
    n = math.hypot(nx, ny) or 1
    return cnn, ['north', 'east', 'south', 'west'][round(deg / 90) % 4], (nx / n, ny / n), mid


def along(s, pt):
    px, py = to_m(pt)
    best, at, run = math.inf, 0, 0
    for i in range(1, len(s['m'])):
        (ax, ay), (bx, by) = s['m'][i - 1], s['m'][i]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        L = math.sqrt(L2)
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L2)) if L2 else 0
        d = math.hypot(ax + t * dx - px, ay + t * dy - py)
        if d < best:
            best, at = d, run + t * L
        run += L
    return at


def cars_in(L):
    return 0 if L < MIN_CAR_M else max(1, math.floor((L + 1) / SPACE_M))


# --- assessor blocks ------------------------------------------------------------------------------------
class Blocks:
    def __init__(self, path, cell=150):
        self.cell, self.polys, self.grid = cell, [], collections.defaultdict(list)
        for f in json.load(open(path))['features']:
            g = f['geometry']
            parts = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
            rings = [[to_m(p) for p in ring] for part in parts for ring in part]
            xs = [p[0] for r in rings for p in r]; ys = [p[1] for r in rings for p in r]
            i = len(self.polys)
            self.polys.append((f['properties']['block_num'], rings))
            for gx in range(int(min(xs) // cell) - 1, int(max(xs) // cell) + 2):
                for gy in range(int(min(ys) // cell) - 1, int(max(ys) // cell) + 2):
                    self.grid[(gx, gy)].append(i)

    def near(self, x, y):
        return self.grid.get((int(x // self.cell), int(y // self.cell)), ())

    def at(self, x, y):
        for i in self.near(x, y):
            inside = False
            for r in self.polys[i][1]:
                for (ax, ay), (bx, by) in zip(r, r[1:]):
                    if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                        inside = not inside
            if inside:
                return self.polys[i][0]
        return None

    def nearest(self, x, y, within):
        best, bd = None, within
        for i in self.near(x, y):
            for r in self.polys[i][1]:
                for (ax, ay), (bx, by) in zip(r, r[1:]):
                    dx, dy = bx - ax, by - ay
                    L = dx * dx + dy * dy
                    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L)) if L else 0
                    d = math.hypot(ax + t * dx - x, ay + t * dy - y)
                    if d < bd:
                        best, bd = self.polys[i][0], d
        return best


# --- build ---------------------------------------------------------------------------------------------
def build(zones, P, st, idx, blocks):
    Z = []
    for z in zones:
        g = z.get('geometry') or {}
        if g.get('type') != 'LineString' or len(g.get('coordinates') or []) < 2:
            continue
        c = g['coordinates']
        kind, sweep = kind_of(z, P)
        rpp = rpp_of(z, P)
        rec = {'z': z, 'c': c, 'kind': kind, 'permit': kind == 'limited' and bool(rpp), 'rpp': rpp, 'len': length(c),
               'cnn': None, 'side': None, 'block': None}
        pl = place(c, st, idx)
        if pl:
            cnn, side, (ux, uy), mid = pl
            rec['cnn'], rec['side'] = cnn, side
            # the lots the curb fronts: OUT_M past the curb, away from the street
            px, py = mid[0] + ux * OUT_M, mid[1] + uy * OUT_M
            rec['block'] = blocks.at(px, py) or blocks.nearest(px, py, BLOCK_NEAR_M)
        Z.append(rec)
    # sides that are all driveways, red and crosswalks: their driveways hold no one (findNoParkSides)
    kinds_by_side = collections.defaultdict(set)
    for r in Z:
        if r['cnn'] is not None:
            kinds_by_side[(r['cnn'], r['side'])].add(r['kind'])
    no_park = {k for k, ks in kinds_by_side.items() if 'driveway' in ks and 'red' in ks and ks <= {'driveway', 'red', 'crosswalk'}}
    # spaces (estimateSpaces): join touching pieces of a kind on a side into runs
    runs = collections.defaultdict(list)
    for r in Z:
        k, z = r['kind'], r['z']
        counts = r['cnn'] is None or (r['cnn'], r['side']) not in no_park
        r['sp'] = (1 if counts else 0) if k == 'driveway' else (z.get('num_spaces') or 0) if k in PARKING else 0
        if not (k in PARKING or k == 'driveway') or r['cnn'] is None or r['cnn'] not in st:
            continue
        s = st[r['cnn']]
        a, b = along(s, r['c'][0]), along(s, r['c'][-1])
        runs[(r['cnn'], r['side'])].append((min(a, b), max(a, b), r))
    for key, lst in runs.items():
        lst.sort(key=lambda p: p[0])
        run, hi = [], -math.inf

        def close():
            if not run:
                return
            L = sum(p[2]['len'] for p in run)
            k0 = run[0][2]['kind']
            meters = sum(p[2]['z'].get('num_spaces') or 0 for p in run) if k0 == 'metered' else 0
            if k0 == 'driveway':
                n = max(1, round(L / DRIVEWAY_M)) if key not in no_park else 0
            else:
                n = meters or cars_in(L)
            for p in run:
                p[2]['sp'] = n * p[2]['len'] / L if L else 0

        for lo, h, r in lst:
            if run and (r['kind'] != run[-1][2]['kind'] or lo - hi > RUN_GAP_M):
                close()
                run, hi = [], -math.inf
            run.append((lo, h, r))
            hi = max(hi, h)
        close()
    return Z


def bucket(r):
    return 'permit' if r['permit'] else r['kind']


def tally(rows):
    out = {}
    for r in rows:
        b = out.setdefault(bucket(r), [0.0, 0.0])
        b[0] += r['len']
        b[1] += r['sp']
    return {k: [round(v[0], 1), round(v[1], 1)] for k, v in sorted(out.items(), key=lambda kv: -kv[1][0])}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--zones', required=True, help="the pull's zones.json(.gz)")
    ap.add_argument('--policies', required=True, help="the pull's policies.json(.gz), or data/curbs/policies.json")
    ap.add_argument('--pulled', help='the pull date, YYYY-MM-DD (from its manifest.json if next to the zones)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'curbs'))
    ap.add_argument('--zones-out', help='also write every zone, classified, as newline GeoJSON for tippecanoe (k: kind, permit split out; sp: spaces; cnn, s: side; b: assessor block)')
    a = ap.parse_args()
    t0 = time.time()
    zones = json.load(opener(a.zones))
    P = json.load(opener(a.policies))
    P = P.get('policies', P) if isinstance(P, dict) and 'policies' in P else P
    P = {k: v for k, v in P.items() if v}
    pulled = a.pulled
    man = os.path.join(os.path.dirname(a.zones), 'manifest.json')
    if not pulled and os.path.exists(man):
        pulled = json.load(open(man)).get('pulled')
    st, idx = load_streets(os.path.join(ROOT, 'data', 'streets.json'))
    blocks = Blocks(os.path.join(ROOT, 'data', 'boundaries', 'assessor_blocks.geojson'))
    Z = build(zones, P, st, idx, blocks)

    by_side, by_block = collections.defaultdict(list), collections.defaultdict(list)
    for r in Z:
        if r['cnn'] is not None:
            by_side[(r['cnn'], r['side'])].append(r)
        if r['block']:
            by_block[r['block']].append(r)
    sides = collections.defaultdict(dict)
    for (cnn, side), rows in sorted(by_side.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        d = {'k': tally(rows), 'n': len(rows)}
        rpp = sorted(set().union(*(r['rpp'] for r in rows)))
        if rpp: d['rpp'] = rpp
        blk = collections.Counter(r['block'] for r in rows if r['block']).most_common(1)
        if blk: d['blk'] = blk[0][0]
        sides[str(cnn)][side] = d
    blocks_out = {}
    for b, rows in sorted(by_block.items()):
        d = {'k': tally(rows), 'n': len(rows), 'cnns': sorted({r['cnn'] for r in rows if r['cnn'] is not None})}
        rpp = sorted(set().union(*(r['rpp'] for r in rows)))
        if rpp: d['rpp'] = rpp
        blocks_out[b] = d

    placed = sum(1 for r in Z if r['cnn'] is not None)
    on_block = sum(1 for r in Z if r['block'])
    unknown = sum(1 for r in Z if r['kind'] == 'unknown')
    meta = {'source': 'SFMTA Digital Curb (CDS 1.1), weekly pull in R2 sf-blocks-raw/curbs/; built by scripts/build_curb_facts.py',
            'pulled': pulled, 'built': time.strftime('%Y-%m-%d'),
            'units': {'length': 'm', 'spaces': 'estimated parking spaces (curbs/README.md)'},
            'kinds': ORDER[:-1] + ['permit', 'unknown'],
            'zones': len(Z), 'zones_on_a_street': placed, 'zones_on_a_block': on_block, 'zones_rules_unknown': unknown,
            'note': "k: kind → [curb length m, spaces]; 'permit' is time-limited curb in a residential permit area (split out of 'limited'); n: zones; rpp: permit areas named; blk: the assessor block a side mostly fronts; cnns: streets around a block"}
    os.makedirs(a.out, exist_ok=True)
    for name, data in (('facts_sides.json', {**meta, 'sides': sides}), ('facts_blocks.json', {**meta, 'blocks': blocks_out})):
        with open(os.path.join(a.out, name), 'w') as f:
            json.dump(data, f, separators=(',', ':'), sort_keys=False)
            f.write('\n')
    if a.zones_out:
        with open(a.zones_out, 'w') as f:
            for r in Z:
                p = {'k': bucket(r), 'sp': round(r['sp'], 1)}
                if r['cnn'] is not None: p['cnn'], p['s'] = r['cnn'], r['side'][0]
                if r['block']: p['b'] = r['block']
                f.write(json.dumps({'type': 'Feature', 'properties': p,
                                    'geometry': {'type': 'LineString', 'coordinates': [[round(x, 6), round(y, 6)] for x, y, *_ in r['c']]}},
                                   separators=(',', ':')) + '\n')
    tot = collections.Counter()
    for r in Z:
        tot[bucket(r)] += r['sp']
    print(f"curb facts: {len(Z):,} zones, {placed:,} on a street side ({placed / max(1, len(Z)):.1%}), {on_block:,} on an assessor block ({on_block / max(1, len(Z)):.1%}), {unknown:,} with rules unknown")
    print(f"  {len(by_side):,} street sides on {len(sides):,} streets; {len(blocks_out):,} assessor blocks; {time.time() - t0:.0f} s")
    print('  spaces citywide: ' + ', '.join(f'{k} {v:,.0f}' for k, v in tot.most_common() if v >= 1) + f"; total {sum(tot.values()):,.0f}")


if __name__ == '__main__':
    main()
