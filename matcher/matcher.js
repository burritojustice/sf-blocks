// Matcher: load a CSV, Excel sheet, GeoJSON or link; match it to San Francisco blocks with sf-blocks'
// own Python scripts (run in a worker with Pyodide); show and fix results on a map and in a table; save
// the enhanced file. Nothing leaves the browser except requests for the map and the libraries.
'use strict';
const MATCHER_VERSION = '12';
const BASE = new URL('../', location.href).href;          // the sf-blocks site root
const STYLE = key => `https://api.protomaps.com/styles/v5/white/en.json?key=${key}`;
const DEFAULT_KEY = '071e272e8d5e13b7';                   // burritojustice.github.io (localhost accepts any key)
const SHOW = 500;                                          // table rows drawn at once
const OUT_FIELDS = ['source_row', 'part', 'parts', 'matched_text', 'type', 'cnn', 'nearby_cnns', 'street', 'from_street',
    'to_street', 'address_low', 'address_high', 'address_ranges', 'supervisor_district', 'nhood', 'wkt',
    'confidence', 'method', 'notes', 'long'];
const POLY_FIELDS = ['polygon_index', 'polygon_name', 'polygon_id', 'shape', 'width_m', 'type', 'cnn', 'street',
    'from_street', 'to_street', 'layer', 'inside_pct', 'near_m', 'status', 'note', 'wkt'];
const CONF = ['high', 'medium', 'low', 'none', 'manual', 'polygon'];
const COLORS = { high: '#22814f', medium: '#c48a00', low: '#d4572a', none: '#8a93a3', manual: '#7a4bd1', polygon: '#5b6475' };
const EXCLUDED_LAYERS = new Set(['FREEWAYS', 'PAPER', 'PAPER_FWYS', 'PAPER_WATER', 'PSEUDO', 'PRIVATE_PARKING']);

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = n => n.toLocaleString('en-US');

// ------------------------------------------------------------------ state
const S = {
    kind: null,          // 'rows' or 'polygons'
    name: '', ext: '',   // file name without extension, and its type
    headers: [], rows: [], features: [], workbook: null,
    drive: null,         // the Google Drive file this came from: {id, name, kind, tabs?}
    airtable: null,      // the Airtable table this came from: {base, table, view, ids (record id per row), tables}
    showCols: true,      // show the person's other columns in the table
    results: [],         // rows: {key, src, out, fixed}; polygons: {key, index, name, feature, rows, fixed, only}
    polys: [],           // polygons loaded, before matching: {index (in the file), feature, removed, only}
    prepSel: new Set(),  // polygons selected in that list (file indexes)
    filter: 'all', query: '', selected: null,
    pick: null,          // {key, cnns: Set, nodes: Set}
    streets: null,       // {segs: Map cnn -> {street, f, t, coords}, nodes: Map cnn -> {streets, xy}}
    version: '',
};

// ------------------------------------------------------------------ worker
// Pyodide 314 (Python 3.14) crashes while starting on Safari 18 ("Out of bounds memory access" in
// _PyRun_SimpleString); Safari 26 is fine. When a version fails to start, Matcher starts a fresh worker
// with the next one. Pyodide 0.27 (Python 3.12) works on Safari 18, and the scripts give the same
// answers on 3.12.
const PYODIDE_VERSIONS = ['https://cdn.jsdelivr.net/npm/pyodide@314.0.7/', 'https://cdn.jsdelivr.net/npm/pyodide@0.27.7/'];
// ?pyodide=<url>[,<url>…] loads Python from other copies, in that order (for tests without the CDN).
const params = new URLSearchParams(location.search);
const PYODIDE_OVERRIDE = params.get('pyodide');
const PYODIDE_URLS = PYODIDE_OVERRIDE ? PYODIDE_OVERRIDE.split(',').map(u => new URL(u, location.href).href) : PYODIDE_VERSIONS;
let worker, nextId = 1;
const waiting = new Map();
function newWorker() {
    worker?.terminate();
    for (const w of waiting.values()) w.reject(new Error('Python stopped'));
    waiting.clear();
    worker = new Worker('worker.js', { type: 'module' });
    worker.onmessage = ({ data: m }) => {
        if (m.op === 'status') { $('engine').textContent = m.text; S.onStatus?.(m.text, m.frac); return; }
        const w = waiting.get(m.id); waiting.delete(m.id);
        if (!w) return;
        m.error ? w.reject(new Error(m.error)) : w.resolve(m.result);
    };
    // a worker that crashes outright (rather than reporting an error) fails whatever was waiting on it
    worker.onerror = e => { for (const w of waiting.values()) w.reject(new Error(e.message || 'Python stopped')); waiting.clear(); };
}
const ask = (op, data = {}) => new Promise((resolve, reject) => {
    const id = nextId++;
    waiting.set(id, { resolve, reject });
    worker.postMessage({ id, op, ...data });
});
async function startEngine() {
    let last;
    for (const [i, url] of PYODIDE_URLS.entries()) {
        newWorker();
        try {
            const info = await ask('init', { base: BASE, pyodide: url });
            if (i) console.info(`[matcher] started with ${url} after: ${last.message}`);
            return info;
        } catch (e) {
            last = e;
            // expected on Safari 18 with Pyodide 314; the next version usually starts
            (i + 1 < PYODIDE_URLS.length ? console.info : console.warn)(`[matcher] Pyodide ${url.match(/pyodide@([\d.]+)/)?.[1] || url} couldn't start here (${e.message})${i + 1 < PYODIDE_URLS.length ? '; trying the next version' : ''}.`);
            if (i + 1 < PYODIDE_URLS.length) $('engine').textContent = 'Trying another Python…';
        }
    }
    throw last;
}
const engine = startEngine().then(info => {
    S.version = info.version;
    $('engine').textContent = `sf-blocks ${info.version} · ready`;
    $('engine').classList.add('ready');
    $('logo').title = `Matcher ${MATCHER_VERSION} · sf-blocks ${info.version} · Pyodide ${info.python}`;
    return info;
}).catch(e => {
    $('engine').textContent = "Python didn't start";
    $('engine').classList.add('bad');
    $('engine').title = e.message;
    toast(`Matching can't start in this browser (${e.message}). Updating the browser, or trying Chrome or Firefox, should fix it.`, null, 12000);
    throw e;
});

// ------------------------------------------------------------------ toast
let toastTimer;
function toast(text, frac = null, hideAfter = 0) {
    clearTimeout(toastTimer);
    // centered over the map, just above the table when it's open
    const m = $('map')?.getBoundingClientRect();
    if (m && m.width) {
        $('toast').style.setProperty('--toast-x', `${m.left + m.width / 2}px`);
        $('toast').style.bottom = `${Math.max(22, innerHeight - m.bottom + 16)}px`;
    }
    $('toast').hidden = false;
    $('toast-text').textContent = text;
    $('toast').classList.toggle('nobar', frac == null);
    if (frac != null) $('toast-bar').style.width = `${Math.round(frac * 100)}%`;
    if (hideAfter) toastTimer = setTimeout(() => { $('toast').hidden = true; }, hideAfter);
}
const done = (text, ms = 3500) => toast(text, null, ms);

// ------------------------------------------------------------------ map
let map, popup, hoverSeg = null, HOME = [[-122.5149, 37.7081], [-122.357, 37.8324]];
const empty = () => ({ type: 'FeatureCollection', features: [] });

async function startMap() {
    let region = {};
    try { region = await (await fetch(BASE + 'region.json')).json(); } catch (e) { console.warn('[region]', e); }
    const keys = region.basemap?.keys || {};
    const key = keys[location.origin] || DEFAULT_KEY;
    const bbox = region.bbox || [-122.5149, 37.7081, -122.357, 37.8324];
    HOME = [[bbox[0], bbox[1]], [bbox[2], bbox[3]]];
    map = new maplibregl.Map({ container: 'map', style: STYLE(key), bounds: [[bbox[0], bbox[1]], [bbox[2], bbox[3]]],
        fitBoundsOptions: { padding: 20 }, attributionControl: { compact: true }, hash: false });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.addControl({ onAdd() {
        const el = document.createElement('div');
        el.className = 'maplibregl-ctrl maplibregl-ctrl-group basemap-switch';
        el.innerHTML = '<button type="button" data-b="map" aria-pressed="true">Map</button><button type="button" data-b="sat" aria-pressed="false">Satellite</button>';
        el.onclick = e => { const b = e.target.closest('[data-b]'); if (b) setBasemap(b.dataset.b === 'sat'); };
        return el;
    }, onRemove() {} }, 'top-right');
    map.addControl({ onAdd() {
        const el = document.createElement('div');
        el.className = 'maplibregl-ctrl maplibregl-ctrl-group parcels-switch';
        el.innerHTML = '<button type="button" id="parcels-toggle" aria-pressed="false" title="Show lot lines (from zoom 15)">Parcels</button>';
        el.onclick = () => showParcels(!S.parcelsOn);
        return el;
    }, onRemove() {} }, 'top-right');
    popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 8 });
    map.on('load', () => {
        fixCreeks();
        const before = map.getStyle().layers.find(l => l.type === 'symbol')?.id;
        map.addSource('streets', { type: 'geojson', data: empty(), promoteId: 'cnn' });
        map.addSource('nodes', { type: 'geojson', data: empty(), promoteId: 'cnn' });
        map.addSource('polys', { type: 'geojson', data: empty() });
        map.addSource('results', { type: 'geojson', data: empty() });
        map.addSource('picked', { type: 'geojson', data: empty() });
        // Satellite: Esri World Imagery, drawn under the basemap's labels and above everything else of it
        map.addSource('satellite', { type: 'raster', tileSize: 256, maxzoom: 19,
            tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
            attribution: 'Imagery © <a href="https://www.esri.com">Esri</a>, Maxar, Earthstar Geographics' });
        map.addLayer({ id: 'satellite', type: 'raster', source: 'satellite', layout: { visibility: 'none' } }, before);
        map.addLayer({ id: 'polys-fill', type: 'fill', source: 'polys', paint: { 'fill-color': ['case', ['get', 'only'], '#5b6475', '#2f5fd0'], 'fill-opacity': ['case', ['get', 'sel'], 0.22, 0.06] } }, before);
        map.addLayer({ id: 'polys-line', type: 'line', source: 'polys', paint: { 'line-color': ['case', ['get', 'only'], '#5b6475', '#2f5fd0'], 'line-width': ['case', ['get', 'sel'], 3, 1.2], 'line-opacity': 0.85 } }, before);
        // Lines go under the basemap's labels so street names stay readable, above all while fixing a row.
        map.addLayer({ id: 'streets-pick', type: 'line', source: 'streets', layout: { visibility: 'none', 'line-cap': 'round' },
            paint: { 'line-color': ['case', ['boolean', ['feature-state', 'hover'], false], '#7a4bd1', '#9aa3b5'],
                     'line-width': ['interpolate', ['linear'], ['zoom'], 13, 2, 17, 7], 'line-opacity': 0.55 } }, before);
        // the row under the pointer in the table: a yellow halo under its lines and dots
        const noKey = ['==', ['get', 'key'], ''];
        const lineOrArea = ['any', ['==', ['geometry-type'], 'LineString'], ['==', ['geometry-type'], 'Polygon']];
        map.addLayer({ id: 'results-fill', type: 'fill', source: 'results', filter: ['==', ['geometry-type'], 'Polygon'],
            paint: { 'fill-color': ['get', 'color'], 'fill-opacity': ['case', ['get', 'sel'], 0.3, 0.15] } }, before);
        map.addLayer({ id: 'results-hover-line', type: 'line', source: 'results', filter: ['all', lineOrArea, noKey],
            layout: { 'line-cap': 'round', 'line-join': 'round' },
            paint: { 'line-color': '#facc15', 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 10, 17, 22] } }, before);
        map.addLayer({ id: 'results-hover-poly', type: 'line', source: 'polys', filter: noKey,
            paint: { 'line-color': '#facc15', 'line-width': 6 } }, before);
        // a light edge under the colored lines, only on Satellite, where the colors sink into the imagery
        map.addLayer({ id: 'results-case', type: 'line', source: 'results', filter: lineOrArea, layout: { visibility: 'none', 'line-cap': 'round', 'line-join': 'round' },
            paint: { 'line-color': '#ffffff', 'line-opacity': 0.9, 'line-width': ['interpolate', ['linear'], ['zoom'], 11, ['case', ['get', 'sel'], 8, 5.5], 17, ['case', ['get', 'sel'], 16, 12]] } }, before);
        map.addLayer({ id: 'results-line', type: 'line', source: 'results', filter: ['all', lineOrArea, ['==', ['coalesce', ['get', 'route'], ''], '']],
            layout: { 'line-cap': 'round', 'line-join': 'round' },
            paint: { 'line-color': ['get', 'color'], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, ['case', ['get', 'sel'], 5, 3], 17, ['case', ['get', 'sel'], 12, 8]],
                     'line-opacity': ['case', ['get', 'sel'], 1, 0.85] } }, before);
        // long ones: rides dashed with a bike every so often, parades dotted with a flag, open streets in long
        // dashes with a balloon
        map.addLayer({ id: 'results-ride', type: 'line', source: 'results', filter: ['all', lineOrArea, ['==', ['get', 'route'], 'ride']],
            layout: { 'line-join': 'round' },
            paint: { 'line-color': ['get', 'color'], 'line-dasharray': [1.6, 1.1], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, ['case', ['get', 'sel'], 5, 3], 17, ['case', ['get', 'sel'], 10, 7]] } }, before);
        map.addLayer({ id: 'results-parade', type: 'line', source: 'results', filter: ['all', lineOrArea, ['==', ['get', 'route'], 'parade']],
            layout: { 'line-join': 'round', 'line-cap': 'round' },
            paint: { 'line-color': ['get', 'color'], 'line-dasharray': [0.1, 1.9], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, ['case', ['get', 'sel'], 7, 5], 17, ['case', ['get', 'sel'], 13, 10]] } }, before);
        map.addLayer({ id: 'results-open', type: 'line', source: 'results', filter: ['all', lineOrArea, ['==', ['get', 'route'], 'open street']],
            layout: { 'line-join': 'round' },
            paint: { 'line-color': ['get', 'color'], 'line-dasharray': [3, 1], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, ['case', ['get', 'sel'], 7, 5], 17, ['case', ['get', 'sel'], 14, 11]] } }, before);
        if (!map.hasImage('bike')) map.addImage('bike', bikeIcon(), { pixelRatio: 2 });
        if (!map.hasImage('balloon')) map.addImage('balloon', balloonIcon(), { pixelRatio: 2 });
        if (!map.hasImage('parade')) map.addImage('parade', paradeIcon(), { pixelRatio: 2 });
        map.addLayer({ id: 'results-ride-bike', type: 'symbol', source: 'results', filter: ['all', lineOrArea, ['in', ['get', 'route'], ['literal', ['ride', 'parade', 'open street']]]],
            layout: { 'symbol-placement': 'line', 'symbol-spacing': 140, 'icon-image': ['match', ['get', 'route'], 'parade', 'parade', 'open street', 'balloon', 'bike'], 'icon-size': ['interpolate', ['linear'], ['zoom'], 11, 0.7, 16, 1], 'icon-rotation-alignment': 'viewport', 'icon-allow-overlap': true } });
        map.addLayer({ id: 'results-hover-pt', type: 'circle', source: 'results', filter: ['all', ['==', ['geometry-type'], 'Point'], noKey],
            paint: { 'circle-color': '#facc15', 'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, 10, 17, 17] } });
        map.addLayer({ id: 'results-pt', type: 'circle', source: 'results', filter: ['==', ['geometry-type'], 'Point'],
            paint: { 'circle-color': ['get', 'color'], 'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, ['*', ['get', 'r'], ['case', ['get', 'sel'], 7, 5]], 17, ['*', ['get', 'r'], ['case', ['get', 'sel'], 13, 9]]],
                     'circle-stroke-color': '#fff', 'circle-stroke-width': ['*', ['get', 'r'], 1.5] } });
        // rows at the same place: a dark badge with how many, at the middle of the place
        map.addSource('stacks', { type: 'geojson', data: empty() });
        map.addLayer({ id: 'stacks-badge', type: 'circle', source: 'stacks',
            paint: { 'circle-color': '#1f2430', 'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, 7, 16, 10], 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.5 } });
        const font = map.getStyle().layers.find(l => l.type === 'symbol' && l.layout?.['text-font'])?.layout['text-font'];
        if (font) map.addLayer({ id: 'stacks-count', type: 'symbol', source: 'stacks',
            layout: { 'text-field': ['get', 'n'], 'text-font': font, 'text-size': ['interpolate', ['linear'], ['zoom'], 11, 10, 16, 12], 'text-allow-overlap': true, 'text-ignore-placement': true },
            paint: { 'text-color': '#fff' } });
        map.addLayer({ id: 'nodes-pick', type: 'circle', source: 'nodes', minzoom: 14.5, layout: { visibility: 'none' },
            paint: { 'circle-color': ['case', ['boolean', ['feature-state', 'hover'], false], '#7a4bd1', '#ffffff'],
                     'circle-stroke-color': '#7a4bd1', 'circle-stroke-width': 1.5, 'circle-radius': ['interpolate', ['linear'], ['zoom'], 15, 4, 18, 8] } });
        map.addLayer({ id: 'picked-fill', type: 'fill', source: 'picked', filter: ['==', ['geometry-type'], 'Polygon'],
            paint: { 'fill-color': '#7a4bd1', 'fill-opacity': 0.25 } }, before);
        map.addLayer({ id: 'picked-case', type: 'line', source: 'picked', filter: ['any', ['==', ['geometry-type'], 'LineString'], ['==', ['geometry-type'], 'Polygon']],
            layout: { visibility: 'none', 'line-cap': 'round' }, paint: { 'line-color': '#ffffff', 'line-opacity': 0.9, 'line-width': ['interpolate', ['linear'], ['zoom'], 13, 8, 17, 16] } }, before);
        map.addLayer({ id: 'picked-line', type: 'line', source: 'picked', filter: ['any', ['==', ['geometry-type'], 'LineString'], ['==', ['geometry-type'], 'Polygon']],
            layout: { 'line-cap': 'round' }, paint: { 'line-color': '#7a4bd1', 'line-width': ['interpolate', ['linear'], ['zoom'], 13, 5, 17, 12], 'line-opacity': 0.8 } }, before);
        map.addLayer({ id: 'picked-pt', type: 'circle', source: 'picked', filter: ['==', ['geometry-type'], 'Point'],
            paint: { 'circle-color': '#7a4bd1', 'circle-radius': 9, 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
        addParcelLayers(before);
        hookMap();
        let sat = false;
        try { sat = localStorage.getItem('matcher.basemap') === 'satellite'; } catch { }
        setBasemap(sat);
        loadStreets();
    });
}

// Over imagery the basemap's dark labels with white halos are hard to read: flip them to white text with a
// dark halo while Satellite is on, and put the style's own colors back for Map.
let labelPaint = null;
function flipLabels(sat) {
    const syms = map.getStyle().layers.filter(l => l.type === 'symbol');
    if (!labelPaint) labelPaint = Object.fromEntries(syms.map(l => [l.id, {
        c: map.getPaintProperty(l.id, 'text-color'), h: map.getPaintProperty(l.id, 'text-halo-color'), w: map.getPaintProperty(l.id, 'text-halo-width') }]));
    for (const l of syms) {
        const o = labelPaint[l.id];
        if (!o) continue;
        map.setPaintProperty(l.id, 'text-color', sat ? '#ffffff' : o.c);
        map.setPaintProperty(l.id, 'text-halo-color', sat ? 'rgba(20, 20, 20, 0.85)' : o.h);
        map.setPaintProperty(l.id, 'text-halo-width', sat ? 1.6 : o.w);
    }
}
function setBasemap(sat) {
    if (map.getLayer('satellite')) map.setLayoutProperty('satellite', 'visibility', sat ? 'visible' : 'none');
    try { flipLabels(sat); } catch (e) { console.warn('[labels]', e); }
    S.sat = sat;
    for (const id of ['results-case', 'picked-case', 'parcels-rows-case']) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', sat ? 'visible' : 'none');
    if (map.getLayer('polys-line')) map.setPaintProperty('polys-line', 'line-color', sat ? ['case', ['get', 'only'], '#e5e7eb', '#9db8ff'] : ['case', ['get', 'only'], '#5b6475', '#2f5fd0']);
    document.querySelectorAll('.basemap-switch button').forEach(b => b.setAttribute('aria-pressed', String((b.dataset.b === 'sat') === sat)));
    try { localStorage.setItem('matcher.basemap', sat ? 'satellite' : 'map'); } catch { }
}

// Creek fix (same as Block Party, Selecter and Joiner): Protomaps tags many Bay Area creeks as rivers,
// including culverted ones underground. Hide streams, and rivers or labels named "Creek" or "Arroyo".
function fixCreeks() {
    try {
        if (map.getLayer('water_stream')) map.setLayoutProperty('water_stream', 'visibility', 'none');
        if (map.getLayer('water_river')) map.setFilter('water_river', ['all',
            ['!', ['in', 'Creek', ['get', 'name']]], ['!', ['in', 'Arroyo', ['get', 'name']]]]);
        if (map.getLayer('water_waterway_label')) map.setFilter('water_waterway_label', ['all',
            ['!=', ['get', 'kind'], 'stream'], ['!', ['in', 'Creek', ['get', 'name']]], ['!', ['in', 'Arroyo', ['get', 'name']]]]);
    } catch (e) { console.warn('[creek filter]', e); }
}

// The city's blocks and intersections, for drawing a fix (same file the Python matcher reads).
async function loadStreets() {
    try {
        const raw = await (await fetch(BASE + 'data/streets.json')).json();
        const Sx = raw.strings, F = Object.fromEntries(raw.seg_fields.map((f, i) => [f, i]));
        const NF = Object.fromEntries(raw.node_fields.map((f, i) => [f, i]));
        const segs = new Map(), nodes = new Map(), feats = [], nfeats = [], used = new Set();
        for (const r of raw.segs) {
            if (!(r[F.flags] & 1) || EXCLUDED_LAYERS.has(Sx[r[F.layer]])) continue;
            const g = r[F.geom], coords = [];
            let x = 0, y = 0;
            for (let i = 0; i < g.length; i += 2) {
                if (i === 0) { x = g[0]; y = g[1]; } else { x += g[i]; y += g[i + 1]; }
                coords.push([x / 1e5, y / 1e5]);
            }
            const s = { cnn: r[F.cnn], street: Sx[r[F.streetname]], f: Sx[r[F.f_st]], t: Sx[r[F.t_st]], coords };
            segs.set(s.cnn, s);
            used.add(r[F.f_node_cnn]); used.add(r[F.t_node_cnn]);
            feats.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: coords }, properties: { cnn: s.cnn, street: s.street, f: s.f, t: s.t } });
        }
        for (const n of raw.nodes) {
            const cnn = n[NF.cnn];
            if (!used.has(cnn)) continue;
            const streets = n[NF.streets].map(i => Sx[i]), xy = [n[NF.x] / 1e5, n[NF.y] / 1e5];
            nodes.set(cnn, { streets, xy });
            nfeats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: xy }, properties: { cnn, streets: streets.join(' & ') } });
        }
        S.streets = { segs, nodes };
        map.getSource('streets').setData({ type: 'FeatureCollection', features: feats });
        map.getSource('nodes').setData({ type: 'FeatureCollection', features: nfeats });
    } catch (e) {
        console.warn('[streets]', e);
    }
}

function hookMap() {
    const base = ['stacks-badge', 'results-line', 'results-ride', 'results-parade', 'results-open', 'results-pt', 'results-fill', 'polys-fill'];
    const hoverable = () => map.getLayer('parcels-rows') ? [...base, 'parcels-rows'] : base;
    // a row's feature under the pointer: its key is on its lines and dots; parcels are looked up by lot
    const hit = e => { const f = map.queryRenderedFeatures(e.point, { layers: hoverable() })[0];
        return f && f.layer.id === 'parcels-rows' ? { properties: { key: S.lotRow?.get(String(f.properties.mapblklot)) } } : f; };
    map.on('mousemove', e => {
        if (S.pick) return pickHover(e);
        const f = hit(e);
        map.getCanvas().style.cursor = f ? 'pointer' : '';
        hoverRow(f?.properties.key || null);
        if (!f) return popup.remove();
        const r = S.results.find(x => x.key === f.properties.key);
        if (!r && S.kind === 'polygons') {
            const p = S.polys.find(x => `p${x.index}` === f.properties.key);
            if (!p) return popup.remove();
            return popup.setLngLat(e.lngLat).setHTML(`<div class="pop-title">${esc(polyName(p) || `Polygon ${p.index + 1}`)}</div>
                <div class="pop-sub">${fmtArea(areaM2(p.feature.geometry))} · click to ${S.prepSel.has(p.index) ? 'unselect' : 'select'}</div>`).addTo(map);
        }
        if (!r) return popup.remove();
        const g = stackOf(r);
        popup.setLngLat(e.lngLat).setHTML(g.length > 1 ? stackHtml(g) : popupHtml(r)).addTo(map);
    });
    map.on('mouseout', () => { popup.remove(); hoverRow(null); });
    map.on('click', e => {
        if (S.pick) return pickClick(e);
        const f = hit(e);
        if (f && S.kind === 'polygons' && !S.results.length) return togglePrep(Number(f.properties.key.slice(1)));
        if (!f) return;
        // a stack: each click selects the next of its rows
        const g = stackOf(S.results.find(x => x.key === f.properties.key) || {});
        const i = g.findIndex(x => x.key === S.selected);
        select(g.length > 1 && i >= 0 ? g[(i + 1) % g.length].key : f.properties.key, { fly: false, scroll: true });
    });
}

// Who and what a row is, for the top of its popup: the organization, name and project title columns, when
// the file has them (found by their names; the columns being matched are left out).
const WHO = [['Org', /\b(org|orgs|organi[sz]ations?|group|business|company|agency|entity)\b/i],
    ['Name', /^(name|names|full name|your name|applicant|applicant name|contact name|contact|host|organizer|first name|lead advocates?)$/i],
    ['Project', /\b(project|title|event name|party name|event title)\b/i]];
// The columns that matter, under the same names and in the same order whatever the table calls them (Block
// Party's "Block you want to party on", CJF's "Project Title"…): Project, Confirmed Location, Name, Org, then
// the description. The original name shows on hover.
const LOCATION_RE = /^confirmed location$/i, PROPOSED_RE = /^(proposed location|location)/i;
const DESC_RE = /^description$|^block you want to party on|^describe the (project|event)|^project description$/i;
function roleCols() {
    if (S.kind === 'polygons') return {};
    const used = new Set(), find = re => { const h = S.headers.find(h => re.test(String(h).trim()) && !used.has(h)); if (h) used.add(h); return h; };
    const out = {};
    out.location = find(LOCATION_RE) || find(PROPOSED_RE);
    for (const [label, re] of [['project', WHO[2][1]], ['name', WHO[1][1]], ['org', WHO[0][1]]]) out[label] = find(re);
    out.desc = find(DESC_RE);
    return out;
}
const ROLE_LABEL = { project: 'Project', location: 'Confirmed Location', name: 'Name', org: 'Org', desc: 'Description' };
const roleLabel = (role, h) => role === 'location' && !LOCATION_RE.test(String(h).trim()) ? 'Location' : ROLE_LABEL[role];
// Block Party applications have no project title: "<street> Block Party", from the row's first matched street.
const BLOCK_PARTY = () => /block party/i.test(S.name);
const niceStreet = s => String(s || '').toLowerCase().replace(/\b0+(\d)/g, '$1').replace(/\b([a-z])/g, c => c.toUpperCase()).replace(/(\d)(St|Nd|Rd|Th)\b/g, (m, d, x) => d + x.toLowerCase());
function partyName(src) {
    const r = S.results.find(x => x.src === src && x.out.street);
    return r ? `${niceStreet(r.out.street)} Block Party` : 'Block Party';
}
function whoCols() {
    const used = new Set((mode() === 'column' ? ['col-text'] : ['col-street', 'col-cross', 'col-cross2']).map(id => $(id).value).filter(Boolean));
    const cols = [];
    for (const [label, re] of WHO) {
        const h = S.headers.find(h => re.test(String(h).trim()) && !used.has(h) && !cols.some(c => c[1] === h));
        if (h) cols.push([label, h]);
    }
    return cols;
}
function whoOf(row) {
    const key = [S.name, mode(), $('col-text').value, $('col-street').value].join('|');
    if (whoOf.key !== key) { whoOf.key = key; whoOf.cols = whoCols(); }
    return whoOf.cols.map(([label, h]) => [label, String(row?.[h] ?? '').trim()]).filter(([, v]) => v)
        .map(([label, v]) => [label, v.length > 70 ? v.slice(0, 69) + '…' : v]);
}

function stackHtml(g) {
    const items = g.slice(0, 8).map(r => {
        const who = whoOf(S.rows[r.src]).map(([, v]) => v).join(' · ');
        return `<li${r.key === S.selected ? ' class="sel"' : ''}><b>Row ${r.out.source_row}${r.out.parts > 1 ? `.${r.out.part}` : ''}</b> ${esc(who || describe(S.rows[r.src]))}</li>`;
    }).join('');
    return `<div class="pop-title">${g.length} rows here</div><ul class="pop-stack">${items}${g.length > 8 ? `<li>… ${g.length - 8} more</li>` : ''}</ul>
        <div class="pop-sub">Click to go through them.</div>`;
}
function popupHtml(r) {
    if (S.kind === 'polygons') {
        const p = r.feature.properties;
        return `<div class="pop-title">${esc(r.name || `Polygon ${r.index + 1}`)}</div>
            <div class="pop-sub">${esc(p.cnn_shape)} · ${p.block_cnns.length} blocks, ${p.partial_cnns.length} partly inside, ${p.intersection_cnns.length} intersections</div>`;
    }
    const o = r.out, who = whoOf(S.rows[r.src]);
    const where = o.type === 'intersection' ? `${o.street} & ${o.from_street}` : [o.street, o.from_street && o.to_street ? `${o.from_street} to ${o.to_street}` : ''].filter(Boolean).join(', ');
    return `${who.length ? `<div class="pop-who">${who.map(([k, v]) => `<div><span>${esc(k)}</span> ${esc(v)}</div>`).join('')}</div>` : ''}
        <div class="pop-title">${esc(describe(S.rows[r.src]))}</div>
        <div class="pop-sub">${esc(where || 'no match')} · ${esc(label(r))}</div>`;
}

// ------------------------------------------------------------------ WKT
function parseWkt(w) {
    if (!w) return null;
    const nums = s => s.trim().split(/\s*,\s*/).map(p => p.split(/\s+/).map(Number));
    let m;
    if ((m = /^POINT\s*\(([^)]*)\)/i.exec(w))) return { type: 'Point', coordinates: nums(m[1])[0] };
    if ((m = /^MULTIPOINT\s*\((.*)\)\s*$/i.exec(w))) return { type: 'MultiPoint', coordinates: m[1].split(/\)\s*,\s*\(/).map(s => nums(s.replace(/[()]/g, ''))[0]) };
    if ((m = /^LINESTRING\s*\(([^)]*)\)/i.exec(w))) return { type: 'LineString', coordinates: nums(m[1]) };
    if ((m = /^MULTILINESTRING\s*\((.*)\)\s*$/i.exec(w))) return { type: 'MultiLineString', coordinates: m[1].split(/\)\s*,\s*\(/).map(s => nums(s.replace(/[()]/g, ''))) };
    const rings = s => s.split(/\)\s*,\s*\(/).map(r => nums(r.replace(/[()]/g, '')));
    if ((m = /^POLYGON\s*\((.*)\)\s*$/i.exec(w))) return { type: 'Polygon', coordinates: rings(m[1]) };
    if ((m = /^MULTIPOLYGON\s*\((.*)\)\s*$/i.exec(w))) return { type: 'MultiPolygon', coordinates: m[1].split(/\)\)\s*,\s*\(\(/).map(rings) };
    return null;
}
// Points and areas back to WKT (places and points picked while fixing a row).
const xyText = c => `${c[0].toFixed(6)} ${c[1].toFixed(6)}`, ringText = r => `(${r.map(xyText).join(', ')})`;
function toWkt(g) {
    if (g.type === 'Point') return `POINT (${xyText(g.coordinates)})`;
    if (g.type === 'Polygon') return `POLYGON (${g.coordinates.map(ringText).join(', ')})`;
    if (g.type === 'MultiPolygon') return `MULTIPOLYGON (${g.coordinates.map(p => `(${p.map(ringText).join(', ')})`).join(', ')})`;
    return '';
}
// MapLibre filters on geometry-type see Multi* as their single type, but splitting keeps hover simple.
function* parts(g) {
    if (!g) return;
    if (g.type === 'MultiPoint') for (const c of g.coordinates) yield { type: 'Point', coordinates: c };
    else if (g.type === 'MultiLineString') for (const c of g.coordinates) yield { type: 'LineString', coordinates: c };
    else if (g.type === 'MultiPolygon') for (const c of g.coordinates) yield { type: 'Polygon', coordinates: c };
    else yield g;
}
function extend(b, g) {
    const walk = c => typeof c[0] === 'number' ? b.extend(c) : c.forEach(walk);
    if (g) walk(g.coordinates);
    return b;
}

// ------------------------------------------------------------------ loading
const drop = $('drop');
['dragenter', 'dragover'].forEach(t => document.addEventListener(t, e => { e.preventDefault(); document.body.classList.add('dragging'); }));
['dragleave', 'drop'].forEach(t => document.addEventListener(t, e => { if (t === 'drop' || !e.relatedTarget) document.body.classList.remove('dragging'); }));
document.addEventListener('drop', e => { e.preventDefault(); const f = e.dataTransfer?.files?.[0]; if (f) loadFile(f); });
$('file').addEventListener('change', e => { const f = e.target.files[0]; if (f) loadFile(f); e.target.value = ''; });
$('link-form').addEventListener('submit', e => { e.preventDefault(); const u = $('link').value.trim(); if (u) loadLink(u); });
$('paste-go').addEventListener('click', () => loadPasted($('paste').value));

const stem = name => name.replace(/\.[^.]+$/, '');

async function loadFile(file, drive = null) {
    S.drive = drive;
    const ext = (file.name.match(/\.([^.]+)$/)?.[1] || '').toLowerCase();
    toast(`Reading ${file.name}…`);
    try {
        if (ext === 'xlsx' || ext === 'xls' || ext === 'xlsm' || ext === 'ods') {
            const wb = XLSX.read(await file.arrayBuffer(), { type: 'array', cellDates: true });
            useWorkbook(wb, stem(file.name), ext);
        } else {
            const text = await file.text();
            if (ext === 'geojson' || ext === 'json' || /^\s*[{[]/.test(text)) useJson(JSON.parse(text), stem(file.name), ext);
            else useCsv(text, stem(file.name), ext);
        }
    } catch (e) {
        done(`Couldn't read ${file.name}: ${e.message}`, 8000);
    }
}

// Google Drive: Google's picker, then a Google Sheet (every tab) or a file in Drive. google-drive.js does
// the signing in and reading; the settings for each site are in google.json.
const DRIVE_TYPES = ['application/vnd.google-apps.spreadsheet', 'text/csv', 'text/tab-separated-values', 'text/plain',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/vnd.ms-excel',
    'application/geo+json', 'application/json', 'application/vnd.geo+json'];
$('drive').addEventListener('click', async () => {
    try {
        if (!GoogleDrive.ready && !(await GoogleDrive.config('google.json')))
            return done("Google Drive isn't set up for this site yet. The steps are in matcher/README.md.", 8000);
        toast('Opening Google Drive…');
        const doc = await GoogleDrive.pick(DRIVE_TYPES);
        if (!doc) return done('No file picked.', 2500);
        toast(`Reading ${doc.name} from Google Drive…`);
        const got = await GoogleDrive.read(doc);
        const drive = { id: got.id, name: got.name, kind: got.kind };
        if (got.kind === 'file') return loadFile(got.file, drive);
        // a Google Sheet: each tab becomes a sheet, so the Sheet menu and column guessing work as for Excel
        const wb = XLSX.utils.book_new(), used = new Set(), tabOf = {};
        for (const t of got.tabs) {
            let n = t.title.replace(/[\\/?*[\]:]/g, ' ').slice(0, 31) || 'Sheet', k = 2;
            while (used.has(n.toLowerCase())) n = `${n.slice(0, 28)} ${k++}`;
            used.add(n.toLowerCase());
            tabOf[n] = { title: t.title, sheetId: t.sheetId };
            XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(t.values.length ? t.values : [['']]), n);
        }
        S.drive = { ...drive, tabs: got.tabs.map(t => ({ title: t.title, sheetId: t.sheetId })), tabOf };
        useWorkbook(wb, got.name, 'gsheet');
    } catch (e) {
        done(`Google Drive: ${e.message}.`, 8000);
    }
});

// Google Sheets and DataSF links become their CSV exports; anything else is fetched as is.
function linkUrl(u) {
    let m;
    if ((m = /docs\.google\.com\/spreadsheets\/d\/([\w-]+)/.exec(u))) {
        const gid = /[#&?]gid=(\d+)/.exec(u)?.[1];
        return { url: `https://docs.google.com/spreadsheets/d/${m[1]}/export?format=csv${gid ? `&gid=${gid}` : ''}`, name: 'google-sheet' };
    }
    if ((m = /^https?:\/\/([\w.-]+)\/(?:.*\/)?([a-z0-9]{4}-[a-z0-9]{4})(?:\/|\.(json|csv|geojson)|\?|$)/i.exec(u)) && /data\.|socrata|opendata/i.test(m[1])) {
        const kind = m[3] === 'geojson' ? 'geojson' : 'csv';
        return { url: `https://${m[1]}/resource/${m[2]}.${kind}?$limit=100000`, name: `${m[1].split('.')[0].replace(/^data$/, 'datasf')}-${m[2]}` };
    }
    return { url: u, name: decodeURIComponent(new URL(u).pathname.split('/').pop() || 'link') };
}

async function loadLink(u) {
    S.drive = null;
    let target;
    try { target = linkUrl(u); } catch { return done("That doesn't look like a link.", 5000); }
    toast(`Loading ${target.name}…`);
    try {
        const r = await fetch(target.url);
        if (!r.ok) throw new Error(`the site answered ${r.status}${r.status === 401 || r.status === 403 ? ' (is it shared publicly?)' : ''}`);
        const type = r.headers.get('content-type') || '';
        const ext = (target.url.match(/\.(\w+)(?:\?|$)/)?.[1] || '').toLowerCase();
        if (/sheet|excel|officedocument/.test(type) || ['xlsx', 'xls'].includes(ext)) {
            useWorkbook(XLSX.read(await r.arrayBuffer(), { type: 'array', cellDates: true }), stem(target.name), 'xlsx');
            return;
        }
        const text = await r.text();
        if (/json/.test(type) || /^\s*[{[]/.test(text)) useJson(JSON.parse(text), stem(target.name), 'geojson');
        else useCsv(text, stem(target.name), 'csv');
    } catch (e) {
        done(`Couldn't load that link: ${e.message === 'Failed to fetch' ? "the site doesn't allow loading from other pages" : e.message}.`, 9000);
    }
}

function loadPasted(text) {
    S.drive = null;
    text = text.trim();
    if (!text) return;
    const first = text.split('\n')[0];
    if (/\t|,/.test(first) && text.includes('\n') && !/\b(between|and|&)\b/i.test(first.split(/[\t,]/)[0])) useCsv(text, 'pasted', 'csv');
    else useRows(['location'], text.split('\n').map(l => l.trim()).filter(Boolean).map(l => ({ location: l })), 'pasted', 'csv');
}

function useCsv(text, name, ext) {
    const p = Papa.parse(text.replace(/^﻿/, ''), { header: true, skipEmptyLines: 'greedy', transformHeader: h => h.trim() });
    if (!p.meta.fields?.length) throw new Error('no header row');
    useRows(p.meta.fields, p.data, name, ext);
}

function useWorkbook(wb, name, ext) {
    S.workbook = wb;
    const names = wb.SheetNames;
    $('sheet').innerHTML = names.map(n => `<option>${esc(n)}</option>`).join('');
    $('sheet-field').hidden = names.length < 2;
    $('sheet').onchange = () => useSheet($('sheet').value, name, ext);
    // start on the sheet with the most rows (a workbook often opens on a notes or summary sheet)
    const size = n => { const r = wb.Sheets[n]['!ref']; return r ? XLSX.utils.decode_range(r).e.r : -1; };
    const first = names.reduce((a, b) => size(b) > size(a) ? b : a, names[0]);
    $('sheet').value = first;
    useSheet(first, name, ext);
}

function useSheet(sheet, name, ext) {
    const ws = S.workbook.Sheets[sheet];
    // blank rows are kept here so row numbers match the sheet's (Save to Google Sheet needs them)
    const grid = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '', raw: false, blankrows: true });
    const top = headerRow(grid);
    if (top < 0) throw new Error(`sheet "${sheet}" is empty`);
    const headers = dedupe(grid[top].map((h, i) => String(h).trim() || `column ${i + 1}`));
    const rows = grid.slice(top + 1).filter(r => r.some(c => String(c).trim())).map(r => Object.fromEntries(headers.map((h, i) => [h, r[i] == null ? '' : String(r[i])])));
    const keep = S.workbook;
    useRows(headers, rows, name, ext);
    S.workbook = keep;
    S.sheet = { name: sheet, headerRow: top + (ws['!ref'] ? XLSX.utils.decode_range(ws['!ref']).s.r : 0) };
    $('sheet-field').hidden = keep.SheetNames.length < 2;
}
// The header is the first row about as wide as the table, so a title or note in the top rows
// ("Traffic intersections, 2026") isn't taken for the header.
function headerRow(grid) {
    const filled = r => r.filter(c => String(c).trim()).length;
    const widest = Math.max(0, ...grid.slice(0, 30).map(filled));
    if (!widest) return -1;
    return grid.findIndex(r => filled(r) >= Math.max(1, Math.ceil(widest * 0.6)));
}
const dedupe = hs => { const seen = {}; return hs.map(h => (seen[h] = (seen[h] || 0) + 1) > 1 ? `${h} ${seen[h]}` : h); };

function useJson(j, name, ext) {
    const feats = j.type === 'FeatureCollection' ? j.features : j.type === 'Feature' ? [j] : null;
    if (feats) {
        const polys = feats.filter(f => /Polygon$/.test(f.geometry?.type || ''));
        if (polys.length) return usePolygons(feats, name, ext);
        const headers = [...new Set(feats.flatMap(f => Object.keys(f.properties || {})))];
        return useRows(headers, feats.map(f => Object.fromEntries(headers.map(h => [h, f.properties?.[h] ?? '']))), name, ext);
    }
    if (Array.isArray(j) && j.length && typeof j[0] === 'object') {
        const headers = [...new Set(j.flatMap(o => Object.keys(o)))].filter(h => !h.startsWith(':@'));
        return useRows(headers, j.map(o => Object.fromEntries(headers.map(h => [h, typeof o[h] === 'object' && o[h] ? JSON.stringify(o[h]) : (o[h] ?? '')]))), name, ext);
    }
    throw new Error('no rows or polygons in this JSON');
}

function reset() {
    S.results = []; S.selected = null; S.filter = 'all'; S.query = ''; $('search').value = '';
    $('sheet-field').hidden = true;
    S.polys = []; S.prepSel = new Set(); $('poly-back').hidden = true;
    endPick(); $('card-results').hidden = true; $('pickbar').hidden = true; $('drawer').hidden = true;
    if (map?.getSource('results')) { map.getSource('results').setData(empty()); map.getSource('polys').setData(empty()); }
}

// After a file loads, the Load card shrinks to one line (the file, Load another, Start over).
function loaded(name) {
    $('loaded-name').textContent = name;
    $('loaded-file').hidden = false;
    $('load-inputs').hidden = true;
}
$('load-another').addEventListener('click', () => { $('load-inputs').hidden = false; reveal($('card-load')); });
$('start-over').addEventListener('click', startOver);
function startOver() {
    reset();
    Object.assign(S, { kind: null, name: '', ext: '', headers: [], rows: [], features: [], workbook: null, drive: null, airtable: null });
    $('at-load').hidden = true; $('at-panel').hidden = true; $('at-open').setAttribute('aria-expanded', 'false');
    ['card-match', 'card-results', 'drawer', 'loaded-file'].forEach(id => { $(id).hidden = true; });
    $('load-inputs').hidden = false;
    $('link').value = ''; $('paste').value = '';
    if (map?.getSource('polys')) {
        ['results', 'polys', 'picked'].forEach(id => map.getSource(id).setData(empty()));
        map.fitBounds(HOME, { padding: 20, duration: 500 });
    }
    $('toast').hidden = true;
    document.querySelector('.side').scrollTop = 0;
}
// Scroll the sidebar so a card that just changed is in view down to its last button.
function reveal(el) {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    requestAnimationFrame(() => el.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' }));
}

function useRows(headers, rows, name, ext) {
    reset();
    S.airtable = S.airtableNext || null; S.airtableNext = null;
    Object.assign(S, { kind: 'rows', headers, rows: rows.map(r => Object.fromEntries(headers.map(h => [h, r[h] == null ? '' : String(r[h])]))), features: [], name, ext });
    if (!['xlsx', 'xls', 'xlsm', 'ods', 'gsheet'].includes(ext)) S.workbook = null;
    $('text-opts').hidden = false; $('poly-opts').hidden = true;
    $('loaded').innerHTML = `${esc(name)} <span>· ${fmt(rows.length)} rows, ${headers.length} columns</span>`;
    S.colInfo = columnInfo(headers, S.rows);
    const opts = ['', ...headers].map(h => `<option value="${esc(h)}">${esc(h || '(none)')}</option>`).join('');
    for (const id of ['col-text', 'col-street', 'col-cross', 'col-cross2']) $(id).innerHTML = opts;
    const g = guessColumns(headers, S.rows);
    // the official field, when there is one and at least half the rows have it filled in (a new, empty one isn't)
    S.prefer = headers.find(h => LOCATION_RE.test(String(h).trim()) && S.rows.filter(r => String(r[h] || '').trim()).length >= S.rows.length / 2) || '';
    $('col-text').value = S.prefer || g.text || headers[0];
    $('col-street').value = g.street || ''; $('col-cross').value = g.cross || ''; $('col-cross2').value = g.cross2 || '';
    document.querySelector(`input[name=mode][value=${g.street && g.cross ? 'columns' : 'column'}]`).checked = true;
    S.picked = false;
    $('suggest').textContent = 'Looking through the columns…';
    showMode();
    $('go').textContent = `Match ${fmt(S.rows.length)} ${S.rows.length === 1 ? 'row' : 'rows'}`;
    $('card-match').hidden = false;
    loaded(`${name}${S.drive ? ' (Google Drive)' : S.airtable ? ' (Airtable)' : ''}`);
    reveal($('card-match'));
    // the loading message counts through what happens next and stays up until Match
    S.loadNote = `Loaded ${fmt(rows.length)} rows from ${name}.${S.airtable?.status ? ' ' + S.airtable.status : ''}`;
    toast(`${S.loadNote} Looking through ${fmt(headers.length)} columns for locations…`);
    suggest(S.rows);
}

// Ask the matcher which columns hold street names or locations (match_blocks.suggest_columns), then
// label each column with what's in it and switch to the suggestion unless the columns were already picked.
async function suggest(rows) {
    const lead = S.loadNote, still = () => rows === S.rows && S.loadNote === lead;
    try {
        if (!S.version) S.onStatus = (t, f) => { if (still()) toast(`${lead} Getting ready to read the columns. ${t}`, f); };
        await engine;
        S.onStatus = null;
        if (still()) toast(`${lead} Looking through ${fmt(S.headers.length)} columns for locations (${fmt(Math.min(80, rows.length))} sample rows)…`);
        const g = await ask('suggest', { rows: rows.slice(0, 80), columns: S.headers });
        if (rows !== S.rows) return;                       // another file was loaded meanwhile
        const pct = x => `${Math.round(x * 100)}%`;
        const note = h => { const r = g.report[h]; if (!r?.filled) return '';
            return r.street >= 0.3 ? ` · street names ${pct(r.street)}` : r.place >= 0.2 ? ` · locations ${pct(r.place)}` : r.pair >= 0.3 ? ` · two streets ${pct(r.pair)}` : ''; };
        for (const h of S.headers) if (S.colInfo[h]) S.colInfo[h].note = note(h).replace(/^ · /, '');
        for (const id of ['col-text', 'col-street', 'col-cross', 'col-cross2'])
            for (const o of $(id).options) if (o.value) o.textContent = o.value + note(o.value);
        refreshPickers();
        if (!S.picked) {
            if (g.mode === 'columns') {
                $('col-street').value = g.street; $('col-cross').value = g.cross; $('col-cross2').value = g.cross2 || '';
            }
            if (S.prefer) { $('col-text').value = S.prefer; g.mode = 'column'; }
            else if (g.column) $('col-text').value = g.column;
            document.querySelector(`input[name=mode][value=${g.mode}]`).checked = true;
            showMode();
        }
        const parts = [];
        if (S.prefer) parts.push(`the official locations in ${q(S.prefer)}`);
        else if (g.mode === 'columns') parts.push(`street names in ${q(g.street)} and ${q(g.cross)}${g.cross2 ? ` and ${q(g.cross2)}` : ''}`);
        if (g.column && !S.prefer) parts.push(`locations in ${q(g.column)}`);
        $('suggest').textContent = parts.length ? `Looks like ${parts.join('; ')}.` : "None of the columns look like street names or locations. Pick the one to match.";
        if (still()) toast(`${lead} ${parts.length ? `Found ${parts.join('; ')}.` : 'No column looks like locations; pick one.'} Check the columns, then Match.`);
    } catch (e) {
        S.onStatus = null;
        if (still()) toast(`${lead} Check the columns, then Match.`);
        $('suggest').textContent = '';
        console.warn('[suggest]', e);
    }
}
const q = s => `“${s}”`;

function usePolygons(feats, name, ext) {
    reset();
    const headers = [...new Set(feats.flatMap(f => Object.keys(f.properties || {})))];
    Object.assign(S, { kind: 'polygons', headers, rows: [], features: feats, name, ext, workbook: null });
    S.polys = feats.map((feature, index) => ({ index, feature, removed: false, only: false })).filter(p => /Polygon$/.test(p.feature.geometry?.type || ''));
    const n = S.polys.length;
    $('text-opts').hidden = true; $('poly-opts').hidden = false;
    $('loaded').innerHTML = `${esc(name)} <span>· ${fmt(n)} polygons${feats.length > n ? `, ${fmt(feats.length - n)} other features skipped` : ''}</span>`;
    S.colInfo = columnInfo(headers, feats.map(f => f.properties || {}));
    $('col-name').innerHTML = ['', ...headers].map(h => `<option value="${esc(h)}">${esc(h || '(numbered)')}</option>`).join('');
    $('col-name').value = headers.find(h => /^(name|title|label)$/i.test(h)) || headers.find(h => /name|title/i.test(h)) || '';
    refreshPickers();
    $('card-match').hidden = false;
    loaded(`${name}${S.drive ? ' (Google Drive)' : ''}`);
    reveal($('card-match'));
    const polys = polyCollection();
    map?.getSource('polys')?.setData(polys);
    const b = new maplibregl.LngLatBounds();
    polys.features.forEach(f => extend(b, f.geometry));
    if (!b.isEmpty()) map.fitBounds(b, { padding: 40, maxZoom: 16 });
    showPrep();
    toast(`Loaded ${fmt(n)} polygons from ${name}. Delete any you don't need, then Match.`);
}

// ------------------------------------------------------------------ polygons before matching
const polyName = p => { const f = $('col-name').value; return f ? String(p.feature.properties?.[f] ?? '') : ''; };
$('col-name').addEventListener('change', () => { if (!S.results.length) showPrep(); });

// Rough area in square meters (equirectangular; fine for a city).
function areaM2(g) {
    const ring = r => { let a = 0; const k = Math.cos(r[0][1] * Math.PI / 180) * 111320 * 110540;
        for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += (r[j][0] - r[i][0]) * (r[j][1] + r[i][1]); return Math.abs(a / 2) * k; };
    const poly = p => ring(p[0]) - p.slice(1).reduce((t, h) => t + ring(h), 0);
    return g.type === 'Polygon' ? poly(g.coordinates) : g.coordinates.reduce((t, p) => t + poly(p), 0);
}
const fmtArea = m2 => m2 >= 10000 ? `${(m2 / 10000).toFixed(m2 >= 1e5 ? 0 : 1)} ha` : `${fmt(Math.round(m2))} m²`;

function showPrep() {
    $('drawer').hidden = false;
    $('card-results').hidden = true; $('pickbar').hidden = true;
    const live = S.polys.filter(p => !p.removed), gone = S.polys.length - live.length;
    const sel = [...S.prepSel].filter(i => live.some(p => p.index === i));
    S.prepSel = new Set(sel);
    $('chips').innerHTML = `<div class="prep-actions">
        <span class="count">${fmt(live.length)} polygons${sel.length ? `, ${fmt(sel.length)} selected` : ''}</span>
        <button type="button" class="btn small" data-prep="all">Select all</button>
        <button type="button" class="btn small" data-prep="none"${sel.length ? '' : ' disabled'}>Clear</button>
        <button type="button" class="btn small" data-prep="delete"${sel.length ? '' : ' disabled'}>Delete selected</button>
        <button type="button" class="btn small" data-prep="only"${sel.length ? '' : ' disabled'}>Keep as polygons</button>
        <button type="button" class="btn small" data-prep="match"${sel.length ? '' : ' disabled'}>Match these</button>
        ${gone ? `<button type="button" class="btn ghost small" data-prep="restore">Bring back ${fmt(gone)} deleted</button>` : ''}</div>`;
    const q = S.query;
    const rows = live.filter(p => !q || polyName(p).toLowerCase().includes(q));
    $('table').innerHTML = `<thead><tr><th></th><th>#</th><th>Polygon</th><th>Area</th><th>Will be</th></tr></thead><tbody>${rows.slice(0, SHOW).map(p => `
        <tr data-k="p${p.index}" class="${S.prepSel.has(p.index) ? 'sel' : ''}${p.only ? ' only' : ''}">
        <td class="check"><input type="checkbox" data-pick="${p.index}"${S.prepSel.has(p.index) ? ' checked' : ''} aria-label="Select polygon ${p.index + 1}"></td>
        <td class="num">${p.index + 1}</td><td class="desc">${esc(polyName(p) || `Polygon ${p.index + 1}`)}</td>
        <td class="num">${fmtArea(areaM2(p.feature.geometry))}</td>
        <td>${p.only ? 'kept as a polygon' : 'matched to blocks'}</td></tr>`).join('')}
        ${rows.length > SHOW ? `<tr class="more"><td colspan="5">Showing ${fmt(SHOW)} of ${fmt(rows.length)}. Search to find others.</td></tr>` : ''}
        ${!rows.length ? `<tr class="more"><td colspan="5">${live.length ? 'No polygons match the search.' : 'All the polygons are deleted.'}</td></tr>` : ''}</tbody>`;
    $('go').disabled = !live.length;
    const toMatch = live.filter(p => !p.only).length;
    $('go').textContent = !live.length || toMatch ? `Match ${fmt(toMatch)} ${toMatch === 1 ? 'polygon' : 'polygons'}` : 'Continue';
    map?.getSource('polys')?.setData(polyCollection());
}

$('chips').addEventListener('click', e => {
    const b = e.target.closest('[data-prep]');
    if (!b) return;
    const act = b.dataset.prep, live = S.polys.filter(p => !p.removed);
    if (act === 'all') live.forEach(p => S.prepSel.add(p.index));
    if (act === 'none') S.prepSel.clear();
    if (act === 'delete') { const n = S.prepSel.size; live.forEach(p => { if (S.prepSel.has(p.index)) p.removed = true; }); S.prepSel.clear(); done(`Deleted ${fmt(n)} ${n === 1 ? 'polygon' : 'polygons'}. They won't be matched or saved.`); }
    if (act === 'only' || act === 'match') { live.forEach(p => { if (S.prepSel.has(p.index)) p.only = act === 'only'; }); S.prepSel.clear(); }
    if (act === 'restore') S.polys.forEach(p => { p.removed = false; });
    showPrep();
});
function togglePrep(i) { S.prepSel.has(i) ? S.prepSel.delete(i) : S.prepSel.add(i); showPrep(); }
$('poly-back').addEventListener('click', () => { S.results = []; S.selected = null; S.filter = 'all'; endPick(); map.getSource('results').setData(empty()); showPrep(); });

// Which columns hold the location? Header names first, then what's in the cells.
function guessColumns(headers, rows) {
    const find = re => headers.find(h => re.test(h.trim()));
    const street = find(/^(street|street ?name|on ?street|main ?street|streetname)$/i);
    const cross = find(/^(cross|cross ?street|cross ?st|at ?street|intersecting ?street|from ?street|cross ?street ?1)$/i);
    const cross2 = find(/^(cross ?2|cross ?street ?2|second ?cross ?street|to ?street)$/i);
    const named = find(/^(location|address|block|where|intersection|site|place)$/i) || find(/location|address|block|intersection|where/i);
    let text = named;
    if (!text) {
        const sample = rows.slice(0, 200), score = h => sample.reduce((n, r) => n +
            (/\b(between|and|&|st|street|ave|avenue|blvd|block|corner)\b|\d+\s+[a-z]/i.test(r[h] || '') ? 1 : 0), 0);
        text = headers.map(h => [h, score(h)]).sort((a, b) => b[1] - a[1])[0]?.[0];
    }
    return { text, street, cross: street ? cross : null, cross2: street && cross ? cross2 : null };
}

document.querySelectorAll('input[name=mode]').forEach(r => r.addEventListener('change', () => { S.picked = true; showMode(); }));
['col-text', 'col-street', 'col-cross', 'col-cross2'].forEach(id => $(id).addEventListener('change', () => { S.picked = true; showMode(); }));
const mode = () => document.querySelector('input[name=mode]:checked').value;

function showMode() {
    refreshPickers();
    const m = mode();
    document.querySelectorAll('[data-mode]').forEach(el => { el.style.opacity = el.dataset.mode === m ? 1 : 0.45; });
    const ex = S.rows.slice(0, 3).map(describe).filter(Boolean);
    $('example').textContent = ex.length ? ex.map(e => `“${e}”`).join('  ') : '';
}

// ------------------------------------------------------------------ column menus
// Each column menu is a button and a list in place of the <select>, so every column can show its
// position, what the matcher thinks is in it, and a few sample values in smaller type. The hidden
// <select> keeps the value, so the rest of the page reads and sets it as before.
function columnInfo(headers, rows) {
    const info = {};
    headers.forEach((h, i) => {
        const seen = new Set();
        for (const r of rows) {
            const v = String(r[h] ?? '').trim();
            if (v && !seen.has(v)) seen.add(v.length > 40 ? v.slice(0, 39) + '…' : v);
            if (seen.size >= 4) break;
        }
        info[h] = { n: i + 1, samples: [...seen], note: '' };
    });
    return info;
}
const PICKERS = ['col-text', 'col-street', 'col-cross', 'col-cross2', 'col-name'];
let openPicker = null;
function optionHtml(o) {
    const c = S.colInfo?.[o.value];
    if (!o.value || !c) return `<span class="cp-name">${esc(o.textContent)}</span>`;
    return `<span class="cp-name"><span class="cp-num">${c.n}</span>${esc(o.value)}${c.note ? ` <span class="cp-note">${esc(c.note)}</span>` : ''}</span>`
        + `<span class="cp-samples">${c.samples.length ? c.samples.map(esc).join(' · ') : 'empty'}</span>`;
}
function makePicker(sel) {
    const btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'cpick'; btn.id = `${sel.id}-pick`;
    btn.setAttribute('aria-haspopup', 'listbox'); btn.setAttribute('aria-expanded', 'false');
    sel.before(btn); sel.hidden = true; sel.tabIndex = -1;
    btn.addEventListener('click', () => openPicker?.sel === sel ? closePicker() : showList(sel, btn));
    btn.addEventListener('keydown', e => { if (['ArrowDown', 'ArrowUp'].includes(e.key)) { e.preventDefault(); showList(sel, btn); } });
}
function refreshPickers() {
    for (const id of PICKERS) {
        const sel = $(id), btn = $(`${id}-pick`);
        if (!btn) continue;
        const o = sel.options[sel.selectedIndex];
        btn.innerHTML = o ? optionHtml(o) : '';
        btn.title = o?.value || '';
    }
}
function showList(sel, btn) {
    closePicker();
    const ul = document.createElement('ul');
    ul.className = 'cpick-list'; ul.setAttribute('role', 'listbox'); ul.tabIndex = -1;
    ul.setAttribute('aria-label', btn.closest('label')?.firstChild?.textContent.trim() || 'Column');
    [...sel.options].forEach((o, i) => {
        const li = document.createElement('li');
        li.setAttribute('role', 'option'); li.id = `${sel.id}-opt-${i}`; li.dataset.i = i;
        li.setAttribute('aria-selected', String(i === sel.selectedIndex));
        li.innerHTML = optionHtml(o);
        ul.appendChild(li);
    });
    document.body.appendChild(ul);
    const r = btn.getBoundingClientRect(), below = innerHeight - r.bottom - 8;
    // wider than the button, so the sample values fit
    const w = Math.min(Math.max(r.width, 440), innerWidth - 16);
    ul.style.left = `${Math.max(8, Math.min(r.left, innerWidth - w - 8))}px`; ul.style.width = `${w}px`;
    if (below >= 200 || below >= r.top) { ul.style.top = `${r.bottom + 2}px`; ul.style.maxHeight = `${Math.min(320, below)}px`; }
    else { ul.style.bottom = `${innerHeight - r.top + 2}px`; ul.style.maxHeight = `${Math.min(320, r.top - 8)}px`; }
    openPicker = { sel, btn, ul, active: Math.max(0, sel.selectedIndex) };
    btn.setAttribute('aria-expanded', 'true');
    setActive(openPicker.active);
    ul.focus();
    ul.addEventListener('click', e => { const li = e.target.closest('li'); if (li) choose(+li.dataset.i); });
    ul.addEventListener('mousemove', e => { const li = e.target.closest('li'); if (li) setActive(+li.dataset.i, false); });
    ul.addEventListener('keydown', e => {
        const n = sel.options.length, a = openPicker.active;
        if (e.key === 'ArrowDown') setActive(Math.min(n - 1, a + 1));
        else if (e.key === 'ArrowUp') setActive(Math.max(0, a - 1));
        else if (e.key === 'Home') setActive(0);
        else if (e.key === 'End') setActive(n - 1);
        else if (e.key === 'Enter' || e.key === ' ') choose(a);
        else if (e.key === 'Escape' || e.key === 'Tab') { closePicker(); if (e.key === 'Escape') btn.focus(); return; }
        else if (e.key.length === 1) {               // type to jump to a column
            const k = e.key.toLowerCase(), opts = [...sel.options];
            const j = opts.findIndex((o, i) => i > a && o.value.toLowerCase().startsWith(k));
            const at = j >= 0 ? j : opts.findIndex(o => o.value.toLowerCase().startsWith(k));
            if (at >= 0) setActive(at);
            return;
        } else return;
        e.preventDefault();
    });
}
function setActive(i, scroll = true) {
    const { ul } = openPicker;
    ul.querySelector('.active')?.classList.remove('active');
    const li = ul.children[i];
    if (!li) return;
    li.classList.add('active'); ul.setAttribute('aria-activedescendant', li.id);
    openPicker.active = i;
    if (scroll) li.scrollIntoView({ block: 'nearest' });
}
function choose(i) {
    const { sel, btn } = openPicker;
    closePicker();
    btn.focus();
    if (sel.selectedIndex === i) return;
    sel.selectedIndex = i;
    sel.dispatchEvent(new Event('change', { bubbles: true }));
    refreshPickers();
}
function closePicker() {
    if (!openPicker) return;
    openPicker.ul.remove(); openPicker.btn.setAttribute('aria-expanded', 'false');
    openPicker = null;
}
document.addEventListener('pointerdown', e => { if (openPicker && !openPicker.ul.contains(e.target) && !openPicker.btn.contains(e.target)) closePicker(); });
document.querySelector('.side').addEventListener('scroll', closePicker);
addEventListener('resize', closePicker);
PICKERS.forEach(id => makePicker($(id)));

// What the matcher reads for a row: the same rule as match_blocks.py's describer()/from_columns().
function describe(row) {
    if (!row) return '';
    if (mode() === 'column') return String(row[$('col-text').value] ?? '');
    const st = String(row[$('col-street').value] ?? '').trim(), c2col = $('col-cross2').value;
    const cross = String(row[$('col-cross').value] ?? '').trim(), cross2 = c2col ? String(row[c2col] ?? '').trim() : '';
    if (!st) return cross;
    const crosses = (cross2 ? [cross, cross2] : cross.split(/\s*(?:&|\/|,|\band\b|\bto\b)\s*/i)).filter(c => c.trim());
    if (crosses.length >= 2) return `${st} between ${crosses[0]} and ${crosses[1]}`;
    return crosses.length ? `${st} & ${crosses[0]}` : st;
}

// ------------------------------------------------------------------ matching
$('go').addEventListener('click', async () => {
    // matching again starts over: say so when there are fixes (or one in progress) to lose
    const fixed = S.results.filter(r => r.fixed).length + (pickDirty() ? 1 : 0);
    if (fixed && await askChoice(`Match again and lose ${fixed} ${fixed === 1 ? 'fix' : 'fixes'}?`,
        'Matching again starts over from the text, and the rows you fixed go back to what Matcher finds.',
        [['keep', 'Keep my fixes', 'ghost'], ['again', 'Start over', 'primary']]) !== 'again') return;
    endPick();
    S.kind === 'polygons' ? matchPolygons() : matchRows();
});

async function matchRows() {
    const m = mode() === 'column' ? { column: $('col-text').value }
        : { street: $('col-street').value, cross: $('col-cross').value, cross2: $('col-cross2').value || null };
    if (m.street === '' || m.cross === '') return done('Pick both the street and cross street columns.', 5000);
    $('go').disabled = true;
    try {
        S.loadNote = null;
        if (!S.version) { toast('Starting Python (only the first time)…'); S.onStatus = (t, f) => toast(`Starting Python. ${t}`, f); }
        await engine;
        S.onStatus = null;
        S.results = []; S.selected = null;
        const n = S.rows.length, t0 = performance.now();
        // one row per trip to Python, so the message can say which row it's on and what it has found so far;
        // a row that takes a while gets a running count of seconds, and rows over a second are noted in the console
        let drawn = performance.now();
        const slow = [];
        for (let i = 0; i < n; i++) {
            const text = describe(S.rows[i]).replace(/\s+/g, ' ').trim(), short = text.length > 70 ? text.slice(0, 68) + '…' : text;
            const found = S.results.filter(r => r.out.cnn).length, split = S.results.filter(r => r.out.part > 1).length;
            const say = extra => toast(`Matching row ${fmt(i + 1)} of ${fmt(n)}: “${short || '(empty)'}”${extra}` +
                (S.results.length ? `\n${fmt(found)} ${found === 1 ? 'place' : 'places'} found so far${split ? `, ${fmt(split)} from rows naming several` : ''}.` : ''), i / n);
            say('');
            const t1 = performance.now();
            const tick = setInterval(() => say(` (${Math.round((performance.now() - t1) / 1000)} s, ${fmt(text.length)} characters)`), 1000);
            let outs;
            try { outs = await ask('rows', { rows: [S.rows[i]], mode: m, start: i + 1 }); } finally { clearInterval(tick); }
            const ms = performance.now() - t1;
            if (ms > 1000) slow.push([i + 1, Math.round(ms), text.length]);
            outs.forEach(list => list.forEach(out => S.results.push({ key: `r${i}-${out.part}`, src: i, out, fixed: false })));
            if (performance.now() - drawn > 1500) { showResults(false); drawn = performance.now(); }
        }
        if (slow.length) console.info('[matcher] slow rows (row, ms, characters):', slow);
        toast(`Drawing ${fmt(S.results.length)} ${S.results.length === 1 ? 'location' : 'locations'} on the map…`, 1);
        await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
        showResults(true);
        reveal($('card-results'));
        const c = counts();
        const secs = (performance.now() - t0) / 1000;
        // rows whose text held several places (Sunday Streets: five events) come back as several parts
        const split = new Set(S.results.filter(r => r.out.parts > 1).map(r => r.src)).size;
        const parts = S.results.filter(r => r.out.parts > 1).length;
        done(`Matched ${fmt(n)} rows in ${secs < 1 ? 'under a second' : `${secs.toFixed(1)} s`}${split ? `; ${fmt(split)} ${split === 1 ? 'row was' : 'rows were'} split into ${fmt(parts)} parts, so ${fmt(S.results.length)} locations` : ''}: ${fmt(c.high)} high, ${fmt(c.medium)} medium, ${fmt(c.low)} low, ${fmt(c.none)} no match.`, 8000);
    } catch (e) {
        done(`Matching stopped: ${e.message}`, 9000);
    } finally { $('go').disabled = false; }
}

async function matchPolygons() {
    $('go').disabled = true;
    try {
        S.loadNote = null;
        if (!S.version) { toast('Starting Python (only the first time)…'); S.onStatus = (t, f) => toast(`Starting Python. ${t}`, f); }
        await engine;
        S.onStatus = null;
        S.results = []; S.selected = null; S.filter = 'all';
        const live = S.polys.filter(p => !p.removed), todo = live.filter(p => !p.only), n = todo.length, step = 10;
        const intersections = document.querySelector('input[name=ix]:checked').value === 'yes';
        const nameField = $('col-name').value;
        for (const p of live.filter(p => p.only)) S.results.push(polygonOnly(p));
        for (let i = 0; i < n; i += step) {
            toast(`Matching polygon ${fmt(Math.min(i + step, n))} of ${fmt(n)}…`, i / n);
            const batch = todo.slice(i, i + step);
            const res = await ask('polygons', { features: batch.map(p => p.feature), nameField: nameField || '__none__', intersections });
            for (const r of res) {
                const p = batch[r.index];
                r.rows.forEach(x => { x.polygon_index = p.index; });
                S.results.push({ key: `p${p.index}`, index: p.index, name: polyName(p), feature: r.feature, rows: r.rows, fixed: false, only: false });
            }
            S.results.sort((a, b) => a.index - b.index);
            showResults(false);
        }
        S.results.sort((a, b) => a.index - b.index);
        if ($('want-parcels').checked) await listParcels(S.results.filter(r => !r.only));
        showResults(true);
        reveal($('card-results'));
        const kept = live.length - n;
        done(`Matched ${fmt(n)} ${n === 1 ? 'polygon' : 'polygons'}${kept ? `; ${fmt(kept)} kept as plain polygons` : ''}.`);
    } catch (e) {
        done(`Matching stopped: ${e.message}`, 9000);
    } finally { $('go').disabled = false; }
}

// ------------------------------------------------------------------ results: tally, chips, table, map
const POLY_STATE = { blocks: 'high', 'intersections only': 'medium', 'nearest only': 'low', 'nothing inside': 'none', 'polygon only': 'polygon' };
const label = r => r.only ? 'polygon only' : r.fixed ? 'fixed' : S.kind === 'polygons' ? polyState(r) : r.out.confidence;
// A person's verdict on a row they didn't fix: OK (it's right) or unsure (? : someone needs to confirm it).
const isLook = r => r.mark === 'unsure' || (r.mark !== 'ok' && ['medium', 'low', 'none'].includes(confOf(r)));
const confOf = r => r.only ? 'polygon' : r.fixed ? 'manual' : S.kind === 'polygons' ? POLY_STATE[polyState(r)] : r.out.confidence;
function polyState(r) {
    if (r.only) return 'polygon only';
    const p = r.feature.properties;
    if (p.block_cnns.length || p.partial_cnns.length) return 'blocks';
    if (p.intersection_cnns.length) return 'intersections only';
    return p.nearest_cnn ? 'nearest only' : 'nothing inside';
}
function counts() {
    const c = Object.fromEntries(CONF.map(k => [k, 0]));
    for (const r of S.results) c[confOf(r)]++;
    return c;
}
const TEXT_NAMES = { high: 'High', medium: 'Medium', low: 'Low', none: 'No match', manual: 'Fixed', polygon: 'Polygon only' };
const POLY_NAMES = { high: 'Blocks', medium: 'Intersections only', low: 'Nearest block only', none: 'Nothing inside', manual: 'Fixed', polygon: 'Polygon only' };
const shown = (k, c) => !['manual', 'polygon'].includes(k) || c[k] > 0;
let NAMES = TEXT_NAMES;

function showResults(final) {
    NAMES = S.kind === 'polygons' ? POLY_NAMES : TEXT_NAMES;
    $('card-results').hidden = false; $('pickbar').hidden = false;
    $('drawer').hidden = false;
    const c = counts(), total = S.results.length || 1;
    $('poly-back').hidden = S.kind !== 'polygons';
    $('tally').innerHTML = CONF.filter(k => shown(k, c)).map(k => `
        <div class="tally-row${S.kind === 'polygons' ? ' wide' : ''}" data-f="${k}"><span class="tally-label">${NAMES[k]}</span>
        <span class="tally-bar"><i style="width:${(c[k] / total * 100).toFixed(1)}%;background:${COLORS[k]}"></i></span>
        <span class="tally-n">${fmt(c[k])}</span></div>`).join('');
    $('tally').querySelectorAll('.tally-row').forEach(el => el.onclick = () => setFilter(el.dataset.f));
    const look = S.results.filter(isLook).length;
    const multi = S.kind === 'polygons' ? [] : S.results.filter(r => r.out.parts > 1);
    const split = new Set(multi.map(r => r.src)).size;
    const splitText = split ? `${fmt(split)} ${split === 1 ? 'row names' : 'rows name'} more than one place, so ${split === 1 ? 'it was' : 'they were'} split into ${fmt(multi.length)} locations (row ${multi[0].out.source_row} became ${multi[0].out.source_row}.1, ${multi[0].out.source_row}.2 …). ` : '';
    $('results-hint').textContent = S.kind === 'polygons'
        ? 'Click a polygon in the table, then Fix to add or remove blocks, or to keep it as a plain polygon.'
        : splitText + (look ? `${fmt(look)} ${look === 1 ? 'location needs' : 'locations need'} a look. They're at the top of the table; Fix lets you pick the right block on the map.`
            : 'Everything matched with high confidence.');
    drawChips(c);
    drawTable();
    drawMap(final);
    findSpelling();
    showLearn();
    $('save-gsheet').hidden = S.drive?.kind !== 'sheet' || S.kind !== 'rows';
    $('save-airtable').hidden = !S.airtable || S.kind !== 'rows';
    if (!places && S.kind === 'rows' && c.none) loadPlaces().then(() => drawTable());
}

function drawChips(c) {
    const marks = S.kind === 'polygons' ? [] : [['ok', 'OK', S.results.filter(r => r.mark === 'ok').length], ['unsure', 'Needs confirmation', S.results.filter(r => r.mark === 'unsure').length]].filter(x => x[2]);
    const list = [['all', 'All', S.results.length], ['look', 'Needs a look', S.results.filter(isLook).length], ...CONF.filter(k => shown(k, c)).map(k => [k, NAMES[k], c[k]]), ...marks];
    $('chips').innerHTML = list.map(([k, n, v]) => `<button type="button" class="chip${S.filter === k ? ' on' : ''}" data-f="${k}">${n}<b>${fmt(v)}</b></button>`).join('');
    $('chips').querySelectorAll('.chip').forEach(el => el.onclick = () => setFilter(el.dataset.f));
}
function setFilter(f) { S.filter = f; drawChips(counts()); drawTable(); }
try { S.showCols = localStorage.getItem('matcher.cols') !== 'off'; } catch { }
$('show-cols').checked = S.showCols;
$('show-cols').addEventListener('change', e => { S.showCols = e.target.checked; try { localStorage.setItem('matcher.cols', S.showCols ? 'on' : 'off'); } catch { } drawTable(); });
$('search').addEventListener('input', e => { S.query = e.target.value.trim().toLowerCase(); S.kind === 'polygons' && !S.results.length ? showPrep() : drawTable(); });
$('drawer-toggle').addEventListener('click', () => {
    const c = $('drawer').classList.toggle('collapsed');
    $('drawer-toggle').textContent = c ? 'Show table' : 'Hide table';
    $('drawer-toggle').setAttribute('aria-expanded', String(!c));
    setTimeout(() => map.resize(), 0);
});

// The divider between map and table: drag it (or arrow keys on it) to resize; the height is kept for next time.
(() => {
    const grip = $('drawer-grip'), drawer = $('drawer'), MIN = 120, MAP_MIN = 200;
    const clamp = h => Math.round(Math.max(MIN, Math.min(h, document.querySelector('.stage').clientHeight - MAP_MIN)));
    let frame = 0;
    const setH = (h, save) => {
        drawer.style.height = clamp(h) + 'px';
        cancelAnimationFrame(frame); frame = requestAnimationFrame(() => map?.resize());
        if (save) try { localStorage.setItem('matcher.tableH', String(clamp(h))); } catch { }
    };
    try { const h = +localStorage.getItem('matcher.tableH'); if (h > 0) drawer.style.height = h + 'px'; } catch { }
    grip.addEventListener('pointerdown', e => {
        if (e.button) return;
        e.preventDefault(); grip.setPointerCapture(e.pointerId);
        const y0 = e.clientY, h0 = drawer.getBoundingClientRect().height;
        grip.classList.add('dragging'); document.body.classList.add('resizing-table');
        const move = ev => setH(h0 + y0 - ev.clientY);
        const up = ev => {
            grip.removeEventListener('pointermove', move); grip.removeEventListener('pointerup', up); grip.removeEventListener('pointercancel', up);
            grip.classList.remove('dragging'); document.body.classList.remove('resizing-table');
            setH(h0 + y0 - ev.clientY, true);
        };
        grip.addEventListener('pointermove', move); grip.addEventListener('pointerup', up); grip.addEventListener('pointercancel', up);
    });
    grip.addEventListener('keydown', e => {
        const step = e.shiftKey ? 80 : 20, h = drawer.getBoundingClientRect().height;
        if (e.key === 'ArrowUp') { e.preventDefault(); setH(h + step, true); }
        else if (e.key === 'ArrowDown') { e.preventDefault(); setH(h - step, true); }
    });
    grip.addEventListener('dblclick', () => {
        drawer.style.height = ''; try { localStorage.removeItem('matcher.tableH'); } catch { }
        requestAnimationFrame(() => map?.resize());
    });
    addEventListener('resize', () => { if (drawer.style.height) drawer.style.height = clamp(parseFloat(drawer.style.height)) + 'px'; });
})();

const ORDER = { none: 0, low: 1, medium: 2, manual: 3, high: 4, polygon: 5 };
function visible() {
    const q = S.query;
    let list = S.results.filter(r => {
        const c = confOf(r);
        if (S.filter === 'look' && !isLook(r)) return false;
        if ((S.filter === 'ok' || S.filter === 'unsure') && r.mark !== S.filter) return false;
        if (CONF.includes(S.filter) && c !== S.filter) return false;
        if (!q) return true;
        const hay = S.kind === 'polygons' ? `${r.name} ${r.rows.map(x => x.street).join(' ')}` : `${describe(S.rows[r.src])} ${Object.values(r.out).join(' ')}`;
        return hay.toLowerCase().includes(q);
    });
    const rank = r => r.mark === 'unsure' ? -1 : r.mark === 'ok' ? 3.5 : ORDER[confOf(r)];
    if (S.kind === 'rows') list = list.slice().sort((a, b) => rank(a) - rank(b) || a.src - b.src || a.out.part - b.out.part);
    return list;
}

// The person's other columns, after Matcher's own, so there's more to go on when a match is unsure.
// The columns already shown as the description are left out. "Your columns" in the table bar hides them.
function extraCols() {
    if (!S.showCols) return [];
    if (S.kind === 'polygons') return S.headers.filter(h => h !== $('col-name').value);
    const used = mode() === 'column' ? [$('col-text').value] : [$('col-street').value, $('col-cross').value, $('col-cross2').value];
    return S.headers.filter(h => !used.includes(h));
}
// A long list of CNNs shows its first 8 and a count (all of them are in the exports and the tooltip).
const cnnShort = c => { const l = String(c || '').split(';').filter(Boolean); return l.length > 8 ? `${l.slice(0, 8).join(', ')} … +${l.length - 8} more` : l.join(', '); };

// A suggestion for a row with no match: a park, school, city land or landmark its text names.
function maybePlace(r) {
    const p = maybeOf(r);
    return p ? `<button type="button" class="btn small maybe" data-maybe="${r.key}">Maybe ${esc(p.label)} <span>${esc(p.kind === 'business' ? `business, ${p.extra}` : p.kind)}</span></button>` : '';
}
// What a row with no match might be: a city place its text names, else a business by name (the listings load the
// first time a row needs them, then the table redraws).
function maybeOf(r) {
    if (r.fixed || r.out.confidence !== 'none' || !places) return null;
    if (r.maybe !== undefined && (r.maybe || r.maybeBiz === !!biz)) return r.maybe;
    const text = describe(S.rows[r.src]);
    r.maybe = placesIn(text, 1)[0] || (biz ? bizIn(text) : null); r.maybeBiz = !!biz;
    if (!r.maybe && !biz) loadBiz().then(() => drawTable());
    return r.maybe;
}
// A business whose whole name is in the text: two words or more, not just generic ones ("Mission Street", "The Café"),
// the longest such name. Only for rows with no match, as a suggestion.
const BIZ_GENERIC = new Set('the a of and inc llc co corp company sf san francisco street st avenue ave blvd market cafe café deli store shop restaurant bar center group services'.split(' '));
function bizIn(text) {
    const t = ' ' + String(text || '').toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, ' ') + ' ';
    let best = null;
    for (const b of biz) {
        if (b.low.length < 9 || (best && b.low.length <= best.low.length) || !t.includes(b.low + ' ')) continue;
        const ws = b.low.trim().split(' ');
        if (ws.length < 2 || ws.filter(w => !BIZ_GENERIC.has(w)).length < 2) continue;
        best = b;
    }
    return best && { name: best.name, label: best.name, kind: 'business', geometry: { type: 'Point', coordinates: [best.x, best.y] }, extra: best.address, words: new Set(), seq: [], key: [] };
}

// The table's columns after the first three (Fix, confidence, row): Matcher's own ("m:…") and the file's ("x:<header>").
// Drag a column's header to move it; the order is kept per kind of file in localStorage and Reset columns forgets it.
function tableCols() {
    const roles = roleCols(), roleOf = new Map(Object.entries(roles).filter(([, h]) => h).map(([k, h]) => [h, k]));
    const ext = extraCols().map(h => ({ id: 'x:' + h, head: roleOf.has(h) ? roleLabel(roleOf.get(h), h) : h, tip: h, theirs: true,
        cell: r => { const v = S.kind === 'polygons' ? S.features[r.index]?.properties?.[h] : S.rows[r.src]?.[h];
            const t = v == null ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v);
            return `<td class="theirs" title="${esc(t)}">${esc(t.length > 80 ? t.slice(0, 79) + '…' : t)}</td>`; } }));
    let own;
    if (S.kind === 'polygons') {
        own = [['desc', 'Polygon', r => `<td class="desc">${esc(r.name || `Polygon ${r.index + 1}`)}</td>`],
            ['shape', 'Shape', r => `<td>${r.only ? 'not matched' : `${esc(r.feature.properties.cnn_shape)}, ${r.feature.properties.cnn_width_m} m`}</td>`],
            ['blocks', 'Blocks', r => `<td class="num">${r.feature.properties.block_cnns.length}</td>`],
            ['partial', 'Partly inside', r => `<td class="num">${r.feature.properties.partial_cnns.length}</td>`],
            ['ints', 'Intersections', r => `<td class="num">${r.feature.properties.intersection_cnns.length}</td>`],
            ['nearest', 'Nearest', r => `<td class="mono">${esc(r.feature.properties.nearest_cnn ?? '')}</td>`]];
    } else {
        const matched = mode() === 'column' ? $('col-text').value : '';
        const descHead = matched ? (roleOf.get(matched) ? roleLabel(roleOf.get(matched), matched) : matched) : 'Location';
        own = [['desc', descHead, r => `<td class="desc">${esc(describe(S.rows[r.src]))}</td>`, matched ? `${matched} (the column matched)` : 'The streets matched'],
            ['as', 'Matched as', r => `<td>${esc(matchedAs(r.out))}</td>`],
            ['notes', 'Notes', r => `<td class="notes">${esc(r.out.notes)}${maybePlace(r)}</td>`],
            ['cnn', 'CNN', r => { const l = r.out.cnn.split(';'); return `<td class="mono"${l.length > 8 ? ` title="${esc(l.join(', '))}"` : ''}>${esc(cnnShort(r.out.cnn))}</td>`; }],
            ['type', 'Type', r => `<td>${esc(r.out.type)}</td>`],
            ['ride', 'Long', r => `<td>${r.out.long ? `<span class="ride-tag" title="A long string of blocks rather than one place">${LONG_ICON[r.out.long] || ''} ${esc(r.out.long)}</span>` : ''}</td>`]];
    }
    if (S.kind !== 'polygons' && !roles.project && BLOCK_PARTY())
        own.unshift(['project', 'Project', r => `<td>${esc(partyName(r.src))}</td>`, 'Not in the table: “<street> Block Party”, from the first matched street']);
    const all = [...own.map(([id, head, cell, tip]) => ({ id: 'm:' + id, head, cell, tip })), ...ext];
    const byId = new Map(all.map(c => [c.id, c]));
    // default: Project, the location matched (Confirmed Location), Name, Org, the description, then what Matcher
    // found, then the rest
    const x = h => h && 'x:' + h;
    const def = S.kind === 'polygons' ? all.map(c => c.id)
        : [x(roles.project) || 'm:project', 'm:desc', x(roles.name), x(roles.org), x(roles.desc), 'm:as', 'm:notes', 'm:cnn', 'm:type', 'm:ride', ...all.map(c => c.id)];
    let saved = [];
    try { saved = JSON.parse(localStorage.getItem(colKey()) || '[]'); } catch { }
    const order = [...new Set([...saved, ...def])].filter(id => id && byId.has(id));
    return order.map(id => byId.get(id));
}
const colKey = () => `matcher.columns3.${S.kind === 'polygons' ? 'polygons' : 'rows'}`;
function matchedAs(o) {
    const lots = String(o.parcels || '').split(';').filter(Boolean);
    return [o.type === 'point' ? `point${o.street ? ` on ${o.street}` : ''}` : o.type === 'intersection' ? `${o.street} & ${o.from_street}` : o.street ? `${o.street}${o.from_street ? `, ${o.from_street} to ${o.to_street}` : ''}` : '',
        lots.length ? `${lots.length === 1 ? `parcel ${lots[0]}` : `${lots.length} parcels`}` : ''].filter(Boolean).join(' + ');
}

function drawTable() {
    const list = visible(), shown = list.slice(0, SHOW), cols = tableCols(), poly = S.kind === 'polygons';
    const tipOf = c => c.tip && c.tip !== c.head ? `${S.airtable && c.theirs ? 'In Airtable: ' : ''}${c.tip}${/[.?!]$/.test(c.tip) ? '' : '.'} ` : '';
    const head = `<tr><th></th><th class="statcell"></th><th>${poly ? '#' : 'Row'}</th>${cols.map(c => `<th draggable="true" data-col="${esc(c.id)}"${c.theirs ? ' class="theirs"' : ''} title="${esc(tipOf(c))}Drag to move this column">${esc(c.head)}</th>`).join('')}</tr>`;
    const body = shown.map(r => {
        const num = poly ? r.index + 1 : `${r.out.source_row}${r.out.parts > 1 ? `.${r.out.part}` : ''}${stackChip(r)}`;
        return `<tr data-k="${r.key}"${S.selected === r.key ? ' class="sel"' : ''}>
            <td class="fixcell"><button type="button" class="btn small" data-fix="${r.key}">Fix</button>${poly ? '' : `<span class="marks">${r.fixed ? ''
                : `<button type="button" class="mark ok" data-mark="ok" aria-pressed="${r.mark === 'ok'}" title="This is right: take it off Needs a look (saved as OK)">✓</button>`}<button type="button" class="mark unsure" data-mark="unsure" aria-pressed="${r.mark === 'unsure'}" title="Not sure: someone needs to confirm this (saved as Needs confirmation)">?</button></span>`}</td>
            <td class="statcell"><span class="conf ${confOf(r)}">${esc(label(r))}</span></td><td class="num">${num}</td>${cols.map(c => c.cell(r)).join('')}</tr>
            ${poly && S.selected === r.key && !r.only && !S.pick ? partsRows(r) : ''}`;
    }).join('');
    const span = 3 + cols.length;
    const more = list.length > SHOW ? `<tr class="more"><td colspan="${span}">Showing ${fmt(SHOW)} of ${fmt(list.length)}. Search or pick a filter to see the others.</td></tr>` : '';
    const none = !list.length ? `<tr class="more"><td colspan="${span}">${S.results.length ? 'No rows match this filter.' : 'Matching…'}</td></tr>` : '';
    $('table').innerHTML = `<thead>${head}</thead><tbody>${body}${more}${none}</tbody>`;
    let moved = false; try { moved = !!localStorage.getItem(colKey()); } catch { }
    $('cols-reset').hidden = !moved;
}

// Dragging a column header onto another puts it there (before it, or after it past the middle).
let dragCol = null;
$('table').addEventListener('dragstart', e => {
    const th = e.target.closest?.('th[data-col]');
    if (!th) return;
    dragCol = th.dataset.col; th.classList.add('dragging');
    e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragCol);
});
$('table').addEventListener('dragover', e => {
    const th = e.target.closest?.('th[data-col]');
    if (!dragCol || !th) return;
    e.preventDefault();
    const after = e.clientX > th.getBoundingClientRect().left + th.offsetWidth / 2;
    $('table').querySelectorAll('th.drop-before, th.drop-after').forEach(x => x.classList.remove('drop-before', 'drop-after'));
    if (th.dataset.col !== dragCol) th.classList.add(after ? 'drop-after' : 'drop-before');
});
$('table').addEventListener('drop', e => {
    const th = e.target.closest?.('th[data-col]');
    if (!dragCol || !th) return;
    e.preventDefault();
    moveCol(dragCol, th.dataset.col, e.clientX > th.getBoundingClientRect().left + th.offsetWidth / 2);
});
$('table').addEventListener('dragend', () => { dragCol = null; drawTable(); });
function moveCol(id, onto, after) {
    if (id === onto) return;
    const ids = tableCols().map(c => c.id).filter(x => x !== id);
    ids.splice(ids.indexOf(onto) + (after ? 1 : 0), 0, id);
    try { localStorage.setItem(colKey(), JSON.stringify(ids)); } catch { }
    drawTable();
}
$('cols-reset').addEventListener('click', () => { try { localStorage.removeItem(colKey()); } catch { } drawTable(); });

// "×3" by a row's number when other rows are at the same place; the tooltip lists them.
function stackChip(r) {
    const g = stackOf(r);
    if (g.length < 2) return '';
    const others = g.filter(x => x !== r).map(x => `${x.out.source_row}${x.out.parts > 1 ? `.${x.out.part}` : ''}`);
    return ` <span class="stackn" title="Same place as row${others.length > 1 ? 's' : ''} ${others.join(', ')}">×${g.length}</span>`;
}

// Hovering a row lights up its feature on the map.
function hoverRow(key) {
    if (!map?.getLayer('results-hover-line') || hoverRow.key === key) return;
    hoverRow.key = key;
    const k = ['==', ['get', 'key'], key || ''];
    map.setFilter('results-hover-line', ['all', ['any', ['==', ['geometry-type'], 'LineString'], ['==', ['geometry-type'], 'Polygon']], k]);
    map.setFilter('results-hover-pt', ['all', ['==', ['geometry-type'], 'Point'], k]);
    map.setFilter('results-hover-poly', k);
    if (map.getLayer('parcels-hl')) map.setFilter('parcels-hl', ['in', ['get', 'mapblklot'], ['literal', lotsOfKey(key)]]);
}
$('table').addEventListener('mouseover', e => hoverRow(e.target.closest('tr[data-k]')?.dataset.k || null));
$('table').addEventListener('mouseleave', () => hoverRow(null));

$('table').addEventListener('click', e => {
    const box = e.target.closest('[data-pick]');
    if (box) { e.stopPropagation(); return togglePrep(Number(box.dataset.pick)); }
    if (S.kind === 'polygons' && !S.results.length) {
        const tr = e.target.closest('tr[data-k]');
        if (tr) flyToPoly(Number(tr.dataset.k.slice(1)));
        return;
    }
    const del = e.target.closest('[data-del]');
    if (del) {
        const r = S.results.find(x => x.key === S.selected);
        if (del.dataset.del === 'ix') r.rows = r.rows.filter(x => x.type !== 'intersection');
        else r.rows.splice(Number(del.dataset.del), 1);
        S.hiPart = null;
        syncPolygon(r); showResults(false); highlightPart(null);
        return;
    }
    const part = e.target.closest('tr[data-part]');
    if (part) {
        const r = S.results.find(x => x.key === S.selected), i = Number(part.dataset.part);
        S.hiPart = S.hiPart === i ? null : i;
        drawTable(); highlightPart(S.hiPart == null ? null : r.rows[i]);
        return;
    }
    const mark = e.target.closest('[data-mark]');
    if (mark) {
        e.stopPropagation();
        const r = S.results.find(x => x.key === mark.closest('tr[data-k]').dataset.k);
        r.mark = r.mark === mark.dataset.mark ? undefined : mark.dataset.mark;
        showResults(false);
        return done(`Row ${r.out.source_row}${r.out.parts > 1 ? `.${r.out.part}` : ''} ${r.mark === 'ok' ? 'marked OK' : r.mark === 'unsure' ? 'marked as needing confirmation' : 'unmarked'}.`, 2500);
    }
    const maybe = e.target.closest('[data-maybe]');
    if (maybe) {
        e.stopPropagation();
        // open Fix on the place, zoomed to it, so a person can check it before using it
        const r = S.results.find(x => x.key === maybe.dataset.maybe), p = maybeOf(r);
        if (p) leavePick().then(go => { if (go) { startPick(r.key, { quiet: true }); setPickMode('place'); choosePlace(p); } });
        return;
    }
    const fix = e.target.closest('[data-fix]');
    if (fix) { e.stopPropagation(); if (S.pick?.key === fix.dataset.fix) return; return leavePick().then(go => go && startPick(fix.dataset.fix)); }
    const tr = e.target.closest('tr[data-k]');
    if (tr && S.pick && tr.dataset.k !== S.pick.key) leavePick().then(go => go && select(tr.dataset.k, { fly: true }));
    else if (tr && !S.pick) select(tr.dataset.k, { fly: true });
});

function geomOf(r) {
    if (S.kind === 'polygons') return r.feature.geometry;
    return parseWkt(r.out.wkt);
}

function drawMap(fit) {
    if (!map?.getSource('results')) return;
    const feats = [];
    for (const r of S.results) {
        const conf = confOf(r), sel = r.key === S.selected;
        if (S.kind === 'polygons') {
            for (const x of r.rows) {
                if (x.type !== 'block' && x.type !== 'intersection') continue;
                const g = parseWkt(x.wkt);
                const c = x.status === 'manual' ? COLORS.manual : x.status === 'partial' ? COLORS.medium : x.status === 'nearest' ? COLORS.low : COLORS.high;
                for (const p of parts(g)) feats.push({ type: 'Feature', geometry: p, properties: { key: r.key, color: c, sel, r: 0.45 } });
            }
        } else {
            // the row being fixed: its blocks are in the picked layer, so its old lines would only confuse
            if (r.key === S.pick?.key && ['block', 'intersection', 'parcel'].includes(r.out.type)) continue;
            for (const p of parts(parseWkt(r.out.wkt))) feats.push({ type: 'Feature', geometry: p, properties: { key: r.key, color: COLORS[conf], sel, r: 1, route: routeOf(r.out) } });
        }
    }
    map.getSource('results').setData({ type: 'FeatureCollection', features: feats });
    drawRowParcels();
    const badges = [];
    for (const g of stackGroups().values()) {
        const mid = g.length > 1 ? midOfWkt(g[0].out.wkt) : null;
        if (mid) badges.push({ type: 'Feature', geometry: { type: 'Point', coordinates: mid }, properties: { key: g[0].key, n: g.length } });
    }
    map.getSource('stacks')?.setData({ type: 'FeatureCollection', features: badges });
    if (S.kind === 'polygons') map.getSource('polys').setData(polyCollection());
    if (fit) {
        const b = new maplibregl.LngLatBounds();
        S.results.forEach(r => extend(b, geomOf(r)));
        if (!b.isEmpty()) map.fitBounds(b, { padding: 50, maxZoom: 16, duration: 600 });
    }
}

// Rows matched to exactly the same place (same blocks, corner or point), which draw on top of each other.
// Worked out once per draw (the table asks for every row) and dropped right after, so fixes show at once.
function stackGroups() {
    if (S.kind === 'polygons') return new Map();
    if (stackGroups.by) return stackGroups.by;
    const by = new Map();
    for (const r of S.results) if (r.out.wkt) { const g = by.get(r.out.wkt) || []; g.push(r); by.set(r.out.wkt, g); }
    stackGroups.by = by;
    queueMicrotask(() => { stackGroups.by = null; });
    return by;
}
const stackOf = r => (S.kind !== 'polygons' && r.out?.wkt && stackGroups().get(r.out.wkt)) || [r];

// The polygons on the map: the matched ones, or before Match, the ones loaded from the file.
function polyCollection() {
    const list = S.results.length ? S.results.map(r => ({ key: r.key, geometry: r.feature.geometry, only: !!r.only, sel: r.key === S.selected }))
        : S.polys.filter(p => !p.removed).map(p => ({ key: `p${p.index}`, geometry: p.feature.geometry, only: p.only, sel: S.prepSel.has(p.index) || S.selected === `p${p.index}` }));
    return { type: 'FeatureCollection', features: list.map(x => ({ type: 'Feature', geometry: x.geometry, properties: { key: x.key, sel: x.sel, only: x.only } })) };
}
function flyToPoly(i) {
    const p = S.polys.find(x => x.index === i);
    if (!p) return;
    S.selected = `p${i}`;
    map.getSource('polys').setData(polyCollection());
    const b = extend(new maplibregl.LngLatBounds(), p.feature.geometry);
    if (!b.isEmpty()) map.fitBounds(b, { padding: 80, maxZoom: 17, duration: 500 });
}

// A polygon kept as is: saved with its properties and no blocks, so it can still be joined by shape later.
function polygonOnly(p) {
    const props = p.feature.properties || {};
    return { key: `p${p.index}`, index: p.index, name: polyName(p), only: true, fixed: false,
        feature: { type: 'Feature', geometry: p.feature.geometry, properties: { ...props, cnn_shape: 'polygon only', cnn_width_m: null,
            block_cnns: [], partial_cnns: [], nearest_cnn: null, intersection_cnns: [] } },
        rows: [{ polygon_index: p.index, polygon_name: polyName(p), polygon_id: props['felt:id'] || props.id || '', shape: 'polygon only', width_m: '',
            type: '', cnn: '', street: '', from_street: '', to_street: '', layer: '', inside_pct: '', near_m: '', status: 'polygon only',
            note: 'kept as a polygon; not matched', wkt: '' }] };
}

// Show one block or intersection of a polygon in the highlight color, and bring it into view.
function highlightPart(x) {
    const g = x && parseWkt(x.wkt);
    map.getSource('picked').setData(g ? { type: 'FeatureCollection', features: [...parts(g)].map(p => ({ type: 'Feature', geometry: p, properties: {} })) } : empty());
    if (g) { const b = extend(new maplibregl.LngLatBounds(), g); if (!b.isEmpty() && !map.getBounds().contains(b.getCenter())) map.easeTo({ center: b.getCenter(), duration: 400 }); }
}

function select(key, { fly = false, scroll = false } = {}) {
    if (S.hiPart != null || key !== S.selected) { S.hiPart = null; highlightPart(null); }
    S.selected = S.selected === key && !fly ? null : key;
    drawTable(); drawMap(false);
    const r = S.results.find(x => x.key === key);
    showSelectedParcels(S.selected ? r : null);
    if (fly && r) {
        const b = extend(new maplibregl.LngLatBounds(), geomOf(r));
        if (!b.isEmpty()) map.fitBounds(b, { padding: 80, maxZoom: 17, duration: 500 });
    }
    if (scroll) $('table').querySelector(`tr[data-k="${key}"]`)?.scrollIntoView({ block: 'nearest' });
}

// ------------------------------------------------------------------ fixing: pick on the map
function startPick(key, { quiet = false } = {}) {
    const r = S.results.find(x => x.key === key);
    if (!r || !S.streets) return done('The street list is still loading; try again in a moment.', 4000);
    S.selected = key;
    if (S.kind === 'polygons') {
        const blocks = r.rows.filter(x => x.type === 'block').map(x => Number(x.cnn));
        const nodes = r.rows.filter(x => x.type === 'intersection').map(x => Number(x.cnn));
        S.pick = { key, cnns: new Set(blocks), nodes: new Set(nodes), lots: new Set(r.rows.filter(x => x.type === 'parcel').map(x => x.blklot)), mode: 'streets' };
        $('pick-title').textContent = `Fixing ${r.name || `polygon ${r.index + 1}`}`;
        $('pick-help').textContent = 'Click blocks, or zoom in and click intersections, to add them to this polygon or take them out.';
        $('pick-change').textContent = '';
        $('pick-use').textContent = 'Done';
        $('pick-none').textContent = r.only ? 'Keep as a polygon' : 'Just a polygon';
        $('pick-none').hidden = false;
    } else {
        const o = r.out, cnns = o.cnn ? o.cnn.split(';').map(Number) : [];
        S.pick = { key, cnns: new Set(o.type === 'block' ? cnns : []), nodes: new Set(o.type === 'intersection' ? cnns : []),
            lots: new Set(String(o.parcels || '').split(';').filter(Boolean)), mode: 'streets', point: null, place: null, route: routeOf(o) };
        $('pick-title').textContent = `Row ${o.source_row}: ${describe(S.rows[r.src]) || '(empty)'}`;
        $('pick-help').textContent = 'Click blocks to add them, or click one again to take it out. Zoom in to click intersections.';
        $('pick-change').textContent = '';
        $('pick-use').textContent = 'Use selection';
        $('pick-none').textContent = 'No match';
        $('pick-none').hidden = false;
    }
    document.querySelectorAll('#pick-mode [data-rows]').forEach(b => { b.hidden = S.kind === 'polygons'; });
    $('pick-route').hidden = S.kind === 'polygons'; syncRoute();
    S.pick.start = pickSig(S.pick);
    $('pickbar').hidden = false; $('pickbar').classList.add('active');
    document.querySelector('.side').classList.add('fixing');
    // bring the Fix card to the top of the left column; it stays there (sticky) while you fix
    requestAnimationFrame(() => $('pickbar').scrollIntoView({ block: 'start', behavior: 'smooth' }));
    setPickMode('streets');
    map.setLayoutProperty('streets-pick', 'visibility', 'visible');
    map.setLayoutProperty('nodes-pick', 'visibility', 'visible');
    map.setPaintProperty('results-line', 'line-opacity', ['case', ['get', 'sel'], 0.35, 0.25]);
    ['results-ride', 'results-parade', 'results-open'].forEach(id => map.getLayer(id) && map.setPaintProperty(id, 'line-opacity', 0.3));
    map.setPaintProperty('results-pt', 'circle-opacity', 0.35);
    drawPicked(); drawTable(); drawMap(false);
    const b = extend(new maplibregl.LngLatBounds(), geomOf(r));
    if (!b.isEmpty()) map.fitBounds(b, { padding: pickPad(), maxZoom: 17, duration: 500 });
    else if (!quiet) toast('Find the location on the map, then click it.', null, 4000);
}

function endPick() {
    S.pick = null;
    $('pickbar').classList.remove('active');
    document.querySelector('.side').classList.remove('fixing');
    if (map?.getLayer('streets-pick')) {
        map.setLayoutProperty('streets-pick', 'visibility', 'none');
        map.setLayoutProperty('nodes-pick', 'visibility', 'none');
        map.setPaintProperty('results-line', 'line-opacity', ['case', ['get', 'sel'], 1, 0.85]);
        ['results-ride', 'results-parade', 'results-open'].forEach(id => map.getLayer(id) && map.setPaintProperty(id, 'line-opacity', 1));
        map.setPaintProperty('results-pt', 'circle-opacity', 1);
        map.getSource('picked').setData(empty());
        setHover(null);
        if (map.getLayer('parcels-picked')) ['parcels-picked', 'parcels-picked-line'].forEach(id => map.setFilter(id, ['in', ['get', 'mapblklot'], ['literal', []]]));
        syncParcelLayers();
    }
}

function setHover(f) {
    if (hoverSeg) map.setFeatureState(hoverSeg, { hover: false });
    hoverSeg = f ? { source: f.source, id: f.id } : null;
    if (hoverSeg) map.setFeatureState(hoverSeg, { hover: true });
}
const pickAt = point => {
    const box = [[point.x - 6, point.y - 6], [point.x + 6, point.y + 6]];
    return map.queryRenderedFeatures(box, { layers: ['nodes-pick'] })[0] || map.queryRenderedFeatures(box, { layers: ['streets-pick'] })[0];
};
function pickHover(e) {
    if (S.pick?.mode === 'parcels') return parcelHover(e);
    if (S.pick?.mode === 'point') { map.getCanvas().style.cursor = 'crosshair'; return popup.remove(); }
    if (S.pick?.mode === 'place') return;
    const f = pickAt(e.point);
    setHover(f);
    map.getCanvas().style.cursor = f ? 'pointer' : '';
    if (!f) return popup.remove();
    const p = f.properties;
    popup.setLngLat(e.lngLat).setHTML(f.source === 'nodes'
        ? `<div class="pop-title">${esc(p.streets)}</div><div class="pop-sub">intersection ${p.cnn}</div>`
        : `<div class="pop-title">${esc(p.street)}</div><div class="pop-sub">${esc(p.f)} to ${esc(p.t)} · block ${p.cnn}</div>`).addTo(map);
}
// A click on an intersection that would replace two or more picked blocks asks first: an accidental click in
// the middle of a long ride shouldn't wipe it out. (A point or a place keeps the blocks; Use selection asks.)
async function keepBlocks(instead) {
    const n = S.pick?.cnns.size || 0;
    if (n < 2) return false;
    return await askChoice(`Use ${instead} instead of the ${n} blocks you picked?`,
        'A row is either blocks or one place, so this would take out the blocks you picked.',
        [['keep', 'Keep my blocks', 'primary'], ['replace', `Use ${instead}`, '']]) !== 'replace';
}
async function pickClick(e) {
    if (S.pick?.mode === 'parcels') { if (S.kind === 'polygons') S.pick.point = S.pick.place = null; return parcelClick(e); }
    if (S.pick?.mode === 'point') {
        const P = S.pick;
        P.place = null;                    // blocks stay: Use selection asks whether the point is another part
        P.point = [e.lngLat.lng, e.lngLat.lat];
        return drawPicked();
    }
    if (S.pick?.mode === 'place') return;
    const f = pickAt(e.point);
    if (!f) return;
    if (S.kind !== 'polygons' && f.source === 'nodes' && await keepBlocks('this intersection')) return;
    if (!S.pick) return;
    const P = S.pick, cnn = Number(f.properties.cnn);
    if (S.kind === 'polygons') {          // polygons: blocks and intersections toggle independently
        const set = f.source === 'nodes' ? P.nodes : P.cnns;
        set.has(cnn) ? set.delete(cnn) : set.add(cnn);
        return drawPicked();
    }
    // rows: a click adds a block or takes it out again, the same as parcels and polygons; a row is blocks or
    // intersections, so picking one kind drops the other
    if (f.source === 'nodes') {
        P.cnns.clear();
        P.nodes.has(cnn) ? P.nodes.delete(cnn) : P.nodes.add(cnn);
    } else {
        P.nodes.clear();
        P.cnns.has(cnn) ? P.cnns.delete(cnn) : P.cnns.add(cnn);
    }
    drawPicked();
}
function drawPicked() {
    const P = S.pick, feats = [];
    for (const c of P.cnns) { const s = S.streets.segs.get(c); if (s) feats.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: s.coords }, properties: {} }); }
    for (const c of P.nodes) { const n = S.streets.nodes.get(c); if (n) feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: n.xy }, properties: {} }); }
    if (P.point) feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: P.point }, properties: {} });
    if (P.place) feats.push({ type: 'Feature', geometry: P.place.geometry, properties: {} });
    map.getSource('picked').setData({ type: 'FeatureCollection', features: feats });
    if (map.getLayer('parcels-picked')) ['parcels-picked', 'parcels-picked-line'].forEach(id => map.setFilter(id, ['in', ['get', 'mapblklot'], ['literal', [...P.lots]]]));
    const n = P.cnns.size + P.nodes.size + P.lots.size + (P.point ? 1 : 0) + (P.place ? 1 : 0);
    $('pick-use').disabled = S.kind !== 'polygons' && !n;
    if (S.kind !== 'polygons') $('pick-change').textContent = n ? `Change to ${pickedText(P)}` : '';
}
// "CNN 22091000, Cayuga Ave and Mount Vernon Ave" / "CNN 9087000, Mission St from 1st St to Fremont St"
const nice = name => String(name || '').toLowerCase().replace(/\b0+(\d)/g, '$1').replace(/\b([a-z])/g, c => c.toUpperCase()).replace(/\b(\d+)(St|Nd|Rd|Th)\b/g, (m, d, x) => d + x.toLowerCase());
function pickedText(P) {
    const spot = placeText(P);
    const blocks = blocksText(P);
    return [blocks, spot].filter(Boolean).join(' + ');
}
function placeText(P) {
    if (P.point) { const s = nearestSeg(P.point); return `a point${s ? ` on ${nice(s.street)} near ${nice(s.f)}` : ''}`; }
    return P.place ? `${P.place.label} (${P.place.kind})` : '';
}
function blocksText(P) {
    const parts = [];
    for (const c of P.nodes) { const x = S.streets.nodes.get(c); parts.push(`CNN ${c}, ${x ? x.streets.map(nice).join(' and ') : 'intersection'}`); }
    for (const c of P.cnns) { const x = S.streets.segs.get(c); parts.push(`CNN ${c}, ${x ? `${nice(x.street)} from ${nice(x.f)} to ${nice(x.t)}` : 'block'}`); }
    const where = parts.length > 3 ? `${parts.length} blocks: ${parts.slice(0, 3).join('; ')}; …` : parts.join('; ');
    const lots = [...P.lots], lotText = !lots.length ? '' : lots.length > 3 ? `${lots.length} parcels` : lots.map(l => `parcel ${l}${S.lotInfo.get(l)?.address ? ` (${S.lotInfo.get(l).address})` : ''}`).join(', ');
    return [where, lotText].filter(Boolean).join(' + ');
}
$('pick-cancel').addEventListener('click', () => { endPick(); drawMap(false); });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && S.pick) { endPick(); drawMap(false); } });

$('pick-use').addEventListener('click', () => usePick());
// One place, or a long string of blocks: the long column is ride, parade or open street (Sunday Streets).
const LONG_ICON = { ride: '🚲', parade: '🚩', 'open street': '🎈' };
const routeOf = o => o.long || '';
function syncRoute() {
    document.querySelectorAll('#pick-route [data-route]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.route === (S.pick?.route || ''))));
}
document.querySelectorAll('#pick-route [data-route]').forEach(b => b.addEventListener('click', () => {
    if (!S.pick) return;
    S.pick.route = b.dataset.route; syncRoute(); drawPicked();
}));
const rowName = r => `${r.out.source_row}${r.out.parts > 1 ? `.${r.out.part}` : ''}`;
// Blocks, corners and parcels picked -> the row's fields (from match_blocks.py's manual()).
async function applyBlocks(r, P) {
    const fields = await ask('manual', { cnns: [...P.cnns], nodes: [...P.nodes], text: describe(S.rows[r.src]) });
    r.before ??= { cnn: r.out.cnn, confidence: r.out.confidence };
    r.out = { ...r.out, ...fields, matched_text: r.out.matched_text || fields.matched_text, ...lotFields(P.lots) };
    if (!fields.type && P.lots.size) Object.assign(r.out, { type: 'parcel', confidence: 'high', method: 'manual', notes: 'picked on the map' });
    r.fixed = true;
}
// Another part for the same source row, right after it (row 11 becomes 11.1 and 11.2); parts are renumbered.
function addPart(r) {
    let n = 2;
    while (S.results.some(x => x.key === `r${r.src}-${n}`)) n++;
    const nr = { key: `r${r.src}-${n}`, src: r.src, out: { ...r.out }, fixed: true, before: { cnn: '', confidence: 'none' } };
    S.results.splice(S.results.indexOf(r) + 1, 0, nr);
    const mine = S.results.filter(x => x.src === r.src);
    mine.forEach((x, i) => { x.out.part = i + 1; x.out.parts = mine.length; });
    return nr;
}
const setRoute = (r, route) => { r.out.long = route || ''; };
async function usePick() {
    const P = S.pick, r = S.results.find(x => x.key === P.key);
    if (S.kind === 'polygons') {
        applyPolygonFix(r, P);
        endPick(); showResults(false); done('Polygon updated.');
        return true;
    }
    const blocks = P.cnns.size + P.nodes.size + P.lots.size > 0, spot = P.point || P.place;
    const was = r.out.type === 'place' || r.out.type === 'point' ? (r.out.street || 'the place') : '';
    let how = 'one', added = null;
    // a row is blocks or one place: with both, ask, so nothing picked is dropped without saying so
    if (blocks && spot) {
        const name = P.place ? P.place.label : 'the point', next = `${r.out.source_row}.${(r.out.parts || 1) + 1}`;
        how = await askChoice(`Row ${rowName(r)} has ${blocksText(P).split(':')[0]} and ${name}`,
            `A row is either blocks or one place. Add ${name} as another part of this row (row ${next}), or keep only one of them.`,
            [['back', 'Keep fixing', 'ghost'], ['blocks', 'Only the blocks', ''], ['spot', `Only ${name}`, ''], ['add', `Add as row ${next}`, 'primary']]);
        if (how === 'back') return false;
    } else if (blocks && was) {
        const next = `${r.out.source_row}.${(r.out.parts || 1) + 1}`;
        how = await askChoice(`Replace ${was} on row ${rowName(r)}?`,
            `This row is ${was}. Use these blocks instead, or add them as another part of the row (row ${next}) and keep ${was} too.`,
            [['back', 'Keep fixing', 'ghost'], ['replace', `Replace ${was}`, ''], ['add2', `Add as row ${next}`, 'primary']]);
        if (how === 'back') return false;
    }
    try {
        if (how === 'add') { await applyBlocks(r, P); setRoute(r, P.route); added = addPart(r); usePlace(added, P.place || { point: P.point }); setRoute(added, ''); }
        else if (how === 'add2') { added = addPart(r); await applyBlocks(added, P); setRoute(added, P.route); }
        else if (spot && how !== 'blocks') { usePlace(r, P.place || { point: P.point }); setRoute(r, P.route); }
        else { await applyBlocks(r, P); setRoute(r, P.route); }
    } catch (e) { done(`Couldn't use that: ${e.message}`, 6000); return false; }
    delete r.mark;
    endPick();
    showResults(false);
    const kind = x => x.out.long ? ` (${x.out.long === 'open street' ? 'an open street' : `a ${x.out.long}`})` : '';
    done(added ? `Row ${rowName(r)} fixed${kind(r)}, and row ${rowName(added)} added.` : `Row ${rowName(r)} fixed${kind(r)}.`);
    return true;
}
// Clear: drop everything picked, to start the row over without No match.
$('pick-clear').addEventListener('click', () => {
    const P = S.pick;
    if (!P) return;
    P.cnns.clear(); P.nodes.clear(); P.lots.clear(); P.point = P.place = null;
    document.querySelectorAll('#place-list [data-place]').forEach(b => b.setAttribute('aria-pressed', 'false'));
    drawPicked();
    $('pick-change').textContent = 'Nothing picked. Click blocks, parcels, a point or a place.';
});

// ---- leaving a fix that wasn't used
// What's picked, to tell whether anything changed since Fix opened (a Maybe place counts as a change).
const pickSig = P => JSON.stringify([[...P.cnns].sort(), [...P.nodes].sort(), [...P.lots].sort(), P.place?.label || '', P.point || '', P.route || '']);
const pickDirty = () => !!S.pick && pickSig(S.pick) !== S.pick.start;
// Before another row is picked or Fix opens on another row: a fix with changes asks to be saved or dropped.
// Resolves true to go on, false to stay on this fix.
async function leavePick() {
    if (!S.pick) return true;
    if (!pickDirty()) { endPick(); return true; }
    const r = S.results.find(x => x.key === S.pick.key);
    const what = S.kind === 'polygons' ? (r.name || `polygon ${r.index + 1}`) : `row ${r.out.source_row}${r.out.parts > 1 ? `.${r.out.part}` : ''}`;
    const a = await askChoice(`Save the fix for ${what}?`, 'You changed what it matches but didn’t click Use selection.',
        [['keep', 'Keep fixing', 'ghost'], ['drop', 'Don’t save', ''], ['save', 'Save fix', 'primary']]);
    if (a === 'save') return usePick();
    if (a === 'drop') { endPick(); drawMap(false); return true; }
    return false;
}
// A small question with buttons: [[value, label, style]]; resolves the value clicked (Esc: the first).
function askChoice(title, text, buttons) {
    const d = $('ask-dlg');
    $('ask-title').textContent = title; $('ask-text').textContent = text;
    $('ask-buttons').innerHTML = buttons.map(([v, l, c]) => `<button class="btn ${c}" value="${v}">${esc(l)}</button>`).join('');
    return new Promise(res => {
        d.addEventListener('close', () => res(d.returnValue || buttons[0][0]), { once: true });
        d.returnValue = ''; d.showModal();
        d.querySelector('.btn.primary')?.focus();
    });
}
$('pick-none').addEventListener('click', () => {
    const r = S.results.find(x => x.key === S.pick.key);
    if (S.kind === 'polygons') {
        const p = S.polys.find(x => x.index === r.index);
        Object.assign(r, polygonOnly(p));
        p.only = true;
        endPick(); showResults(false);
        return done(`${r.name || `Polygon ${r.index + 1}`} kept as a plain polygon.`);
    }
    r.before ??= { cnn: r.out.cnn, confidence: r.out.confidence };
    Object.assign(r.out, { parcels: '', parcel_addresses: '', type: '', cnn: '', nearby_cnns: '', street: '', from_street: '', to_street: '', address_low: '', address_high: '',
        address_ranges: '', supervisor_district: '', nhood: '', wkt: '', confidence: 'none', method: 'manual', notes: 'marked as no match' });
    r.fixed = true;
    endPick(); showResults(false);
    done(`Row ${r.out.source_row} marked as no match.`);
});

// Polygons: blocks picked by hand are added with status "manual"; blocks taken out are dropped.
function applyPolygonFix(r, P) {
    const hadLots = r.only ? new Set() : new Set(r.rows.filter(x => x.type === 'parcel').map(x => x.blklot));
    if (r.only) {          // matching a polygon that was kept as is
        r.only = false; r.rows = [];
        Object.assign(r.feature.properties, { cnn_shape: 'manual', cnn_width_m: null });
        const p = S.polys.find(x => x.index === r.index); if (p) p.only = false;
    }
    const had = t => new Set(r.rows.filter(x => x.type === t).map(x => Number(x.cnn)));
    const beforeB = had('block'), beforeN = had('intersection');
    const base = { polygon_index: r.index, polygon_name: r.name, polygon_id: r.rows[0]?.polygon_id ?? (r.feature.properties.id || ''),
        shape: r.feature.properties.cnn_shape, width_m: r.feature.properties.cnn_width_m };
    r.rows = r.rows.filter(x => x.type === 'parcel' ? P.lots.has(x.blklot) : (x.type === 'block' ? P.cnns : P.nodes).has(Number(x.cnn)));
    for (const c of P.cnns) {
        if (beforeB.has(c)) continue;
        const s = S.streets.segs.get(c);
        r.rows.push({ ...base, type: 'block', cnn: c, street: s.street, from_street: s.f, to_street: s.t, layer: '', inside_pct: '', near_m: '',
            status: 'manual', note: 'picked on the map', wkt: `LINESTRING (${s.coords.map(([x, y]) => `${x.toFixed(6)} ${y.toFixed(6)}`).join(', ')})` });
    }
    for (const c of P.nodes) {
        if (beforeN.has(c)) continue;
        const n = S.streets.nodes.get(c);
        r.rows.push({ ...base, type: 'intersection', cnn: c, street: n.streets[0] || '', from_street: n.streets.slice(1).join(' & '), to_street: '', layer: '',
            inside_pct: '', near_m: '', status: 'manual', note: 'picked on the map', wkt: `POINT (${n.xy[0].toFixed(6)} ${n.xy[1].toFixed(6)})` });
    }
    for (const lot of P.lots) if (!hadLots.has(lot)) r.rows.push(parcelRow(r, lot, 'manual'));
    syncPolygon(r);
}

// After blocks or intersections change by hand: keep the rows in the script's order and the feature's lists in step.
function syncPolygon(r) {
    const rank = { block: 0, intersection: 1, parcel: 2 };
    r.rows.sort((a, b) => (rank[a.type] ?? 1) - (rank[b.type] ?? 1) || String(a.street).localeCompare(b.street) || a.cnn - b.cnn || String(a.blklot || '').localeCompare(b.blklot || ''));
    const p = r.feature.properties, blocks = r.rows.filter(x => x.type === 'block');
    p.block_cnns = blocks.filter(x => x.status === 'full' || x.status === 'manual').map(x => Number(x.cnn));
    p.partial_cnns = blocks.filter(x => x.status === 'partial').map(x => Number(x.cnn));
    p.nearest_cnn = blocks.find(x => x.status === 'nearest')?.cnn ?? null;
    p.intersection_cnns = r.rows.filter(x => x.type === 'intersection').map(x => Number(x.cnn));
    if (r.rows.some(x => x.type === 'parcel') || p.parcels) p.parcels = r.rows.filter(x => x.type === 'parcel').map(x => x.blklot);
    r.fixed = true;
}

// The selected polygon's blocks and intersections, listed under its row, each with Remove.
function partsRows(r) {
    const nb = r.rows.filter(x => x.type === 'block').length, ni = r.rows.filter(x => x.type === 'intersection').length;
    const np = r.rows.filter(x => x.type === 'parcel').length;
    const list = r.rows.map((x, i) => !x.type ? '' : x.type === 'parcel' ? `<tr data-part="${i}"${S.hiPart === i ? ' class="hi"' : ''}>
        <td>parcel</td><td>${esc(x.street)}</td><td>${esc(landuseName(x.landuse))}${x.homes ? `, ${x.homes} ${x.homes === 1 ? 'home' : 'homes'}` : ''}</td>
        <td class="mono">${esc(x.blklot)}</td><td>${esc(x.status)}</td>
        <td class="x"><button type="button" class="btn small" data-del="${i}">Remove</button></td></tr>` : `<tr data-part="${i}"${S.hiPart === i ? ' class="hi"' : ''}>
        <td>${x.type}</td><td>${esc(x.street)}</td><td>${esc(x.type === 'block' ? `${x.from_street} to ${x.to_street}` : x.from_street)}</td>
        <td class="mono">${x.cnn}</td><td>${esc(x.status)}${x.inside_pct !== '' && x.inside_pct != null && x.type === 'block' ? `, ${x.inside_pct}% inside` : ''}</td>
        <td class="x"><button type="button" class="btn small" data-del="${i}">Remove</button></td></tr>`).join('');
    return `<tr class="detail"><td colspan="9"><div class="parts-head">${fmt(nb)} ${nb === 1 ? 'block' : 'blocks'}, ${fmt(ni)} ${ni === 1 ? 'intersection' : 'intersections'}${np ? `, ${fmt(np)} ${np === 1 ? 'parcel' : 'parcels'}` : ''}
        ${ni ? `<button type="button" class="btn small" data-del="ix">Remove all intersections</button>` : ''}</div>
        ${r.rows.some(x => x.type) ? `<table class="parts"><tbody>${list}</tbody></table>` : ''}</td></tr>`;
}

// ------------------------------------------------------------------ saving
function download(name, blob) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
// The same rows match_blocks.py / match_polygons.py would write, in the input's order, with fixes applied
// (and spelling fixed in the person's own columns, if they asked for that).
function outputRows() {
    if (S.kind === 'polygons') {
        const rows = S.results.flatMap(r => r.rows);
        return { fields: rows.some(x => x.type === 'parcel') ? [...POLY_FIELDS, ...PARCEL_FIELDS] : POLY_FIELDS, rows };
    }
    const extra = S.results.some(r => r.out.parcels) ? ['parcels', 'parcel_addresses'] : [];
    const fields = [...S.headers, ...[...OUT_FIELDS, ...extra].filter(f => !S.headers.includes(f))];
    const rows = S.results.slice().sort((a, b) => a.src - b.src || a.out.part - b.out.part).map(r => ({ ...spelled(r.src), ...r.out }));
    return { fields, rows };
}

// ------------------------------------------------------------------ spelling
// When the matcher read a misspelled street ('read "mision" as "mission"'), offer to fix the spelling in
// the person's own column too: "Mision between 1st and Fremont" becomes "Mission between 1st and Fremont".
const SUFFIX_WORDS = new Set(['ST', 'AVE', 'BLVD', 'TER', 'CT', 'WAY', 'PL', 'DR', 'ALY', 'LN', 'RD', 'CIR', 'PLZ', 'HWY', 'ROW', 'WALK', 'LOOP']);
const SUFFIX_TYPED = /^(st|str|street|ave?|avenue|blvd|boulevard|ter|terrace|ct|court|way|wy|pl|place|dr|drive|aly|alley|ln|lane|rd|road|cir|circle|plz|plaza|hwy|highway|row|walk|loop)\.?$/i;
const baseOf = name => { const w = String(name).split(' '); return w.length > 1 && SUFFIX_WORDS.has(w[w.length - 1]) ? w.slice(0, -1).join(' ') : name; };
const flat = k => String(k).toLowerCase().replace(/\b0+(\d)/g, '$1').replace(/[^a-z0-9]/g, '');
const spellRe = wrong => new RegExp(`(?<![A-Za-z0-9])${wrong.match(/[a-z0-9]+/gi).map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join("[\\s.'’-]*")}(?![A-Za-z0-9])`, 'i');
function findSpelling() {
    S.spell = [];
    if (S.kind !== 'rows') return;
    const cols = mode() === 'column' ? [$('col-text').value] : [$('col-street').value, $('col-cross').value, $('col-cross2').value].filter(Boolean);
    const seen = new Set();
    for (const r of S.results) {
        if (r.fixed) continue;
        const o = r.out;
        for (const m of String(o.notes || '').matchAll(/read (?:cross street )?"([^"]+)" as "([^"]+)"/g)) {
            const [, wrong, key] = m;
            if (!/[a-z]/i.test(wrong)) continue;
            const name = [o.street, o.from_street, o.to_street].find(n => n && (flat(baseOf(n)) === flat(key) || flat(n) === flat(key)));
            if (!name) continue;
            const to = nice(SUFFIX_TYPED.test(wrong.trim().split(/\s+/).pop()) ? name : baseOf(name));
            const re = spellRe(wrong);
            for (const c of cols) {
                const cell = String(S.rows[r.src][c] ?? ''), hit = cell.match(re);
                if (!hit || hit[0].toLowerCase() === to.toLowerCase() || seen.has(`${r.src}|${c}|${hit[0]}`)) continue;
                seen.add(`${r.src}|${c}|${hit[0]}`);
                S.spell.push({ src: r.src, col: c, from: hit[0], to, re });
            }
        }
    }
    const n = new Set(S.spell.map(x => x.src)).size;
    $('spell').hidden = !n;
    if (!n) return;
    $('spell-text').textContent = `Also fix the spelling in your ${S.spell.length > 1 && new Set(S.spell.map(x => x.col)).size > 1 ? 'columns' : `“${S.spell[0].col}” column`} (${fmt(n)} row${n === 1 ? '' : 's'}) when saving`;
    const pairs = {};
    for (const x of S.spell) { const k = `${x.from} → ${x.to}`; pairs[k] = (pairs[k] || 0) + 1; }
    $('spell-list').innerHTML = Object.entries(pairs).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<li>${esc(k)}${v > 1 ? ` <span>× ${v}</span>` : ''}</li>`).join('');
}
// A row with its spelling fixed, if the person asked for it.
function spelled(src) {
    const row = S.rows[src];
    if (!$('spell-on').checked || !S.spell?.length) return row;
    let out = row;
    for (const x of S.spell) if (x.src === src) { if (out === row) out = { ...row }; out[x.col] = String(out[x.col]).replace(x.re, x.to); }
    return out;
}
const spellChanges = () => $('spell-on').checked ? S.spell : [];
const suffix = () => S.kind === 'polygons' ? '_cnns' : '_matched';

$('save-csv').addEventListener('click', () => {
    const { fields, rows } = outputRows();
    download(`${S.name}${suffix()}.csv`, new Blob(['﻿' + Papa.unparse({ fields, data: rows.map(r => fields.map(f => r[f] ?? '')) })], { type: 'text/csv' }));
});
function resultsGeoJSON() {
    if (S.kind === 'polygons') return { type: 'FeatureCollection', features: S.results.map(r => r.feature) };
    const { rows } = outputRows();
    return { type: 'FeatureCollection', features: rows.map(r => { const { wkt, ...props } = r; return { type: 'Feature', geometry: parseWkt(wkt), properties: props }; }) };
}
$('save-geojson').addEventListener('click', () => {
    download(`${S.name}${suffix()}.geojson`, new Blob([JSON.stringify(resultsGeoJSON())], { type: 'application/geo+json' }));
});

// ------------------------------------------------------------------ parcels
// SF Planning's parcels (2023 land use and zoning), the same pmtiles file Block Party uses, read two ways:
// drawn on the map from zoom 15 (Parcels button; picking parcels while fixing a row or polygon), and
// decoded tile by tile to list the lots inside polygons. A lot counts as inside when its middle is.
const PARCELS_URL = BASE + 'data/Land_Use_with_Active_Parcel_Information.pmtiles';
const PARCEL_FIELDS = ['blklot', 'landuse', 'homes'];
const LANDUSE_NAMES = { RESIDENT: 'Residential', MIXRES: 'Mixed, with homes', MIXED: 'Mixed use', RETAIL: 'Retail and entertainment',
    'RETAIL/ENT': 'Retail and entertainment', MIPS: 'Offices', CIE: 'Cultural, institutional, education', PDR: 'Industrial (PDR)',
    MED: 'Medical', VISITOR: 'Hotels', OPENSPACE: 'Open space', VACANT: 'Vacant', ROW: 'Right of way', MISSING: 'Unknown' };
const landuseName = k => LANDUSE_NAMES[String(k || '').toUpperCase()] || (k ? nice(k) : '');
S.lotInfo = new Map();          // mapblklot -> {address, landuse, homes}
function lotOf(p) {
    const st = nice([p.street, p.st_type].filter(Boolean).join(' ')), a = +p.from_st || 0, b = +p.to_st || 0;
    const address = !p.street ? '' : !a ? st : b && b !== a ? `${a}–${b} ${st}` : `${a} ${st}`;
    const info = { address, landuse: p.landuse || '', homes: +p.resunits || 0 };
    if (p.mapblklot) S.lotInfo.set(String(p.mapblklot), info);
    return info;
}
const lotFields = lots => !lots.size ? { parcels: '', parcel_addresses: '' } : {
    parcels: [...lots].join(';'), parcel_addresses: [...lots].map(l => S.lotInfo.get(l)?.address || '').join('; ') };
function parcelRow(r, lot, status) {
    const first = r.rows[0] || {}, info = S.lotInfo.get(lot) || {};
    return { polygon_index: r.index, polygon_name: first.polygon_name ?? r.name ?? '', polygon_id: first.polygon_id ?? '', shape: first.shape ?? r.feature.properties.cnn_shape ?? '',
        width_m: first.width_m ?? '', type: 'parcel', cnn: '', street: info.address || '', from_street: '', to_street: '', layer: '', inside_pct: '', near_m: '',
        status, note: status === 'manual' ? 'picked on the map' : '', wkt: '', blklot: lot, landuse: info.landuse || '', homes: info.homes || '' };
}

function addParcelLayers(before) {
    if (!window.pmtiles) return;
    maplibregl.addProtocol('pmtiles', new pmtiles.Protocol().tile);
    map.addSource('parcels', { type: 'vector', url: 'pmtiles://' + PARCELS_URL,
        attribution: 'Parcels and land use 2023: <a href="https://data.sf.gov/d/h5vv-2u24">SF Planning / DataSF</a>' });
    const L = { source: 'parcels', 'source-layer': 'parcels', minzoom: 15, layout: { visibility: 'none' } };
    map.addLayer({ ...L, id: 'parcels-fill', type: 'fill', paint: { 'fill-color': '#7a4bd1', 'fill-opacity': 0.01 } }, before);     // for clicking
    map.addLayer({ ...L, id: 'parcels-hover', type: 'fill', layout: {}, filter: ['==', ['get', 'mapblklot'], ''], paint: { 'fill-color': '#7a4bd1', 'fill-opacity': 0.18 } }, before);
    map.addLayer({ ...L, id: 'parcels-line', type: 'line', paint: { 'line-color': '#8A8478', 'line-opacity': 0.6, 'line-width': ['interpolate', ['linear'], ['zoom'], 15, 0.4, 18, 1.2] } }, before);
    const none = ['in', ['get', 'mapblklot'], ['literal', []]];
    map.addLayer({ ...L, id: 'parcels-sel', type: 'fill', layout: {}, filter: none, paint: { 'fill-color': '#2f5fd0', 'fill-opacity': 0.25 } }, before);
    // every row's parcels, in its color, outlined (white under it on Satellite), and a yellow edge on hover
    map.addLayer({ ...L, id: 'parcels-rows', type: 'fill', layout: {}, filter: none, paint: { 'fill-color': '#7a4bd1', 'fill-opacity': 0.35 } }, before);
    map.addLayer({ ...L, id: 'parcels-rows-case', type: 'line', layout: { visibility: S.sat ? 'visible' : 'none' }, filter: none, paint: { 'line-color': '#ffffff', 'line-width': 5 } }, before);
    map.addLayer({ ...L, id: 'parcels-rows-line', type: 'line', layout: {}, filter: none, paint: { 'line-color': '#7a4bd1', 'line-width': 2.2 } }, before);
    map.addLayer({ ...L, id: 'parcels-hl', type: 'line', layout: {}, filter: none, paint: { 'line-color': '#facc15', 'line-width': 6 } }, before);
    map.addLayer({ ...L, id: 'parcels-picked', type: 'fill', layout: {}, filter: none, paint: { 'fill-color': '#7a4bd1', 'fill-opacity': 0.35 } }, before);
    map.addLayer({ ...L, id: 'parcels-picked-line', type: 'line', layout: {}, filter: none, paint: { 'line-color': '#7a4bd1', 'line-width': 2 } }, before);
    let on = false;
    try { on = localStorage.getItem('matcher.parcels') === 'on'; } catch { }
    showParcels(on);
}
function showParcels(on) {
    S.parcelsOn = on;
    $('parcels-toggle')?.setAttribute('aria-pressed', String(on));
    try { localStorage.setItem('matcher.parcels', on ? 'on' : 'off'); } catch { }
    syncParcelLayers();
    if (on && map.getZoom() < 15) toast('Parcels show from zoom 15. Zoom in to see the lot lines.', null, 4000);
}
function syncParcelLayers() {
    if (!map?.getLayer('parcels-line')) return;
    const vis = S.parcelsOn || S.pick?.mode === 'parcels' ? 'visible' : 'none';
    map.setLayoutProperty('parcels-line', 'visibility', vis);
    map.setLayoutProperty('parcels-fill', 'visibility', S.pick?.mode === 'parcels' ? 'visible' : 'none');
    if (S.pick?.mode !== 'parcels') map.setFilter('parcels-hover', ['==', ['get', 'mapblklot'], '']);
}
// Every row's parcels on the map, in the row's color; lot -> row key for hovering and clicking them.
function drawRowParcels() {
    S.lotRow = new Map();
    if (!map?.getLayer('parcels-rows') || S.kind === 'polygons') return;
    const color = new Map();
    for (const r of S.results) {
        if (r.key === S.pick?.key) continue;
        for (const l of String(r.out.parcels || '').split(';').filter(Boolean)) { S.lotRow.set(l, r.key); color.set(l, COLORS[confOf(r)]); }
    }
    const lots = [...color.keys()], f = ['in', ['get', 'mapblklot'], ['literal', lots]];
    const paint = lots.length ? ['match', ['get', 'mapblklot'], ...lots.flatMap(l => [l, color.get(l)]), '#7a4bd1'] : '#7a4bd1';
    ['parcels-rows', 'parcels-rows-case', 'parcels-rows-line'].forEach(id => map.setFilter(id, f));
    map.setPaintProperty('parcels-rows', 'fill-color', paint);
    map.setPaintProperty('parcels-rows-line', 'line-color', paint);
}
const lotsOfKey = key => { const r = key && S.results.find(x => x.key === key); return r?.out ? String(r.out.parcels || '').split(';').filter(Boolean) : []; };
// the selected result's parcels, tinted
function showSelectedParcels(r) {
    if (!map?.getLayer('parcels-sel')) return;
    const lots = !r ? [] : S.kind === 'polygons' ? r.rows.filter(x => x.type === 'parcel').map(x => x.blklot) : String(r.out.parcels || '').split(';').filter(Boolean);
    map.setFilter('parcels-sel', ['in', ['get', 'mapblklot'], ['literal', lots]]);
}

function setPickMode(m) {
    if (!S.pick) return;
    if (m === 'parcels' && !map.getLayer('parcels-fill')) return done("Parcels couldn't load here.", 4000);
    S.pick.mode = m;
    document.querySelectorAll('#pick-mode button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pm === m)));
    const streets = m === 'streets' || m === 'point' ? 'visible' : 'none';
    $('pick-place').hidden = m !== 'place';
    map.getCanvas().style.cursor = m === 'point' ? 'crosshair' : '';
    if (m === 'place') {
        const r = S.results.find(x => x.key === S.pick.key), q = describe(S.rows[r.src]);
        showPlaceSearch(''); $('place-q').value = '';
        loadPlaces().then(() => { if (S.pick?.mode === 'place') { const hits = placesIn(q, 8); showPlaceSearch(''); $('place-list')._list = hits;
            // a place already picked (a Maybe business, say) leads the list
            if (S.pick.place && !hits.some(h => h.label === S.pick.place.label && h.kind === S.pick.place.kind)) hits.unshift(S.pick.place);
            $('place-list').innerHTML = hits.length ? hits.map((p, i) => `<li><button type="button" data-place="${i}" aria-pressed="${S.pick.place?.label === p.label && S.pick.place?.kind === p.kind}">${esc(p.label)} <span>${esc(p.kind === 'business' ? `business, ${p.extra}` : p.kind)}</span></button></li>`).join('')
                : '<li class="none">Nothing in this row names a place. Type to search.</li>'; } });
        setTimeout(() => $('place-q').focus(), 0);
    }
    map.setLayoutProperty('streets-pick', 'visibility', streets);
    map.setLayoutProperty('nodes-pick', 'visibility', streets);
    syncParcelLayers();
    setHover(null); popup.remove();
    if (m === 'parcels' && map.getZoom() < 15.5) map.easeTo({ zoom: 16.5, duration: 500 });
    $('pick-help').textContent = m === 'parcels' ? 'Click parcels to add them, or click one again to take it out.'
        : m === 'point' ? 'Click the map where it is.'
        : m === 'place' ? 'Pick a park, school, city land or landmark.'
        : S.kind === 'polygons' ? 'Click blocks, or zoom in and click intersections, to add them to this polygon or take them out.'
        : 'Click blocks to add them, or click one again to take it out. Zoom in to click intersections.';
}
$('pick-mode').addEventListener('click', e => { const b = e.target.closest('[data-pm]'); if (b) setPickMode(b.dataset.pm); });
function parcelAt(point) {
    return map.queryRenderedFeatures([[point.x - 2, point.y - 2], [point.x + 2, point.y + 2]], { layers: ['parcels-fill'] })[0];
}
function parcelHover(e) {
    const f = parcelAt(e.point);
    map.setFilter('parcels-hover', ['==', ['get', 'mapblklot'], f?.properties.mapblklot ?? '']);
    map.getCanvas().style.cursor = f ? 'pointer' : '';
    if (!f) return popup.remove();
    const info = lotOf(f.properties);
    popup.setLngLat(e.lngLat).setHTML(`<div class="pop-title">${esc(info.address || `Lot ${f.properties.mapblklot}`)}</div>
        <div class="pop-sub">parcel ${esc(f.properties.mapblklot)}${info.landuse ? ` · ${esc(landuseName(info.landuse))}` : ''}${info.homes ? ` · ${info.homes} ${info.homes === 1 ? 'home' : 'homes'}` : ''}</div>`).addTo(map);
}
function parcelClick(e) {
    const f = parcelAt(e.point);
    if (!f?.properties.mapblklot) return;
    lotOf(f.properties);
    const lot = String(f.properties.mapblklot), P = S.pick;
    P.lots.has(lot) ? P.lots.delete(lot) : P.lots.add(lot);
    drawPicked();
}

// Reading the tiles directly, to list the lots inside polygons
const ParcelTiles = (() => {
    const Z = 15;
    let pm = null;
    const cache = new Map();
    const tx = lon => (lon + 180) / 360 * 2 ** Z;
    const ty = lat => (1 - Math.log(Math.tan(lat * Math.PI / 180) + 1 / Math.cos(lat * Math.PI / 180)) / Math.PI) / 2 * 2 ** Z;
    const lon = x => x / 2 ** Z * 360 - 180;
    const lat = y => Math.atan(Math.sinh(Math.PI * (1 - 2 * y / 2 ** Z))) * 180 / Math.PI;
    function tile(x, y) {
        const k = `${x}/${y}`;
        if (!cache.has(k)) cache.set(k, pm.getZxy(Z, x, y).then(r => !r ? [] : decodeMVT(new Uint8Array(r.data), 'parcels').map(f => ({
            p: f.props, ring: (f.rings[0] || []).map(([px, py]) => [lon(x + px / f.extent), lat(y + py / f.extent)]) })))
            .catch(err => { cache.delete(k); throw err; }));
        return cache.get(k);
    }
    const range = b => ({ x0: Math.floor(tx(b[0])), x1: Math.floor(tx(b[2])), y0: Math.floor(ty(b[3])), y1: Math.floor(ty(b[1])) });
    return {
        tilesFor(b) { const r = range(b); return (r.x1 - r.x0 + 1) * (r.y1 - r.y0 + 1); },
        async inBox(b) {
            pm ||= new pmtiles.PMTiles(PARCELS_URL);
            const r = range(b), jobs = [];
            for (let x = r.x0; x <= r.x1; x++) for (let y = r.y0; y <= r.y1; y++) jobs.push(tile(x, y));
            return (await Promise.all(jobs)).flat();
        },
    };
})();
function bboxOf(g) {
    const b = [Infinity, Infinity, -Infinity, -Infinity];
    const walk = c => typeof c[0] === 'number' ? (b[0] = Math.min(b[0], c[0]), b[1] = Math.min(b[1], c[1]), b[2] = Math.max(b[2], c[0]), b[3] = Math.max(b[3], c[1])) : c.forEach(walk);
    walk(g.coordinates);
    return b;
}
function inRing(x, y, ring) {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
        const [xi, yi] = ring[i], [xj, yj] = ring[j];
        if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
}
const inPolygon = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [])
    .some(poly => inRing(x, y, poly[0]) && !poly.slice(1).some(h => inRing(x, y, h)));
const middleOf = ring => { const pts = ring.length > 1 ? ring.slice(0, -1) : ring; return [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length]; };
async function listParcels(results) {
    if (!window.pmtiles) return done("Parcels couldn't load here, so they weren't listed.", 6000);
    const work = results.filter(r => /Polygon$/.test(r.feature.geometry?.type || ''));
    const tiles = work.reduce((n, r) => n + ParcelTiles.tilesFor(bboxOf(r.feature.geometry)), 0);
    let i = 0;
    for (const r of work) {
        toast(`Finding parcels: polygon ${fmt(++i)} of ${fmt(work.length)}${tiles > 20 ? ` (${fmt(tiles)} map tiles to read)` : ''}…`, i / work.length);
        const g = r.feature.geometry, seen = new Set();
        r.rows = r.rows.filter(x => x.type !== 'parcel');
        for (const f of await ParcelTiles.inBox(bboxOf(g))) {
            const lot = f.p.mapblklot;
            if (!lot || seen.has(lot) || !f.ring.length) continue;
            const [x, y] = middleOf(f.ring);
            if (!inPolygon(x, y, g)) continue;
            seen.add(lot); lotOf(f.p);
            r.rows.push(parcelRow(r, String(lot), 'inside'));
        }
        r.feature.properties.parcels = [...seen].map(String);
    }
}

// A small Mapbox Vector Tile reader (the same one as Block Party's): one layer's features, their
// properties and rings in tile units.
function decodeMVT(buf, wantLayer) {
    let pos = 0;
    const varint = () => { let r = 0, s = 0, b; do { b = buf[pos++]; r += (b & 0x7f) * 2 ** s; s += 7; } while (b & 0x80); return r; };
    const str = n => { const v = new TextDecoder().decode(buf.subarray(pos, pos + n)); pos += n; return v; };
    const out = [];
    while (pos < buf.length) {
        const tag = varint(), field = tag >> 3, wt = tag & 7;
        if (field !== 3 || wt !== 2) { skip(wt); continue; }
        const len = varint(), end = pos + len;
        let name = '', extent = 4096; const keys = [], vals = [], feats = [];
        while (pos < end) {
            const t2 = varint(), f2 = t2 >> 3, w2 = t2 & 7;
            if (f2 === 1 && w2 === 2) name = str(varint());
            else if (f2 === 3 && w2 === 2) keys.push(str(varint()));
            else if (f2 === 5 && w2 === 0) extent = varint();
            else if ((f2 === 2 || f2 === 4) && w2 === 2) {
                const l = varint(), e = pos + l;
                if (f2 === 4) {
                    let v = null;
                    while (pos < e) {
                        const t3 = varint(), f3 = t3 >> 3;
                        if (f3 === 1) v = str(varint());
                        else if (f3 === 2) { v = new DataView(buf.buffer, buf.byteOffset + pos, 4).getFloat32(0, true); pos += 4; }
                        else if (f3 === 3) { v = new DataView(buf.buffer, buf.byteOffset + pos, 8).getFloat64(0, true); pos += 8; }
                        else if (f3 === 7) v = !!varint();
                        else if (f3 === 6) { const n = varint(); v = n % 2 ? -(n + 1) / 2 : n / 2; }
                        else v = varint();
                    }
                    vals.push(v);
                } else feats.push(buf.subarray(pos, e));
                pos = e;
            } else skip(w2);
        }
        pos = end;
        if (name !== wantLayer) continue;
        for (const fb of feats) out.push(feature(fb, keys, vals, extent));
    }
    return out;
    function skip(wt) { if (wt === 0) varint(); else if (wt === 1) pos += 8; else if (wt === 2) pos += varint(); else if (wt === 5) pos += 4; }
    function feature(fb, keys, vals, extent) {
        const save = [buf, pos]; buf = fb; pos = 0;
        const props = {}, rings = []; let geom = null;
        const packed = () => { const l = varint(), e = pos + l, a = []; while (pos < e) a.push(varint()); return a; };
        while (pos < buf.length) {
            const t = varint(), f = t >> 3, w = t & 7;
            if (f === 2 && w === 2) { const tags = packed(); for (let i = 0; i < tags.length; i += 2) props[keys[tags[i]]] = vals[tags[i + 1]]; }
            else if (f === 4 && w === 2) geom = packed();
            else skip(w);
        }
        let x = 0, y = 0, ring = null;
        for (let i = 0; geom && i < geom.length;) {
            const cmd = geom[i] & 7, n = geom[i++] >> 3;
            if (cmd === 7) { if (ring) { ring.push(ring[0]); rings.push(ring); } ring = null; continue; }
            for (let k = 0; k < n; k++) {
                const dx = geom[i++], dy = geom[i++];
                x += dx & 1 ? -(dx + 1) / 2 : dx / 2; y += dy & 1 ? -(dy + 1) / 2 : dy / 2;
                if (cmd === 1) { if (ring) rings.push(ring); ring = [[x, y]]; } else ring.push([x, y]);
            }
        }
        if (ring && ring.length > 1) rings.push(ring);
        [buf, pos] = save;
        return { props, rings, extent };
    }
}

// ------------------------------------------------------------------ learning from fixes
// The rows fixed on the map, as test cases for the matcher: what it read, and what the person picked.
// scripts/test_matcher.py runs every file in tests/corrections/ and says which the matcher gets right.
// Only the description and CNNs go in, never the person's other columns, because the files are public.
const SHARE_URL = 'https://github.com/burritojustice/sf-blocks/new/main/tests/corrections';
const CORR_FIELDS = ['text', 'part', 'expected_type', 'expected_cnn', 'matcher_cnn', 'matcher_confidence', 'source', 'fixed_on', 'note'];
const today = () => new Date().toISOString().slice(0, 10);
function corrections() {
    return S.kind !== 'rows' ? [] : S.results.filter(r => r.fixed && r.before).sort((a, b) => a.src - b.src || a.out.part - b.out.part).map(r => ({
        // a point or a place isn't a street, so for the street matcher the right answer is no match
        text: describe(S.rows[r.src]), part: r.out.part || 1, ...(r.out.type === 'point' || r.out.type === 'place'
            ? { expected_type: '', expected_cnn: '', note: r.out.type === 'place' ? `a place, not a street: ${r.out.street}` : 'a point picked on the map, not a street' }
            : { expected_type: r.out.type, expected_cnn: r.out.cnn, note: '' }),
        matcher_cnn: r.before.cnn, matcher_confidence: r.before.confidence, source: S.name, fixed_on: today() }));
}
const corrCsv = () => Papa.unparse({ fields: CORR_FIELDS, data: corrections().map(c => CORR_FIELDS.map(f => c[f] ?? '')) });
const corrName = () => `${today()}-${S.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40) || 'fixes'}.csv`;
function showLearn() {
    const n = corrections().length;
    $('learn').hidden = !n;
    if (n) $('learn-text').textContent = `You fixed ${fmt(n)} ${n === 1 ? 'row' : 'rows'}. Each fix can teach the matcher:`;
}
$('save-fixes').addEventListener('click', () => download(corrName(), new Blob([corrCsv()], { type: 'text/csv' })));
$('share-fixes').addEventListener('click', () => {
    const csvText = corrCsv(), url = `${SHARE_URL}?filename=${encodeURIComponent(corrName())}&value=${encodeURIComponent(csvText)}`;
    if (url.length > 7500) {          // too long for a link: save the file to upload instead
        download(corrName(), new Blob([csvText], { type: 'text/csv' }));
        window.open(`https://github.com/burritojustice/sf-blocks/upload/main/tests/corrections`, '_blank');
        return done(`Saved ${corrName()}; drop it on the GitHub page that opened.`, 9000);
    }
    window.open(url, '_blank');
    done('GitHub opened with your fixes as a new file. Click "Commit changes…" to propose it.', 7000);
});

// ------------------------------------------------------------------ save to Google Sheet
// The default writes a new tab: the person's columns and Matcher's, one row per location, the same rows
// as Save CSV. The other choice adds Matcher's columns to the right of the original tab, one row per row
// (several locations joined with ";"). Before that, Matcher reads the tab again and stops if its rows
// don't line up with what was loaded, so results can't land on the wrong rows.
const gsTab = () => S.drive?.tabOf?.[S.sheet?.name] || null;
const quoteTab = t => `'${t.replace(/'/g, "''")}'`;
const colLetter = n => { let s = ''; for (n++; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; };
const GS_COLS = [['cnn', 'Matcher: CNN'], ['type', 'Matcher: type'], ['street', 'Matcher: street'], ['from_street', 'Matcher: from'],
    ['to_street', 'Matcher: to'], ['confidence', 'Matcher: confidence'], ['notes', 'Matcher: notes']];
$('save-gsheet').addEventListener('click', () => {
    const t = gsTab();
    if (!t) return done("Couldn't tell which tab of the Sheet this came from. Load it again with Open from Google Drive.", 7000);
    $('gs-tabname').textContent = `“${(t.title + ' matched').slice(0, 100)}”`;
    $('gs-src').textContent = t.title;
    $('gs-msg').textContent = ''; $('gs-go').textContent = 'Save'; delete $('gs-go').dataset.replace;
    $('gsheet-panel').hidden = false;
    showGsWarn();
    reveal($('gsheet-panel'));
});
const showGsWarn = () => { $('gs-warn').hidden = document.querySelector('input[name=gs]:checked').value !== 'cols'; };
document.querySelectorAll('input[name=gs]').forEach(i => i.addEventListener('change', () => { showGsWarn(); $('gs-go').textContent = 'Save'; delete $('gs-go').dataset.replace; $('gs-msg').textContent = ''; }));
$('gs-cancel').addEventListener('click', () => { $('gsheet-panel').hidden = true; });
$('gs-go').addEventListener('click', async () => {
    const how = document.querySelector('input[name=gs]:checked').value, t = gsTab(), id = S.drive.id;
    const btn = $('gs-go');
    btn.disabled = true;
    try {
        await GoogleDrive.signIn();                    // first, while the click still counts, in case Google asks again
        if (how === 'tab') await saveNewTab(id, t, btn);
        else await saveColumns(id, t);
    } catch (e) {
        $('gs-msg').textContent = `Couldn't save: ${e.message}.`;
        done(`Couldn't save to the Google Sheet: ${e.message}.`, 9000);
    } finally { btn.disabled = false; }
});
async function writeRows(id, tab, values, startRow = 1, startCol = 0) {
    const CH = 2000;
    for (let i = 0; i < values.length; i += CH) {
        toast(`Saving to Google Sheets…`, Math.min(1, i / values.length));
        await GoogleDrive.putValues(id, `${quoteTab(tab)}!${colLetter(startCol)}${startRow + i}`, values.slice(i, i + CH));
    }
}
async function saveNewTab(id, t, btn) {
    const { fields, rows } = outputRows();
    const values = [fields, ...rows.map(r => fields.map(f => String(r[f] ?? '')))];
    let title = (t.title + ' matched').slice(0, 100);
    const tabs = await GoogleDrive.sheetTabs(id);
    const have = tabs.find(x => x.title === title);
    if (have && btn.dataset.replace !== title) {
        btn.dataset.replace = title; btn.textContent = `Replace “${title}”`;
        $('gs-msg').innerHTML = `This Sheet already has a tab called “${esc(title)}”. Replace it, or <button type="button" class="linkish" id="gs-new">save as a new tab</button>.`;
        $('gs-new').onclick = () => { btn.dataset.replace = 'new'; btn.click(); };
        return;
    }
    let sheetId;
    if (have && btn.dataset.replace === title) {
        sheetId = have.sheetId;
        await GoogleDrive.clearValues(id, quoteTab(title));
        await GoogleDrive.resizeTab(id, sheetId, Math.max(values.length, have.rows || 0), Math.max(fields.length, have.cols || 0));
    } else {
        if (have) { let k = 2; while (tabs.some(x => x.title === `${title} ${k}`)) k++; title = `${title} ${k}`.slice(0, 100); }
        sheetId = await GoogleDrive.addTab(id, title, values.length + 10, fields.length);
    }
    await writeRows(id, title, values);
    finishSave(id, sheetId, have && btn.dataset.replace === title ? `Replaced the tab “${title}” with ${fmt(rows.length)} rows.` : `Saved ${fmt(rows.length)} rows to the new tab “${title}”.`);
}
async function saveColumns(id, t) {
    // read the tab again and check its rows still line up with the rows Matcher loaded
    toast('Checking the Sheet before changing it…');
    const now = await GoogleDrive.getValues(id, quoteTab(t.title));
    const top = S.sheet.headerRow, head = (now[top] || []).map(h => String(h).trim());
    const used = mode() === 'column' ? [$('col-text').value] : [$('col-street').value, $('col-cross').value, $('col-cross2').value].filter(Boolean);
    const at = used.map(c => S.headers.indexOf(c));
    const body = now.slice(top + 1).filter(r => r.some(c => String(c).trim()));
    const problem = at.some(i => i < 0 || (head[i] || `column ${i + 1}`) !== S.headers[i]) ? 'its header row has changed'
        : body.length !== S.rows.length ? `it has ${fmt(body.length)} rows now and Matcher loaded ${fmt(S.rows.length)}`
        : (() => { const i = S.rows.findIndex((r, k) => at.some(j => String(body[k][j] ?? '') !== String(r[S.headers[j]] ?? ''))); return i >= 0 ? `row ${i + 1} is different from what Matcher loaded` : ''; })();
    if (problem) {
        $('gs-msg').textContent = `Nothing was changed: ${problem}. Load the Sheet again and match it, or save to a new tab.`;
        return done(`Didn't change the Sheet: ${problem}.`, 9000);
    }
    // one row per row: several locations from one row are joined with ";"
    const per = new Map();
    for (const r of S.results) { const a = per.get(r.src) || []; a.push(r.out); per.set(r.src, a); }
    const join = (outs, f) => [...new Set(outs.map(o => String(o[f] ?? '')).filter(Boolean))].join('; ');
    // reuse Matcher's columns from an earlier save; otherwise start after the last column used
    let start = head.indexOf(GS_COLS[0][1]);
    if (start < 0) start = Math.max(head.length, ...now.map(r => r.length));
    const spell = spellChanges(), fixCols = [...new Set(spell.map(x => x.col))];
    // the data rows as they sit in the tab (blank rows in between are kept as they are)
    const lines = [];
    let k = 0;
    for (let i = top + 1; i < now.length && k < S.rows.length; i++) {
        if (!now[i].some(c => String(c).trim())) continue;
        lines.push({ line: i + 1, src: k++ });
    }
    const values = [];
    const firstLine = top + 2, lastLine = lines.length ? lines[lines.length - 1].line : firstLine - 1;
    for (let line = firstLine; line <= lastLine; line++) values.push(GS_COLS.map(() => ''));
    for (const { line, src } of lines) { const outs = per.get(src) || []; values[line - firstLine] = GS_COLS.map(([f]) => join(outs, f)); }
    await GoogleDrive.resizeTab(id, t.sheetId, Math.max(lastLine, now.length, 1000), Math.max(start + GS_COLS.length, head.length));
    await writeRows(id, t.title, [GS_COLS.map(c => c[1])], top + 1, start);
    await writeRows(id, t.title, values, firstLine, start);
    // spelling, cell by cell, in the person's own columns
    for (const c of fixCols) {
        const j = S.headers.indexOf(c);
        const colVals = lines.map(({ src }) => [String(spelled(src)[c] ?? '')]);
        if (lines.length) {
            // write the whole column back only from its first to last data line, keeping blank lines blank
            const vals = [];
            for (let line = firstLine; line <= lastLine; line++) vals.push([String(now[line - 1]?.[j] ?? '')]);
            lines.forEach(({ line }, n) => { vals[line - firstLine] = colVals[n]; });
            await writeRows(id, t.title, vals, firstLine, j);
        }
    }
    // the Sheet now has the fixed spellings, so the rows Matcher holds do too (and a later save still lines up)
    if (spell.length) { for (const x of spell) S.rows[x.src] = spelled(x.src); findSpelling(); drawTable(); }
    finishSave(id, t.sheetId, `Added Matcher's columns to “${t.title}”${spell.length ? `, and fixed ${fmt(spell.length)} spelling${spell.length === 1 ? '' : 's'}` : ''}.`);
}
function finishSave(id, sheetId, msg) {
    const url = `https://docs.google.com/spreadsheets/d/${encodeURIComponent(id)}/edit#gid=${sheetId}`;
    $('gs-msg').innerHTML = `${esc(msg)} <a href="${url}" target="_blank" rel="noopener">Open it in Google Sheets</a>`;
    $('gs-go').textContent = 'Save'; delete $('gs-go').dataset.replace;
    done(msg, 6000);
}

// ------------------------------------------------------------------ points and city places
// While fixing a row, Point drops a point anywhere, and Place searches parks, schools, city-owned land and
// landmarks from sf-blocks. Rows with no match get a "Maybe" suggestion when a place's name is in their
// text. Nothing changes a row until someone picks it, so Matcher's own results still match the command line.
const PLACE_WORDS = new Set(['park', 'parks', 'playground', 'square', 'plaza', 'garden', 'gardens', 'center', 'centre', 'recreation', 'rec',
    'school', 'elementary', 'middle', 'high', 'academy', 'the', 'of', 'and', 'at', 'mini', 'open', 'space', 'library', 'branch', 'station',
    'st', 'ave', 'street', 'avenue', 'lot', 'property', 'site', 'club', 'field', 'fields', 'court', 'courts', 'pool', 'clubhouse',
    'community', 'building', 'sf', 'san', 'francisco', 'a', 'in', 'on', 'for', 'to', 'k', 'ii', 'iii', 'blvd', 'way', 'dr', 'hall']);
const words = t => String(t || '').toLowerCase().replace(/['’]/g, '').split(/[^a-z0-9]+/).filter(Boolean).map(w => w.length > 3 ? w.replace(/s$/, '') : w);
const KINDS = { park: 'city park', school: 'school (city land)', library: 'library', landmark: 'landmark', schools: 'school', lands: 'city land' };
let places = null, placesLoading = null, placeIndex = null;
// Business listings (sf-blocks data/search/businesses.json, about 100,000) are only for the search box, loaded the first time
// someone types there, and leave out the owners that aren't a place to go (contractors at client sites, ATMs, landlords …).
let biz = null, bizLoading = null;
function loadBiz() {
    return bizLoading ??= (async () => {
        await loadPlaces();
        const d = await (await fetch(BASE + 'data/search/businesses.json')).json(), ix = placeIndex;
        const F = Object.fromEntries(d.fields.map((k, i) => [k, i]));
        biz = d.rows.filter(r => !r[F.kind] && r[F.name]).map(r => ({ name: r[F.name], low: ' ' + r[F.name].toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, ' '),
            address: r[F.address] || '', x: ix.x0 + r[F.x] / ix.scale, y: ix.y0 + r[F.y] / ix.scale }));
        if (S.pick?.mode === 'place' && $('place-q').value) showPlaceSearch($('place-q').value);
    })().catch(e => { console.warn('[businesses]', e); biz = []; });
}
function searchBiz(q, limit = 6) {
    if (!biz) return [];
    const qw = words(q).filter(w => w.length > 1);
    if (!qw.length || qw.join('').length < 3) return [];
    const out = [];
    for (const b of biz) if (qw.every(w => b.low.includes(' ' + w))) { out.push(b); if (out.length > 400) break; }
    return out.sort((a, b) => a.name.length - b.name.length).slice(0, limit).map(b => ({ name: b.name, label: b.name, kind: 'business',
        geometry: { type: 'Point', coordinates: [b.x, b.y] }, extra: b.address, words: new Set(), seq: [], key: [] }));
}
function loadPlaces() {
    return placesLoading ??= (async () => {
        const get = async path => { try { return await (await fetch(BASE + path)).json(); } catch { return null; } };
        const [lands, schools, marks, ix, aliases] = await Promise.all([get('data/layers/lands.geojson'), get('data/layers/schools.geojson'),
            get('data/search/landmarks.json'), get('data/search/index.json'), get('data/aliases.json')]);
        placeIndex = ix;
        const out = [];
        const add = (name, kind, geometry, extra = '') => {
            const w = words(name), key = w.filter(x => !PLACE_WORDS.has(x));
            if (name && geometry && key.length) out.push({ name, label: nice(name), kind, geometry, extra, words: new Set(w), seq: w, key });
        };
        const landKind = f => KINDS[f.properties.cat] || `${KINDS.lands}, ${f.properties.dept || ''}`.replace(/, $/, '');
        for (const f of lands?.features || []) add(f.properties.name, landKind(f), f.geometry, f.properties.addr || '');
        // other names for city land, from sf-blocks' data/aliases.json ("Sunset Dunes" is still "GREAT HIGHWAY" in the city's file)
        for (const [alias, name] of Object.entries(aliases?.lands || {}))
            for (const f of lands?.features || []) if (f.properties.name === name) add(alias, landKind(f), f.geometry, `listed as ${nice(name)}`);
        for (const f of schools?.features || []) add(f.properties.name, KINDS.schools, f.geometry);
        if (marks && ix) {
            const F = Object.fromEntries(marks.fields.map((k, i) => [k, i]));
            for (const r of marks.rows) add(r[F.name], KINDS.landmark, { type: 'Point', coordinates: [ix.x0 + r[F.x] / ix.scale, ix.y0 + r[F.y] / ix.scale] }, r[F.address] || '');
        }
        places = out;
        return out;
    })();
}
// Places named in a description: every word of the name that isn't generic is in the text ("McLaren"), or
// part of the name appears word for word with a place word in it ("Dolores Park" for Mission Dolores Park).
const PLACE_KIND_WORDS = new Set(['park', 'playground', 'square', 'plaza', 'garden', 'school', 'library', 'center', 'centre', 'field', 'pool', 'clubhouse', 'recreation']);
function placesIn(text, limit = 3) {
    if (!places) return [];
    const tw = words(text), t = new Set(tw), out = [];
    for (const p of places) {
        if (!p.key.some(w => t.has(w))) continue;
        let run = [];                                  // the longest stretch of the name found word for word in the text
        for (let i = 0; i < tw.length; i++) for (let j = 0; j < p.seq.length; j++) {
            let k = 0;
            while (i + k < tw.length && j + k < p.seq.length && tw[i + k] === p.seq[j + k]) k++;
            if (k > run.length) run = p.seq.slice(j, j + k);
        }
        const all = p.key.every(w => t.has(w)) && (p.key.length > 1 || p.key[0].length > 3);
        const phrase = run.length >= 2 && run.some(w => p.key.includes(w)) && run.some(w => PLACE_KIND_WORDS.has(w));
        if (all || phrase) out.push({ p, score: (all ? p.key.length * 3 : 0) + run.length * 2 + (p.kind === KINDS.park ? 1 : 0) - p.seq.length * 0.1 });
    }
    return out.sort((a, b) => b.score - a.score).slice(0, limit).map(x => x.p);
}
// Places whose names start with each word typed, for the search box.
function searchPlaces(q, limit = 8) {
    if (!places) return [];
    const qw = words(q);
    if (!qw.length) return [];
    const rank = p => p.kind === KINDS.park ? 0 : p.kind === KINDS.landmark || p.kind === KINDS.schools ? 2 : 1;   // parks, then city land, then the rest
    return places.filter(p => qw.every(w => [...p.words].some(x => x.startsWith(w))))
        .sort((a, b) => rank(a) - rank(b) || a.name.length - b.name.length).slice(0, limit);
}
// The nearest street block to a point (for a point or place: its street, district and neighborhood).
function nearestSeg(xy) {
    if (!S.streets) return null;
    const kx = Math.cos(xy[1] * Math.PI / 180);
    let best = null, bd = Infinity;
    for (const [cnn, s] of S.streets.segs) {
        const c = s.coords;
        for (let i = 1; i < c.length; i++) {
            const ax = (c[i - 1][0] - xy[0]) * kx, ay = c[i - 1][1] - xy[1], bx = (c[i][0] - xy[0]) * kx, by = c[i][1] - xy[1];
            const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
            const u = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0;
            const d = (ax + u * dx) ** 2 + (ay + u * dy) ** 2;
            if (d < bd) { bd = d; best = { cnn, ...s }; }
        }
    }
    return best;
}
// A row fixed to a point or a place.
function usePlace(r, place) {
    const g = place.point ? { type: 'Point', coordinates: place.point } : place.geometry;
    const mid = midOfWkt(toWkt(g)), s = mid ? nearestSeg(mid) : null;
    r.before ??= { cnn: r.out.cnn, confidence: r.out.confidence };
    Object.assign(r.out, { parcels: '', parcel_addresses: '', type: place.point ? 'point' : 'place', cnn: '', nearby_cnns: s ? String(s.cnn) : '',
        street: place.point ? (s ? s.street : '') : place.name, from_street: '', to_street: '', address_low: '', address_high: '', address_ranges: '',
        supervisor_district: '', nhood: '', wkt: toWkt(g), confidence: 'high', method: 'manual',
        notes: place.point ? `point picked on the map${s ? `, on ${nice(s.street)} near ${nice(s.f)} (block ${s.cnn})` : ''}`
            : `${place.kind}: ${place.label}${place.extra ? `, ${nice(place.extra)}` : ''}` });
    r.fixed = true;
}
function showPlaceSearch(q, typed = false) {
    $('place-q').value = q;
    const found = q ? searchPlaces(q) : [];
    // what the search box finds, then businesses by that name when someone typed it
    const list = [...(found.length ? found : placesIn(q, 8)), ...(typed && q ? searchBiz(q) : [])];
    $('place-list').innerHTML = list.length ? list.map((p, i) => `<li><button type="button" data-place="${i}">${esc(p.label)} <span>${esc(p.kind === 'business' ? `business, ${p.extra}` : p.kind)}</span></button></li>`).join('')
        : `<li class="none">${!places ? 'Loading places…' : typed && !biz ? 'Loading business listings…' : 'No parks, schools, city land, landmarks or businesses by that name.'}</li>`;
    $('place-list')._list = list;
}
$('place-q').addEventListener('input', () => { loadBiz(); showPlaceSearch($('place-q').value, true); });
// Room for the Fix panel on the left of the map when zooming to what's being fixed.
function pickPad() {
    const bar = $('pickbar'), m = map.getContainer().getBoundingClientRect();
    const left = bar && !bar.hidden ? Math.max(0, bar.getBoundingClientRect().right - m.left) : 0;
    return { top: 50, bottom: 50, left: left + 40, right: 60 };
}
// Picking a place only selects it and zooms to it; Use selection applies it.
function choosePlace(p) {
    Object.assign(S.pick, { place: p, point: null });        // blocks stay: Use selection asks whether the place is another part
    drawPicked();
    $('place-list').querySelectorAll('[data-place]').forEach(b => b.setAttribute('aria-pressed', String($('place-list')._list[Number(b.dataset.place)] === p)));
    const bb = extend(new maplibregl.LngLatBounds(), p.geometry);
    if (!bb.isEmpty()) map.fitBounds(bb, { padding: pickPad(), maxZoom: 17, duration: 500 });
}
$('place-list').addEventListener('click', async e => {
    const b = e.target.closest('[data-place]');
    if (!b || !S.pick) return;
    const p = $('place-list')._list[Number(b.dataset.place)];
    if (b.getAttribute('aria-pressed') === 'true') {             // again: take the place out
        S.pick.place = null; b.setAttribute('aria-pressed', 'false');
        return drawPicked();
    }
    choosePlace(p);
});

// ------------------------------------------------------------------ Airtable
// Open from Airtable reads a table or view with a personal access token (airtable.js). Save to Airtable
// writes a geo table: one row per place, linked to its record, with Matcher's columns and a review field.
// Matcher's own review states are Matched (high) and Needs review (the rest); a person sets OK, Fixed or
// Can't place, and Matcher never overwrites those. Nothing else from the source table is copied.
const AT = window.MatcherAirtable;
const REVIEW = { matched: 'Matched', look: 'Needs review', ok: 'OK', fixed: 'Fixed', cant: "Can't place", unsure: 'Needs confirmation' };
const KEEP = new Set([REVIEW.ok, REVIEW.fixed, REVIEW.cant, REVIEW.unsure]);
let atTables = null;                                   // the chosen base's tables (Airtable's schema)

$('at-open').addEventListener('click', () => {
    const open = $('at-load').hidden;
    $('at-load').hidden = !open; $('at-open').setAttribute('aria-expanded', String(open));
    if (open) { atShowToken(); reveal($('at-load')); }
});
$('at-load-cancel').addEventListener('click', () => { $('at-load').hidden = true; $('at-open').setAttribute('aria-expanded', 'false'); });
function atShowToken() {
    const has = !!AT.token.get();
    $('at-token-ask').hidden = has; $('at-pick').hidden = !has;
    // the token's id (the part before the dot) says which token this is; the secret after it never shows
    $('at-token-id').textContent = has ? AT.token.get().split('.')[0] + '…' : '';
    if (has && !$('at-base').options.length) {
        // pick the base, table and view used last time, if the token can still see them
        let last = null;
        try { last = JSON.parse(localStorage.getItem('matcher.airtable.last') || 'null'); } catch { }
        atBases(last);
    }
}
// While the base, table and view menus fill in: a spinner with what it's reading, and the menus and Load wait.
function atBusy(text) {
    $('at-busy').hidden = !text; $('at-busy-text').textContent = text || '';
    for (const id of ['at-base', 'at-table', 'at-view', 'at-load-go']) $(id).disabled = !!text;
}
$('at-token-go').addEventListener('click', () => {
    const v = $('at-token').value.trim();
    if (!v.startsWith('pat')) return done('That doesn’t look like a personal access token (they start with “pat”).', 6000);
    AT.token.set(v); $('at-token').value = '';
    atShowToken();
});
$('at-token').addEventListener('keydown', e => { if (e.key === 'Enter') $('at-token-go').click(); });
$('at-forget').addEventListener('click', () => {
    AT.token.set(''); atTables = null;
    for (const id of ['at-base', 'at-table', 'at-view']) $(id).innerHTML = '';
    $('at-fields').hidden = true; $('at-load-msg').textContent = '';
    atShowToken();
});
const atMsg = text => { $('at-load-msg').textContent = text; };
const opt = (v, t, sel) => `<option value="${esc(v)}"${sel ? ' selected' : ''}>${esc(t)}</option>`;

async function atBases(pick = null) {
    atBusy('Loading your Airtable bases…');
    try {
        const bases = await AT.listBases();
        if (!bases.length) { atBusy(''); return atMsg('This token can’t see any bases. Add bases to it in Airtable’s token settings.'); }
        $('at-base').innerHTML = bases.map(b => opt(b.id, b.name, b.id === pick?.base)).join('');
        atMsg('');
        await atBaseTables(pick);
    } catch (e) { atMsg(e.message); }
    atBusy('');
}
async function atBaseTables(pick = null) {
    $('at-table').innerHTML = ''; $('at-view').innerHTML = ''; $('at-fields').hidden = true;
    const name = $('at-base').selectedOptions[0]?.textContent || 'this base';
    atBusy(`Loading the tables and views in ${name}…`);
    try {
        atTables = await AT.tables($('at-base').value);
        $('at-table').innerHTML = atTables.map(t => opt(t.id, t.name.trim(), t.id === pick?.table)).join('');
        atTableViews(pick);
    } catch (e) { atMsg(e.message); }
    atBusy('');
}
function atTableViews(pick = null) {
    const t = atTables?.find(x => x.id === $('at-table').value);
    if (!t) return;
    $('at-view').innerHTML = opt('', 'All records') + (t.views || []).map(v => opt(v.id, v.name, v.id === pick?.view)).join('');
    // which fields to read: text fields to start with, or what was picked last time for this table
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(`matcher.airtable.fields.${t.id}`) || 'null'); } catch { }
    const choices = AT.fieldChoices(t).map(f => ({ ...f, on: saved ? saved.includes(f.name) : f.on }));
    $('at-field-list').innerHTML = choices.map(f => `<label><input type="checkbox" value="${esc(f.name)}" data-text="${f.type in AT_TEXT ? 1 : 0}"${f.on ? ' checked' : ''}> ${esc(f.name)} <span>${esc(AT_TYPE[f.type] || f.type)}</span></label>`).join('');
    $('at-fields').hidden = false;
    atFieldsSum();
}
const AT_TEXT = { singleLineText: 1, multilineText: 1, richText: 1, formula: 1, multipleLookupValues: 1, rollup: 1, singleSelect: 1, multipleSelects: 1, aiText: 1 };
const AT_TYPE = { singleLineText: 'text', multilineText: 'long text', richText: 'long text', formula: 'formula', multipleLookupValues: 'lookup', rollup: 'rollup',
    singleSelect: 'choice', multipleSelects: 'choices', email: 'email', phoneNumber: 'phone', number: 'number', currency: 'money', percent: 'percent',
    date: 'date', dateTime: 'date', checkbox: 'checkbox', multipleAttachments: 'files', url: 'link', autoNumber: 'number', createdTime: 'date',
    lastModifiedTime: 'date', singleCollaborator: 'person', multipleCollaborators: 'people', createdBy: 'person', lastModifiedBy: 'person',
    rating: 'rating', count: 'count', duration: 'duration', barcode: 'barcode', aiText: 'AI text', multipleRecordLinks: 'linked records' };
const atPicked = () => [...$('at-field-list').querySelectorAll('input:checked')].map(i => i.value);
function atFieldsSum() {
    const all = $('at-field-list').querySelectorAll('input').length;
    $('at-fields-sum').textContent = `Fields to read: ${atPicked().length} of ${all}`;
}
$('at-field-list').addEventListener('change', atFieldsSum);
$('at-fields').addEventListener('click', e => {
    const b = e.target.closest('[data-at-all]');
    if (!b) return;
    $('at-field-list').querySelectorAll('input').forEach(i => { i.checked = b.dataset.atAll === 'text' ? i.dataset.text === '1' : b.dataset.atAll === '1'; });
    atFieldsSum();
});
$('at-base').addEventListener('change', () => atBaseTables());
$('at-table').addEventListener('change', () => atTableViews());
$('at-link').addEventListener('change', async () => {
    const l = AT.parseLink($('at-link').value);
    if (!l) return atMsg('That isn’t an Airtable link (it should have app… in it).');
    if (![...$('at-base').options].some(o => o.value === l.base)) return atMsg('This token can’t see that base. Add it in Airtable’s token settings.');
    $('at-base').value = l.base;
    await atBaseTables(l);
    $('at-link').value = '';
});
$('at-load-go').addEventListener('click', async () => {
    const link = { base: $('at-base').value, table: $('at-table').value, view: $('at-view').value || null };
    if (!link.base || !link.table) return atMsg('Pick a base and a table.');
    const fields = atPicked();
    if (!fields.length) return atMsg('Pick at least one field to read.');
    try { localStorage.setItem(`matcher.airtable.fields.${link.table}`, JSON.stringify(fields)); localStorage.setItem('matcher.airtable.last', JSON.stringify(link)); } catch { }
    $('at-load-go').disabled = true;
    try {
        toast(`Reading ${fmt(fields.length)} fields from Airtable…`);
        let page = 0;
        const got = await AT.load(link, { fields, onProgress: (n, more, note) => toast(note ? `Read ${fmt(n)} records. ${note}` : `Reading from Airtable: ${fmt(n)} records so far (page ${fmt(++page)})${more ? ', more to come…' : '.'}`) });
        if (!got.rows.length) return done('That table or view has no records.', 6000);
        S.drive = null;
        S.airtableNext = { base: got.base, table: got.table, view: got.view, ids: got.ids, tables: got.tables };
        toast(`Read ${fmt(got.rows.length)} records. Checking whether they've been matched before…`);
        S.airtableNext.status = await atStatus(S.airtableNext).catch(e => { console.warn('[airtable status]', e); return ''; });
        $('at-load').hidden = true; $('at-open').setAttribute('aria-expanded', 'false');
        useRows(got.headers, got.rows, got.name, 'airtable');
    } catch (e) {
        atMsg(e.message); done(`Couldn't read from Airtable: ${e.message}`, 8000);
    } finally { $('at-load-go').disabled = false; }
});

// How far a table has got: its geo table (a table linked to it with "geo" in the name), how many of these
// records have rows there, when they were last saved, what the review column says, and how many records were
// edited since (when the table has a last-modified field). New data says so.
async function atStatus(A) {
    const src = A.table.id, full = A.tables.find(t => t.id === src);
    const geo = A.tables.find(t => t.id !== src && linkTo(t, src) && /geo/i.test(t.name));
    if (!geo) return 'This is new data: nothing from it has been matched yet.';
    const lf = linkTo(geo, src), has = n => geo.fields.some(f => f.name === n);
    const there = await AT.listAll(A.base, geo.id, { fields: [lf.name, ...['review', 'matched_by'].filter(has)] });
    const mine = new Set(A.ids), rec = new Set(), review = {};
    let last = '';
    for (const x of there) {
        const ids = (x.fields[lf.name] || []).filter(id => mine.has(id));
        if (!ids.length) continue;
        ids.forEach(id => rec.add(id));
        const rv = typeof x.fields.review === 'string' ? x.fields.review : x.fields.review?.name || REVIEW.look;
        review[rv] = (review[rv] || 0) + 1;
        const d = String(x.fields.matched_by || '').match(/\d{4}-\d{2}-\d{2}/)?.[0] || x.createdTime?.slice(0, 10) || '';
        if (d > last) last = d;
    }
    const name = geo.name.trim();
    if (!rec.size) return `This is new data for ${name}: none of these records have been matched yet.`;
    const check = (review[REVIEW.look] || 0) + (review[REVIEW.unsure] || 0), done = (review[REVIEW.ok] || 0) + (review[REVIEW.fixed] || 0) + (review[REVIEW.cant] || 0);
    let edited = '';
    const lm = full?.fields.find(f => f.type === 'lastModifiedTime');
    if (lm && last) {
        const recs = await AT.listAll(A.base, src, { fields: [lm.name], ...(A.view ? { view: A.view.id } : {}) });
        const n = recs.filter(r => rec.has(r.id) && String(r.fields[lm.name] || '').slice(0, 10) > last).length;
        if (n) edited = ` ${fmt(n)} ${n === 1 ? 'was' : 'were'} edited since.`;
    }
    const left = A.ids.length - rec.size;
    return `${name} has ${fmt(rec.size)} of these ${fmt(A.ids.length)} records${last ? `, last saved ${last}` : ''}: ` +
        `${fmt(review[REVIEW.matched] || 0)} matched, ${fmt(done)} checked, ${fmt(check)} to check.` +
        `${left ? ` ${fmt(left)} ${left === 1 ? 'record is' : 'records are'} new.` : ''}${edited}`;
}

// ---- saving a geo table
const atGeoName = () => `${S.airtable.table.name} geo`;
const num0 = { precision: 0 }, num6 = { precision: 6 };
function geoFieldSpecs(linkName) {
    return [
        { name: 'Location', type: 'singleLineText', description: 'The place as matched: street and cross streets, or the corner' },
        { name: linkName, type: 'multipleRecordLinks', options: { linkedTableId: S.airtable.table.id }, description: 'The record this place came from' },
        { name: 'review', type: 'singleSelect', description: 'Matched and Needs review come from Matcher. Set OK, Fixed, Can’t place or Needs confirmation after checking, and Matcher leaves the row alone.',
          options: { choices: [{ name: REVIEW.look, color: 'yellowLight2' }, { name: REVIEW.matched, color: 'blueLight2' }, { name: REVIEW.ok, color: 'greenLight2' },
              { name: REVIEW.fixed, color: 'purpleLight2' }, { name: REVIEW.cant, color: 'grayLight2' }, { name: REVIEW.unsure, color: 'orangeLight2' }] } },
        { name: 'source_text', type: 'multilineText', description: 'The whole description Matcher read from the record' },
        { name: 'matched_text', type: 'multilineText', description: 'The part of it this row came from' },
        { name: 'part', type: 'number', options: num0 }, { name: 'parts', type: 'number', options: num0 },
        { name: 'type', type: 'singleLineText' }, { name: 'cnn', type: 'singleLineText', description: 'CNN(s) of the block(s) or corner(s), separated by ;' },
        { name: 'nearby_cnns', type: 'singleLineText', description: 'For corners: the blocks touching it' },
        { name: 'street', type: 'singleLineText' }, { name: 'from_street', type: 'singleLineText' }, { name: 'to_street', type: 'singleLineText' },
        { name: 'address_low', type: 'number', options: num0 }, { name: 'address_high', type: 'number', options: num0 },
        { name: 'address_ranges', type: 'singleLineText' }, { name: 'supervisor_district', type: 'singleLineText' }, { name: 'nhood', type: 'singleLineText' },
        { name: 'wkt', type: 'multilineText', description: 'LINESTRING / MULTILINESTRING for blocks, POINT / MULTIPOINT for corners and points, POLYGON / MULTIPOLYGON for places (WGS84)' },
        { name: 'latitude', type: 'number', options: num6, description: 'Middle of the block, or the corner' }, { name: 'longitude', type: 'number', options: num6 },
        { name: 'confidence', type: 'singleSelect', options: { choices: ['high', 'medium', 'low', 'none', 'manual'].map(name => ({ name })) } },
        { name: 'method', type: 'singleLineText' }, { name: 'notes', type: 'multilineText' },
        { name: 'long', type: 'singleSelect', options: { choices: [{ name: 'ride', color: 'greenLight2' }, { name: 'parade', color: 'orangeLight2' }, { name: 'open street', color: 'pinkLight2' }] },
          description: 'A long string of blocks rather than one place: a bike ride or walk, a parade, or an open street (a long block party like Sunday Streets). Empty for one place.' },
        { name: 'matched_by', type: 'singleLineText', description: 'Matcher and sf-blocks versions, and the date' },
    ];
}
// A small bike on a white disc (drawn, so it needs no sprite), for rides on the map.
function bikeIcon() {
    const c = document.createElement('canvas'); c.width = c.height = 44;
    const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.strokeStyle = '#1f2430'; g.lineWidth = 2;
    g.beginPath(); g.arc(22, 22, 20, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.lineWidth = 2.6; g.lineCap = g.lineJoin = 'round';
    g.beginPath(); g.arc(13, 27, 6, 0, 2 * Math.PI); g.moveTo(37, 27); g.arc(31, 27, 6, 0, 2 * Math.PI); g.stroke();
    g.beginPath(); g.moveTo(13, 27); g.lineTo(19, 16); g.lineTo(28, 16); g.lineTo(31, 27); g.moveTo(13, 27); g.lineTo(22, 27); g.lineTo(28, 16);
    g.moveTo(17, 13); g.lineTo(21, 13); g.moveTo(28, 16); g.lineTo(27, 12); g.lineTo(30, 12); g.stroke();
    return g.getImageData(0, 0, 44, 44);
}

// A small balloon on a white disc, for open streets on the map.
function balloonIcon() {
    const c = document.createElement('canvas'); c.width = c.height = 44;
    const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.strokeStyle = '#1f2430'; g.lineWidth = 2;
    g.beginPath(); g.arc(22, 22, 20, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.fillStyle = '#d6409f'; g.beginPath(); g.ellipse(22, 18, 7.5, 9, 0, 0, 2 * Math.PI); g.fill();
    g.lineWidth = 1.6; g.beginPath(); g.moveTo(22, 27); g.quadraticCurveTo(18, 31, 22, 35); g.stroke();
    return g.getImageData(0, 0, 44, 44);
}
// A small flag on a white disc, for parades on the map.
function paradeIcon() {
    const c = document.createElement('canvas'); c.width = c.height = 44;
    const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.strokeStyle = '#1f2430'; g.lineWidth = 2;
    g.beginPath(); g.arc(22, 22, 20, 0, 2 * Math.PI); g.fill(); g.stroke();
    g.lineWidth = 2.6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(15, 34); g.lineTo(15, 10); g.stroke();
    g.fillStyle = '#e8483b'; g.beginPath(); g.moveTo(16, 11); g.lineTo(32, 16); g.lineTo(16, 22); g.closePath(); g.fill();
    return g.getImageData(0, 0, 44, 44);
}

// The middle of a block (the middle vertex, or halfway between the two middle ones), or the corner.
function midOfWkt(wkt) {
    const g = parseWkt(wkt);
    if (!g) return null;
    if (g.type === 'Point') return g.coordinates;
    if (g.type === 'MultiPoint') return g.coordinates[0];
    if (g.type === 'Polygon' || g.type === 'MultiPolygon') {
        const ring = (g.type === 'Polygon' ? g.coordinates : g.coordinates[0])[0].slice(0, -1);
        return [ring.reduce((a, c) => a + c[0], 0) / ring.length, ring.reduce((a, c) => a + c[1], 0) / ring.length];
    }
    const l = g.type === 'LineString' ? g.coordinates : g.coordinates[0], h = l.length / 2;
    return l.length % 2 ? l[(l.length - 1) / 2] : [(l[h - 1][0] + l[h][0]) / 2, (l[h - 1][1] + l[h][1]) / 2];
}
function locationText(o) {
    if (o.type === 'block') return o.from_street ? `${o.street}, ${o.from_street}${o.to_street ? ` to ${o.to_street}` : ''}` : o.street;
    if (o.type === 'intersection') return o.from_street ? `${o.street} & ${o.from_street}` : o.street;
    if (o.type === 'parcel') return `Parcel ${o.blklot || ''} ${o.street || ''}`.trim();
    if (o.type === 'place') return o.street;
    if (o.type === 'point') return o.street ? `Point on ${o.street}` : 'Point picked on the map';
    if (o.street) return `${o.street} (which block?)`;          // only a street named
    return `No match: ${String(o.matched_text || '').slice(0, 80)}`;
}
function reviewOf(r) {
    if (r.mark === 'unsure') return REVIEW.unsure;
    if (r.mark === 'ok' && !r.fixed) return REVIEW.ok;
    if (r.fixed) return r.out.confidence === 'none' ? REVIEW.cant : REVIEW.fixed;
    return r.out.confidence === 'high' ? REVIEW.matched : REVIEW.look;
}
function geoRecord(r, linkName, by) {
    const o = r.out, mid = midOfWkt(o.wkt), n = v => v === '' || v == null ? null : Number(v);
    return {
        Location: locationText(o), [linkName]: [S.airtable.ids[r.src]], review: reviewOf(r),
        source_text: describe(S.rows[r.src]), matched_text: o.matched_text || '', part: n(o.part), parts: n(o.parts),
        type: o.type || '', cnn: String(o.cnn ?? ''), nearby_cnns: String(o.nearby_cnns ?? ''),
        street: o.street || '', from_street: o.from_street || '', to_street: o.to_street || '',
        address_low: n(o.address_low), address_high: n(o.address_high), address_ranges: o.address_ranges || '',
        supervisor_district: String(o.supervisor_district ?? ''), nhood: o.nhood || '', wkt: o.wkt || '',
        latitude: mid ? +mid[1].toFixed(6) : null, longitude: mid ? +mid[0].toFixed(6) : null,
        confidence: r.fixed ? 'manual' : (o.confidence || 'none'), method: o.method || '', notes: o.notes || '', long: o.long || null, matched_by: by,
    };
}
// The geo table's link to the source table, if it has one.
const linkTo = (t, srcId) => t.fields.find(f => f.type === 'multipleRecordLinks' && f.options?.linkedTableId === srcId);
let atExisting = null;                                 // {dest, bySrc: Map(source record id -> [{id, review}])} for the table picked

$('save-airtable').addEventListener('click', async () => {
    $('at-panel').hidden = false; $('at-msg').textContent = '';
    try { S.airtable.tables = await AT.tables(S.airtable.base); } catch (e) { $('at-msg').textContent = e.message; }
    const src = S.airtable.table.id, tabs = S.airtable.tables.filter(t => t.id !== src);
    const linked = tabs.filter(t => linkTo(t, src)), other = tabs.filter(t => !linkTo(t, src));
    const guess = linked.find(t => /geo/i.test(t.name)) || null;
    $('at-dest').innerHTML = opt('', 'A new table', !guess) +
        (linked.length ? `<optgroup label="Linked to ${esc(S.airtable.table.name)}">${linked.map(t => opt(t.id, t.name.trim(), t === guess)).join('')}</optgroup>` : '') +
        (other.length ? `<optgroup label="Other tables">${other.map(t => opt(t.id, t.name.trim())).join('')}</optgroup>` : '');
    $('at-newname').value = atGeoName();
    await atDestChanged();
    reveal($('at-panel'));
});
$('at-cancel').addEventListener('click', () => { $('at-panel').hidden = true; });
$('at-dest').addEventListener('change', atDestChanged);
async function atDestChanged() {
    const dest = $('at-dest').value, src = S.airtable.table;
    $('at-newname-field').hidden = !!dest; $('at-existing').hidden = true; atExisting = null;
    const places = S.results.length, recs = new Set(S.results.map(r => r.src)).size;
    $('at-what').textContent = `${fmt(places)} ${places === 1 ? 'place' : 'places'} from ${fmt(recs)} ${recs === 1 ? 'record' : 'records'}, one row each, linked to its record in ${src.name}. ` +
        `High matches are marked ${REVIEW.matched}; the rest ${REVIEW.look}. Nothing else from ${src.name} is copied.` +
        (dest ? '' : ` Airtable adds a link field to ${src.name} too.`);
    if (!dest) return;
    const t = S.airtable.tables.find(x => x.id === dest), lf = linkTo(t, src.id);
    if (!lf) { $('at-what').textContent += ` ${t.name.trim()} has no link to ${src.name} yet; Matcher adds one.`; return; }
    try {
        $('at-msg').textContent = `Reading ${t.name.trim()}…`;
        const there = await AT.listAll(S.airtable.base, dest, { fields: [lf.name, ...(t.fields.some(f => f.name === 'review') ? ['review'] : [])] });
        const bySrc = new Map();
        for (const x of there) for (const id of x.fields[lf.name] || []) {
            if (!bySrc.has(id)) bySrc.set(id, []);
            bySrc.get(id).push({ id: x.id, review: typeof x.fields.review === 'string' ? x.fields.review : x.fields.review?.name || '' });
        }
        atExisting = { dest, bySrc };
        const here = new Set(S.airtable.ids.filter(id => bySrc.has(id))).size;
        $('at-msg').textContent = '';
        if (here) {
            $('at-existing-n').textContent = `${fmt(here)} of these ${here === 1 ? 'record is' : 'records are'} already in ${t.name.trim()}:`;
            $('at-existing').hidden = false;
        }
    } catch (e) { $('at-msg').textContent = e.message; }
}

$('at-go').addEventListener('click', async () => {
    const btn = $('at-go'); btn.disabled = true;
    try { await atSave(); }
    catch (e) { $('at-msg').textContent = `Couldn't save: ${e.message}`; done(`Couldn't save to Airtable: ${e.message}`, 9000); }
    finally { btn.disabled = false; }
});
async function atSave() {
    const A = S.airtable, src = A.table;
    let dest = $('at-dest').value, t, created = false;
    toast('Saving to Airtable…');
    if (!dest) {
        const name = $('at-newname').value.trim() || atGeoName();
        if (A.tables.some(x => x.name.trim().toLowerCase() === name.toLowerCase())) throw new Error(`there's already a table called ${name}. Pick it under Write to, or choose another name.`);
        t = await AT.createTable(A.base, name, geoFieldSpecs(src.name),
            `One row per place named in ${src.name}, matched to San Francisco street blocks (CNNs) by sf-blocks' Matcher. No contact details are stored here.`);
        dest = t.id; created = true;
    } else {
        t = A.tables.find(x => x.id === dest);
        // fields the geo table is missing (and the link to the source table) get added
        const have = new Set(t.fields.map(f => f.name.toLowerCase())), lf = linkTo(t, src.id);
        for (const f of geoFieldSpecs(lf?.name || src.name)) {
            if (f.name === 'Location' && !have.has('location')) continue;   // the primary field takes the Location text
            if (f.type === 'multipleRecordLinks' && lf) continue;
            if (!have.has(f.name.toLowerCase())) { toast(`Adding the ${f.name} field to ${t.name.trim()}…`); await AT.createField(A.base, dest, f); }
        }
        t = (await AT.tables(A.base)).find(x => x.id === dest);
    }
    const lf = linkTo(t, src.id), primary = t.fields.find(f => f.id === t.primaryFieldId);
    const by = `Matcher ${MATCHER_VERSION} · sf-blocks ${S.version || '?'} · ${new Date().toISOString().slice(0, 10)}`;
    const bySrc = (!created && atExisting?.dest === dest) ? atExisting.bySrc : new Map();
    const again = document.querySelector('input[name=at-again]:checked').value;
    const keep = new Set(), drop = [];
    for (const [id, list] of bySrc) {
        if (again === 'skip' || list.some(x => KEEP.has(x.review))) keep.add(id);
        else drop.push(...list.map(x => x.id));
    }
    const rows = S.results.slice().sort((a, b) => a.src - b.src || a.out.part - b.out.part)
        .filter(r => A.ids[r.src] && !keep.has(A.ids[r.src]))
        .map(r => {
            const rec = geoRecord(r, lf.name, by);
            if (primary && primary.name !== 'Location') { rec[primary.name] = rec.Location; delete rec.Location; }
            return rec;
        });
    if (drop.length) await AT.deleteRecords(A.base, dest, drop, (i, n) => toast(`Replacing rows in ${t.name.trim()}…`, i / n));
    if (rows.length) await AT.createRecords(A.base, dest, rows, (i, n) => toast(`Saving to Airtable… ${fmt(i)} of ${fmt(n)} rows`, i / n));
    const left = new Set(A.ids.filter(id => keep.has(id))).size;
    const msg = `Wrote ${fmt(rows.length)} ${rows.length === 1 ? 'row' : 'rows'} to ${t.name.trim()}${created ? ' (new table)' : ''}` +
        (drop.length ? `, replacing ${fmt(drop.length)}` : '') + (left ? `. Left ${fmt(left)} ${left === 1 ? 'record as it was' : 'records as they were'}` : '') + '.';
    const link = `${esc(msg)} <a href="${esc(AT.linkFor({ base: A.base, table: dest }))}" target="_blank" rel="noopener">Open it in Airtable</a>`;
    A.tables = await AT.tables(A.base);
    if (created) { $('at-dest').insertAdjacentHTML('beforeend', opt(dest, t.name.trim())); $('at-dest').value = dest; }
    await atDestChanged();
    $('at-msg').innerHTML = link;
    done(msg, 6000);
}

// ------------------------------------------------------------------ open in Joiner / Block Party
// Both apps live on the same site as Matcher, so Matcher can hand Joiner the results directly: it opens
// Joiner, waits for it to start, and gives it the GeoJSON as a file, as if it had been dropped there.
// Block Party takes a list of blocks in its link (#cnn=…). ?joiner= and ?blockparty= point at other copies.
const APPS = {
    joiner: params.get('joiner') || 'https://burritojustice.github.io/joiner/',
    blockParty: params.get('blockparty') || 'https://burritojustice.github.io/block-party/',
};
const sameSite = u => { try { return new URL(u, location.href).origin === location.origin; } catch { return false; } };
$('open-joiner').addEventListener('click', () => {
    const name = `${S.name}${suffix()}.geojson`, json = JSON.stringify(resultsGeoJSON());
    const w = window.open(APPS.joiner, '_blank');
    if (!w) return done('The browser blocked the new tab. Allow pop-ups for this page, then try again.', 8000);
    if (!sameSite(APPS.joiner)) {
        download(name, new Blob([json], { type: 'application/geo+json' }));
        return done(`Saved ${name}. Drop it on Joiner to map it.`, 8000);
    }
    toast('Opening Joiner…');
    const start = Date.now();
    const tick = setInterval(() => {
        if (w.closed || Date.now() - start > 45000) {
            clearInterval(tick);
            if (!w.closed) { download(name, new Blob([json], { type: 'application/geo+json' })); done(`Joiner took too long to start. Saved ${name}; drop it on Joiner.`, 9000); }
            else done('Joiner was closed.', 3000);
            return;
        }
        let J;
        try { J = w.Joiner; } catch { return; }
        if (!J?.loadFile || !J.state?.layerId || !J.map?.isStyleLoaded?.()) return;
        clearInterval(tick);
        J.loadFile(new w.File([json], name, { type: 'application/geo+json' }));
        done(`Opened ${fmt(resultsGeoJSON().features.length)} features in Joiner.`, 4000);
    }, 250);
});
// Every matched block and intersection; Block Party takes both kinds of CNN.
function matchedCnns() {
    const cnns = new Set();
    for (const r of outputRows().rows)
        if (r.type === 'block' || r.type === 'intersection') for (const c of String(r.cnn ?? '').split(/[;,\s]+/)) if (/^\d+$/.test(c)) cnns.add(c);
    return [...cnns];
}
$('open-blockparty').addEventListener('click', () => {
    const cnns = matchedCnns();
    if (!cnns.length) return done('Nothing matched yet to show in Block Party.', 5000);
    window.open(`${APPS.blockParty}#cnn=${cnns.join(',')}`, '_blank');
    done(`Opened ${fmt(cnns.length)} location${cnns.length === 1 ? '' : 's'} in Block Party.`, 5000);
});
$('save-xlsx').addEventListener('click', () => {
    const { fields, rows } = outputRows();
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(rows.map(r => Object.fromEntries(fields.map(f => [f, r[f] ?? '']))), { header: fields }), 'matched');
    XLSX.writeFile(wb, `${S.name}${suffix()}.xlsx`);
});

// ------------------------------------------------------------------ test hook
window.Matcher = { state: S, engine, get map() { return map; }, version: MATCHER_VERSION, outputRows, describe, geoRecord };

startMap();
