"""
ops1.py - OPS-1 Tools kept in sync (TUC sheet v1, wave 3).

Expert method: a good operations admin first decides which tool is the source of truth for each field and which key
identifies a record in every tool (email, phone, GSTIN, order number). They write the field map and the direction,
decide who wins a conflict, test on a sample, and watch for failures. They never delete automatically: a record missing
on one side is reported, not removed.
The workflow copies changes, merges by key (CORE SUB 70, keys mode) and reports. A person approves the field map (it
lives in Config), settles the conflicts the map leaves to a person, and handles duplicates and deletions. A second run
on the same data changes nothing.
  OPS1 MAIN 01 Nightly Sync   every night: each map in settings.sync.maps -> OPS1 SUB 10
  OPS1 MAIN 02 Record Changed a change event from the source tool (record keys) -> OPS1 SUB 10 for those records only
MAIN path: n8n Data Tables on both sides. ALT: Google Sheets, HubSpot, Zoho CRM, Airtable through their nodes.
"""
from lib import WF, code, run_sub, start, schedule, webhook
from sysbase import settings_for, main

SYSTEM = "OPS-1"
FOLDER = "Blueprint / OPS-1 Tools Kept in Sync"
TABLES = {"crm": "ops_contacts_crm", "books": "ops_contacts_books", "sync_log": "ops_sync_log"}
N = None

SYNC = {
    "maps": [{
        "name": "crm_to_books", "source": "crm", "target": "books", "keys": ["email", "phone", "gstin"],
        "create_missing": True, "target_key_prefix": "BK-",
        "fields": [
            {"field": "name", "direction": "both", "winner": "person"},
            {"field": "phone", "direction": "source_to_target"},
            {"field": "email", "direction": "source_to_target"},
            {"field": "gstin", "direction": "target_to_source"},
            {"field": "address", "direction": "both", "winner": "newest"},
            {"field": "credit_days", "direction": "target_to_source"},
        ],
    }],
    "_doc": "One map per pair of tools. keys: tried in order to find the same record on both sides. direction: "
            "source_to_target, target_to_source or both. For both, winner says who wins a difference: source, target, "
            "newest (the side changed last, by updated_at) or person (nothing is written; a person is told). "
            "create_missing: a source record with no match is created in the target. Nothing is ever deleted.",
}

SYNC_JS = r"""
// The changes one map asks for. Pure: rows and matches in, changes and reports out. Never a delete.
const sv = (x) => String(x ?? '').trim();
// The same value written differently is not a change: email in any case, phone by its last 10 digits, IDs (GSTIN, PAN) in any case.
const same = (f, a, b) => f === 'email' ? sv(a).toLowerCase() === sv(b).toLowerCase() : f === 'phone' ? sv(a).replace(/\D/g, '').slice(-10) === sv(b).replace(/\D/g, '').slice(-10)
  : /gstin|pan|id$/.test(f) ? sv(a).toUpperCase().replace(/\s/g, '') === sv(b).toUpperCase().replace(/\s/g, '') : sv(a) === sv(b);
const planSync = (map, src, tgt, matches) => {
  const S = Object.fromEntries(src.map(r => [r.record_key, r])); const T = Object.fromEntries(tgt.map(r => [r.record_key, r]));
  const changes = [], conflicts = [], duplicates = [], creates = [];
  for (const m of matches) { const a = S[m.left_key];
    if (m.status === 'maybe') { duplicates.push({ source: a.record_key, target: m.right_keys, why: m.reason }); continue; }
    if (m.status === 'unmatched') {
      if (map.create_missing) { const data = { record_key: (map.target_key_prefix || '') + a.record_key, source_key: a.record_key, synced_at: '' };
        for (const f of map.fields) if (f.direction !== 'target_to_source') data[f.field] = sv(a[f.field]);
        for (const k of map.keys) if (data[k] === undefined) data[k] = sv(a[k]);
        creates.push(data); }
      continue; }
    const b = T[m.right_keys[0]];
    for (const f of map.fields) { const va = sv(a[f.field]), vb = sv(b[f.field]);
      if (same(f.field, va, vb)) continue;
      let to = '';
      if (f.direction === 'source_to_target') to = va === '' ? '' : 'target';
      else if (f.direction === 'target_to_source') to = vb === '' ? '' : 'source';
      else { const w = f.winner || 'person';
        if (va === '' || vb === '') to = va === '' ? 'source' : 'target';
        else if (w === 'source') to = 'target'; else if (w === 'target') to = 'source';
        else if (w === 'newest') { const ta = Date.parse(a.updated_at || 0) || 0, tb = Date.parse(b.updated_at || 0) || 0; to = ta === tb ? 'person' : ta > tb ? 'target' : 'source'; }
        else to = 'person'; }
      if (to === 'person') { conflicts.push({ source: a.record_key, target: b.record_key, field: f.field, source_value: va, target_value: vb, why: `both changed; the map says ${f.winner || 'person'} decides` }); continue; }
      if (!to) continue;
      const rec = to === 'target' ? b : a; const val = to === 'target' ? va : vb;
      changes.push({ side: to, record_key: rec.record_key, field: f.field, old: sv(rec[f.field]), new: val,
        why: f.direction === 'both' ? `both sides differ; ${f.winner} wins` : `${f.direction.replace(/_/g, ' ')}` }); } }
  // A target record already named in a duplicate report is not also 'missing in the source'.
  const used = new Set(matches.filter(m => m.status !== 'unmatched').flatMap(m => m.right_keys));
  const missing_in_source = tgt.filter(r => !used.has(r.record_key) && !creates.some(c => c.record_key === r.record_key)).map(r => r.record_key);
  return { changes, creates, conflicts, duplicates, missing_in_source };
};
"""


def sub10(base):
    w = WF("OPS1_SUB_10", "OPS1 SUB 10 Sync One Map", "SUB", SYSTEM,
           "Syncs one pair of tools by its field map: finds the same record on both sides by key (CORE SUB 70), copies "
           "each field the way the map says, creates a missing record in the target, logs every change, and reports "
           "conflicts the map leaves to a person, duplicates and records missing in the source. Never deletes. In dry "
           "run it only returns the list of changes.", folder=FOLDER, tables=["ops_contacts_crm", "ops_contacts_books", "ops_sync_log", "core_run_log"])
    start(w)
    code(w, "Pick the map", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const maps = (ctx.settings.sync || {}).maps || [];
  const map = maps.find(m => m.name === (ctx.map_name || r.map)) || maps[0];
  if (!map) throw new Error('OPS1: settings.sync.maps is empty');
  ctx.map = map; ctx.only_keys = Array.isArray(r.record_keys) ? r.record_keys.map(String) : null;
  ctx.store_request = { action: 'list', table: map.source, limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Source records", "CORE_SUB_63")
    code(w, "Ask for target", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._src = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: ctx.map.target, limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Target records", "CORE_SUB_63")
    code(w, "Ask for matches", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._tgt = (ctx.store_result || {}).rows || [];
  const left = ctx.only_keys ? ctx._src.filter(r => ctx.only_keys.includes(String(r.record_key))) : ctx._src;
  // Duplicates on the source side are found against the whole source, so a change event cannot hide them.
  ctx._left_keys = left.map(r => r.record_key);
  ctx.match_request = { mode: 'keys', keys: ctx.map.keys, left: ctx._src, right: ctx._tgt };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Match", "CORE_SUB_70")
    code(w, "Plan the changes", SYNC_JS + r"""
const ctx = Object.assign({}, $input.first().json); const keep = new Set(ctx._left_keys);
const plan = planSync(ctx.map, ctx._src, ctx._tgt, ctx.matches.filter(m => keep.has(m.left_key)));
if (ctx.only_keys) plan.missing_in_source = [];
ctx.plan = plan; const run = 'SYNC-' + String(ctx.now || '').replace(/[^0-9]/g, '').slice(0, 14);
// One update per record (all its fields), one insert per created record, one log row per field change.
const by = {}; for (const c of plan.changes) { const k = c.side + '|' + c.record_key; (by[k] = by[k] || { side: c.side, record_key: c.record_key, data: {} }).data[c.field] = c.new; }
const writes = Object.values(by).map(u => ({ action: 'update', table: u.side === 'target' ? ctx.map.target : ctx.map.source, data: Object.assign({ record_key: u.record_key, synced_at: ctx.now }, u.data) }))
  .concat(plan.creates.map(d => ({ action: 'insert', table: ctx.map.target, data: Object.assign({}, d, { synced_at: ctx.now, updated_at: ctx.now }) })))
  .concat(plan.changes.map((c, i) => ({ action: 'insert', table: 'sync_log', data: { record_key: `${run}-${i}`, run, map: ctx.map.name, side: c.side, target_key: c.record_key, field: c.field, old: c.old, new: c.new, action: 'update', why: c.why, at: ctx.now } })))
  .concat(plan.creates.map((d, i) => ({ action: 'insert', table: 'sync_log', data: { record_key: `${run}-c${i}`, run, map: ctx.map.name, side: 'target', target_key: d.record_key, field: '*', old: '', new: d.source_key, action: 'create', why: 'no match in the target', at: ctx.now } })));
const doWrite = !ctx.settings.dry_run || ctx.test_mode === true; ctx.wrote = doWrite;
delete ctx._src; delete ctx._tgt; delete ctx.matches; delete ctx.match_summary;
const list = doWrite && writes.length ? writes : [{ action: 'find', table: 'sync_log', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Write", "CORE_SUB_63", each=True)
    code(w, "Report", r"""
const ctx = Object.assign({}, $('Plan the changes').first().json); const p = ctx.plan;
const lines = [].concat(p.conflicts.map(c => `- conflict ${c.source} / ${c.target}: ${c.field} is "${c.source_value}" here and "${c.target_value}" there (${c.why})`),
  p.duplicates.map(d => `- duplicate: ${d.source} -> ${[].concat(d.target).join(', ')} (${d.why})`), p.missing_in_source.map(k => `- in ${ctx.map.target} but not in ${ctx.map.source}: ${k} (not deleted)`));
ctx.alert = lines.length ? { kind: 'info', title: `Sync ${ctx.map.name}: ${p.conflicts.length} conflicts, ${p.duplicates.length} duplicates, ${p.missing_in_source.length} missing`, text: lines.join('\n') } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; const p = ctx.plan;
  ctx.result = { status: 'done', map: ctx.map.name, wrote: ctx.wrote, changes: p.changes, creates: p.creates.map(c => c.record_key), conflicts: p.conflicts, duplicates: p.duplicates,
    missing_in_source: p.missing_in_source, deletes: 0 };
  ctx.path = `sync:${p.changes.length}:${p.creates.length}`; ctx.record_id = ctx.map.name; delete ctx.alert; delete ctx.plan; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Pick the map", "Source records", "Ask for target", "Target records", "Ask for matches", "Match", "Plan the changes",
            "Write", "Report", "Tell a person", "Build result", "Write run log", "Return")
    w.step("READ AND MATCH", "Both sides of the map; the same record found by key, in the map's order (CORE SUB 70).",
           "settings.sync.maps, the two tables", "input",
           [["Start", "Pick the map", "Source records", "Ask for target", "Target records", "Ask for matches", "Match"]])
    w.step("CHANGE, LOG AND REPORT", "Each field the way the map says; missing records created in the target; a log row per change; "
                                     "conflicts, duplicates and missing records reported. Never a delete.",
           "Table ops_sync_log, settings.alert", "write",
           [["Plan the changes", "Write", "Report", "Tell a person", "Build result", "Write run log", "Return"]])
    return w


def sub11(base):
    w = WF("OPS1_SUB_11", "OPS1 SUB 11 All Maps", "SUB", SYSTEM,
           "Runs OPS1 SUB 10 once for every map in settings.sync.maps and returns one line per map.", folder=FOLDER, tables=["core_run_log"])
    start(w)
    code(w, "One item per map", r"""
const ctx = $input.first().json; const maps = (ctx.settings.sync || {}).maps || [];
return maps.map(m => ({ json: Object.assign({}, ctx, { map_name: m.name }) }));
""")
    run_sub(w, "Sync each map", "OPS1_SUB_10", each=True)
    code(w, "Return", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {});
ctx.result = { status: 'done', maps: outs.map(o => o.result) }; return [{ json: ctx }];
""", notes="Ending. ctx.result.maps.")
    w.chain("Start", "One item per map", "Sync each map", "Return")
    w.step("EVERY MAP", "One run of OPS1 SUB 10 per map.", "settings.sync.maps", "logic", [["Start", "One item per map", "Sync each map", "Return"]])
    return w


def build_ops1(base):
    s = settings_for(base, SYSTEM, TABLES, {}, sync=SYNC)
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Online store", signature="Team Kaveri Home Store")
    nightly = {"make": lambda w: schedule(w, "Each night", "40 1 * * *", notes="01:40 every night (instance time zone)."),
               "channel": "schedule", "what": "Each night: every map, all records", "needs": "Nothing"}
    hook = {"make": lambda w: webhook(w, "Record changed", "ops1-changed", respond="onReceived", auth=True),
            "channel": "webhook", "what": "The source tool says records changed: {map, record_keys}", "needs": "Header Auth 'AutoFlow Intake Key'"}
    subs = [sub10(base), sub11(base)]
    m1 = main("OPS1_MAIN_01", "OPS1 MAIN 01 Nightly Sync", SYSTEM,
              "Every night syncs each pair of tools by its field map: copies changes, creates missing records in the target, "
              "logs every change and reports conflicts, duplicates and missing records. Never deletes.",
              FOLDER, s, "OPS1_SUB_11", [nightly], "ops1-main01-test", "Body: {now}.")
    m2 = main("OPS1_MAIN_02", "OPS1 MAIN 02 Record Changed", SYSTEM,
              "When the source tool reports changed records, syncs those records at once by the map.", FOLDER, s, "OPS1_SUB_10",
              [hook], "ops1-main02-test", "Body: {map, record_keys, now}.")
    return subs + [m1, m2]
