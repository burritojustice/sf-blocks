"""crops of the scan around places, with today's streets drawn on (red) through the current fit, to read
control points by eye. python3 crop.py out.png 'name;lon;lat' ...  (half-size HALF px, tiled 2 across)"""
import json, sys, math
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
HALF = 230
A = np.array(json.load(open('affine_cur.json'))['to_px'])
to_px = lambda lon, lat: (A[0][0] * lon + A[0][1] * lat + A[0][2], A[1][0] * lon + A[1][1] * lat + A[1][2])
d = json.load(open('/home/claude/sf-blocks/data/streets.json'))
F = d['seg_fields']; gi = F.index('geom')
segs = []
for r in d['segs']:
    g = r[gi]; x, y = g[0], g[1]; pts = [(x / 1e5, y / 1e5)]
    for i in range(2, len(g), 2):
        x += g[i]; y += g[i + 1]; pts.append((x / 1e5, y / 1e5))
    segs.append(pts)
full = Image.open('full.png').convert('RGB')
out, places = sys.argv[1], [a.split(';') for a in sys.argv[2:]]
tiles = []
for name, lon, lat in places:
    lon, lat = float(lon), float(lat); px, py = to_px(lon, lat)
    c = full.crop((int(px) - HALF, int(py) - HALF, int(px) + HALF, int(py) + HALF)); dr = ImageDraw.Draw(c)
    for s in segs:
        if all(abs(p[0] - lon) > 0.004 or abs(p[1] - lat) > 0.004 for p in s): continue
        q = [(to_px(*p)[0] - px + HALF, to_px(*p)[1] - py + HALF) for p in s]
        dr.line(q, fill=(230, 40, 40), width=1)
    dr.line((HALF - 8, HALF, HALF + 8, HALF), fill=(0, 120, 255), width=2); dr.line((HALF, HALF - 8, HALF, HALF + 8), fill=(0, 120, 255), width=2)
    dr.rectangle((0, 0, 2 * HALF - 1, 2 * HALF - 1), outline=(0, 0, 0)); dr.text((6, 6), f'{name} ({int(px)},{int(py)})', fill=(0, 0, 255))
    tiles.append(c)
cols = 2; rows = math.ceil(len(tiles) / cols)
sheet = Image.new('RGB', (cols * 2 * HALF, rows * 2 * HALF), 'white')
for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * 2 * HALF, (i // cols) * 2 * HALF))
sheet.save(out)
