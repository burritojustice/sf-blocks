"""carry the 1853 chart's control points onto the 1857 scan: predict each through the two georeferences (1853 px ->
lon/lat by an affine on its own control points; lon/lat -> 1857 px by the 1857 bent fit), warp a 1853 patch into the
1857 frame, and slide it up to SHIFT px for the best match (both blurred, so engraving style matters less)."""
import cv2, numpy as np, csv, json
SHIFT, HALF = 40, 110
a = cv2.GaussianBlur(cv2.imread('full.png', 0), (0, 0), 1.8).astype(np.float32)
b = cv2.GaussianBlur(cv2.imread('/home/claude/sf-blocks/tools/georef/1857/work/full.png', 0), (0, 0), 1.8).astype(np.float32)
rows = list(csv.DictReader(open('/home/claude/sf-blocks/data/georef/uscs-1853/control_points.csv')))
P = np.array([[float(r['px_x']), float(r['px_y'])] for r in rows]); G = np.array([[float(r['lon']), float(r['lat'])] for r in rows])
f53, *_ = np.linalg.lstsq(np.c_[P, np.ones(len(P))], G, rcond=None)          # 1853 px -> lon/lat
# the 1857 bent fit: affine plus thin-plate spline, from the match map's build
import importlib.util, sys
g = '/home/claude/sf-blocks/tools/georef/1857/work/'
A57 = np.array(json.load(open(g + 'affine_cur.json'))['to_px'])
k = json.load(open(g + 'inliers.json')); so = [r for r in json.load(open(g + 'soma_fit.json')) if r['in_soma_fit']]
pts = [(r['lon'], r['lat'], r['px0'] + r['dx'], r['py0'] + r['dy']) for r in k + so] + [(-122.42695, 37.76443, 2998, 1963)]
Q = np.array(list({(round(p[0], 5), round(p[1], 5)): p for p in pts}.values()))
aff = lambda lon, lat: np.c_[A57[0][0] * lon + A57[0][1] * lat + A57[0][2], A57[1][0] * lon + A57[1][1] * lat + A57[1][2]]
lon0, lat0 = Q[:, 0].mean(), Q[:, 1].mean(); X = np.c_[(Q[:, 0] - lon0) * 88000, (Q[:, 1] - lat0) * 111000]; R = Q[:, 2:4] - aff(Q[:, 0], Q[:, 1])
U = lambda r2: np.where(r2 > 0, 0.5 * r2 * np.log(np.maximum(r2, 1e-12)), 0)
n = len(X); K = U(((X[:, None] - X[None]) ** 2).sum(-1)) + 1e5 * np.eye(n); Pm = np.c_[np.ones(n), X]
w = np.linalg.solve(np.block([[K, Pm], [Pm.T, np.zeros((3, 3))]]), np.r_[R, np.zeros((3, 2))])
def to57(lon, lat):
    x = np.c_[(np.atleast_1d(lon) - lon0) * 88000, (np.atleast_1d(lat) - lat0) * 111000]
    return aff(np.atleast_1d(lon), np.atleast_1d(lat)) + U(((x[:, None] - X[None]) ** 2).sum(-1)) @ w[:n] + np.c_[np.ones(len(x)), x] @ w[n:]
out = []
for r, p in zip(rows, P):
    # local map 1853 px -> 1857 px, from three nearby points through both fits
    tri = np.array([p, p + [60, 0], p + [0, 60]])
    ll = np.c_[tri, np.ones(3)] @ f53; q = to57(ll[:, 0], ll[:, 1])
    M = cv2.getAffineTransform(tri.astype(np.float32), q.astype(np.float32))   # 1853 px -> 1857 px near p
    c = q[0]; T = HALF + SHIFT
    if not (T < c[0] < b.shape[1] - T and T < c[1] < b.shape[0] - T): continue
    # warp the 1853 patch into a window of the 1857 frame centred on the prediction
    Mw = M.copy(); Mw[:, 2] -= (c - HALF)                  # so the prediction lands at (HALF, HALF) of the patch
    patch = cv2.warpAffine(a, Mw, (2 * HALF, 2 * HALF), flags=cv2.INTER_LINEAR, borderValue=255)
    win = b[int(c[1]) - T:int(c[1]) + T, int(c[0]) - T:int(c[0]) + T]
    res = cv2.matchTemplate(win, patch, cv2.TM_CCOEFF_NORMED)
    _, sc, _, loc = cv2.minMaxLoc(res)
    dx, dy = loc[0] - SHIFT, loc[1] - SHIFT
    # how sharp is the peak: the best score elsewhere, at least 12 px away
    r2 = res.copy(); cv2.circle(r2, loc, 12, -1, -1); second = r2.max()
    out.append({'streets': r['streets'], 'lon': float(r['lon']), 'lat': float(r['lat']), 'px57_pred': c.round(1).tolist(),
                'px57': [round(c[0] + dx, 1), round(c[1] + dy, 1)], 'score': round(float(sc), 3), 'second': round(float(second), 3)})
json.dump(out, open('carried.json', 'w'), indent=0)
sc = np.array([o['score'] for o in out]); sh = np.array([np.hypot(o['px57'][0] - o['px57_pred'][0], o['px57'][1] - o['px57_pred'][1]) for o in out])
print(len(out), 'carried; score median', round(float(np.median(sc)), 2), '| shift from prediction median', round(float(np.median(sh)), 1), 'px')
