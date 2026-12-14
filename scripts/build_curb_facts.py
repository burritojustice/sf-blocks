#!/usr/bin/env python3
"""Curb facts from a Digital Curb pull: curb length and parking spaces by kind, for each side of each street
(CNN) and for each assessor block, so the curbs page and other tools can show stats without asking SFMTA.

Reads a pull (zones.json.gz and policies.json.gz from scripts/pull_curbs.py, or the repo's trimmed
data/curbs/policies.json), data/streets.json and data/boundaries/assessor_blocks.geojson. Writes
data/curbs/facts_sides.json and data/curbs/facts_blocks.json (formats in data/curbs/README.md), and a census:
data/curbs/blocks.csv (one row per assessor block, with a point, for Joiner) and data/curbs/census/<set>.csv
(each block rolled up into the area its middle is in, with homes and people from the 2020 census blocks).
Standard library only. See #108.

The rules are the curbs page's (curbs/index.html: kindOf, rppOf, placeZone, findNoParkSides,
estimateSpaces), ported line for line, so the two agree; change them together.

  python3 scripts/build_curb_facts.py --zones /tmp/curbs/zones.json.gz --policies /tmp/curbs/policies.json.gz
"""
import argparse, collections, gzip, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_POLICY = '50396405'   # on almost every zone, never loads
# tiles, changes and links name a zone by the start of its id; 6 characters left 3,229 of 357,000 zones sharing theirs
# (2026-12-07 pull), 8 leaves about 15. The build logs any that still clash.
ZID = 8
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


# --- intersections ------------------------------------------------------------------------------------------
DAYLIT_FT = 20                       # AB 413: no parking within 20 ft of the approach side of a crosswalk
# SFMTA's zones start where the straight curb starts, after the corner's curve. The 20 ft run from the crosswalk
# (at the line of the property edge), and a corner's curve takes up about 10 ft of it, so what's left to keep
# clear is about the first 10 ft of straight curb. SFMTA's own daylighting paints about that much: red of
# 13-20 ft at the corners we checked (Pine & Larkin, Sutter & Franklin, Polk & Eddy).
CURVE_FT = 10
DAYLIT_M = (DAYLIT_FT - CURVE_FT) * 0.3048
# shorter red at the corner counts as partly daylighted: corners vary and the measuring is rough (about 5 ft
# either way), so anything from 3 ft up is worth showing
PARTLY_M = 3 * 0.3048
CLEAR = {'red', 'crosswalk', 'bus', 'driveway'}   # curb kinds that keep that 20 ft clear of parked cars
NEAR_M = 30                          # "at the corner": curb within this far of the intersection, along each street
FIRST_M = 25                         # a side's curb has to start this close to count as reaching the corner
FIRST_MAX_M = 45                     # ... or this close at a big intersection, where every side starts far out


def leg_at(p, m):
    """(distance along the leg m from its corner end, side: + left / - right looking out) for a point p."""
    best, run, out = None, 0.0, (0.0, 0.0)
    for a, b in zip(m, m[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L:
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (L * L)))
            d = math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])
            if best is None or d < best:
                # past the far end, keep counting out along the last piece
                along = run + ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L if b is m[-1] and t >= 1 else run + t * L
                best, out = d, (along, dx * (p[1] - a[1]) - dy * (p[0] - a[0]))
        run += L
    return out



def write_nodes(out, Z, pulled):
    """facts_nodes.json: each intersection (two or more street names meeting, freeways and ramps left out) with
    its legs and, for each leg, the curb nearest the corner on each side: the kind that fills most of the first
    10 ft and whether that's the approach side (two-way: the right of traffic coming in, which is the left
    looking out from the corner; one-way toward the corner: both; away: neither). An approach is daylighted when
    CLEAR kinds fill 80% of its first 10 ft of straight curb (see CURVE_FT). Also the curb within NEAR_M of the
    corner, by kind."""
    raw = json.load(open(os.path.join(ROOT, 'data', 'streets.json')))
    # continental crosswalks (DataSF g9zy-srvv, by intersection CNN): the install year, else 1; -1 where the city's
    # list says UNDETERMINED
    cont = {}
    cpath = os.path.join(ROOT, 'data', 'tiles', 'continental_crosswalks.geojson')
    if os.path.exists(cpath):
        for f in json.load(open(cpath))['features']:
            pr = f['properties']
            v = str(pr.get('continental', 'YES')).upper()
            if v == 'YES' and pr.get('cnn'):
                y = str(pr.get('yr_install') or '')
                cont[str(pr['cnn'])] = int(y) if y.isdigit() else 1
            elif v == 'UNDETERMINED' and pr.get('cnn'):
                cont.setdefault(str(pr['cnn']), -1)   # the city's list says it doesn't know
    S, F = raw['strings'], {f: i for i, f in enumerate(raw['seg_fields'])}
    sv = lambda r, f: S[r[F[f]]] if isinstance(r[F[f]], int) else (r[F[f]] or '')
    segs = {}
    for r in raw['segs']:
        if r[F['classcode']] in (0, 1, 6): continue   # paper streets, freeways, ramps
        segs[r[F['cnn']]] = {'f': r[F['f_node_cnn']], 't': r[F['t_node_cnn']], 'name': sv(r, 'streetname'), 'ow': sv(r, 'oneway')}
    by_cnn = collections.defaultdict(list)
    for z in Z:
        if z['cnn'] is not None: by_cnn[z['cnn']].append(z)
    legs_at = collections.defaultdict(list)
    for cnn, sg in segs.items():
        for end in ('f', 't'):
            if sg[end]: legs_at[sg[end]].append((cnn, end))
    st, _ = load_streets(os.path.join(ROOT, 'data', 'streets.json'))
    nodes, tot = {}, collections.Counter()
    for node, legs in legs_at.items():
        legs = [(c, e) for c, e in legs if c in st]
        if len(legs) < 2 or len({segs[c]['name'] for c, _ in legs}) < 2:
            continue
        pts = [st[c]['m'][0] if e == 'f' else st[c]['m'][-1] for c, e in legs]
        n0 = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        out_legs, near = [], collections.defaultdict(lambda: [0.0, 0.0])
        appr = dl = pd = xw = 0
        names = []
        for c, _ in legs:
            if segs[c]['name'] not in names:
                names.append(segs[c]['name'])
        # each leg's curb, measured along the leg itself (not a straight line from the corner, which put the outer
        # curb of a roadway that bends away, like Guerrero's below Cesar Chavez, on the wrong side)
        info = []
        for cnn, end in legs:
            m = st[cnn]['m'] if end == 'f' else st[cnn]['m'][::-1]
            # the leg's direction: toward the point 15 m out (or its far end)
            q, run = m[-1], 0.0
            for a_, b_ in zip(m, m[1:]):
                run += math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                if run >= 15:
                    q = b_
                    break
            ux, uy = q[0] - m[0][0], q[1] - m[0][1]
            L = math.hypot(ux, uy) or 1
            ux, uy = ux / L, uy / L
            sides = {'L': [], 'R': []}
            for z in by_cnn.get(cnn, ()):
                zm = [to_m(c) for c in z['c']]
                ds = [leg_at(p, m)[0] for p in zm]
                d0, d1 = min(ds), max(ds)
                if d0 > NEAR_M + FIRST_MAX_M or d1 < 0:
                    continue
                mid = ((zm[0][0] + zm[-1][0]) / 2, (zm[0][1] + zm[-1][1]) / 2)
                sides['L' if leg_at(mid, m)[1] > 0 else 'R'].append((d0, d1, bucket(z), z))
            info.append((cnn, end, ux, uy, sides))
        # where the corner's curb starts: FIRST_M out, or further at a big intersection (Market & Noe & 16th,
        # Market & Castro & 17th), where every side's curb starts 25-45 m from the centre: up to 12 m past the
        # nearest side's first zone, at most FIRST_MAX_M
        starts = [min(t[0] for t in sd) for *_, sides in info for sd in sides.values() if sd]
        first_m = min(FIRST_MAX_M, max(FIRST_M, min(starts) + 12)) if starts else FIRST_M
        near_m = NEAR_M + (first_m - FIRST_M)
        for cnn, end, ux, uy, sides in info:
            ow = segs[cnn]['ow']
            toward = (ow == 'T' and end == 'f') or (ow == 'F' and end == 't')
            away = (ow == 'F' and end == 'f') or (ow == 'T' and end == 't')
            for sd in sides.values():
                for d0, d1, b, z in sd:
                    if d0 < near_m:
                        f = max(0.0, min(1.0, (near_m - d0) / ((d1 - d0) or 1)))
                        k = near[b]
                        k[0] += z['len'] * f
                        k[1] += z['sp'] * f
                        if b == 'crosswalk':
                            xw += 1
            leg = [round(math.degrees(math.atan2(ux, uy)) % 360)]
            for side in ('L', 'R'):
                zs = sorted((d0, d1, b) for d0, d1, b, _ in sides[side])
                is_appr = not away and (toward or side == 'L')
                if not zs or zs[0][0] > first_m:
                    leg.append(['', 1 if is_appr else 0, 0])
                    continue
                w0 = zs[0][0]
                w1 = w0 + DAYLIT_M
                cover = collections.Counter()
                for d0, d1, k in zs:
                    o = min(d1, w1) - max(d0, w0)
                    if o > 0:
                        cover[k] += o
                # zones can overlap (rules for different hours on one stretch), so the clear kinds are summed on
                # their own; the kind shown is the biggest clear one when it's daylighted, else the biggest
                clear = sum(v for k, v in cover.items() if k in CLEAR)
                ok = 1 if clear >= 0.8 * DAYLIT_M else 0.5 if clear >= PARTLY_M else 0
                pool = [kv for kv in cover.items() if (kv[0] in CLEAR) == bool(ok)] or list(cover.items())
                top = max(pool, key=lambda kv: kv[1])[0] if pool else ''
                if is_appr:
                    appr += 1
                    dl += ok == 1
                    pd += ok == 0.5
                leg.append([top, 1 if is_appr else 0, ok])
            # which street the leg is (index into 'name'), so drawings can pair a divided street's two roadways
            leg.append(names.index(segs[cnn]['name']))
            out_legs.append(leg)
        if not appr and not near:
            continue
        nodes[str(node)] = {'ll': [round(n0[0] / KX, 5), round(n0[1] / KY, 5)], 'name': names, 'legs': out_legs, 'a': appr, 'dl': dl, 'pd': pd, 'xw': xw,
                            'k': {k: [round(v[0]), round(v[1], 1)] for k, v in sorted(near.items(), key=lambda kv: -kv[1][0]) if v[0] >= 0.5}}
        if str(node) in cont:
            nodes[str(node)]['cc'] = cont[str(node)]
            tot['cc' if cont[str(node)] > 0 else 'cc_undetermined'] += 1
        tot['nodes'] += 1
        tot['appr'] += appr
        tot['dl'] += dl
        tot['pd'] += pd
        if appr and dl == appr:
            tot['full'] += 1
        if near.get('red', [0])[0] > 0:
            tot['red'] += 1
    meta = {'pulled': pulled, 'built': time.strftime('%Y-%m-%d'),
            'note': (f"intersections: ll; name (streets); legs: [bearing out from the corner, left side, right side, street (index into name)], each side [kind filling most "
                     f"of the first {DAYLIT_FT - CURVE_FT} ft of straight curb (the corner's curve is the rest of the {DAYLIT_FT} ft), 1 if an approach, 1 if daylighted ({'/'.join(sorted(CLEAR))} fill 80% of it), 0.5 if partly (3 ft or more), else 0]; "
                     f"a: approaches; dl: daylighted approaches; pd: partly daylighted; xw: crosswalk zones within {NEAR_M} m; k: kind -> [m, spaces] within {NEAR_M} m"),
            'totals': dict(tot)}
    with open(os.path.join(out, 'facts_nodes.json'), 'w') as f:
        json.dump({**meta, 'nodes': nodes}, f, separators=(',', ':'))
        f.write('\n')
    pc = lambda a_, b_: f"{a_ / b_ * 100:.0f}%" if b_ else '-'
    print(f"  intersections: {tot['nodes']:,}; red curb at the corner at {tot['red']:,} ({pc(tot['red'], tot['nodes'])}); "
          f"approaches daylighted {tot['dl']:,} of {tot['appr']:,} ({pc(tot['dl'], tot['appr'])}), partly {tot['pd']:,} ({pc(tot['pd'], tot['appr'])}); every approach at {tot['full']:,} ({pc(tot['full'], tot['nodes'])})")


def write_changes(a, Z, P, pulled):
    """changes.geojson: zones new since the pull before, gone since, or changed (kind, rules, or moved more than
    MOVED_M at an end). The pull before is classified with this pull's rules, so a rule that's gone reads unknown."""
    MOVED_M = 2.0
    prev = json.load(opener(a.prev_zones))
    man = os.path.join(os.path.dirname(a.prev_zones), 'manifest.json')
    since = json.load(open(man)).get('pulled') if os.path.exists(man) else None
    def cls(z):
        kind, _ = kind_of(z, P)
        return 'permit' if kind == 'limited' and rpp_of(z, P) else kind
    def ends_moved(c0, c1):
        return length([c0[0][:2], c1[0][:2]]) > MOVED_M or length([c0[-1][:2], c1[-1][:2]]) > MOVED_M
    def pids(z): return sorted(i for i in z.get('curb_policy_ids') or [] if not i.startswith(BASE_POLICY))
    old = {}
    for z in prev:
        g = z.get('geometry') or {}
        if g.get('type') == 'LineString' and len(g.get('coordinates') or []) >= 2:
            old[z['curb_zone_id']] = z
    now, feats, n = set(), [], collections.Counter()
    def feat(s, z, c, k, k0=None, why=None):
        p = {'s': s, 'k': k, 'i': z['curb_zone_id'][:ZID], 'len': round(length(c), 1)}
        if k0 is not None: p['k0'] = k0
        if why: p['why'] = why
        for key, f in (('st', 'street_name'), ('from', 'cross_street_start_name'), ('to', 'cross_street_end_name')):
            if z.get(f): p[key] = z[f]
        if z.get('last_updated_date'): p['u'] = int(time.strftime('%Y%m%d', time.gmtime(z['last_updated_date'] / 1000)))
        n[s] += 1
        return {'type': 'Feature', 'properties': p, 'geometry': {'type': 'LineString', 'coordinates': [[round(x, 6), round(y, 6)] for x, y, *_ in c]}}
    for r in Z:
        z = r['z']; zid = z['curb_zone_id']; now.add(zid); k = bucket(r)
        o = old.get(zid)
        if o is None:
            feats.append(feat('new', z, r['c'], k)); continue
        k0, why = cls(o), []
        if k0 != k: why.append('kind')
        if pids(o) != pids(z): why.append('rules')
        if ends_moved(o['geometry']['coordinates'], r['c']): why.append('moved')
        if why: feats.append(feat('changed', z, r['c'], k, k0, ','.join(why)))
    for zid, o in old.items():
        if zid not in now: feats.append(feat('gone', o, o['geometry']['coordinates'], cls(o)))
    with open(os.path.join(a.out, 'changes.geojson'), 'w') as f:
        json.dump({'type': 'FeatureCollection', 'pulled': pulled, 'since': since,
                   'note': "curbs new, gone or changed since the pull before (s); k: kind now (for gone, before); k0: kind before; why: kind, rules, moved; i: zone id, first 6; u: SFMTA's last update, YYYYMMDD; st, from, to: SFMTA's street and cross streets",
                   'features': feats}, f, separators=(',', ':'))
        f.write('\n')
    print(f"  changes since {since or 'the pull before'}: {n['new']:,} new, {n['changed']:,} changed, {n['gone']:,} gone")
    # the history: one file per pull (rules-only changes keep only their ends, to stay small) and an index
    if pulled:
        hdir = os.path.join(a.out, 'history'); os.makedirs(hdir, exist_ok=True)
        hist = []
        for f in feats:
            p = f['properties']
            if p['s'] == 'changed' and p.get('why') == 'rules':
                c = f['geometry']['coordinates']; f = {**f, 'geometry': {'type': 'LineString', 'coordinates': [c[0], c[-1]]}}
            hist.append(f)
        with open(os.path.join(hdir, f'{pulled}.geojson'), 'w') as f:
            json.dump({'type': 'FeatureCollection', 'pulled': pulled, 'since': since, 'features': hist}, f, separators=(',', ':'))
            f.write('\n')
        ip = os.path.join(hdir, 'index.json')
        idx = json.load(open(ip)) if os.path.exists(ip) else {'note': 'one file per pull: <pulled>.geojson, the curbs that changed since the pull before (same fields as changes.geojson; rules-only changes keep only their ends)', 'pulls': []}
        kind = sum(1 for f in feats if f['properties']['s'] == 'changed' and f['properties'].get('why') != 'rules')
        row = {'pulled': pulled, 'since': since, 'new': n['new'], 'gone': n['gone'], 'changed_kind': kind, 'changed_rules': n['changed'] - kind}
        idx['pulls'] = sorted([r for r in idx['pulls'] if r['pulled'] != pulled] + [row], key=lambda r: r['pulled'])
        with open(ip, 'w') as f:
            json.dump(idx, f, indent=1)
            f.write('\n')


def bucket(r):
    return 'permit' if r['permit'] else r['kind']


def tally(rows):
    out = {}
    for r in rows:
        b = out.setdefault(bucket(r), [0.0, 0.0])
        b[0] += r['len']
        b[1] += r['sp']
    return {k: [round(v[0], 1), round(v[1], 1)] for k, v in sorted(out.items(), key=lambda kv: -kv[1][0])}


# --- census by area -----------------------------------------------------------------------------------------
# Buckets for the census: parking spaces (free, permit, paid, other), driveways, and curb where you can't park.
GROUPS = {'free': ['parking'], 'permit': ['permit', 'limited'], 'paid': ['metered'], 'other': ['blue', 'motorcycle'],
          'driveways': ['driveway'], 'no_parking': ['red', 'bus', 'crosswalk', 'yellow', 'white', 'bikeshare']}
AREA_SETS = [('analysis_neighborhoods', 'nhood'), ('supervisor_districts', 'sup_dist_name'), ('census_tracts', 'name'),
             ('zip_codes', 'zip_code'), ('rpp_areas', 'rppeligib'), ('sf_find_neighborhoods', 'name'),
             ('planning_neighborhoods', 'neighborho')]


def rings_of(g):
    return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']


def middle(parts):
    """A point for a polygon: the middle of its biggest ring's vertices (fine for blocks and census blocks)."""
    ring = max((p[0] for p in parts), key=len)
    return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))


class Areas:
    def __init__(self, path, field):
        self.f = []
        for f in json.load(open(path))['features']:
            parts = rings_of(f['geometry'])
            xs = [p[0] for part in parts for ring in part for p in ring]; ys = [p[1] for part in parts for ring in part for p in ring]
            self.f.append((str(f['properties'].get(field, '')), parts, (min(xs), min(ys), max(xs), max(ys))))

    def at(self, x, y):
        for name, parts, (a, b, c, d) in self.f:
            if a <= x <= c and b <= y <= d:
                for part in parts:
                    inside = False
                    for ring in part:
                        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
                            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                                inside = not inside
                    if inside:
                        return name
        return None


def block_row(k):
    """A block's (or area's) k → census numbers: spaces by group, driveways, curb meters."""
    row = {g: 0.0 for g in GROUPS}
    row.update({g + '_m': 0.0 for g in GROUPS if g != 'no_parking'})
    row['curb_m'] = row['no_parking_m'] = 0.0
    for kind, (length_m, sp) in k.items():
        g = next((g for g, ks in GROUPS.items() if kind in ks), None)
        row['curb_m'] += length_m
        if g == 'no_parking': row['no_parking_m'] += length_m
        elif g: row[g] += sp; row[g + '_m'] += length_m
    row['spaces'] = row['free'] + row['permit'] + row['paid'] + row['other']
    return row


CENSUS_COLS = ['spaces', 'free', 'permit', 'paid', 'other', 'driveways', 'curb_m', 'no_parking_m',
               'free_m', 'permit_m', 'paid_m', 'other_m', 'driveways_m']





def write_census(out, blocks_out, pulled):
    import csv
    root = os.path.join(ROOT, 'data', 'boundaries')
    geo = {f['properties']['block_num']: rings_of(f['geometry']) for f in json.load(open(os.path.join(root, 'assessor_blocks.geojson')))['features']}
    sets = [(sid, Areas(os.path.join(root, sid + '.geojson'), field)) for sid, field in AREA_SETS if os.path.exists(os.path.join(root, sid + '.geojson'))]
    pts = {b: middle(geo[b]) for b in blocks_out if b in geo}
    # blocks.csv: one row per block with a point, so Joiner (or anything) can total it into any set of areas
    with open(os.path.join(out, 'blocks.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['block_num', 'lat', 'lon'] + CENSUS_COLS + ['rpp'])
        for b, d in sorted(blocks_out.items()):
            if b not in pts: continue
            r = block_row(d['k'])
            w.writerow([b, round(pts[b][1], 6), round(pts[b][0], 6)] + [round(r[c], 1) for c in CENSUS_COLS] + [' '.join(d.get('rpp', []))])
    # homes and people: 2020 census blocks, each into the area its middle is in
    # and land: the census blocks' aland20 (water left out; area polygons can reach into the bay and ocean)
    cb = [(middle(rings_of(f['geometry'])), f['properties'].get('housing20') or 0, f['properties'].get('pop20') or 0, f['properties'].get('aland20') or 0)
          for f in json.load(open(os.path.join(root, 'census_blocks.geojson')))['features']]
    cb = [c for c in cb if c[1] or c[2] or c[3]]
    os.makedirs(os.path.join(out, 'census'), exist_ok=True)
    city = {c: 0.0 for c in CENSUS_COLS}
    for b in pts:
        r = block_row(blocks_out[b]['k'])
        for c in CENSUS_COLS: city[c] += r[c]
    city['homes'] = sum(c[1] for c in cb); city['people'] = sum(c[2] for c in cb)
    city['land_m2'] = sum(c[3] for c in cb)
    summary = {'pulled': pulled, 'built': time.strftime('%Y-%m-%d'), 'city': {k: round(v) for k, v in city.items()}, 'sets': {}}
    # how far SFCTA's curb tracing has got: its length against the curb SFMTA has zones on
    sf = os.path.join(ROOT, 'data', 'layers', 'sfcta_curbs.geojson')
    if os.path.exists(sf):
        def lines(g):
            t = g['type']
            return [g['coordinates']] if t == 'LineString' else g['coordinates'] if t == 'MultiLineString' else [r for p in rings_of(g) for r in p]
        km = sum(length(c) for f in json.load(open(sf))['features'] for c in lines(f['geometry'])) / 1000
        summary['sfcta'] = {'km': round(km), 'share': round(km / max(1, city['curb_m'] / 1000), 3)}
    for sid, areas in sets:
        acc = collections.defaultdict(lambda: {c: 0.0 for c in CENSUS_COLS + ['homes', 'people', 'blocks', 'land']})
        for b, (x, y) in pts.items():
            a = areas.at(x, y)
            if a is None: continue
            r = block_row(blocks_out[b]['k'])
            for c in CENSUS_COLS: acc[a][c] += r[c]
            acc[a]['blocks'] += 1
        for (x, y), homes, people, aland in cb:
            a = areas.at(x, y)
            if a is None: continue
            acc[a]['homes'] += homes; acc[a]['people'] += people; acc[a]['land'] += aland
        with open(os.path.join(out, 'census', sid + '.csv'), 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['area', 'blocks'] + CENSUS_COLS + ['no_parking_share', 'homes', 'people', 'spaces_per_home', 'land_m2'])
            for a, v in sorted(acc.items()):
                w.writerow([a, int(v['blocks'])] + [round(v[c]) for c in CENSUS_COLS] +
                           [round(v['no_parking_m'] / v['curb_m'], 3) if v['curb_m'] else '', int(v['homes']), int(v['people']),
                            round(v['spaces'] / v['homes'], 2) if v['homes'] else '', round(v['land'])])
        summary['sets'][sid] = len(acc)
    with open(os.path.join(out, 'census', 'city.json'), 'w') as f:
        json.dump(summary, f, indent=1)
        f.write('\n')
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--zones', required=True, help="the pull's zones.json(.gz)")
    ap.add_argument('--policies', required=True, help="the pull's policies.json(.gz), or data/curbs/policies.json")
    ap.add_argument('--pulled', help='the pull date, YYYY-MM-DD (from its manifest.json if next to the zones)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'data', 'curbs'))
    ap.add_argument('--prev-zones', help="the pull before's zones.json(.gz): writes changes.geojson, the curbs that are new, gone or changed since then")
    ap.add_argument('--zones-out', help='also write every zone, classified, as newline GeoJSON for tippecanoe (k: kind, permit split out; sp: spaces; len: meters; i: zone id, first 6; u: last updated, YYYYMMDD; ps: rule set, in policy_sets.json), and policy_sets.json next to the facts')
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

    short = collections.Counter(r['z']['curb_zone_id'][:ZID] for r in Z)
    clash = sum(n for n in short.values() if n > 1)
    if clash: print(f'{clash} zones share their first {ZID} characters with another: ' + ', '.join(k for k, n in short.items() if n > 1)[:400], file=sys.stderr)
    placed = sum(1 for r in Z if r['cnn'] is not None)
    on_block = sum(1 for r in Z if r['block'])
    unknown = sum(1 for r in Z if r['kind'] == 'unknown')
    meta = {'source': 'SFMTA Digital Curb (CDS 1.1), weekly pull in R2 sf-blocks-raw/curbs/; built by scripts/build_curb_facts.py',
            'pulled': pulled, 'built': time.strftime('%Y-%m-%d'),
            'units': {'length': 'm', 'spaces': 'estimated parking spaces (curbs/README.md)'},
            'kinds': ORDER[:-1] + ['permit', 'unknown'],
            'zones': len(Z), 'zone_id_chars': ZID, 'zone_ids_shared': clash, 'zones_on_a_street': placed, 'zones_on_a_block': on_block, 'zones_rules_unknown': unknown,
            'note': "k: kind → [curb length m, spaces]; 'permit' is time-limited curb in a residential permit area (split out of 'limited'); n: zones; rpp: permit areas named; blk: the assessor block a side mostly fronts; cnns: streets around a block"}
    os.makedirs(a.out, exist_ok=True)
    for name, data in (('facts_sides.json', {**meta, 'sides': sides}), ('facts_blocks.json', {**meta, 'blocks': blocks_out})):
        with open(os.path.join(a.out, name), 'w') as f:
            json.dump(data, f, separators=(',', ':'), sort_keys=False)
            f.write('\n')
    if a.zones_out:
        # rule sets: each distinct list of a zone's rules, numbered, so tiles carry one small number per zone and
        # the page looks up the rules (policy_sets.json, then data/curbs/policies.json)
        sets, set_ids = [], {}
        with open(a.zones_out, 'w') as f:
            for r in Z:
                z = r['z']
                pids = tuple(sorted(i for i in z.get('curb_policy_ids') or [] if not i.startswith(BASE_POLICY)))
                if pids not in set_ids:
                    set_ids[pids] = len(sets); sets.append(list(pids))
                # kept small (the tiles are about 20 MB): the page compares a live zone with its saved one by i, the
                # rule set and the ends of the line; streets and blocks are in the facts files
                p = {'k': bucket(r), 'sp': round(r['sp'], 1), 'i': z['curb_zone_id'][:ZID], 'ps': set_ids[pids], 'len': round(r['len'], 1)}
                if z.get('last_updated_date'): p['u'] = int(time.strftime('%Y%m%d', time.gmtime(z['last_updated_date'] / 1000)))
                f.write(json.dumps({'type': 'Feature', 'properties': p,
                                    'geometry': {'type': 'LineString', 'coordinates': [[round(x, 6), round(y, 6)] for x, y, *_ in r['c']]}},
                                   separators=(',', ':')) + '\n')
        with open(os.path.join(a.out, 'policy_sets.json'), 'w') as f:
            json.dump({'pulled': pulled, 'note': "rule sets for curb_zones.pmtiles' ps: each a zone's curb_policy_ids (without the base policy)", 'sets': sets}, f, separators=(',', ':'))
            f.write('\n')
        print(f'  {len(sets):,} rule sets')
    if a.prev_zones:
        write_changes(a, Z, P, pulled)
    write_nodes(a.out, Z, pulled)
    census = write_census(a.out, blocks_out, pulled)
    c = census['city']
    print(f"  census: {c['spaces']:,} parking spaces (free {c['free']:,}, permit {c['permit']:,}, paid {c['paid']:,}, other {c['other']:,}), "
          f"{c['driveways']:,} driveways, {c['curb_m'] / 1609.344:,.0f} mi of curb ({c['no_parking_m'] / max(1, c['curb_m']):.0%} no parking), "
          f"{c['homes']:,} homes: {c['spaces'] / max(1, c['homes']):.2f} spaces per home; tables for {', '.join(census['sets'])}")
    tot = collections.Counter()
    for r in Z:
        tot[bucket(r)] += r['sp']
    print(f"curb facts: {len(Z):,} zones, {placed:,} on a street side ({placed / max(1, len(Z)):.1%}), {on_block:,} on an assessor block ({on_block / max(1, len(Z)):.1%}), {unknown:,} with rules unknown")
    print(f"  {len(by_side):,} street sides on {len(sides):,} streets; {len(blocks_out):,} assessor blocks; {time.time() - t0:.0f} s")
    print('  spaces citywide: ' + ', '.join(f'{k} {v:,.0f}' for k, v in tot.most_common() if v >= 1) + f"; total {sum(tot.values()):,.0f}")


if __name__ == '__main__':
    main()
