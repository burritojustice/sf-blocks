// Matcher ↔ Airtable with a personal access token. Self-contained (window.MatcherAirtable), so other pages
// can copy it; the reading half follows Joiner's js/airtable.js.
//
// The token stays in this browser tab (sessionStorage) and is sent only to api.airtable.com. The person picks
// which fields to read (text fields to start with), and nothing from the source table is copied into the geo
// table except the link back to its record.
(function () {
'use strict';

const API = 'https://api.airtable.com/v0';
const TOKEN_KEY = 'matcher.airtable.token';
const GAP_MS = 220;                       // Airtable allows 5 requests a second per base
const CHUNK = 10;                         // records per create / update / delete request
const SCOPES = ['data.records:read', 'data.records:write', 'schema.bases:read', 'schema.bases:write'];
const TOKEN_URL = 'https://airtable.com/create/tokens';

// Fields that can hold a description or a name, read unless unticked. Other readable fields start unticked;
// linked records (record ids) and buttons can't be read as text at all.
const TEXT_TYPES = new Set(['singleLineText', 'multilineText', 'richText', 'formula', 'multipleLookupValues', 'rollup',
    'singleSelect', 'multipleSelects', 'aiText']);
const NEVER = new Set(['button']);

const sleep = ms => new Promise(r => setTimeout(r, ms));

// An Airtable link: https://airtable.com/appXXXX/tblXXXX/viwXXXX (any part may be missing but the base).
function parseLink(s) {
    const t = String(s || '');
    const base = t.match(/\bapp[A-Za-z0-9]{14}\b/)?.[0];
    if (!base) return null;
    return { base, table: t.match(/\btbl[A-Za-z0-9]{14}\b/)?.[0] || null, view: t.match(/\bviw[A-Za-z0-9]{14}\b/)?.[0] || null };
}
const linkFor = ({ base, table, view }) => `https://airtable.com/${[base, table, view].filter(Boolean).join('/')}`;

const token = {
    get() { try { return sessionStorage.getItem(TOKEN_KEY) || ''; } catch { return mem; } },
    set(v) { mem = v || ''; try { v ? sessionStorage.setItem(TOKEN_KEY, v) : sessionStorage.removeItem(TOKEN_KEY); } catch { /* private mode: memory only */ } },
};
let mem = '';

class AirtableError extends Error {}

async function call(path, { method = 'GET', body } = {}) {
    const tok = token.get();
    if (!tok) throw new AirtableError('Paste a personal access token first.');
    for (let attempt = 0; ; attempt++) {
        let res;
        try {
            res = await fetch(API + path, { method, headers: { Authorization: 'Bearer ' + tok, ...(body ? { 'Content-Type': 'application/json' } : {}) },
                body: body ? JSON.stringify(body) : undefined });
        } catch { throw new AirtableError('Couldn’t reach Airtable (network, or the browser blocked the request).'); }
        if (res.status === 429 && attempt < 4) { await sleep(1000 * (attempt + 1)); continue; }   // rate limited: back off
        if (res.ok) return res.status === 204 ? {} : res.json();
        let detail = '';
        try { const j = await res.json(); detail = j.error?.message || j.error?.type || (typeof j.error === 'string' ? j.error : ''); } catch { /* not JSON */ }
        const msg = {
            401: 'Airtable didn’t accept the token. Check that it was pasted whole and hasn’t been revoked.',
            403: `This token can’t do that. In Airtable’s token settings, add this base and the scopes ${SCOPES.join(', ')}.`,
            404: 'Airtable couldn’t find that base, table or view, or the token doesn’t include the base.',
            422: 'Airtable turned down the request' + (detail ? `: ${detail}` : '.'),
        }[res.status] || `Airtable error ${res.status}${detail ? `: ${detail}` : ''}.`;
        throw new AirtableError(msg);
    }
}

// ------------------------------------------------------------------ reading
async function listBases() {
    const bases = [];
    let offset;
    do {
        const page = await call('/meta/bases' + (offset ? `?offset=${encodeURIComponent(offset)}` : ''));
        bases.push(...(page.bases || []).map(b => ({ id: b.id, name: b.name.trim(), level: b.permissionLevel })));
        offset = page.offset;
    } while (offset);
    return bases.sort((a, b) => a.name.localeCompare(b.name));
}
async function tables(base) {
    return (await call(`/meta/bases/${base}/tables`)).tables || [];
}

// Every field that can be read, and whether it's read to start with.
function fieldChoices(table) {
    return table.fields.filter(f => !NEVER.has(f.type))
        .map(f => ({ name: f.name, type: f.type, on: TEXT_TYPES.has(f.type) || f.type === 'multipleRecordLinks' || f.id === table.primaryFieldId }));
}
const cellText = v => v == null ? '' : Array.isArray(v) ? v.map(cellText).filter(Boolean).join(', ')
    : typeof v === 'object' ? String(v.name ?? v.text ?? v.value ?? v.email ?? v.url ?? v.filename ?? '') : String(v);

async function listAll(base, table, body, onPage) {
    const out = [];
    let offset;
    do {
        const page = await call(`/${base}/${table}/listRecords`, { method: 'POST', body: { pageSize: 100, ...body, ...(offset ? { offset } : {}) } });
        out.push(...(page.records || []));
        offset = page.offset;
        onPage?.(out.length, !!offset);
        if (offset) await sleep(GAP_MS);
    } while (offset);
    return out;
}

// A table (or view) as rows of text: { name, headers, rows, ids, table, view, tables }. `fields` names the
// fields to read (default: the ones fieldChoices ticks).
async function load(link, { fields = null, onProgress } = {}) {
    const all = await tables(link.base);
    const table = link.table ? all.find(t => t.id === link.table) : all[0];
    if (!table) throw new AirtableError('That table isn’t in the base, or the token can’t see it.');
    const view = link.view ? (table.views || []).find(v => v.id === link.view) : null;
    if (link.view && !view) throw new AirtableError('That view isn’t in the table.');
    const names = new Set(fields || fieldChoices(table).filter(f => f.on).map(f => f.name));
    const headers = table.fields.filter(f => names.has(f.name) && !NEVER.has(f.type)).map(f => f.name);
    if (!headers.length) throw new AirtableError('Pick at least one field to read.');
    const recs = await listAll(link.base, table.id, { fields: headers, ...(view ? { view: view.id } : {}) },
        (n, more) => onProgress?.(n, more));
    // linked records come back as record ids: read each linked table's primary field and show those names
    for (const f of table.fields.filter(f => headers.includes(f.name) && f.type === 'multipleRecordLinks')) {
        const other = all.find(t => t.id === f.options?.linkedTableId);
        const primary = other?.fields.find(x => x.id === other.primaryFieldId);
        if (!primary) continue;
        const ids = new Set(recs.flatMap(r => r.fields[f.name] || []));
        if (!ids.size) continue;
        onProgress?.(recs.length, false, `Reading names from ${other.name.trim()}…`);
        const names = new Map((await listAll(link.base, other.id, { fields: [primary.name] })).map(r => [r.id, cellText(r.fields[primary.name])]));
        for (const r of recs) if (r.fields[f.name]) r.fields[f.name] = r.fields[f.name].map(id => names.get(id) || '');
    }
    return {
        name: `${table.name.trim()}${view ? ' · ' + view.name : ''}`,
        headers, ids: recs.map(r => r.id),
        rows: recs.map(r => Object.fromEntries(headers.map(h => [h, cellText(r.fields[h])]))),
        base: link.base, table: { id: table.id, name: table.name.trim(), primaryFieldId: table.primaryFieldId },
        view: view ? { id: view.id, name: view.name } : null, tables: all,
    };
}

// ------------------------------------------------------------------ writing
async function createTable(base, name, fields, description = '') {
    return call(`/meta/bases/${base}/tables`, { method: 'POST', body: { name, fields, ...(description ? { description } : {}) } });
}
async function createField(base, table, field) {
    return call(`/meta/bases/${base}/tables/${table}/fields`, { method: 'POST', body: field });
}
async function inChunks(list, fn, onProgress) {
    const out = [];
    for (let i = 0; i < list.length; i += CHUNK) {
        out.push(...(await fn(list.slice(i, i + CHUNK)) || []));
        onProgress?.(Math.min(i + CHUNK, list.length), list.length);
        if (i + CHUNK < list.length) await sleep(GAP_MS);
    }
    return out;
}
const createRecords = (base, table, rows, onProgress) => inChunks(rows,
    async part => (await call(`/${base}/${table}`, { method: 'POST', body: { records: part.map(fields => ({ fields })), typecast: true } })).records, onProgress);
const updateRecords = (base, table, recs, onProgress) => inChunks(recs,
    async part => (await call(`/${base}/${table}`, { method: 'PATCH', body: { records: part, typecast: true } })).records, onProgress);
const deleteRecords = (base, table, ids, onProgress) => inChunks(ids,
    async part => (await call(`/${base}/${table}?${part.map(id => 'records[]=' + encodeURIComponent(id)).join('&')}`, { method: 'DELETE' })).records, onProgress);

window.MatcherAirtable = { parseLink, linkFor, token, listBases, tables, load, fieldChoices, listAll, createTable, createField,
    createRecords, updateRecords, deleteRecords, SCOPES, TOKEN_URL, AirtableError };
})();
