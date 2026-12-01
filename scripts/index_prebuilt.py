#!/usr/bin/env python3
# sf-blocks 2026.12.01.5
"""List tile sets built outside build_tiles.py in data/tiles/index.json, so apps that read the manifest
(Joiner's SF Layers) show them like any other map layer.

    python3 scripts/index_prebuilt.py              every set in PREBUILT
    python3 scripts/index_prebuilt.py parcels      just these

The sets stay where they are (their live paths don't move); the manifest entry points at them with a path
relative to data/tiles/. For each one it reads every tile at the set's top zoom, counts each feature once
(by its id field) and writes <id>.stats.json with the counts of its category fields, then replaces the
set's entry in index.json and keeps the others. build_tiles.py keeps entries it didn't build, so a
rebuild of another layer leaves these alone. Run it again after the parcels or the OSM ways are rebuilt.
Standard library only (the PMTiles and vector tile readers are build_facts.py's).
"""
import json, sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_facts import pmtiles, mvt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data' / 'tiles'

# Block Party's land use colors, so the two apps agree
LANDUSE = {'RESIDENT': '#E9C845', 'MIXRES': '#F0A04B', 'MIXED': '#C9825A', 'RETAIL/ENT': '#9C6FB6', 'MIPS': '#6E8FC9',
           'CIE': '#3B6FB6', 'MED': '#C92A2A', 'VISITOR': '#E5683C', 'PDR': '#7A6A8E', 'OPENSPACE': '#4C9A3F', 'VACANT': '#B8B4AA'}
OSM_KINDS = {'road': '#868E96', 'service': '#A3A8B5', 'alley': '#868E96', 'foot': '#8B5A2B', 'bike': '#A0522D',
             'steps': '#5F3DC4', 'sidewalk': '#CBB59B', 'crossing': '#CBB59B', 'other': '#ADB5BD'}

PREBUILT = [
    {'id': 'parcels', 'label': 'Parcels (land use)', 'year': '2023',
     'path': '../Land_Use_with_Active_Parcel_Information.pmtiles', 'layer': 'parcels', 'geometry': 'Polygon',
     'zoom': 15, 'key': 'mapblklot',
     'fields': {'mapblklot': 'id', 'landuse': 'text', 'restype': 'text', 'resunits': 'number', 'street': 'text'},
     'categories': ['landuse', 'restype'], 'category': 'landuse', 'colors': LANDUSE,
     'dataset': 'h5vv-2u24', 'page': 'https://data.sf.gov/Housing-and-Buildings/Land-Use/h5vv-2u24',
     'note': "SF Planning's land use by parcel (2023), built for Block Party; see data/README.md"},
    {'id': 'osm_ways', 'label': 'OpenStreetMap paths and streets', 'year': 'current',
     'path': '../osm/ways.pmtiles', 'layer': 'ways', 'geometry': 'LineString',
     'zoom': 16, 'key': 'id', 'about': '../osm/index.json',
     'fields': {'id': 'id', 'kind': 'text', 'highway': 'text', 'name': 'text', 'surface': 'text', 'cnns': 'id'},
     'categories': ['kind', 'highway', 'surface'], 'category': 'kind', 'colors': OSM_KINDS,
     'page': 'https://www.openstreetmap.org/', 'attribution': '© OpenStreetMap contributors', 'license': 'ODbL-1.0',
     'note': 'OpenStreetMap highway=* ways split where they meet (scripts/build_osm.py); see data/osm/index.json'},
]
TOP = 60   # category values kept in stats, like build_tiles.py


def read(p):
    path = (OUT / p['path']).resolve()
    seen, counts, minz = set(), {c: {} for c in p['categories']}, None
    for x, y, data in pmtiles(path, p['zoom']):
        for props, _, _ in mvt(data, p['layer']):
            k = props.get(p['key'])
            if k in seen: continue
            seen.add(k)
            for c in p['categories']:
                v = props.get(c)
                if v not in (None, ''): counts[c][str(v)] = counts[c].get(str(v), 0) + 1
    b = path.read_bytes()[:127]
    return len(seen), counts, b[100], b[101], path.stat().st_size


def main(ids):
    index_file = OUT / 'index.json'
    index = json.loads(index_file.read_text())
    for p in PREBUILT:
        if ids and p['id'] not in ids: continue
        n, counts, minz, maxz, size = read(p)
        today = date.today().isoformat()
        fields = {}
        for c, vals in counts.items():
            top = dict(sorted(vals.items(), key=lambda kv: -kv[1])[:TOP])
            fields[c] = {'type': 'category', 'n': sum(vals.values()), 'missing': n - sum(vals.values()),
                         'distinct': len(vals), 'values': top, 'others': sum(vals.values()) - sum(top.values())}
        (OUT / f"{p['id']}.stats.json").write_text(json.dumps({'id': p['id'], 'records': n, 'built': today, 'fields': fields}, ensure_ascii=False) + '\n')
        entry = {'id': p['id'], 'label': p['label'], 'year': p['year'], 'file': p['path'], 'format': 'pmtiles',
                 'layer': p['layer'], 'bytes': size, 'features': n, 'records': n, 'geometry': p['geometry'],
                 'minzoom': minz, 'maxzoom': maxz, 'detailzoom': p['zoom'], 'fields': p['fields'],
                 'stats': f"{p['id']}.stats.json", 'category': p['category'], 'colors': p['colors'], 'prebuilt': True}
        for k in ('about', 'dataset', 'page', 'attribution', 'license', 'note'):
            if p.get(k): entry[k] = p[k]
        entry['retrieved'] = today
        index['layers'] = [l for l in index['layers'] if l['id'] != p['id']] + [entry]
        print(f"{p['id']}: {n:,} features, zooms {minz}–{maxz}, {size / 1e6:.1f} MB; "
              + '; '.join(f"{c}: {len(v)} values" for c, v in counts.items()))
    index_file.write_text(json.dumps(index, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main(sys.argv[1:])
