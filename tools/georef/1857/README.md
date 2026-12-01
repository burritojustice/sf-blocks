# 1857 chart: georeference workbench

Scratch tools for fitting the 1857 Coast Survey chart (Rumsey's scan, 11297 × 7822 px, about 0.85 m a pixel, north to the right) more closely than the affine in `data/georef/uscs-1857/`. They're kept here so the work can be picked up again; they aren't part of the build. They need numpy, Pillow and scipy (`carry.py` also needs OpenCV), and the paths assume the sf-blocks clone is at `/home/claude/sf-blocks` (Claude's session layout).

The scan isn't committed: download Rumsey's full-size image (RUMSEY~8~1~239938~5512085) to `work/full.png`.

## Where it stands (2026-12-01)

- **The published affine** (`data/georef/uscs-1857/`, 337 corners plus Mission Dolores) is good downtown, about 3.7 m RMS. South of Market the chart is about 10 m off it; the 1853 chart shows the same offset. South of 16th St the fit is barely constrained.
- **The bent fit** is a thin-plate spline through the affine's corners, 66 South of Market matches (`work/soma_fit.json`), and John's hand-placed corners and street ties. It's what the match map draws as "Bent fit".
- **John's placements** are in `data/georef/uscs-1857/hand_points.csv`, 53 rows: 25 corners, 9 street ties, 5 hilltops and 14 ties to the 1857 T-sheet shoreline. Each row has its real-world position (`lon`, `lat`), its source, where it sits on the scan (`px_x`, `px_y`) and where the fit put it before the move (`from_px_x`, `from_px_y`). The hilltops and shore ties are **not** in the fit yet. They're being held out as checks (see "Keeping sources independent" in `docs/shoreline.md`).
- **What the held-out points say:** compared with the street fit, the chart's 1857 shore sits about 17 m west and 30 m north of the T-sheet line (±6 m and ±14 m across 14 ties). The hilltops sit about 45 m north (5 summits, noisy). Two independent sources agree that the fit in the south is too far south, so the fit is what's wrong there, not the T-sheet.
- **Hilltops:** `work/hills.json` and `data/georef/hilltops.csv` hold 14 summits from USGS elevation (Terrarium z15, found by `summits.py`), including Noe Valley (Dolores St) and Duncan Hill.

## Files

| File | What it does |
| --- | --- |
| `match.py` | Matches today's streets to the scan around each intersection: draws the corridors at real widths, then slides the drawing for the best correlation. Highway ramps are ignored. Options: `--edges`, `--box=`, `--out=` |
| `fit.py`, `somafit.py` | Affine fit with RANSAC; the separate South of Market fit |
| `loo.py` | Leave-one-out test: how well the bent fit predicts each hand-placed corner when that corner is left out |
| `carry.py` | Carries the 1853 chart's control points onto the 1857 scan through both fits plus patch matching. Only useful as suggestions, since it's circular (`docs/shoreline.md`) |
| `summits.py` | Finds hilltops in the terrain tiles |
| `crop.py`, `zoom.py` | Crops of the scan with today's streets drawn on, for checking by eye |
| `matchmap/` | The match map page (Leaflet), `build_data.py` (writes `data.json`: dots, streets and shorelines through both fits, hilltops) and the current `data.json`. Live as a Claude artifact: https://claude.ai/artifact/XmTopgCtrCbsQFTQUSyePF (John's placements are saved in its database) |
| `work/` | Fits and matches: `affine_cur.json`, `inliers.json`, `soma_fit.json`, `matches.json`, and `fixes.json` (an older, shorter list of John's placements than `hand_points.csv`) |

## Next steps

1. Switch `matchmap/build_data.py` to read `hand_points.csv`. Fit on corners and street ties only, and report the held-out hilltop and shore-tie errors by area.
2. Choose the spline's stiffness by leaving out whole areas, not by eye.
3. Rerun `match.py` from the bent fit with a small search (about ±15 px). South of Townsend, match whole street lines against the dashed survey lines (see the issue).
4. Then move the result into `data/georef/uscs-1857/` as a second, bent georeference, with the error by area written down.
