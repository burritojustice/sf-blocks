#!/usr/bin/env python3
"""Build the Assessor's secured roll (DataSF wv5m-vpq2) into map data, #233.

  python3 scripts/build_assessor.py --in DIR --out DIR [--repo data/assessor]

--in holds what the Assessor profile Action pulled: rolls/<year>.csv.gz and parcels.csv.gz.
--out gets the files for R2 (too big or too many for git):
  lots.csv          the latest roll by outline (mapblklot), condo units added up; joined onto our parcels tiles
                    with tippecanoe's tile-join to make assessor_lots.pmtiles
  exclude.txt       the parcels tiles' own fields, for tile-join -x
  blocks/<b>.json   every roll year for every lot on assessor block <b> (a lot's record and its history)
--repo gets the small summaries apps load (committed):
  blocks.json       by assessor block; areas.json by analysis neighborhood and supervisor district; stats.json

Homeowner's exemptions are only ever counted, never shown per lot: a block's share is given when it has at least
MIN_HOMES residential lots, rounded to 10%. Standard library only.
"""
import argparse, csv, gzip, json, math, re, statistics, sys, time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from profile_assessor import rolls, num            # noqa: E402
import build_facts as bf                            # noqa: E402  (PMTiles and vector tile readers)

PARCEL_TILES = ROOT / 'data' / 'Land_Use_with_Active_Parcel_Information.pmtiles'
RES_USE = {'SRES', 'MRES'}
HOME_USE = 'SRES'   # one home per roll lot: a house or a condo unit (apartment buildings and flats are MRES)
MIN_HOMES = 10              # residential lots a block needs before its homeowner's exemption share is shown
RECENT = 5                  # sale years counted as "recent" for land value per square foot
SQFT = 10.7639
GROW_SHARE, GROW_SQFT = 0.10, 200
NEW_BUILT_YEARS = 3         # a new parcel whose year built is this close to when it first appears is a new building    # building work: the building's area grew by 10% and 200 sq ft or more (or it gained a story)


def log(*a): print(*a, file=sys.stderr, flush=True)


def whole(v):
    f = num(v)
    return None if f is None else int(round(f))


def year_built(v, last):
    y = whole(v)
    return y if y and 1800 <= y <= last + 1 else None


ADDR = re.compile(r'^(\d{4}[A-Z]?)\s+(\d{4}[A-Z]?)\s+(.*?)\s*([A-Z]{2})?(\w{4})?$')


def address(raw):
    """'0000 3001 HYDE                ST0000' → '3001 Hyde St'; '1179 1177 CHURCH ST0000' → '1177–1179 Church St'.
    Best effort: the roll packs the number range, name, street type and unit into one padded field."""
    s = ' '.join((raw or '').split())
    m = ADDR.match(s)
    if not m: return s.title()
    a, b, name, kind, unit = m.groups()
    a, b = a.lstrip('0'), b.lstrip('0')
    nums = '–'.join(sorted({a, b} - {''}, key=lambda x: (len(x), x)))
    unit = (unit or '').lstrip('0')
    return ' '.join(x for x in (nums, name.title(), (kind or '').title(), f'#{unit}' if unit else '') if x)


def street_num(raw):
    """'1179 1177 CHURCH ST0000' → '1177–1179'; '' when the roll has no number. For the lot labels on the map."""
    m = ADDR.match(' '.join((raw or '').split()))
    if not m: return ''
    a, b = m.group(1).lstrip('0'), m.group(2).lstrip('0')
    return '–'.join(sorted({a, b} - {''}, key=lambda x: (len(x), x)))


def lot_fields(r, last):
    """One roll row → the fields we keep (None for empty, which isn't stored)."""
    land, impr = whole(r.get('assessed_land_value')), whole(r.get('assessed_improvement_value'))
    return {
        'use': r.get('use_code') or None,
        'cls': r.get('property_class_code') or None,
        'yb': year_built(r.get('year_property_built'), last),
        'units': whole(r.get('number_of_units')) or None,
        'stories': whole(r.get('number_of_stories')) or None,
        'rooms': whole(r.get('number_of_rooms')) or None,
        'baths': num(r.get('number_of_bathrooms')) or None,
        'bldg': whole(r.get('property_area')) or None,
        'lot': whole(r.get('lot_area')) or None,
        'land': land or None,
        'impr': impr or None,
        'status': (r.get('status_code') or 'NA') if (r.get('status_code') or 'NA') != 'NA' else None,
    }


# ---------------------------------------------------------------- lot outline areas from our parcels tiles

def clip(ring, ext):
    """Sutherland–Hodgman against the tile square, so the buffer around each tile isn't counted twice."""
    for axis, lim, keep in ((0, 0, 1), (0, ext, -1), (1, 0, 1), (1, ext, -1)):
        out, n = [], len(ring)
        for i in range(n):
            p, q = ring[i], ring[(i + 1) % n]
            pin, qin = (p[axis] - lim) * keep >= 0, (q[axis] - lim) * keep >= 0
            if pin: out.append(p)
            if pin != qin:
                t = (lim - p[axis]) / (q[axis] - p[axis])
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        ring = out
        if not ring: break
    return ring


def outline_areas():
    """mapblklot → (outline area in sq ft, its fields in the tiles) from the z15 parcels tiles. Condo buildings are
    in the tiles once per unit, all the same outline, so each tile counts an outline once (the largest copy)."""
    piece, keys = {}, set()
    lat = math.radians(37.76)
    for x, y, data in bf.pmtiles(PARCEL_TILES, 15):
        for props, rings, ext in bf.mvt(data, 'parcels'):
            keys.update(props)
            lot = props.get('mapblklot')
            if not lot: continue
            m_px = 40075016.686 * math.cos(lat) / 2 ** 15 / ext
            a = 0.0
            for r in rings:
                c = clip(r, ext)
                a += sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c))) / 2
            a = abs(a) * m_px * m_px * SQFT
            if a > piece.get((lot, x, y), 0): piece[(lot, x, y)] = a
    area = defaultdict(float)
    for (lot, _, _), a in piece.items(): area[lot] += a
    return area, keys


# ---------------------------------------------------------------- the build

def work_events(lots, first_year, to_map):
    """Building work on one block's parcels, from each lot's history: {parcel: {'adds': [years], 'new': year, 'kind': k}}.
    lots: {blklot: (years, rows)}. An addition is a year the building's area grew (GROW_SHARE and GROW_SQFT) or it
    gained a story, read on the parcel's own lot (else its first). New: every lot on the parcel first appears after
    the first roll, and kind says why (DATA-NOTES.md): 'built' when its year built is within NEW_BUILT_YEARS of then
    (a new building), 'condo' when its lots are condo units of an older building (property class Z..., a conversion),
    else 'remap' (lots split, merged or renumbered)."""
    by_m = defaultdict(list)
    for p, (ys, rows) in lots.items(): by_m[to_map.get(p, p)].append((p, ys, rows))
    out = {}
    for m, ls in by_m.items():
        e = {}
        start = min(ys[0] for _, ys, _ in ls)
        if start > first_year:
            latest = [rows[-1] for _, _, rows in ls]
            yb = Counter(r.get('yb') for r in latest if r.get('yb')).most_common(1)
            e['new'] = start
            e['kind'] = ('built' if yb and yb[0][0] >= start - NEW_BUILT_YEARS
                         else 'condo' if any((r.get('cls') or '').startswith('Z') for r in latest) else 'remap')
        p, ys, rows = next((x for x in ls if x[0] == m), sorted(ls)[0])
        adds = []
        for i in range(1, len(ys)):
            if ys[i] != ys[i - 1] + 1: continue
            a, b = rows[i - 1].get('bldg'), rows[i].get('bldg')
            sa, sb = rows[i - 1].get('stories'), rows[i].get('stories')
            if (a and b and b >= a * (1 + GROW_SHARE) and b - a >= GROW_SQFT) or (sa and sb and sb > sa): adds.append(ys[i])
        if adds: e['adds'] = adds
        if e: out[m] = e
    return out


def decades(years):
    return {str(d): n for d, n in sorted(Counter(y // 10 * 10 for y in years).items())}


def compact(vals):
    """A field over a lot's years: one value when it never changed, else the list."""
    return vals[0] if all(v == vals[0] for v in vals) else vals


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--in', dest='src', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--repo', default=str(ROOT / 'data' / 'assessor'))
    a = ap.parse_args()
    src, out, repo = Path(a.src), Path(a.out), Path(a.repo)
    (out / 'blocks').mkdir(parents=True, exist_ok=True); repo.mkdir(parents=True, exist_ok=True)

    to_map = {}
    with gzip.open(src / 'parcels.csv.gz', 'rt', newline='') as f:
        rd = csv.DictReader(f); hd = {h.lower(): h for h in rd.fieldnames}
        for r in rd:
            b = r[hd['blklot']]
            if b: to_map[b] = r.get(hd.get('mapblklot', ''), '') or b
    log(f'{len(to_map):,} lots in Parcels – Active and Retired')
    areas, tile_keys = outline_areas()
    log(f'{len(areas):,} outlines in our parcels tiles')
    # keep the outline's land use and zoning code, so apps can filter and color the Assessor's lots by them too
    keep = {'mapblklot', 'landuse', 'parcelsactiveandretired_zoning_code'}
    (out / 'exclude.txt').write_text('\n'.join(sorted(tile_keys - keep)) + '\n')

    readers = rolls(src); years = sorted(readers); last = years[-1]
    heads = {y: next(r, None) for y, r in readers.items()}
    cur = {}                                    # blklot → latest-roll fields, for the outlines and summaries
    work = {}                                   # outline → building work (work_events)
    nblocks = 0
    t0 = time.time()
    while any(heads.values()):
        blk = min(h[0] for h in heads.values() if h)
        lots = defaultdict(dict)
        for y in years:
            h = heads[y]
            if not h or h[0] != blk: continue
            for r in h[1]: lots[r['parcel_number']][y] = r
            heads[y] = next(readers[y], None)
        rec = {}; hist = {}
        for p, by in sorted(lots.items()):
            ys = sorted(by)
            rows = [lot_fields(by[y], last) for y in ys]
            e = {'y': [ys[0], ys[-1]] if ys == list(range(ys[0], ys[-1] + 1)) else ys}
            m = to_map.get(p, p)
            if m != p: e['m'] = m
            e['addr'] = address(by[ys[-1]].get('property_location'))
            for k in rows[0]:
                vals = [r[k] for r in rows]
                if any(v is not None for v in vals): e[k] = compact(vals)
            hist[p] = (ys, rows)
            sales = sorted({(by[y].get('current_sales_date') or '')[:10] for y in ys} - {''})
            if sales: e['sales'] = sales
            rec[p] = e
            if last in by:
                r = by[last]
                c = rows[-1]
                c.update(m=m, blk=blk, hood=r.get('analysis_neighborhood') or '', sup=r.get('supervisor_district') or '',
                         hox=(num(r.get('homeowner_exemption_value')) or 0) > 0, sold=int(sales[-1][:4]) if sales else None,
                         sales=[int(s[:4]) for s in sales], num=street_num(r.get('property_location')))
                cur[p] = c
        work.update(work_events(hist, years[0], to_map))
        (out / 'blocks' / f'{blk}.json').write_text(json.dumps({'block': blk, 'years': [years[0], last], 'lots': rec}, separators=(',', ':')))
        nblocks += 1
        if nblocks % 500 == 0: log(f'{nblocks:,} blocks, {time.time() - t0:.0f} s')
    log(f'{nblocks:,} block files, {len(cur):,} lots in the {last} roll')

    # ---- the latest roll by outline: condo units and other lots sharing an outline added up
    by_m = defaultdict(list)
    for p, c in cur.items(): by_m[c['m']].append(c)
    # num: the outline's street number (its lots' most common; a condo building's units share one), for labels
    cols = ['mapblklot', 'use', 'cls', 'yb', 'units', 'stories', 'bldg', 'lot', 'land', 'impr', 'lpsf', 'sold', 'n', 'ntax', 'num']
    lot_area = {}
    with open(out / 'lots.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(cols)
        for m, cs in sorted(by_m.items()):
            s = lambda k: sum(c[k] or 0 for c in cs) or ''
            # the outline's measured area, else the roll's (the roll's is close for single lots, often wrong for condos)
            area = round(areas.get(m, 0)) or max((c['lot'] or 0) for c in cs) or None
            lot_area[m] = area
            land = sum(c['land'] or 0 for c in cs)
            yb = [c['yb'] for c in cs if c['yb']]
            uses, clss = Counter(c['use'] for c in cs if c['use']), Counter(c['cls'] for c in cs if c['cls'])
            ntax = all(c['status'] == 'N' for c in cs)
            nums = Counter(c['num'] for c in cs if c.get('num'))
            w.writerow([m, uses.most_common(1)[0][0] if uses else '', clss.most_common(1)[0][0] if clss else '', min(yb) if yb else '',
                        s('units'), max((c['stories'] or 0) for c in cs) or '', s('bldg'), area or '', land or '',
                        s('impr'), round(land / area) if land and area else '', max((c['sold'] or 0) for c in cs) or '',
                        len(cs), 1 if ntax else '', nums.most_common(1)[0][0] if nums else ''])
    log(f'{len(by_m):,} outlines in lots.csv; {sum(1 for m in by_m if m in areas):,} of them in our tiles')

    # ---- summaries by assessor block and by area
    def summarize(group):
        res = [c for c in group if c['use'] in RES_USE]
        n_res = len(res)
        # land value per square foot: taxable outlines with land value and area, all of them and those sold recently
        outl = defaultdict(list)
        for c in group: outl[c['m']].append(c)
        tot = [0, 0]; rec = [0, 0, 0]; per_all, per_rec, vals = [], [], []
        # per taxable parcel, condo units added up the way lots.csv does, so a block's median is in the same units as
        # its lots on the map: land, structure, homes, stories, building area, lots on the outline, last sale year
        pm = defaultdict(list)
        for m, cs in outl.items():
            if all(c['status'] == 'N' for c in cs): continue
            for k in ('land', 'impr', 'units', 'bldg'):
                v = sum(c[k] or 0 for c in cs)
                if v: pm[k].append(v)
            st = max((c['stories'] or 0) for c in cs)
            if st: pm['stories'].append(st)
            sold = max((c['sold'] or 0) for c in cs)
            if sold: pm['sold'].append(sold)
            pm['n'].append(len(cs))
        for m, cs in outl.items():
            if all(c['status'] == 'N' for c in cs): continue
            v = sum((c['land'] or 0) + (c['impr'] or 0) for c in cs)   # the parcel's assessed value, condo units added up
            if v: vals.append(v)
            land, area = sum(c['land'] or 0 for c in cs), lot_area.get(m)
            if not land or not area: continue
            tot[0] += land; tot[1] += area; per_all.append(land / area)
            if max((c['sold'] or 0) for c in cs) > last - RECENT:
                rec[0] += land; rec[1] += area; rec[2] += 1; per_rec.append(land / area)
        # homes only: a value per home (each condo unit on its own, not added up by parcel), and land per sq ft for
        # parcels that are all homes. For the map's spread, which shops and apartment buildings otherwise stretch.
        homes = [(c['land'] or 0) + (c['impr'] or 0) for c in group if c['use'] == HOME_USE and c['status'] != 'N']
        homes = [v for v in homes if v]
        home_psf = [sum(c['land'] or 0 for c in cs) / lot_area[m] for m, cs in outl.items()
                    if lot_area.get(m) and all(c['use'] == HOME_USE and c['status'] != 'N' for c in cs) and any(c['land'] for c in cs)]
        # histograms. Year built: one per parcel (its lots' most common year), by decade and by year, all the way back.
        # Sales and building work only from the first roll on (2007): before it, the rolls hold just each lot's latest
        # sale, and there's no year-to-year history to read work from. Sales count per lot, so every condo unit's
        # sale counts; building work per parcel (additions; parcels first appearing). See DATA-NOTES.md.
        ybs = [y[0][0] for y in (Counter(c['yb'] for c in cs if c['yb']).most_common(1) for cs in outl.values()) if y]
        y0 = years[0]
        all_sales = [y for c in group for y in c['sales'] if y >= y0]
        adds = Counter(y for m in outl for y in work.get(m, {}).get('adds', []))
        new = {k: Counter(work[m]['new'] for m in outl if m in work and work[m].get('kind') == k) for k in ('built', 'condo', 'remap')}
        yr = lambda c: {str(y): n for y, n in sorted(c.items())}
        # the most common use among the block's parcels (each parcel by its lots' most common use)
        puse = Counter(Counter(c['use'] for c in cs if c['use']).most_common(1)[0][0] for cs in outl.values() if any(c['use'] for c in cs))
        use_top = puse.most_common(1)[0][0] if puse else None
        o = {'lots': len(group), 'parcels': len(outl), 'res_lots': n_res, 'units': sum(c['units'] or 0 for c in group),
             # year built per parcel (ybs), not per lot: counting each condo unit let one new building outvote a block
             'built_median': int(statistics.median(ybs)) if ybs else None, 'built_pre1906': sum(1 for y in ybs if y < 1906),
             'built_1900': sum(1 for y in ybs if y == 1900),
             'land_psf': round(tot[0] / tot[1], 1) if tot[1] else None, 'land_psf_recent': round(rec[0] / rec[1], 1) if rec[1] else None,
             'land_psf_median': round(statistics.median(per_all), 1) if per_all else None,
             'land_psf_recent_median': round(statistics.median(per_rec), 1) if per_rec else None,
             # assessed value per taxable parcel: the median and the range (for the map's "spread within a block")
             'value_median': round(statistics.median(vals)) if vals else None,
             'value_min': min(vals) if vals else None, 'value_max': max(vals) if vals else None,
             'homes': len(homes), 'home_value_median': round(statistics.median(homes)) if homes else None,
             'home_value_min': min(homes) if len(homes) > 1 else None, 'home_value_max': max(homes) if len(homes) > 1 else None,
             'home_land_psf_min': round(min(home_psf), 1) if len(home_psf) > 1 else None,
             'home_land_psf_max': round(max(home_psf), 1) if len(home_psf) > 1 else None,
             **{f'{k}_median': round(statistics.median(v)) for k, v in pm.items() if v},
             # the block's whole assessed value, every lot (exempt ones too: they're still assessed)
             'land_total': sum(c['land'] or 0 for c in group), 'impr_total': sum(c['impr'] or 0 for c in group),
             'value_total': sum((c['land'] or 0) + (c['impr'] or 0) for c in group),
             'use_top': use_top,
             'land_psf_min': round(min(per_all), 1) if per_all else None, 'land_psf_max': round(max(per_all), 1) if per_all else None,
             'recent_sold': rec[2], 'nontaxable': sum(1 for c in group if c['status'] == 'N'),
             'built_dec': decades(ybs), 'built_yr': yr(Counter(ybs)), 'sales_yr': yr(Counter(all_sales)),
             'adds_yr': yr(adds), 'newbldg_yr': yr(new['built']), 'condo_yr': yr(new['condo']), 'remap_yr': yr(new['remap'])}
        if n_res >= MIN_HOMES: o['hox_share'] = round(sum(1 for c in res if c['hox']) / n_res, 1)
        return {k: v for k, v in o.items() if v not in (None, {}, 0) or k in ('lots', 'hox_share')}

    groups = defaultdict(list)
    for c in cur.values(): groups[c['blk']].append(c)
    (repo / 'blocks.json').write_text(json.dumps({b: summarize(g) for b, g in sorted(groups.items())}, separators=(',', ':')))
    area_out = {}
    for key, name in (('hood', 'analysis_neighborhood'), ('sup', 'supervisor_district')):
        gs = defaultdict(list)
        for c in cur.values():
            if c[key]: gs[c[key]].append(c)
        area_out[name] = {k: summarize(g) for k, g in sorted(gs.items())}
    area_out['city'] = summarize(list(cur.values()))
    (repo / 'areas.json').write_text(json.dumps(area_out, indent=1))
    stats = {'built': time.strftime('%Y-%m-%d'), 'dataset': 'wv5m-vpq2', 'roll_years': [years[0], last], 'lots': len(cur),
             'parcels': len(by_m), 'parcels_in_tiles': sum(1 for m in by_m if m in areas), 'blocks': nblocks,
             'min_homes': MIN_HOMES, 'recent_years': RECENT,
             'fields': {'use': 'use code', 'cls': 'property class code', 'yb': 'year built (earliest on the outline)',
                        'units': 'units', 'stories': 'stories (most)', 'bldg': 'building sq ft', 'lot': 'lot sq ft (the outline measured on our parcels tiles; the roll\'s figure when the outline is missing)',
                        'land': 'assessed land value', 'impr': 'assessed improvement value', 'lpsf': 'land value per lot sq ft',
                        'sold': 'year of the latest recorded sale', 'n': 'roll lots on the outline (condo units)', 'ntax': '1 when every lot is non-taxable', 'landuse': 'Planning\'s land use (2023), from the parcels tiles', 'parcelsactiveandretired_zoning_code': 'zoning code(s), from the parcels tiles'},
             'files': {'tiles': 'assessor/build/latest/assessor_lots.pmtiles', 'blocks': 'assessor/build/latest/blocks/<block>.json'}}
    (repo / 'stats.json').write_text(json.dumps(stats, indent=1))
    print(json.dumps({k: v for k, v in stats.items() if k != 'fields'}, indent=1))
    print('city:', json.dumps(area_out['city']))


if __name__ == '__main__':
    main()
