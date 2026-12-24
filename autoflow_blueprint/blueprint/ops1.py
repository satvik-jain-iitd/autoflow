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
    code(w, "Choose two lists", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const maps = (ctx.settings.sync || {}).maps || [];
  const map = maps.find(m => m.name === (ctx.map_name || r.map)) || maps[0];
  if (!map) throw new Error('OPS1: settings.sync.maps is empty');
  ctx.map = map; ctx.only_keys = Array.isArray(r.record_keys) ? r.record_keys.map(String) : null;
  ctx.store_request = { action: 'list', table: map.source, limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Open the first", "CORE_SUB_63")
    code(w, "Ask for the second", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._src = (ctx.store_result || {}).rows || [];
  ctx.store_request = { action: 'list', table: ctx.map.target, limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Open the second", "CORE_SUB_63")
    code(w, "Prepare to match", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._tgt = (ctx.store_result || {}).rows || [];
  const left = ctx.only_keys ? ctx._src.filter(r => ctx.only_keys.includes(String(r.record_key))) : ctx._src;
  // Duplicates on the source side are found against the whole source, so a change event cannot hide them.
  ctx._left_keys = left.map(r => r.record_key);
  ctx.match_request = { mode: 'keys', keys: ctx.map.keys, left: ctx._src, right: ctx._tgt };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Match the people", "CORE_SUB_70")
    code(w, "List what to change", SYNC_JS + r"""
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
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "List the odd ones", r"""
const ctx = Object.assign({}, $('List what to change').first().json); const p = ctx.plan;
const lines = [].concat(p.conflicts.map(c => `- conflict ${c.source} / ${c.target}: ${c.field} is "${c.source_value}" here and "${c.target_value}" there (${c.why})`),
  p.duplicates.map(d => `- duplicate: ${d.source} -> ${[].concat(d.target).join(', ')} (${d.why})`), p.missing_in_source.map(k => `- in ${ctx.map.target} but not in ${ctx.map.source}: ${k} (not deleted)`));
ctx.alert = lines.length ? { kind: 'info', title: `Sync ${ctx.map.name}: ${p.conflicts.length} conflicts, ${p.duplicates.length} duplicates, ${p.missing_in_source.length} missing`, text: lines.join('\n') } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; const p = ctx.plan;
  ctx.result = { status: 'done', map: ctx.map.name, wrote: ctx.wrote, changes: p.changes, creates: p.creates.map(c => c.record_key), conflicts: p.conflicts, duplicates: p.duplicates,
    missing_in_source: p.missing_in_source, deletes: 0 };
  ctx.path = `sync:${p.changes.length}:${p.creates.length}`; ctx.record_id = ctx.map.name; delete ctx.alert; delete ctx.plan; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Choose two lists", "Open the first", "Ask for the second", "Open the second", "Prepare to match", "Match the people", "List what to change",
            "Save the changes", "List the odd ones", "Tell the team", "Build result", "Write run log", "Return")
    w.here = {"from": "The night run, or a change in one tool, starts this.", "job": "We make two customer lists say the same thing.",
              "person": ["Put the two lists side by side.", "Find the same person in both lists.", "Copy what is new, and ask when you are not sure."],
              "back": "The result goes back: what we copied, and what a person must look at.", "example": "Imran Kulkarni has a new phone number in the sales list.",
              "people": "If both lists changed the same thing, a person decides. We never delete anyone from a list."}
    w.example = {"case": "ops1_night", "call": 0}
    w.step("PUT THE LISTS SIDE BY SIDE", ["One list is in the sales tool, and one is in the books.", "We find the same person by email, phone or tax number.", "The same number written in another way still counts as the same."],
           "settings.sync.maps (source, target, keys). Tables ops_contacts_crm, ops_contacts_books. CORE SUB 70 (keys mode).", "input",
           [["Start", "Choose two lists", "Open the first", "Ask for the second", "Open the second", "Prepare to match", "Match the people"]],
           like="You lay two address books next to each other.", comes_in=["The night run, for the pair \"{in.map_name|words}\"."], card=["People found in both lists: {out.match_summary.sure}.", "Only in the first list: {out.match_summary.unmatched}."])
    w.step("COPY WHAT IS NEW", ["For each field, a rule says which list is right.", "We copy the new value to the other list.", "A person who is in the first list only is added to the second.", "If both lists changed, we copy nothing and ask the team.", "We note each change, with the old value."],
           "settings.sync.maps.fields (direction, winner), settings.dry_run. Table ops_sync_log. CORE SUB 61, CORE SUB 62.", "write",
           [["List what to change", "Save the changes", "List the odd ones", "Tell the team", "Build result", "Write run log", "Return"]],
           like="You copy the new number into the other book.", card=["Copied: the {out.result.changes.0.field}, from {out.result.changes.0.old} to {out.result.changes.0.new}.", "People added: {out.result.creates|count}. Questions for the team: {out.result.conflicts|count}. Deleted: {out.result.deletes}."])
    return w


def sub11(base):
    w = WF("OPS1_SUB_11", "OPS1 SUB 11 All Maps", "SUB", SYSTEM,
           "Runs OPS1 SUB 10 once for every map in settings.sync.maps and returns one line per map.", folder=FOLDER, tables=["core_run_log"])
    start(w)
    code(w, "Take each pair", r"""
const ctx = $input.first().json; const maps = (ctx.settings.sync || {}).maps || [];
return maps.map(m => ({ json: Object.assign({}, ctx, { map_name: m.name }) }));
""")
    run_sub(w, "Compare one pair", "OPS1_SUB_10", each=True)
    code(w, "Return", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || {});
ctx.result = { status: 'done', maps: outs.map(o => o.result) }; return [{ json: ctx }];
""", notes="Ending. ctx.result.maps.")
    w.chain("Start", "Take each pair", "Compare one pair", "Return")
    w.here = {"from": "The night run asks us to compare all the lists.", "job": "We go through each pair of lists, one after another.",
              "person": ["Take one pair of lists, and make them the same.", "Then take the next pair."], "back": "The result goes back, with one line for each pair.",
              "example": "The sales list and the books are one pair.", "people": "If both lists changed the same thing, a person decides."}
    w.example = {"case": "ops1_night", "call": 0}
    w.step("COMPARE EACH PAIR", ["The settings say which lists belong together.", "Each pair is done on its own.", "At the end we put all the results in one list."],
           "settings.sync.maps. OPS1 SUB 10 once per map.", "logic", [["Start", "Take each pair", "Compare one pair", "Return"]],
           like="You take the first two address books from the pile.", comes_in=["The night run, on {in.now|when}."], card=["Pairs compared: {out.result.maps|count}.", "In the first pair, {out.result.maps.0.changes|count} things were copied."])
    return w


def build_ops1(base):
    s = settings_for(base, SYSTEM, TABLES, {}, sync=SYNC)
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Online store", signature="Team Kaveri Home Store")
    nightly = {"make": lambda w: schedule(w, "Each night", "40 1 * * *", notes="01:40 every night (time zone of the business, in the workflow settings)."),
               "channel": "schedule", "what": "Each night: every map, all records", "needs": "Nothing"}
    hook = {"make": lambda w: webhook(w, "Record changed", "ops1-changed", respond="onReceived", auth=True),
            "channel": "webhook", "what": "The source tool says records changed: {map, record_keys}", "needs": "Header Auth 'AutoFlow Intake Key'"}
    subs = [sub10(base), sub11(base)]
    m1 = main("OPS1_MAIN_01", "OPS1 MAIN 01 Nightly Sync", SYSTEM,
              "Every night syncs each pair of tools by its field map: copies changes, creates missing records in the target, "
              "logs every change and reports conflicts, duplicates and missing records. Never deletes.",
              FOLDER, s, "OPS1_SUB_11", [nightly], "ops1-main01-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each night we make sure that our customer lists say the same thing.", "person": ["Start at night, when nobody is working in the lists.", "Ask the list desk to compare each pair of lists."],
                            "example": "Imran Kulkarni has a new phone number in the sales list.", "people": "If both lists changed the same thing, a person decides. We never delete anyone from a list."},
                  "case": "ops1_night", "title": "START EACH NIGHT", "desk": "Run the list desk", "like": "You do this job when the office is quiet.",
                  "what": ["A clock starts this workflow each night.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 40 1 * * *.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE LIST DESK", "like": "You ask someone to compare the address books.",
                           "what": ["We start a note with the time and all the settings.", "The desk compares the lists and copies what is new.", "Its result comes back here at the end."], "card": ["Pairs compared: {out.result.maps|count}.", "In the first pair, {out.result.maps.0.changes|count} things were copied."]}})
    m2 = main("OPS1_MAIN_02", "OPS1 MAIN 02 Record Changed", SYSTEM,
              "When the source tool reports changed records, syncs those records at once by the map.", FOLDER, s, "OPS1_SUB_10",
              [hook], "ops1-main02-test", "Body: {map, record_keys, now}.",
              reader={
                  "story": {"job": "When a customer changes in one tool, we change the other tool right away.", "person": ["Take the message from the tool.", "Ask the list desk to copy the change."],
                            "example": "Asha Iyer gets a new phone number in the sales list.", "people": "If both lists changed the same thing, a person decides. We never delete anyone from a list."},
                  "case": "ops1_changed", "title": "TAKE THE NEWS", "desk": "Run the list desk", "like": "You hear that a customer has a new phone number.",
                  "what": ["The sales tool tells us which customer has changed.", "We then look only at that customer, not at the whole list."], "needs": "Webhook POST ops1-changed {map, record_keys}, Header Auth 'AutoFlow Intake Key'.",
                  "comes_in": ["A message about customer {in.body.record_keys.0}."], "card": ["The message goes on as it came, about {out.body.record_keys|count} customer."],
                  "hand": {"title": "HAND OVER TO THE LIST DESK", "like": "You ask someone to write it in the other book.",
                           "what": ["We start a note with the message and all the settings.", "The desk copies the change to the other list.", "Its result comes back here at the end."], "card": ["Copied: the {out.result.changes.0.field}, now {out.result.changes.0.new}."]}})
    return subs + [m1, m2]
