"""Curb zone inconsistencies, by zone: rules that repeat, wrap past midnight, never apply, tie, or permit days that
don't match; and zones drawn twice over the same curb. Reads the saved tiles (z16) and policies."""
import sys, json, math, csv, collections, itertools
sys.path.insert(0, './scripts')
from pathlib import Path
import build_facts as bf
ROOT = Path('.')
P = json.load(open(ROOT / 'data/curbs/policies.json'))['policies']
pol = P if isinstance(P, dict) else {p['curb_policy_id']: p for p in P}
S = json.load(open(ROOT / 'data/curbs/policy_sets.json')); S = S.get('sets', S) if isinstance(S, dict) else S
KX, KY = 111320 * math.cos(math.radians(37.76)), 110540
# zones from the tiles: i -> {ps, k, pieces[[(x,y)...]] in metres}
Z = {}
for x, y, data in bf.pmtiles(Path(sys.argv[1]), 16):
    for props, rings, ext in bf.mvt(data, 'zones'):
        i = props.get('i')
        if i is None: continue
        # the short id (6 hex characters) isn't unique across the city, so a zone is its id and its policy set
        z = Z.setdefault((i, props.get('ps')), {'ps': props.get('ps'), 'k': props.get('k'), 'len': props.get('len'), 'pieces': []})
        for r in rings:
            pts = [bf.tile_lonlat(16, x, y, px, py, ext) for px, py in r]
            # drop the tile buffer: keep points inside the tile (with a little slack)
            z['pieces'].append([(lo * KX, la * KY) for lo, la in pts])
print(len(Z), 'zones;', len(Z) - len({i for i, _ in Z}), 'share a short id with another', file=sys.stderr)
SHORT = collections.Counter(i for i, _ in Z)
D = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
import re
def mins(t):
    m = re.search(r'(\d{1,2}):(\d{2})(?::\d{2})?\s*([AP]M)?', t); h, mm = int(m[1]), int(m[2])
    if m[3] == 'PM' and h < 12: h += 12
    if m[3] == 'AM' and h == 12: h = 0
    return h * 60 + mm
def slots(sp):
    """(day, 15-min slot) pairs a time span covers; wraps past midnight onto the next day."""
    a, b = mins(sp.get('time_of_day_start', '00:00')), mins(sp.get('time_of_day_end', '23:59'))
    if b == 23 * 60 + 59: b = 1440
    out = set()
    for d in sp.get('days_of_week') or D:
        di = D.index(str(d).strip().lower()[:3])
        if b > a: out |= {(di, s) for s in range(a // 15, -(-b // 15))}
        else: out |= {(di, s) for s in range(a // 15, 96)} | {((di + 1) % 7, s) for s in range(0, -(-b // 15))}
    return out
def rules_of(ps):
    out = []
    for pid in S[ps]:
        p = pol.get(pid)
        if not p: continue
        spans = p.get('time_spans') or [{}]
        cov = set().union(*(slots(s) for s in spans))
        for r in p['rules']:
            out.append({'pid': pid, 'pri': p.get('priority'), 'act': r.get('activity', '?'), 'stay': r.get('max_stay'), 'unit': r.get('max_stay_unit'),
                        'uc': tuple(r.get('user_classes') or []), 'pu': tuple(r.get('purposes') or []), 'rate': tuple(x.get('rate') for x in r.get('rate') or []),
                        'spans': spans, 'cov': cov})
    return out
def say(r): return f"{r['act']}{' '+str(r['stay'])+(r['unit'] or '')[:1] if r['stay'] else ''}{' $'+'/'.join(f'{v/100:.2f}' for v in r['rate']) if r['rate'] else ''}{' for '+'+'.join(r['uc']) if r['uc'] else ''}{' ('+'+'.join(r['pu'])+')' if r['pu'] else ''}"
def spans_txt(sps): return '; '.join(f"{','.join(s.get('days_of_week') or ['all'])} {s.get('time_of_day_start','00:00')}-{s.get('time_of_day_end','23:59')}" for s in sps)
SETP = {}
for ps in set(z['ps'] for z in Z.values() if z['ps'] is not None):
    R = rules_of(ps); probs = []
    # 1 the same policy (priority, rule, times) listed more than once
    seen = collections.Counter(json.dumps([pol[p].get('priority'), pol[p]['rules'], pol[p].get('time_spans')], sort_keys=True) for p in S[ps] if p in pol)
    dup = sum(n - 1 for n in seen.values() if n > 1)
    if dup: probs.append(('repeated', f'{dup} of {len(S[ps])} policies repeat another exactly'))
    # 2 spans that end before they start (past midnight), other than all-day
    for r in R:
        for s in r['spans']:
            a, b = s.get('time_of_day_start'), s.get('time_of_day_end')
            # overnight (evening to morning) is fine; other wraps look like typos
            if a and b and mins(b) <= mins(a) and not (a == '00:00') and not (mins(a) >= 17 * 60 and mins(b) <= 10 * 60):
                probs.append(('wraps', f"{say(r)}: {spans_txt([s])} ends before it starts")); break
    # 2b times not written as HH:MM (spreadsheet dates like 12/30/1899 8:00:00 AM, or 7:00)
    odd = sorted({v for r in R for sp in r['spans'] for v in (sp.get('time_of_day_start'), sp.get('time_of_day_end')) if v and not re.fullmatch(r'\d\d:\d\d', v)})
    if odd: probs.append(('time format', 'times written as ' + ', '.join(odd)))
    oddd = sorted({d for r in R for sp in r['spans'] for d in (sp.get('days_of_week') or []) if d not in D})
    if oddd: probs.append(('day format', 'days written as ' + ', '.join(map(str, oddd))))
    # 3 a rule that never applies: every slot it covers is taken by a higher-priority rule for everyone
    for r in R:
        if not r['cov'] or r['uc']: continue
        hi = set().union(*([q['cov'] for q in R if q['pri'] is not None and r['pri'] is not None and q['pri'] < r['pri'] and not q['uc']] or [set()]))
        if r['cov'] <= hi: probs.append(('never applies', f"{say(r)} {spans_txt(r['spans'])} (priority {r['pri']}) is always under a higher-priority rule"))
    # 4 ties: same priority, overlapping times, different outcome, both for everyone
    tied = set()
    for a, b in itertools.combinations([r for r in R if not r['uc']], 2):
        if a['pri'] == b['pri'] and (a['act'], a['stay'], a['rate']) != (b['act'], b['stay'], b['rate']) and not (a['act'].startswith('no ') and b['act'].startswith('no ')) and a['cov'] & b['cov']:
            k = tuple(sorted([say(a), say(b)]))
            if k not in tied: tied.add(k); probs.append(('tie', f"{k[0]} and {k[1]} overlap at priority {a['pri']}"))
    # 5 permit exemptions that cover fewer days than the time limit they're exempt from
    lim = set(d for r in R if r['act'] == 'parking' and r['stay'] and not r['uc'] and not r['rate'] for s in r['spans'] for d in [str(x).lower()[:3] for x in (s.get('days_of_week') or D)])
    for r in R:
        if r['act'] == 'parking' and any('permit' in c for c in r['uc']) and lim:
            days = set(d for s in r['spans'] for d in [str(x).lower()[:3] for x in (s.get('days_of_week') or D)])
            miss = [d for d in D if d in lim and d not in days]
            clean = set(str(d).lower()[:3] for q in R if 'street cleaning' in q['pu'] for sp in q['spans'] for d in (sp.get('days_of_week') or []))
            if miss: probs.append(('permit days, cleaning day' if set(miss) <= clean else 'permit days', f"{'+'.join(r['uc'])} exempt only {','.join(d for d in D if d in days)}; the limit also runs {','.join(miss)}" + (' (the street cleaning day)' if set(miss) <= clean else '')))
    SETP[ps] = probs
# 6 zones drawn twice: another zone within 1 m, running the same way, for 5 m or more
G = collections.defaultdict(list)
for i, z in Z.items():
    for pc in z['pieces']:
        for a, b in zip(pc, pc[1:]):
            for gx in range(int(min(a[0], b[0]) // 5), int(max(a[0], b[0]) // 5) + 1):
                for gy in range(int(min(a[1], b[1]) // 5), int(max(a[1], b[1]) // 5) + 1): G[gx, gy].append((i, a, b))
def near(p, d0, me):
    hits = set()
    for gx in range(int(p[0] // 5) - 1, int(p[0] // 5) + 2):
        for gy in range(int(p[1] // 5) - 1, int(p[1] // 5) + 2):
            for i, a, b in G.get((gx, gy), ()):
                if i == me or i in hits: continue
                dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
                if L < 0.1: continue
                t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L / L))
                if math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1]) < 1.0 and abs(dx * d0[1] - dy * d0[0]) / L < 0.17: hits.add(i)
    return hits
DOUBLE = collections.defaultdict(collections.Counter)
for i, z in Z.items():
    for pc in z['pieces']:
        for a, b in zip(pc, pc[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.1: continue
            d0 = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            for k in range(int(L // 2)):
                p = (a[0] + d0[0] * (k + 0.5) * 2, a[1] + d0[1] * (k + 0.5) * 2)
                for j in near(p, d0, i): DOUBLE[i][j] += 2
rows = []
def mid(z):
    pc = max(z['pieces'], key=len); x, y = pc[len(pc) // 2]; return y / KY, x / KX
for key, z in Z.items():
    i = key[0]; lat, lon = mid(z)
    link = f'https://burritojustice.github.io/sf-blocks/curbs/?zone={i}#19/{lat:.6f}/{lon:.6f}'
    for kind, what in SETP.get(z['ps'], []): rows.append([kind, i, z['k'], z['len'], z['ps'], what, f'{lat:.6f}', f'{lon:.6f}', link])
    for j, m in DOUBLE[key].items():
        if m >= 5 and key < j: rows.append(['double', i, z['k'], z['len'], z['ps'], f"overlaps zone {j[0]} ({Z[j]['k']}) for about {m} m", f'{lat:.6f}', f'{lon:.6f}', link])
    if SHORT[i] > 1: rows.append(['short id shared', i, z['k'], z['len'], z['ps'], f'{SHORT[i]} zones start with {i}; ?zone={i} links may open the wrong one', f'{lat:.6f}', f'{lon:.6f}', link])
rows.sort(key=lambda r: (r[0], r[1]))
w = csv.writer(open(sys.argv[2], 'w', newline='')); w.writerow(['problem', 'zone', 'kind', 'length_m', 'policy_set', 'detail', 'lat', 'lon', 'map']); w.writerows(rows)
print(collections.Counter(r[0] for r in rows), file=sys.stderr)
