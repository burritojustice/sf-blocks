"""data.json for the 1857 match map: dots (each tried corner), today's streets through the straight and bent fits,
all in the page's frame (the scan turned north-up, at half size)."""
import json, numpy as np
from PIL import Image
g = '/home/claude/sf-blocks/tools/georef/1857/work/'
W0, SC = 11297, 2
old = json.load(open('data.json'))
m = json.load(open(g + 'matches.json')); fit = {r['cnn'] for r in json.load(open(g + 'inliers.json'))}
so = [r for r in json.load(open(g + 'soma_fit.json')) if r['in_soma_fit']]
A = np.array(json.load(open(g + 'affine_cur.json'))['to_px'])
aff = lambda lon, lat: np.c_[A[0][0] * lon + A[0][1] * lat + A[0][2], A[1][0] * lon + A[1][1] * lat + A[1][2]]
d = json.load(open('/home/claude/sf-blocks/data/streets.json')); F = d['seg_fields']; S = d['strings']
fi, ti, hi, gi, ci = F.index('f_node_cnn'), F.index('t_node_cnn'), F.index('analysis_neighborhood'), F.index('geom'), F.index('cnn')

def is_ramp(name, cls):
    """freeways (class 1), ramps (class 6) and anything named as a ramp or highway: no 1850s street under them"""
    n = (name or '').upper()
    return cls in (1, 6) or 'RAMP' in n or n.startswith(('HWY', 'I-80', 'I-280', 'US-101')) or ' HWY' in n or 'FWY' in n or 'FREEWAY' in n
ni = F.index('streetname')
nm = lambda r: (S[r[ni]] if isinstance(r[ni], int) else r[ni]) or ''
ramp_nodes = {n for r in d['segs'] if is_ramp(nm(r), r[F.index('classcode')]) for n in (r[fi], r[ti])}
hood = {}
for r in d['segs']:
    h = S[r[hi]] if isinstance(r[hi], int) else r[hi]
    for n in (r[fi], r[ti]): hood.setdefault(n, h)
# bent fit: thin-plate spline on top of the affine, through the downtown inliers, South of Market's and Mission Dolores
# John's hand-placed corners (match map fixes, page frame -> scan px) come first, so they win over matched ones
ll = {r['cnn']: (r['lon'], r['lat']) for r in m}
fixes = [(*ll[f[1]], W0 - f[4] * SC, f[3] * SC) for f in json.load(open(g + 'fixes.json')) if f[0] == 'corner' and f[1] in ll]
pts = fixes + [(r['lon'], r['lat'], r['px0'] + r['dx'], r['py0'] + r['dy']) for r in json.load(open(g + 'inliers.json')) + so if r['cnn'] not in ramp_nodes] + [(-122.42695, 37.76443, 2998, 1963)]
# John's street ties: the point on today's street (segment i, t along it) sits at the tie's spot on the chart
geo = {}
for r in d['segs']:
    gg = r[gi]; x, y = gg[0], gg[1]; q = [(x / 1e5, y / 1e5)]
    for i in range(2, len(gg), 2): x += gg[i]; y += gg[i + 1]; q.append((x / 1e5, y / 1e5))
    geo[r[ci]] = q
for f in json.load(open(g + 'fixes.json')):
    if f[0] != 'street' or f[1] not in geo: continue
    q, i, t = geo[f[1]], f[5], f[6]
    fixes.append((q[i][0] + t * (q[i + 1][0] - q[i][0]), q[i][1] + t * (q[i + 1][1] - q[i][1]), W0 - f[4] * SC, f[3] * SC))
pts = fixes + pts[len(fixes) - sum(1 for f in json.load(open(g + 'fixes.json')) if f[0] == 'street' and f[1] in geo):]
shore = {f['properties']['id']: f['geometry']['coordinates'] for f in json.load(open('/home/claude/sf-blocks/data/layers/shoreline.geojson'))['features']}
hl = {h['name']: h for h in json.load(open('/home/claude/sf-blocks/tools/georef/1857/work/hills.json'))}
extra = []
for f in json.load(open(g + 'fixes.json')):
    if f[0] == 'shore' and f[1] in shore:
        q, i, t = shore[f[1]], f[5], f[6]; extra.append((q[i][0] + t * (q[i + 1][0] - q[i][0]), q[i][1] + t * (q[i + 1][1] - q[i][1]), W0 - f[4] * SC, f[3] * SC))
    if f[0] == 'hill' and f[2] in hl: extra.append((hl[f[2]]['lon'], hl[f[2]]['lat'], W0 - f[4] * SC, f[3] * SC))
nx = len(fixes); fixes += extra; pts = fixes + pts[nx:]
print(len(fixes), 'hand-placed corners, street and shore ties, and hilltops in the bent fit')
seen = set(); P = []
for p in pts:
    k = (round(p[0], 5), round(p[1], 5))
    if k not in seen: seen.add(k); P.append(p)
P = np.array(P); lon0, lat0 = P[:, 0].mean(), P[:, 1].mean(); kx, ky = 88000, 111000
X = np.c_[(P[:, 0] - lon0) * kx, (P[:, 1] - lat0) * ky]; R = P[:, 2:4] - aff(P[:, 0], P[:, 1])
U = lambda r2: np.where(r2 > 0, 0.5 * r2 * np.log(np.maximum(r2, 1e-12)), 0)
n = len(X); K = U(((X[:, None] - X[None]) ** 2).sum(-1)) + 1e5 * np.eye(n); Pm = np.c_[np.ones(n), X]
w = np.linalg.solve(np.block([[K, Pm], [Pm.T, np.zeros((3, 3))]]), np.r_[R, np.zeros((3, 2))])
def bent(lon, lat):
    x = np.c_[(lon - lon0) * kx, (lat - lat0) * ky]
    return aff(lon, lat) + U(((x[:, None] - X[None]) ** 2).sum(-1)) @ w[:n] + np.c_[np.ones(len(x)), x] @ w[n:]
page = lambda px: [(round(p[1] / SC, 1), round((W0 - p[0]) / SC, 1)) for p in px]
p0 = aff(np.array([-122.40]), np.array([37.79]))[0]
pe = aff(np.array([-122.40 + 1 / 88000]), np.array([37.79]))[0] - p0; pn = aff(np.array([-122.40]), np.array([37.79 + 1 / 111000]))[0] - p0
Minv = np.linalg.inv(np.c_[pe, pn])
m = [r for r in m if r['cnn'] not in ramp_nodes]
lon = np.array([r['lon'] for r in m]); lat = np.array([r['lat'] for r in m])
E_, B_ = aff(lon, lat), bent(lon, lat)
dots = []
for r, e, b in zip(m, E_, B_):
    sc = r['score']; f = np.array([r['px0'] + r['dx'], r['py0'] + r['dy']])
    c = ('strong' if sc >= 0.35 else 'good' if sc >= 0.25 else 'fair') if r['cnn'] in fit else ('disagrees' if sc >= 0.2 else 'weak')
    (x, y), (ex, ey), (bx, by) = page([f, e, b])
    dots.append([r['streets'].title(), round(sc * 100), c, x, y, ex, ey, round(float(np.hypot(*(Minv @ (f - e)))), 1), hood.get(r['cnn'], ''), bx, by, r['cnn']])
streets = {'bent': [], 'straight': []}
for r in d['segs']:
    gg = r[gi]; x, y = gg[0], gg[1]; q = [(x / 1e5, y / 1e5)]
    for i in range(2, len(gg), 2): x += gg[i]; y += gg[i + 1]; q.append((x / 1e5, y / 1e5))
    q = np.array(q)
    if is_ramp(nm(r), r[F.index('classcode')]): continue
    if q[:, 0].min() > -122.36 or q[:, 0].max() < -122.52 or q[:, 1].max() < 37.70 or q[:, 1].min() > 37.82: continue
    for k, f in (('bent', bent), ('straight', aff)):
        px = f(q[:, 0], q[:, 1])
        if (px[:, 0] < 0).all() or (px[:, 0] > W0).all() or (px[:, 1] < 0).all() or (px[:, 1] > 7822).all(): continue
        streets[k].append([r[ci]] + [round(v) for p in page(px) for v in p])
# the published shorelines (sf-blocks), 1853 and 1857, through both fits: [survey, kind, id, x, y, ...]
shores = {'bent': [], 'straight': []}
for f in json.load(open('/home/claude/sf-blocks/data/layers/shoreline.geojson'))['features']:
    pr = f['properties']
    if pr['survey'] not in ('1853', '1857'): continue
    q = np.array(f['geometry']['coordinates'])
    for k, fn in (('bent', bent), ('straight', aff)):
        shores[k].append([pr['survey'], pr['kind'], pr['id']] + [round(v, 1) for p in page(fn(q[:, 0], q[:, 1])) for v in p])
hills = []
for h in json.load(open('/home/claude/sf-blocks/tools/georef/1857/work/hills.json')):
    (bx, by), = page(bent(np.array([h['lon']]), np.array([h['lat']]))); (sx, sy), = page(aff(np.array([h['lon']]), np.array([h['lat']])))
    hills.append([h['name'], h['lon'], h['lat'], bx, by, sx, sy, h['elev_m'], h['note']])
json.dump({'hills': hills, 'shores_bent': shores['bent'], 'shores_straight': shores['straight'], 'names': old['names'], 'W': old['W'], 'H': old['H'], 'tiles': old['tiles'], 'pts': dots, 'streets_bent': streets['bent'], 'streets_straight': streets['straight'],
           'frame': {'W0': W0, 'SC': SC, 'note': 'page x = scan y / SC; page y = (W0 - scan x) / SC'}}, open('data.json', 'w'), separators=(',', ':'))
print(len(dots), 'dots;', len(streets['bent']), 'streets')
