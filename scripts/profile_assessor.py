#!/usr/bin/env python3
"""Pull and profile the Assessor's secured property tax rolls (DataSF wv5m-vpq2), #233.

  python3 scripts/profile_assessor.py pull DIR      download every roll year, plus Parcels – Active and Retired
  python3 scripts/profile_assessor.py profile DIR   write DIR/report.md and DIR/report.json

pull writes DIR/rolls/<year>.csv.gz (Socrata field names, sorted by block then lot) and DIR/parcels.csv.gz
(acdm-wktn without its geometry). profile reads them, and data/Land_Use_with_Active_Parcel_Information.pmtiles
for the lots our maps draw. It streams the years side by side, block by block, so memory stays small.
Standard library only.
"""
import csv, gzip, io, json, statistics, sys, time, urllib.parse, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLL, PARCELS = 'wv5m-vpq2', 'acdm-wktn'
API = 'https://data.sf.gov/resource/{id}.{ext}'
csv.field_size_limit(10 ** 8)


def log(*a): print(*a, file=sys.stderr, flush=True)


def get(url, tries=6):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept-Encoding': 'gzip'}), timeout=600) as r:
                b = r.read()
                return gzip.decompress(b) if r.headers.get('Content-Encoding') == 'gzip' else b
        except Exception as e:
            log(f'  {e}; again in {10 * (k + 1)} s'); time.sleep(10 * (k + 1))
    raise SystemExit(f'gave up on {url}')


def query(id, ext, **q):
    return get(API.format(id=id, ext=ext) + '?' + urllib.parse.urlencode({'$' + k: v for k, v in q.items()}))


def pull(d):
    d = Path(d); (d / 'rolls').mkdir(parents=True, exist_ok=True)
    years = [int(float(r['closed_roll_year'])) for r in json.loads(query(ROLL, 'json', select='closed_roll_year', group='closed_roll_year', order='closed_roll_year'))]
    log('roll years', years)
    meta = {'pulled': time.strftime('%Y-%m-%d'), 'years': {}}
    for y in years:
        t = time.time()
        b = query(ROLL, 'csv', where=f'closed_roll_year={y}', order='block,lot,parcel_number', limit=2000000)
        (d / 'rolls' / f'{y}.csv.gz').write_bytes(gzip.compress(b, 6))
        n = b.count(b'\n') - 1
        meta['years'][y] = {'rows': n, 'bytes': len(b), 'gz': (d / 'rolls' / f'{y}.csv.gz').stat().st_size}
        log(f'{y}: {n:,} rows, {len(b) / 1e6:.0f} MB in {time.time() - t:.0f} s')
    cols = json.loads(get(f'https://data.sf.gov/api/views/{PARCELS}.json'))['columns']
    keep = [c['fieldName'] for c in cols if not c['fieldName'].startswith(':') and c['dataTypeName'] not in ('point', 'polygon', 'multipolygon', 'line', 'multiline', 'location')]
    b = query(PARCELS, 'csv', select=','.join(keep), limit=2000000)
    (d / 'parcels.csv.gz').write_bytes(gzip.compress(b, 6))
    meta['parcels'] = {'rows': b.count(b'\n') - 1, 'columns': keep}
    (d / 'pull.json').write_text(json.dumps(meta, indent=1))


# ---------------------------------------------------------------- profile

NUM = {'number_of_bathrooms', 'number_of_bedrooms', 'number_of_rooms', 'number_of_stories', 'number_of_units', 'lot_depth',
       'lot_frontage', 'property_area', 'basement_area', 'lot_area', 'percent_of_ownership', 'misc_exemption_value',
       'homeowner_exemption_value', 'assessed_fixtures_value', 'assessed_improvement_value', 'assessed_land_value',
       'assessed_personal_property_value', 'volume_number'}
CODES = ['use_code', 'property_class_code', 'construction_type', 'status_code', 'exemption_code', 'lot_code', 'zoning_code',
         'assessor_neighborhood_district', 'tax_rate_area_code']
NAMES = {'use_code': 'use_definition', 'property_class_code': 'property_class_code_definition', 'exemption_code': 'exemption_code_definition'}
# fields tried in the history size trial: what a lot's record would show
HIST = ['use_code', 'property_class_code', 'year_property_built', 'number_of_units', 'number_of_stories', 'number_of_bedrooms',
        'number_of_bathrooms', 'number_of_rooms', 'property_area', 'lot_area', 'assessed_land_value', 'assessed_improvement_value',
        'current_sales_date', 'status_code', 'exemption_code']


def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def tight(v):
    f = num(v)
    if f is None: return v or None
    return int(f) if f == int(f) else f


def rolls(d):
    """Per year, a reader yielding (block, [rows]) in file order."""
    def blocks(path):
        with gzip.open(path, 'rt', newline='') as f:
            cur, rows = None, []
            for r in csv.DictReader(f):
                if r['block'] != cur:
                    if rows: yield cur, rows
                    cur, rows = r['block'], []
                rows.append(r)
            if rows: yield cur, rows
    return {int(p.name.split('.')[0]): blocks(p) for p in sorted((Path(d) / 'rolls').glob('*.csv.gz'))}


def pct(n, d): return f'{100 * n / d:.1f}%' if d else '–'


def qs(v):
    v = sorted(v)
    if not v: return {}
    at = lambda f: v[min(len(v) - 1, int(f * len(v)))]
    return {'min': v[0], 'p10': at(.1), 'median': at(.5), 'p90': at(.9), 'max': v[-1], 'n': len(v)}


def profile(d):
    d = Path(d)
    pullmeta = json.loads((d / 'pull.json').read_text()) if (d / 'pull.json').exists() else {}
    readers = rolls(d); years = sorted(readers); last = years[-1]
    heads = {}
    rows_y, blank, zero, seen_cols = Counter(), defaultdict(Counter), defaultdict(Counter), {}
    dup, codes, code_name = Counter(), defaultdict(Counter), defaultdict(dict)
    nums_last = defaultdict(list)
    parcels_y, sales_y, geo_blank = defaultdict(set), Counter(), Counter()
    oddyear, locs = Counter(), []
    hist_bytes = hist_gz = 0; hist_sizes = []; cur_bytes = 0
    # k-way walk: the same block from every year at once
    heads = {y: next(r, None) for y, r in readers.items()}
    while any(heads.values()):
        blk = min(h[0] for h in heads.values() if h)
        lots = defaultdict(dict)                     # parcel -> year -> row
        for y in years:
            h = heads[y]
            if not h or h[0] != blk: continue
            for r in h[1]:
                rows_y[y] += 1
                p = r['parcel_number']
                if p in lots and y in lots[p]: dup[y] += 1
                lots[p][y] = r
                parcels_y[y].add(p)
                if not r.get('the_geom'): geo_blank[y] += 1
                for k, v in r.items():
                    if k in ('the_geom',): continue
                    if v in ('', None): blank[y][k] += 1
                    elif k in NUM and num(v) == 0: zero[y][k] += 1
                    if v not in ('', None) and not (k in NUM and num(v) == 0) and y < seen_cols.get(k, 9999): seen_cols[k] = y
                if y == last:
                    for k in CODES: codes[k][r.get(k) or '(blank)'] += 1
                    for k, kn in NAMES.items():
                        if r.get(k): code_name[k][r[k]] = r.get(kn, '')
                    for k in NUM | {'year_property_built'}:
                        f = num(r.get(k))
                        if f is not None and f > 0: nums_last[k].append(f)
                    yb = r.get('year_property_built') or ''
                    if yb and not yb.isdigit(): oddyear[yb] += 1
                    if len(locs) < 8 and r.get('property_location') and rows_y[y] % 25000 == 1: locs.append(r['property_location'])
            heads[y] = next(readers[y], None)
        for p, by in lots.items():                   # a sale: the latest sale date changed from the year before
            prev = None
            for y in sorted(by):
                sd = (by[y].get('current_sales_date') or '')[:10]
                if sd and prev and sd != prev: sales_y[y] += 1
                prev = sd or prev
        # history trial for this block: one entry per lot, a value or a list by year
        out = {}
        for p, by in lots.items():
            ys = sorted(by); e = {'y': [ys[0], ys[-1]] if ys == list(range(ys[0], ys[-1] + 1)) else ys}
            for k in HIST:
                vals = [tight(by[y].get(k)) for y in ys]
                if k == 'current_sales_date': vals = [v[:10] if isinstance(v, str) else v for v in vals]
                if all(v is None for v in vals): continue
                e[k] = vals[0] if all(v == vals[0] for v in vals) else vals
            out[p] = e
        js = json.dumps(out, separators=(',', ':')).encode()
        hist_bytes += len(js); g = len(gzip.compress(js, 9)); hist_gz += g; hist_sizes.append((g, blk))
        cur = {p: {k: tight(by[last].get(k)) for k in HIST if by.get(last) and by[last].get(k)} for p, by in lots.items() if last in by}
        cur_bytes += len(json.dumps(cur, separators=(',', ':')))
    log('rolls read')

    # joins: the latest roll to Parcels – Active and Retired, and to the lots in our tiles
    joins = {}
    pf = d / 'parcels.csv.gz'
    if pf.exists():
        with gzip.open(pf, 'rt', newline='') as f:
            rd = csv.DictReader(f); hd = {h.lower(): h for h in rd.fieldnames}
            bl, mb = hd.get('blklot'), hd.get('mapblklot'); act = next((hd[h] for h in hd if h in ('active', 'is_active')), None)
            to_map, active = {}, set()
            for r in rd:
                to_map[r[bl]] = r.get(mb) or r[bl]
                if act and str(r.get(act)).lower() in ('true', '1', 't', 'yes'): active.add(r[bl])
        cur = parcels_y[last]
        hit = cur & to_map.keys()
        maps = Counter(to_map[p] for p in hit)
        tiles = set()
        try:
            sys.path.insert(0, str(ROOT / 'scripts')); import build_facts as bf
            for x, y, data in bf.pmtiles(ROOT / 'data' / 'Land_Use_with_Active_Parcel_Information.pmtiles', 15):
                for props, _, _ in bf.mvt(data, 'parcels'):
                    if props.get('mapblklot'): tiles.add(props['mapblklot'])
        except Exception as e: log('tiles:', e)
        sizes = Counter(min(n, 100) for n in maps.values())
        joins = {'parcels_rows': len(to_map), 'parcels_columns': rd.fieldnames, 'roll_parcels': len(cur), 'in_parcels': len(hit),
                 'in_active': len(cur & active), 'mapblklots': len(maps), 'condo_groups': sum(1 for n in maps.values() if n > 1),
                 'units_in_condo_groups': sum(n for n in maps.values() if n > 1), 'biggest_groups': maps.most_common(5),
                 'group_sizes': sorted(sizes.items()), 'tile_lots': len(tiles), 'mapblklots_in_tiles': len(maps.keys() & tiles),
                 'missing_from_parcels_sample': sorted(cur - to_map.keys())[:10],
                 'mapblklots_not_in_tiles_sample': sorted(maps.keys() - tiles)[:10], 'tile_lots_not_in_roll': len(tiles - maps.keys()),
                 'tile_lots_not_in_roll_sample': sorted(tiles - maps.keys())[:10]}

    # parcels coming and going
    churn = {y: {'parcels': len(parcels_y[y]), 'new': len(parcels_y[y] - parcels_y[years[i - 1]]) if i else None,
                 'gone': len(parcels_y[years[i - 1]] - parcels_y[y]) if i else None} for i, y in enumerate(years)}
    every = set.intersection(*parcels_y.values())
    cols = sorted({k for y in years for k in list(blank[y]) + list(zero[y])} | set(seen_cols))
    hist_sizes.sort()
    rep = {'pull': pullmeta, 'years': years, 'rows': dict(rows_y), 'total_rows': sum(rows_y.values()), 'duplicates': dict(dup),
           'blank_by_year': {k: {y: blank[y][k] for y in years} for k in ('current_sales_date', 'year_property_built', 'number_of_units', 'property_area')},
           'churn': churn, 'in_every_year': len(every), 'sales_seen': dict(sales_y), 'geom_blank': dict(geo_blank),
           'columns': {k: {'first_year': seen_cols.get(k), 'blank_all': sum(blank[y][k] for y in years), 'blank_last': blank[last][k],
                           'zero_last': zero[last][k]} for k in cols},
           'codes': {k: [[c, n, code_name[k].get(c, '')] for c, n in codes[k].most_common(40)] for k in CODES},
           'distinct_codes': {k: len(codes[k]) for k in CODES},
           'numbers_last': {k: qs(v) for k, v in sorted(nums_last.items())}, 'odd_year_built': oddyear.most_common(10),
           'location_samples': locs, 'joins': joins,
           'size_trial': {'fields': HIST, 'blocks': len(hist_sizes), 'history_json_mb': round(hist_bytes / 1e6, 1),
                          'history_gz_mb': round(hist_gz / 1e6, 1), 'block_gz_kb': qs([s / 1000 for s, _ in hist_sizes]),
                          'biggest_blocks': [[b, round(s / 1000)] for s, b in hist_sizes[-5:]], 'current_json_mb': round(cur_bytes / 1e6, 1)}}
    (d / 'report.json').write_text(json.dumps(rep, indent=1, default=str))
    (d / 'report.md').write_text(markdown(rep))
    log('wrote', d / 'report.md')


def markdown(r):
    Y, last = r['years'], r['years'][-1]
    n_last = r['rows'][last]
    L = [f"## Assessor roll profile ({r['pull'].get('pulled', '?')})", '',
         f"**{r['total_rows']:,} rows**, roll years {Y[0]}–{last}. {r['in_every_year']:,} parcels are in every year.", '',
         '| Year | Rows | Parcels | New | Gone | Sales seen | Duplicates | No point | MB (CSV) |', '|---|---|---|---|---|---|---|---|---|']
    for y in Y:
        c, p = r['churn'][y], r['pull'].get('years', {}).get(str(y), {})
        L.append(f"| {y} | {r['rows'][y]:,} | {c['parcels']:,} | {c['new'] if c['new'] is not None else ''} | {c['gone'] if c['gone'] is not None else ''} | "
                 f"{r['sales_seen'].get(y, '') if y != Y[0] else ''} | {r['duplicates'].get(y, 0)} | {r['geom_blank'].get(y, 0):,} | {p.get('bytes', 0) / 1e6:.0f} |")
    tot = sum(v.get('bytes', 0) for v in r['pull'].get('years', {}).values()); gz = sum(v.get('gz', 0) for v in r['pull'].get('years', {}).values())
    if tot: L += ['', f"All years: **{tot / 1e9:.2f} GB as CSV, {gz / 1e6:.0f} MB gzipped.** \"Sales seen\" counts lots whose latest sale date changed from the year before."]
    L += ['', '### Blank by year', '', '| Year | ' + ' | '.join(f'`{k}`' for k in r['blank_by_year']) + ' |', '|---|' + '---|' * len(r['blank_by_year'])]
    for y in Y: L.append(f'| {y} | ' + ' | '.join(pct(v[y], r['rows'][y]) for v in r['blank_by_year'].values()) + ' |')
    L += ['', f'### Columns ({last}: {n_last:,} rows)', '', '| Column | First filled | Blank (all years) | Blank, ' + str(last) + ' | Zero, ' + str(last) + ' |', '|---|---|---|---|---|']
    tot_rows = r['total_rows']
    for k, c in r['columns'].items():
        L.append(f"| `{k}` | {c['first_year'] or 'never'} | {pct(c['blank_all'], tot_rows)} | {pct(c['blank_last'], n_last)} | {pct(c['zero_last'], n_last) if c['zero_last'] else ''} |")
    L += ['', f'### Numbers, {last} (above zero)', '', '| Field | Lots | Min | 10% | Median | 90% | Max |', '|---|---|---|---|---|---|---|']
    for k, q in r['numbers_last'].items():
        f = (lambda v: f'{v:.0f}') if 'year' in k else (lambda v: f'{v:,.0f}' if abs(v) >= 100 else f'{v:g}')
        L.append(f"| `{k}` | {q['n']:,} | {f(q['min'])} | {f(q['p10'])} | {f(q['median'])} | {f(q['p90'])} | {f(q['max'])} |")
    if r['odd_year_built']: L += ['', 'Year built that isn\'t a plain year: ' + ', '.join(f'`{v}` ({n})' for v, n in r['odd_year_built'])]
    L += ['', f'### Codes, {last}', '']
    for k, rows in r['codes'].items():
        L += [f"<details><summary><code>{k}</code>: {r['distinct_codes'][k]} values</summary>", '', '| Code | Lots | Meaning |', '|---|---|---|']
        L += [f'| `{c}` | {n:,} | {m} |' for c, n, m in rows[:25]] + ['', '</details>']
    j = r['joins']
    if j:
        L += ['', '### Joining to the map', '',
              f"- Parcels – Active and Retired: {j['parcels_rows']:,} rows.",
              f"- {last} roll parcels found there: **{pct(j['in_parcels'], j['roll_parcels'])}** ({j['in_parcels']:,} of {j['roll_parcels']:,}); marked active: {pct(j['in_active'], j['roll_parcels'])}.",
              f"- They make {j['mapblklots']:,} outlines (`mapblklot`): {j['condo_groups']:,} hold more than one lot (condos), {j['units_in_condo_groups']:,} lots in all. Biggest: " + ', '.join(f'`{m}` ({n})' for m, n in j['biggest_groups']) + '.',
              f"- Our parcels tiles have {j['tile_lots']:,} lots; **{pct(j['mapblklots_in_tiles'], j['mapblklots'])}** of the roll's outlines are among them. {j['tile_lots_not_in_roll']:,} tile lots have no roll record (streets, parks, government land?).",
              f"- Samples: not in Parcels {', '.join('`'+x+'`' for x in j['missing_from_parcels_sample'])}; outlines not in our tiles {', '.join('`'+x+'`' for x in j['mapblklots_not_in_tiles_sample'])}; tile lots not in the roll {', '.join('`'+x+'`' for x in j['tile_lots_not_in_roll_sample'])}."]
    s = r['size_trial']
    L += ['', '### Size trial', '',
          f"One JSON file per assessor block with every year for each lot ({len(s['fields'])} fields; a field that never changed is stored once):",
          f"- **{s['blocks']:,} blocks, {s['history_json_mb']} MB, {s['history_gz_mb']} MB gzipped.** Gzipped block files: median {s['block_gz_kb'].get('median', 0):.1f} KB, 90% under {s['block_gz_kb'].get('p90', 0):.1f} KB, largest " + ', '.join(f'{b} ({k} KB)' for b, k in s['biggest_blocks']) + '.',
          f"- The latest year alone, same fields: {s['current_json_mb']} MB of JSON (before tiles).",
          '', 'Address samples: ' + ', '.join(f'`{x}`' for x in r['location_samples'])]
    return '\n'.join(L) + '\n'


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('pull', 'profile'): raise SystemExit(__doc__)
    (pull if sys.argv[1] == 'pull' else profile)(sys.argv[2])
