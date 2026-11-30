// Matcher ↔ Airtable with a personal access token. Self-contained (window.MatcherAirtable), so other pages
// can copy it; the reading half follows Joiner's js/airtable.js.
//
// The token stays in this browser tab (sessionStorage) and is sent only to api.airtable.com. Contact fields
// (email, phone, street address, attachments, Airtable users) aren't read unless the person ticks them, and
// nothing from the source table is copied into the geo table except the link back to its record.
(function () {
'use strict';

const API = 'https://api.airtable.com/v0';
const TOKEN_KEY = 'matcher.airtable.token';
const GAP_MS = 220;                       // Airtable allows 5 requests a second per base
const CHUNK = 10;                         // records per create / update / delete request
const SCOPES = ['data.records:read', 'data.records:write', 'schema.bases:read', 'schema.bases:write'];
const TOKEN_URL = 'https://airtable.com/create/tokens';

const SKIP_TYPES = {
    email: 'email', phoneNumber: 'phone', multipleAttachments: 'attachments', button: 'button',
    singleCollaborator: 'Airtable user', multipleCollaborators: 'Airtable users', createdBy: 'Airtable user', lastModifiedBy: 'Airtable user',
};
const SKIP_NAMES = /(e-?mail|phone|street address|mailing address|home address|^address$|contact info)/i;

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

// Which fields to read: text-like fields, minus contact fields unless asked for. Linked records arrive as
// record ids, so they're left out; lookups and formulas come as their values.
const NOT_TEXT = new Set(['multipleRecordLinks', 'checkbox', 'multipleAttachments', 'button']);
function planFields(table, include = []) {
    const read = [], skipped = [];
    for (const f of table.fields) {
        if (NOT_TEXT.has(f.type) && !SKIP_TYPES[f.type]) continue;
        const why = SKIP_TYPES[f.type] || (SKIP_NAMES.test(f.name) && f.id !== table.primaryFieldId ? 'contact info' : '');
        if (why && !include.includes(f.name)) skipped.push({ name: f.name, type: f.type, why });
        else read.push(f);
    }
    return { read, skipped };
}
const cellText = v => v == null ? '' : Array.isArray(v) ? v.map(cellText).filter(Boolean).join(', ')
    : typeof v === 'object' ? String(v.name ?? v.text ?? v.email ?? v.url ?? '') : String(v);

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

// A table (or view) as rows of text: { name, headers, rows, ids, table, view, skipped, tables }.
async function load(link, { include = [], onProgress } = {}) {
    const all = await tables(link.base);
    const table = link.table ? all.find(t => t.id === link.table) : all[0];
    if (!table) throw new AirtableError('That table isn’t in the base, or the token can’t see it.');
    const view = link.view ? (table.views || []).find(v => v.id === link.view) : null;
    if (link.view && !view) throw new AirtableError('That view isn’t in the table.');
    const { read, skipped } = planFields(table, include);
    const recs = await listAll(link.base, table.id, { fields: read.map(f => f.name), ...(view ? { view: view.id } : {}) },
        (n, more) => onProgress?.(n, more));
    const headers = read.map(f => f.name);
    return {
        name: `${table.name.trim()}${view ? ' · ' + view.name : ''}`,
        headers, ids: recs.map(r => r.id),
        rows: recs.map(r => Object.fromEntries(headers.map(h => [h, cellText(r.fields[h])]))),
        base: link.base, table: { id: table.id, name: table.name.trim(), primaryFieldId: table.primaryFieldId },
        view: view ? { id: view.id, name: view.name } : null, skipped, include, tables: all,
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

window.MatcherAirtable = { parseLink, linkFor, token, listBases, tables, load, planFields, listAll, createTable, createField,
    createRecords, updateRecords, deleteRecords, SCOPES, TOKEN_URL, AirtableError };
})();
