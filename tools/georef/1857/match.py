"""1857 chart georeference, step 1: match today's streets to the scan around each intersection.

For each intersection with 3+ street legs inside the chart's frame, draw today's street corridors (real widths)
into the scan's pixels through the current affine, slide the drawing up to SHIFT px, and keep the shift with
the best normalized correlation against the scan (streets are white on the chart, blocks inked).
Writes matches.json: [{cnn, streets, lon, lat, px0, py0, dx, dy, score}].
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
Image.MAX_IMAGE_PIXELS = None

AFF = sys.argv[1] if len(sys.argv) > 1 else 'affine0.json'
EDGES = '--edges' in sys.argv
BOX = [float(v) for v in next((a for a in sys.argv if a.startswith('--box=')), '--box=-999,-999,999,999')[6:].split(',')]
OUT = next((a[6:] for a in sys.argv if a.startswith('--out=')), 'matches.json')
SHIFT = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 45
R = 110          # template half-size, px
M_PER_DEG = (88000, 111000)

d = json.load(open('/home/claude/sf-blocks/data/streets.json'))
F = d['seg_fields']; S = d['strings']
gi, fi, ti, ni, ci = F.index('geom'), F.index('f_node_cnn'), F.index('t_node_cnn'), F.index('streetname'), F.index('classcode')
segs = []
for r in d['segs']:
    g = r[gi]; x, y = g[0], g[1]; pts = [(x / 1e5, y / 1e5)]
    for i in range(2, len(g), 2):
        x += g[i]; y += g[i + 1]; pts.append((x / 1e5, y / 1e5))
    segs.append({'name': S[r[ni]] if isinstance(r[ni], int) else r[ni], 'f': r[fi], 't': r[ti], 'pts': pts, 'cls': r[ci]})

def is_ramp(name, cls):
    """freeways (class 1), ramps (class 6) and anything named as a ramp or highway: no 1850s street under them"""
    n = (name or '').upper()
    return cls in (1, 6) or 'RAMP' in n or n.startswith(('HWY', 'I-80', 'I-280', 'US-101')) or ' HWY' in n or 'FWY' in n or 'FREEWAY' in n
ramp_nodes = {n for s in segs if is_ramp(s['name'], s['cls']) for n in (s['f'], s['t'])}
segs = [s for s in segs if not is_ramp(s['name'], s['cls'])]
legs = {}
for s in segs:
    for n in (s['f'], s['t']):
        legs.setdefault(n, []).append(s)
nodes = {n[0]: (n[1] / 1e5, n[2] / 1e5) for n in d['nodes']}

A = json.load(open(AFF))   # {'px': [[a,b,c],[d,e,f]]} lon/lat -> px ; and inverse
P = np.array(A['to_px'])
to_px = lambda lon, lat: (P[0][0] * lon + P[0][1] * lat + P[0][2], P[1][0] * lon + P[1][1] * lat + P[1][2])

mask = [tuple(map(int, p.split(','))) for p in open('mask.txt').read().split()]
def in_poly(p, poly):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c

def width_m(s):
    n = s['name'] or ''
    if n.startswith('MARKET'): return 36.6
    a, b = s['pts'][0], s['pts'][-1]
    br = math.degrees(math.atan2((b[0] - a[0]) * M_PER_DEG[0], (b[1] - a[1]) * M_PER_DEG[1])) % 90
    return 25.0 if 25 < br < 65 else 21.0   # the south-of-Market grid runs at about 45°

img = np.asarray(Image.open('full.png').filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32)
H, W = img.shape
mpp = math.hypot(*(np.array(to_px(-122.40, 37.79)) - np.array(to_px(-122.40 + 1 / M_PER_DEG[0] * 100, 37.79)))) / 100  # px per m
print('px per m', round(mpp, 3))

out = []
cand = [(n, ll) for n, ll in nodes.items() if n in legs and len(legs[n]) >= 3 and n not in ramp_nodes]
for k, (n, (lon, lat)) in enumerate(cand):
    px, py = to_px(lon, lat)
    if not (BOX[0] <= lon <= BOX[2] and BOX[1] <= lat <= BOX[3]):
        continue
    if not (R + SHIFT < px < W - R - SHIFT and R + SHIFT < py < H - R - SHIFT) or not in_poly((px, py), mask):
        continue
    # streets near the node: every segment with a point within 160 m
    near = [s for s in segs if s['cls'] not in (0,) and any(abs(p[0] - lon) * M_PER_DEG[0] < 160 and abs(p[1] - lat) * M_PER_DEG[1] < 160 for p in s['pts'])]
    T = R + SHIFT
    tpl = Image.new('L', (2 * R, 2 * R), 0); dr = ImageDraw.Draw(tpl)
    for s in near:
        q = [to_px(*p) for p in s['pts']]; q = [(x - px + R, y - py + R) for x, y in q]
        if EDGES:   # the corridor's two edges as thin lines, matched against ink (the chart's dashed street lines)
            import math as _m
            half = width_m(s) * mpp / 2
            for a, b in zip(q, q[1:]):
                L = _m.hypot(b[0] - a[0], b[1] - a[1]) or 1; nx, ny = -(b[1] - a[1]) / L * half, (b[0] - a[0]) / L * half
                for sg in (1, -1): dr.line([(a[0] + sg * nx, a[1] + sg * ny), (b[0] + sg * nx, b[1] + sg * ny)], fill=255, width=3)
        else:
            dr.line(q, fill=255, width=max(2, int(round(width_m(s) * mpp))))
    t = np.asarray(tpl, dtype=np.float32)
    if t.mean() < 20 or t.mean() > 200:
        continue
    t = (t - t.mean()) / (t.std() + 1e-6)
    win = img[int(py) - T:int(py) + T, int(px) - T:int(px) + T]
    if EDGES: win = 255 - win
    best = (-9, 0, 0)
    for step, rng in ((3, range(-SHIFT, SHIFT + 1, 3)), (1, None)):
        if rng is None:
            _, bx, by = best; rng2 = [(bx + i, by + j) for i in range(-3, 4) for j in range(-3, 4)]
        else:
            rng2 = [(i, j) for i in rng for j in rng]
        for dx, dy in rng2:
            if abs(dx) > SHIFT or abs(dy) > SHIFT: continue
            w = win[T - R + dy:T + R + dy, T - R + dx:T + R + dx]
            w = (w - w.mean()) / (w.std() + 1e-6)
            sc = float((w * t).mean())
            if sc > best[0]: best = (sc, dx, dy)
    sc, dx, dy = best
    names = sorted({s['name'] for s in legs[n] if s['name']})
    out.append({'cnn': n, 'streets': ' & '.join(names), 'lon': lon, 'lat': lat, 'px0': round(px, 1), 'py0': round(py, 1), 'dx': dx, 'dy': dy, 'score': round(sc, 3)})
    if len(out) % 100 == 0: print(len(out), 'matched', flush=True)
json.dump(out, open(OUT, 'w'))
print('done', len(out))
