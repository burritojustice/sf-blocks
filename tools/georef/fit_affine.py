# 1857 chart georeference (sf-blocks tools/georef). Needs numpy and Pillow; run from a folder holding full.png (the scan), mask.txt and a starting affine.
"""1857 chart georeference, step 2: RANSAC affine on the matched intersections; keep inliers within TOL px.
Writes affine1.json (lon/lat -> px, for another matching pass) and inliers.json."""
import json, random, sys
import numpy as np
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 10
MIN_SCORE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
m = [r for r in json.load(open('matches.json')) if r['score'] >= MIN_SCORE]
G = np.array([[r['lon'], r['lat'], 1] for r in m]); X = np.array([[r['px0'] + r['dx'], r['py0'] + r['dy']] for r in m])
best = None; random.seed(1)
for _ in range(4000):
    idx = random.sample(range(len(m)), 3)
    try: sol = np.linalg.solve(G[idx], X[idx])
    except np.linalg.LinAlgError: continue
    err = np.hypot(*(G @ sol - X).T); inl = err < TOL
    if best is None or inl.sum() > best[0]: best = (inl.sum(), inl)
inl = best[1]
for _ in range(3):   # refit on the inliers, then re-pick them
    sol, *_ = np.linalg.lstsq(G[inl], X[inl], rcond=None)
    err = np.hypot(*(G @ sol - X).T); inl = err < TOL
sol, *_ = np.linalg.lstsq(G[inl], X[inl], rcond=None); err = np.hypot(*(G @ sol - X).T)
# meters: invert to lon/lat, measure there
inv, *_ = np.linalg.lstsq(np.c_[X[inl], np.ones(inl.sum())], G[inl][:, :2], rcond=None)
ll = np.c_[X[inl], np.ones(inl.sum())] @ inv
em = np.hypot((ll[:, 0] - G[inl][:, 0]) * 88000, (ll[:, 1] - G[inl][:, 1]) * 111000)
print(f'{len(m)} matches with score >= {MIN_SCORE}; {inl.sum()} inliers within {TOL} px; RMS {np.sqrt((em ** 2).mean()):.1f} m, max {em.max():.1f} m')
json.dump({'to_px': sol.T.tolist()}, open('affine1.json', 'w'))
keep = [dict(r, err_px=round(float(e), 1)) for r, e, k in zip(m, err, inl) if k]
json.dump(keep, open('inliers.json', 'w'))
lat = [r['lat'] for r in keep]; lon = [r['lon'] for r in keep]
print('extent', min(lon), max(lon), min(lat), max(lat))
