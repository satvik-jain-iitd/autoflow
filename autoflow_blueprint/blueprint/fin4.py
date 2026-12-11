"""
fin4.py - FIN-4 Payments matched (TUC sheet v1, wave 3).

Expert method: an accountant takes the bank statement and the gateway settlements and matches them to open invoices in
rounds: an exact amount with the invoice number or UTR in the narration first, then the amount with the customer's
name, then the harder cases. Indian business customers often pay short by the TDS they deducted, gateways pay net of
their fee, and one transfer can cover several invoices. Anything they cannot explain goes on a short list for a person;
they never force a match.
The workflow matches with a score and a reason (CORE SUB 70). Sure matches update the invoice (paid or part paid), which
stops FIN-1's chase for it. Maybes and leftovers wait for a person, in one list. No money moves.
  FIN4 MAIN 01 Statement Upload   upload form (CSV or Excel) or the test webhook -> FIN4 SUB 10
  FIN4 MAIN 02 Person Decides     form: confirm a maybe (invoice numbers) or mark a line 'not a customer payment' -> FIN4 SUB 11
  FIN4 MAIN 03 Gateway Payment    ALT: a Razorpay 'payment.captured' event becomes one line -> FIN4 SUB 10
The month-end summary arrives with CORE SUB 67 Report Builder (wave 4); until then the person list is the summary.
"""
from lib import WF, code, if_, noop, run_sub, start, switch, webhook, form_trigger
from sysbase import settings_for, main

SYSTEM = "FIN-4"
FOLDER = "Blueprint / FIN-4 Payments Matched"
TABLES = {"payments": "fin_payments", "invoices": "fin_invoices"}
N = None

MATCHING = {
    "tolerance": 1, "gst_rate": 18, "tds_rates": [10, 2], "fee_rate": 2, "fee_gst": 18, "name_min": 0.6,
    "gateway_words": "razorpay|rzp|payu|cashfree|stripe|paytm|ccavenue|phonepe pg",
    "_doc": "tolerance in rupees. tds_rates: the TDS rates your customers deduct, in percent of the value before GST "
            "(10 for professional fees, 2 for contract work). fee_rate and fee_gst: the gateway's fee and the GST on it. "
            "name_min: the share of the customer's name words that must appear in the narration.",
}

READ_JS = r"""
// Bank statements differ by bank: the columns are found by their names. Only money in (credits) is kept.
const pick = (keys, res) => keys.find(k => res.some(re => re.test(k)));
const amt = (x) => { const s = String(x ?? '').replace(/,/g, '').trim(); if (!s || s === '-') return 0; const n = Number(s.replace(/[^0-9.\-]/g, '')); return isFinite(n) ? Math.round(n * 100) / 100 : 0; };
const MON = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
const day = (s) => { s = String(s || '').trim(); let m = s.match(/^(\d{4})-(\d{2})-(\d{2})/); if (m) return `${m[1]}-${m[2]}-${m[3]}`;
  m = s.match(/^(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{2,4})/); if (m) { const y = m[3].length === 2 ? '20' + m[3] : m[3]; return `${y}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}`; }
  m = s.match(/^(\d{1,2})[\s\-]([A-Za-z]{3})[a-z]*[\s\-,]+(\d{2,4})/); if (m && MON[m[2].toLowerCase()]) { const y = m[3].length === 2 ? '20' + m[3] : m[3]; return `${y}-${String(MON[m[2].toLowerCase()]).padStart(2, '0')}-${m[1].padStart(2, '0')}`; }
  return s.slice(0, 10); };
const hash = (s) => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) >>> 0; return h.toString(36); };
const cleanLines = (rows, source) => {
  if (!rows.length) return [];
  const keys = Object.keys(rows[0]);
  const kDate = pick(keys, [/^(txn|transaction|tran)\.? ?date/i, /^date$/i, /date/i]);
  const kNarr = pick(keys, [/narration|description|particulars|remarks|details/i]);
  const kRef = pick(keys, [/utr|ref|chq|cheque/i]);
  const kCr = pick(keys, [/deposit|credit|cr\.? ?amount|amount ?\(?cr|^cr$/i]);
  const kDr = pick(keys, [/withdrawal|debit|dr\.? ?amount|amount ?\(?dr|^dr$/i]);
  const kAmt = pick(keys, [/^amount|amount \(inr\)|txn amount/i]); const kType = pick(keys, [/^(cr\/dr|dr\/cr|type)$/i]);
  return rows.map(r => { let credit = kCr ? amt(r[kCr]) : 0;
    if (!kCr && kAmt) { const t = String(r[kType] || '').toLowerCase(); credit = (!kType || /^c/.test(t)) ? amt(r[kAmt]) : 0; if (kDr && amt(r[kDr]) > 0) credit = 0; }
    const narration = String(r[kNarr] || '').trim(); const ref = String(r[kRef] || '').trim(); const date = day(r[kDate]);
    return { record_key: 'PAY-' + hash(`${date}|${credit}|${narration}|${ref}`), date, amount: credit, narration, ref, payer: String(r.payer || ''), source: r.source || source || 'bank' }; })
    .filter(l => l.amount > 0);
};
"""


def sub10(base):
    w = WF("FIN4_SUB_10", "FIN4 SUB 10 Match Statement", "SUB", SYSTEM,
           "Reads a bank statement or gateway lines, keeps the money in, drops lines already imported, matches the rest to "
           "open invoices (CORE SUB 70), marks sure matches paid or part paid on the invoice (with TDS and fee), saves every "
           "line with its status and reason, and sends a person one list of the maybes and leftovers.",
           folder=FOLDER, tables=["fin_payments", "fin_invoices", "core_run_log"])
    start(w)
    code(w, "Is there a file?", r"""
// The upload form gives the file as binary; the test webhook and the gateway event give lines in raw.
return $input.all().map((item) => { const ctx = item.json; const b = item.binary || {}; const k = Object.keys(b)[0];
  ctx.file_kind = k ? (/\.xlsx?$/i.test(b[k].fileName || '') ? 'xlsx' : 'csv') : 'none';
  return { json: ctx, binary: k ? { data: b[k] } : undefined }; });
""")
    switch(w, "Which file?", "={{ $json.file_kind }}", ["csv", "xlsx", "none"], fallback=False)
    w.add("Read CSV", "n8n-nodes-base.extractFromFile", 1, {"operation": "csv", "binaryPropertyName": "data", "options": {"headerRow": True}},
          notes="One item per statement row, with the bank's own column names.")
    w.add("Read Excel", "n8n-nodes-base.extractFromFile", 1, {"operation": "xlsx", "binaryPropertyName": "data", "options": {"headerRow": True}},
          notes="One item per statement row, with the bank's own column names.")
    noop(w, "Lines in the request", notes="Lane node: test lines, or one gateway event.")
    code(w, "Clean the lines", READ_JS + r"""
const ctx = Object.assign({}, $('Is there a file?').first().json); const raw = ctx.raw || {};
let rows;
if (ctx.file_kind === 'none') {
  // ALT gateway event: one captured payment becomes one line (source gateway, net of fee arrives later in the settlement).
  const e = ((raw.payload || {}).payment || {}).entity;
  rows = e ? [{ date: new Date((e.created_at || 0) * 1000).toISOString().slice(0, 10), narration: `RAZORPAY ${e.id} ${e.description || ''} ${(e.notes || {}).invoice_no || ''}`, amount: (e.amount || 0) / 100, ref: e.id, payer: e.email || '', source: 'gateway' }]
    : (raw.lines || []);
} else rows = $input.all().map(x => x.json);
ctx.lines = cleanLines(rows, ctx.file_kind === 'none' ? (raw.source || 'bank') : 'bank');
ctx.store_request = { action: 'list', table: 'payments', limit: 100000 };
return [{ json: ctx }];
""")
    run_sub(w, "Imported before", "CORE_SUB_63")
    code(w, "Ask for invoices", r"""
return $input.all().map((item) => { const ctx = item.json; const have = new Set(((ctx.store_result || {}).rows || []).map(r => r.record_key));
  ctx.repeat_lines = ctx.lines.filter(l => have.has(l.record_key)).length; ctx.lines = ctx.lines.filter(l => !have.has(l.record_key));
  ctx.store_request = { action: 'list', table: 'invoices', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Open invoices", "CORE_SUB_63")
    code(w, "Ask for matches", r"""
return $input.all().map((item) => { const ctx = item.json; const inv = (ctx.store_result || {}).rows || [];
  ctx._invoices = inv; ctx.match_request = { mode: 'payments', left: ctx.lines, right: inv, rules: ctx.settings.matching || {} };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Match", "CORE_SUB_70")
    code(w, "Plan the writes", r"""
// Every line is saved with its status and reason. A sure match adds cash, TDS and fee to the invoice's paid amount;
// balance 0 (within the tolerance) is paid, otherwise part paid. FIN-1 stops chasing a paid invoice.
const ctx = Object.assign({}, $input.first().json); const tol = Number((ctx.settings.matching || {}).tolerance ?? 1);
const num = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.\-]/g, '')); return isFinite(n) ? n : 0; }; const r2 = (x) => Math.round(x * 100) / 100;
const byLine = Object.fromEntries(ctx.lines.map(l => [l.record_key, l])); const inv = Object.fromEntries((ctx._invoices || []).map(I => [I.record_key, I]));
const ups = {}; const writes = [];
for (const m of ctx.matches) { const l = byLine[m.left_key];
  const tds = r2((m.parts || []).reduce((a, p) => a + Number(p.tds || 0), 0)); const fee = r2((m.parts || []).reduce((a, p) => a + Number(p.fee || 0), 0));
  writes.push({ action: 'insert', table: 'payments', data: { record_key: l.record_key, date: l.date, amount: String(l.amount), payer: l.payer || '', narration: l.narration.slice(0, 500),
    ref: l.ref, source: l.source, match_status: m.status, invoice_keys: m.right_keys.join(','), score: String(m.score), reason: m.reason.slice(0, 500),
    tds: String(tds), fee: String(fee), person_status: m.status === 'sure' ? '' : 'to check', imported_at: ctx.now } });
  if (m.status !== 'sure') continue;
  for (const p of m.parts) { const I = inv[p.key]; const u = ups[p.key] || (ups[p.key] = { paid: num(I.paid_amount), tds: num(I.tds_deducted), fee: num(I.fee), refs: I.payment_refs ? String(I.payment_refs).split(',') : [] });
    u.paid = r2(u.paid + Number(p.cash || 0) + Number(p.tds || 0) + Number(p.fee || 0)); u.tds = r2(u.tds + Number(p.tds || 0)); u.fee = r2(u.fee + Number(p.fee || 0)); u.refs.push(l.record_key); } }
for (const [k, u] of Object.entries(ups)) { const I = inv[k]; const left = r2(num(I.amount) - u.paid);
  writes.push({ action: 'update', table: 'invoices', data: { record_key: k, paid_amount: String(u.paid), tds_deducted: String(u.tds), fee: String(u.fee),
    status: left <= tol ? 'paid' : 'part_paid', paid_at: ctx.now, payment_refs: u.refs.join(','), updated_at: ctx.now } }); }
ctx.plan = { lines: ctx.lines.length, invoices_updated: Object.keys(ups).length };
const doWrite = !ctx.settings.dry_run || ctx.test_mode === true;
delete ctx._invoices;
const list = doWrite && writes.length ? writes : [{ action: 'find', table: 'payments', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "List for a person", r"""
// One message: every maybe with its candidates and reason, then every leftover. Nothing is left out.
const ctx = Object.assign({}, $('Plan the writes').first().json); const byLine = Object.fromEntries(ctx.lines.map(l => [l.record_key, l]));
const maybe = ctx.matches.filter(m => m.status === 'maybe'); const left = ctx.matches.filter(m => m.status === 'unmatched');
const line = (m) => { const l = byLine[m.left_key]; return `${l.date} Rs ${l.amount} "${l.narration.slice(0, 60)}" [${l.record_key}]`; };
const text = (maybe.length ? 'To confirm:\n' + maybe.map(m => `- ${line(m)} -> ${m.right_keys.join(', ')}: ${m.reason}`).join('\n') : '') +
  (left.length ? '\n\nNot matched:\n' + left.map(m => `- ${line(m)}: ${m.reason}`).join('\n') : '');
ctx.person_list = { maybe: maybe.map(m => m.left_key), unmatched: left.map(m => m.left_key) };
ctx.alert = maybe.length + left.length ? { kind: 'info', title: `Bank lines to check: ${maybe.length} to confirm, ${left.length} not matched`, text: text.trim() + '\n\nUse the Person Decides form for each.' } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: 'done', lines: ctx.plan.lines, repeat_lines: ctx.repeat_lines || 0, summary: ctx.match_summary, invoices_updated: ctx.plan.invoices_updated,
    matches: ctx.matches.map(m => ({ line: m.left_key, status: m.status, invoices: m.right_keys, score: m.score, reason: m.reason, parts: m.parts })), person_list: ctx.person_list };
  ctx.path = 'match:' + ctx.plan.lines; ctx.record_id = String(ctx.now || '').slice(0, 10); delete ctx.alert; delete ctx.matches; delete ctx.lines; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Is there a file?", "Which file?")
    w.link("Which file?", "Read CSV", 0)
    w.link("Which file?", "Read Excel", 1)
    w.link("Which file?", "Lines in the request", 2)
    for n in ("Read CSV", "Read Excel", "Lines in the request"):
        w.link(n, "Clean the lines")
    w.chain("Clean the lines", "Imported before", "Ask for invoices", "Open invoices", "Ask for matches", "Match", "Plan the writes", "Save",
            "List for a person", "Tell a person", "Build result", "Write run log", "Return")
    w.step("READ", "CSV or Excel from the form (columns found by name), or lines from the test or a gateway event. Money in only.",
           "An uploaded statement", "input",
           [["Start", "Is there a file?", "Which file?", "Read CSV", "Clean the lines"], [N, N, N, "Read Excel", N], [N, N, N, "Lines in the request", N]], grid=True)
    w.step("MATCH", "Drops lines imported before; open invoices; CORE SUB 70 with the TDS rates, the gateway fee and the tolerance.",
           "settings.matching, Tables fin_payments, fin_invoices", "logic",
           [["Imported before", "Ask for invoices", "Open invoices", "Ask for matches", "Match"]])
    w.step("SAVE AND LIST", "Every line saved with its status and reason; sure matches update the invoice; one list for a person.",
           "Tables fin_payments, fin_invoices, settings.alert", "write",
           [["Plan the writes", "Save", "List for a person", "Tell a person", "Build result", "Write run log", "Return"]])
    return w


def sub11(base):
    w = WF("FIN4_SUB_11", "FIN4 SUB 11 Person Decides", "SUB", SYSTEM,
           "A person settles one bank line: confirms it against one or more invoices (the invoice is marked paid or part paid) "
           "or marks it as not a customer payment. The line keeps who decided.", folder=FOLDER, tables=["fin_payments", "fin_invoices"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.decision = { line: String(r.line || r['Bank line'] || '').trim(), invoices: String(r.invoices || r['Invoice numbers (comma)'] || '').split(',').map(x => x.trim()).filter(Boolean),
    not_ours: /^(y|yes|true|1)$/i.test(String(r.not_ours || r['Not a customer payment'] || '')), by: String(r.by || r['Your name'] || 'person') };
  ctx.store_request = { action: 'find', table: 'payments', where: [{ field: 'record_key', value: ctx.decision.line || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "The line", "CORE_SUB_63")
    code(w, "Ask for invoices", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._line = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.store_request = { action: 'list', table: 'invoices', limit: 100000 }; return { json: ctx }; });
""")
    run_sub(w, "Invoices", "CORE_SUB_63")
    code(w, "Plan", r"""
// The person's invoices get the line's amount in order of their balance; the last one takes what is left.
const ctx = Object.assign({}, $input.first().json); const L = ctx._line; const d = ctx.decision; const inv = (ctx.store_result || {}).rows || [];
const num = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.\-]/g, '')); return isFinite(n) ? n : 0; }; const r2 = (x) => Math.round(x * 100) / 100;
const writes = []; let status = '';
if (!L) status = 'no such line';
else if (d.not_ours) { status = 'not a customer payment'; writes.push({ action: 'update', table: 'payments', data: { record_key: L.record_key, match_status: 'not_customer', person_status: 'done by ' + d.by } }); }
else { const pick = d.invoices.map(no => inv.find(I => String(I.invoice_no).toUpperCase() === no.toUpperCase() || I.record_key === no)).filter(Boolean);
  if (!pick.length || pick.length !== d.invoices.length) status = 'invoice not found';
  else { let rest = num(L.amount) + num(L.tds) + num(L.fee);
    pick.forEach((I, i) => { const bal = r2(num(I.amount) - num(I.paid_amount)); const take = i === pick.length - 1 ? rest : Math.min(bal, rest); rest = r2(rest - take);
      const paid = r2(num(I.paid_amount) + take); writes.push({ action: 'update', table: 'invoices', data: { record_key: I.record_key, paid_amount: String(paid),
        status: num(I.amount) - paid <= 1 ? 'paid' : 'part_paid', paid_at: ctx.now, payment_refs: [I.payment_refs, L.record_key].filter(Boolean).join(','), updated_at: ctx.now } }); });
    writes.push({ action: 'update', table: 'payments', data: { record_key: L.record_key, match_status: 'confirmed', invoice_keys: pick.map(I => I.record_key).join(','), person_status: 'done by ' + d.by } });
    status = 'confirmed'; } }
ctx.result = { status, line: d.line, invoices: d.invoices };
const list = writes.length ? writes : [{ action: 'find', table: 'payments', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.store_result; delete ctx._line;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "Return", "return [{ json: Object.assign({}, $('Plan').first().json, { store_request: undefined }) }];", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "The line", "Ask for invoices", "Invoices", "Plan", "Save", "Return")
    w.step("DECIDE", "Confirm against invoices (paid or part paid) or mark not a customer payment.", "Tables fin_payments, fin_invoices", "write",
           [["Start", "Read the form", "The line", "Ask for invoices", "Invoices", "Plan", "Save", "Return"]])
    return w


def build_fin4(base):
    s = settings_for(base, SYSTEM, TABLES, {}, matching=MATCHING)
    s["business"] = dict(base["business"], name="Mehta and Co, Chartered Accountants", industry="Accounting firm", signature="Team Mehta and Co")
    upload = {"make": lambda w: form_trigger(w, "Statement upload form", "fin4-statement", "Upload a bank statement",
                                             "CSV or Excel from your bank. Lines already imported are skipped.",
                                             [{"fieldLabel": "Statement", "fieldType": "file", "acceptFileTypes": ".csv,.xls,.xlsx", "requiredField": True}]),
              "channel": "form", "what": "Someone uploads a statement", "needs": "Nothing"}
    decide = {"make": lambda w: form_trigger(w, "Person decides form", "fin4-decide", "Settle a bank line",
                                             "Confirm a line against invoices, or mark it as not a customer payment.",
                                             [{"fieldLabel": "Bank line", "requiredField": True, "placeholder": "PAY-..."},
                                              {"fieldLabel": "Invoice numbers (comma)"}, {"fieldLabel": "Not a customer payment", "placeholder": "yes"},
                                              {"fieldLabel": "Your name", "requiredField": True}]),
              "channel": "form", "what": "A person settles one line", "needs": "Nothing"}
    gw = {"make": lambda w: webhook(w, "ALT: Gateway payment", "fin4-gateway", respond="onReceived", auth=True),
          "channel": "webhook", "what": "ALT: a Razorpay payment.captured event", "needs": "Header Auth 'AutoFlow Intake Key'"}
    subs = [sub10(base), sub11(base)]
    m1 = main("FIN4_MAIN_01", "FIN4 MAIN 01 Statement Upload", SYSTEM,
              "When a bank statement is uploaded, matches the money in to open invoices (sure, maybe or not matched, each with "
              "a reason), marks sure matches paid, and sends a person one list of the rest. No money moves.",
              FOLDER, s, "FIN4_SUB_10", [upload], "fin4-main01-test", "Body: {lines: [{date, narration, amount, ref}], now}.")
    m2 = main("FIN4_MAIN_02", "FIN4 MAIN 02 Person Decides", SYSTEM,
              "A person confirms a bank line against invoices or marks it as not a customer payment.", FOLDER, s, "FIN4_SUB_11",
              [decide], "fin4-main02-test", "Body: {line, invoices, not_ours, by, now}.")
    m3 = main("FIN4_MAIN_03", "FIN4 MAIN 03 Gateway Payment", SYSTEM,
              "ALT: a payment gateway event (Razorpay payment.captured) is matched like a statement line.", FOLDER, s, "FIN4_SUB_10",
              [gw], "fin4-main03-test", "Body: {payload: {payment: {entity}}, now}.")
    return subs + [m1, m2, m3]
