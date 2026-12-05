#!/usr/bin/env python3
"""Pull SFMTA's Digital Curb data for the whole city, as published (standard library only).

Writes into --out:
  zones.json.gz      every curb zone, as the API sends it (a JSON list)
  policies.json.gz   every rule the zones name: {policy id: the API's "data", or null if never found}
  meters.csv.gz      DataSF Parking Meters (8vzz-qzz9), as published
  manifest.json      when, how many, how many requests, what failed

The zones endpoint needs a bounding box and stops at 500 zones with no paging, so the city is asked for in
0.01° squares and any square that comes back full is split in four until each answer is under 500. Rules
are one request each. SFMTA rate-limits (429) and sometimes answers "not found" at random, so every request
is retried with a growing wait. Run by the "Curb pull" Action; see #108.

Rules rarely change, so --seed reuses an earlier pull's (or the repo's trimmed data/curbs/policies.json) and
only asks for new ones. --budget stops asking at that many minutes from the start and writes what it has:
rules not yet asked are left out (counted as `policies_unasked`, and `partial` is true), so the next run,
seeded from this one, carries on. With time to spare, it re-asks reused rules, a different slice each week,
so changed rules are picked up over a few weeks.
"""
import argparse, concurrent.futures as cf, csv, gzip, io, json, os, sys, time, urllib.error, urllib.request

API = 'https://services.sfmta.com/streets/curbs'
METERS = 'https://data.sf.gov/resource/8vzz-qzz9.csv?$limit=100000'
BBOX = (-122.515, 37.705, -122.355, 37.835)   # W, S, E, N
CAP = 500
BASE_POLICY = '50396405'                       # on almost every zone; the API never finds it
UA = 'sf-blocks curb pull (+https://github.com/burritojustice/sf-blocks)'
stats = {'requests': 0, 'retries': 0, 'rate_limited': 0}


def get(url, tries=6, missing_ok=False):
    for t in range(tries):
        stats['requests'] += 1
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stats['rate_limited'] += 1
                wait = float(e.headers.get('Retry-After') or 0) or 5 * (t + 1)
            # a rule SFMTA doesn't have: one retry (its 404s are partly random), then call it missing. Most of
            # the rules left after the first runs 404 every time, and four tries each with waits took a whole run
            elif e.code == 404 and missing_ok and t >= min(1, tries - 1):
                return None
            else:
                wait = 2 * (t + 1)
        except Exception:
            wait = 3 * (t + 1)
        stats['retries'] += 1
        time.sleep(min(wait, 60))
    return None


def zones_in(box):
    s, n, w, e = box
    body = get(f'{API}/zones?min_lat={s:.5f}&max_lat={n:.5f}&min_lng={w:.5f}&max_lng={e:.5f}')
    if body is None:
        return None
    d = json.loads(body)
    d = d.get('data', d)
    return d.get('zones', d) if isinstance(d, dict) else d


def split(box):
    s, n, w, e = box
    ms, mw = (s + n) / 2, (w + e) / 2
    return [(s, ms, w, mw), (s, ms, mw, e), (ms, n, w, mw), (ms, n, mw, e)]


def pull_zones(workers):
    W, S, E, N = BBOX
    todo, step, y = [], 0.01, S
    while y < N - 1e-9:
        x = W
        while x < E - 1e-9:
            todo.append((round(y, 5), round(y + step, 5), round(x, 5), round(x + step, 5)))
            x += step
        y += step
    zones, failed, boxes = {}, [], 0
    with cf.ThreadPoolExecutor(workers) as ex:
        while todo:
            nxt = []
            for box, got in zip(todo, ex.map(zones_in, todo)):
                boxes += 1
                if got is None:
                    failed.append(box)
                elif len(got) >= CAP:
                    nxt += split(box)
                else:
                    for z in got:
                        zones[z['curb_zone_id']] = z
            print(f'zones: asked {len(todo)} boxes, {len(nxt)} to split, {len(zones):,} zones', flush=True)
            todo = nxt
    return list(zones.values()), failed, boxes


def ask_until(ids, workers, deadline, label, tries=6):
    """Ask for each rule until the deadline (time.time()); returns {id: data or None} for the ones asked."""
    def one(pid):
        body = get(f'{API}/policies/{pid}', tries=tries, missing_ok=True)
        return pid, (json.loads(body).get('data') if body else None)
    got, it = {}, iter(ids)
    with cf.ThreadPoolExecutor(workers) as ex:
        running = set()
        while True:
            while len(running) < workers * 2 and time.time() < deadline:
                pid = next(it, None)
                if pid is None:
                    break
                running.add(ex.submit(one, pid))
            if not running:
                break
            done, running = cf.wait(running, return_when=cf.FIRST_COMPLETED)
            for f in done:
                pid, d = f.result()
                got[pid] = d
                if len(got) % 1000 == 0:
                    print(f'{label}: {len(got):,} of {len(ids):,}', flush=True)
    return got


def pull_policies(ids, workers, seed, deadline):
    reused = [i for i in ids if seed.get(i)]
    out = {i: seed[i] for i in reused}
    # never asked first; rules an earlier run asked for and SFMTA didn't find (null in the seed) last, with one
    # retry each: SFMTA's 404s are partly random, but re-asking them with full retries took most of a run
    fresh = [i for i in ids if i not in out and i not in seed]
    again = [i for i in ids if i not in out and i in seed]
    todo = fresh + again
    print(f'policies: {len(ids):,} named, {len(out):,} reused, {len(fresh):,} to ask, {len(again):,} not found before to ask again', flush=True)
    out.update(ask_until(fresh, workers, deadline, 'policies'))
    out.update(ask_until(again, workers, deadline, 'again', tries=2))
    unasked = len(todo) - sum(1 for i in todo if i in out)
    if unasked:
        print(f'policies: out of time with {unasked:,} not asked; the next run carries on', flush=True)
    # time left: re-ask reused rules, starting at a different place each week, keeping the old copy if not found
    refreshed = 0
    if reused and time.time() < deadline:
        k = int(time.time() // (7 * 86400)) * 997 % len(reused)
        again = ask_until(reused[k:] + reused[:k], workers, deadline, 'refresh')
        for i, d in again.items():
            if d:
                out[i] = d
                refreshed += 1
        print(f'refresh: re-asked {len(again):,} reused rules, {refreshed:,} answered', flush=True)
    return out, unasked, refreshed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--seed', help='an earlier policies.json(.gz) to reuse rules from (rules rarely change)')
    ap.add_argument('--trimmed', help='also write a trimmed rules file for the curbs page here')
    ap.add_argument('--budget', type=float, default=0, help='minutes from the start after which no new rule is asked (0: no limit)')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    started = time.time()
    zones, failed_boxes, boxes = pull_zones(a.workers)
    ids = sorted({p for z in zones for p in z.get('curb_policy_ids') or [] if not p.startswith(BASE_POLICY)})
    seed = {}
    if a.seed and os.path.exists(a.seed):
        op = gzip.open if a.seed.endswith('.gz') else open
        with op(a.seed, 'rt') as f:
            seed = json.load(f)
        seed = seed.get('policies', seed)
    deadline = started + a.budget * 60 if a.budget else float('inf')
    policies, unasked, refreshed = pull_policies(ids, a.workers, seed, deadline)
    meters = get(METERS) or b''
    def gz(name, data):
        with gzip.open(os.path.join(a.out, name), 'wb', compresslevel=9) as f:
            f.write(data if isinstance(data, bytes) else data.encode())
    gz('zones.json.gz', json.dumps(zones, separators=(',', ':')))
    gz('policies.json.gz', json.dumps(policies, separators=(',', ':'), sort_keys=True))
    gz('meters.csv.gz', meters)
    missing = sorted(k for k, v in policies.items() if not v)
    manifest = {
        'source': {'zones': API + '/zones', 'policies': API + '/policies/{id}', 'meters': METERS},
        'pulled': time.strftime('%Y-%m-%d', time.gmtime(started)),
        'pulled_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(started)),
        'minutes': round((time.time() - started) / 60, 1),
        'zones': len(zones), 'boxes_asked': boxes, 'boxes_failed': failed_boxes,
        'policies_named': len(ids), 'policies': len(policies), 'policies_missing': len(missing), 'policies_missing_ids': missing,
        'policies_reused': sum(1 for i in ids if seed.get(i)), 'policies_refreshed': refreshed,
        'policies_unasked': unasked, 'policies_new': sum(1 for k, v in policies.items() if v and not seed.get(k)),
        'partial': unasked > 0 or bool(failed_boxes),
        'meters_rows': max(0, meters.count(b'\n') - 1),
        **stats,
    }
    with open(os.path.join(a.out, 'manifest.json'), 'w') as f:
        json.dump(manifest, f, indent=1)
    if a.trimmed:
        keep = {k: {'priority': v.get('priority'), 'rules': v.get('rules'),
                    'time_spans': [{x: t.get(x) for x in ('days_of_week', 'time_of_day_start', 'time_of_day_end') if t.get(x)} for t in v.get('time_spans') or []]}
                for k, v in sorted(policies.items()) if v}
        os.makedirs(os.path.dirname(a.trimmed) or '.', exist_ok=True)
        with open(a.trimmed, 'w') as f:
            json.dump({'source': API + '/policies/{id}', 'fetched': manifest['pulled'],
                       'note': 'SFMTA curb rules, trimmed to priority, rules and time spans, for the curbs page. Written by scripts/pull_curbs.py.',
                       'count': len(keep), 'policies': keep}, f, separators=(',', ':'))
    print(json.dumps({k: v for k, v in manifest.items() if k != 'policies_missing_ids'}, indent=1))
    # a box that never answered no longer stops the run before the upload: the pull counts as partial, so the
    # next run (which asks for every box again) carries on and only a complete pull opens the pull request
    if failed_boxes:
        print(f'zones: {len(failed_boxes)} boxes never answered; partial pull', flush=True)


if __name__ == '__main__':
    main()
