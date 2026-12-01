"""summits in the 1857 chart's area from Terrarium z15 tiles: local maxima with 25 m+ of prominence (rough)"""
import math, os, io, urllib.request, numpy as np, json
from PIL import Image
Z = 15
def tile(lon, lat):
    n = 2 ** Z; x = (lon + 180) / 360 * n; y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; return x, y
x0, y0 = tile(-122.455, 37.815); x1, y1 = tile(-122.375, 37.733)
X0, Y0, X1, Y1 = int(x0), int(y0), int(x1), int(y1)
rows = []
for ty in range(Y0, Y1 + 1):
    row = []
    for tx in range(X0, X1 + 1):
        f = f'{tx}_{ty}.png'
        if not os.path.exists(f):
            urllib.request.urlretrieve(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{tx}/{ty}.png', f)
        a = np.asarray(Image.open(f).convert('RGB')).astype(float)
        row.append(a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)
    rows.append(np.hstack(row))
E_ = np.vstack(rows); np.save('dem.npy', E_); print(E_.shape, E_.max())
def ll(px, py):
    n = 2 ** Z; x = X0 + px / 256; y = Y0 + py / 256
    return x / n * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
from scipy.ndimage import maximum_filter, gaussian_filter
S = gaussian_filter(E_, 1.0)
pk = (S == maximum_filter(S, size=41)) & (S > 25)
out = []
for py, px in zip(*np.nonzero(pk)):
    # prominence-ish: drop within 300 m ring
    r = 70; ring = S[max(0, py - r):py + r, max(0, px - r):px + r]
    lon, lat = ll(px + 0.5, py + 0.5)
    out.append({'lon': round(lon, 6), 'lat': round(lat, 6), 'm': round(float(S[py, px]), 1), 'drop300': round(float(S[py, px] - np.percentile(ring, 10)), 1)})
out.sort(key=lambda o: -o['m'])
json.dump(out, open('summits.json', 'w'), indent=0)
for o in out: print(o)
