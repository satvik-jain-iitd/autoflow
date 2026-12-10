"""
fin3.py - FIN-3 Missing documents chased (TUC sheet v1, wave 1).

Expert method: an accountant's assistant sends one checklist per client per period, made for that client type, with plain
names and an example of each document, and one place to upload. They acknowledge what arrived, check each file (right
period, readable, not locked by a password), chase only what is missing, and raise it to the accountant when the filing
date gets close. A person reviews any file the check is unsure about.
  FIN3 MAIN 01 New Period      the 1st of each month (or the owner form for one client) -> FIN3 SUB 10
  FIN3 MAIN 02 Upload          the client's upload form (one link per request) -> FIN3 SUB 12
  FIN3 MAIN 03 Chase Run       each working morning -> FIN3 SUB 13
  FIN3 SUB 10 Make Requests    clients due a checklist for the period -> FIN3 SUB 11 once per client
  FIN3 SUB 11 Send One Request the request and its items are saved, CORE 66 makes the upload link, CORE 54/55/56 send it
  FIN3 SUB 12 Receive Upload   CORE 66 saves the files; each file is read and checked (item, period, readable, locked);
                               CORE 60 updates what is missing; the client gets a receipt; a person is told about files
                               the check is unsure about
  FIN3 SUB 13 Chase Missing    CORE 57 (calendar days from the request) -> FIN3 SUB 14 once per due request; near the
                               deadline the accountant is told
  FIN3 SUB 14 Send One Reminder lists only the missing items
Tables: fin_clients, fin_doc_requests, fin_doc_items.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, token, form_trigger
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS

SYSTEM = "FIN-3"
FOLDER = "Blueprint / FIN-3 Missing Documents Chased"
TABLES = {"clients": "fin_clients", "requests": "fin_doc_requests", "items": "fin_doc_items"}

TEMPLATES = {
    "fin3_request": "Hi {name},\n\nFor {period_label}, please upload these documents:\n\n{item_lines}\n\nUpload them here, all at once "
                    "or one by one: {upload_link}\n\nWe need them by {deadline}. Thank you!\n\n{signature}",
    "fin3_request_subject": "Documents for {period_label}",
    "fin3_receipt": "Hi {name},\n\nThank you. We received: {received_list}.{problem_lines}{missing_lines}\n\n{signature}",
    "fin3_receipt_subject": "Received: your documents for {period_label}",
    "fin3_reminder": "Hi {name},\n\nA reminder for {period_label}. We still need:\n\n{missing_items}\n\nUpload here: {upload_link}\n"
                     "We need them by {deadline}.\n\n{signature}",
    "fin3_reminder_subject": "Still needed for {period_label}",
}

# Checklists per client type. keywords: words in the file name or the text that show which document it is.
DOC_CHASE = {
    "checklists": {
        "business": [
            {"key": "bank_statement", "label": "Bank statement", "example": "the PDF your bank emails you, or a download from net banking",
             "keywords": ["bank statement", "statement of account", "account statement"]},
            {"key": "sales_invoices", "label": "Sales invoices", "example": "the invoices you sent to customers this month",
             "keywords": ["sales invoice", "sales register", "sales"]},
            {"key": "expense_bills", "label": "Expense bills", "example": "rent, electricity, phone and other bills you paid",
             "keywords": ["expense", "bill", "rent receipt", "electricity"]}],
        "gst": [
            {"key": "bank_statement", "label": "Bank statement", "example": "the PDF your bank emails you, or a download from net banking",
             "keywords": ["bank statement", "statement of account", "account statement"]},
            {"key": "sales_invoices", "label": "Sales invoices", "example": "every tax invoice you issued this month",
             "keywords": ["sales invoice", "sales register", "sales"]},
            {"key": "purchase_invoices", "label": "Purchase invoices", "example": "tax invoices from your suppliers",
             "keywords": ["purchase invoice", "purchase register", "purchase"]},
            {"key": "gstr_2b", "label": "GSTR-2B", "example": "download it from the GST portal: Returns, GSTR-2B",
             "keywords": ["gstr-2b", "gstr 2b", "gstr2b"]}],
        "salaried": [
            {"key": "form_16", "label": "Form 16", "example": "from your employer, usually sent in June",
             "keywords": ["form 16", "form16", "form no. 16"]},
            {"key": "bank_statement", "label": "Bank statement", "example": "the whole year, from net banking",
             "keywords": ["bank statement", "statement of account", "account statement"]},
            {"key": "investment_proofs", "label": "Investment proofs", "example": "PPF, ELSS, insurance premium receipts",
             "keywords": ["investment", "ppf", "elss", "premium", "80c"]}]},
    "period_types": {"monthly": {"deadline_day_next_month": 7}, "yearly": {"deadline_month_day": "07-10"}},
    "reminder_days": [3, 6, 9], "escalate_days_before": 2, "min_text_chars": 40, "auto_send": False,
    "form_path": "fin3-upload",
    "_doc": "checklists: per client type, each item with a plain name, an example and the words that show which document "
            "a file is. period_types: when the documents are needed. reminder_days: counted from the request. "
            "escalate_days_before: the accountant is told this many days before the deadline. auto_send false = a person "
            "approves every message.",
}

NOOP = lambda t: "{ action: 'find', table: '" + t + "', where: [{ field: 'record_key', value: '__none__' }] }"

PERIOD_JS = r"""
const MONTHS_LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
// period: 'YYYY-MM' (monthly) or 'FY YYYY-YY' (yearly, April to March). Returns { from, to, label } as YYYY-MM-DD.
const periodRange = (p) => { let m;
  if ((m = String(p).match(/^(\d{4})-(\d{2})$/))) { const y = +m[1], mo = +m[2]; const last = new Date(Date.UTC(y, mo, 0)).getUTCDate();
    return { from: `${m[1]}-${m[2]}-01`, to: `${m[1]}-${m[2]}-${String(last).padStart(2, '0')}`, label: `${MONTHS_LONG[mo - 1]} ${y}` }; }
  if ((m = String(p).match(/^FY (\d{4})-(\d{2})$/))) { const y = +m[1]; return { from: `${y}-04-01`, to: `${y + 1}-03-31`, label: `the year April ${y} to March ${y + 1}` }; }
  return null; };
"""

CHECK_FILE_JS = PERIOD_JS + r"""
// Reads the dates in a file's text and decides: which checklist item it is, and whether it is right (period, readable,
// not locked). Unsure -> a person reviews it.
const MON3 = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const datesIn = (text) => { const t = String(text || '').toLowerCase(); const out = []; let m;
  const push = (y, mo, d) => { if (y < 100) y += 2000; if (mo >= 1 && mo <= 12 && d >= 1 && d <= 31 && y > 1990 && y < 2100) out.push(`${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`); };
  const re1 = /\b(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{2,4})\b/g; while ((m = re1.exec(t))) push(+m[3], +m[2], +m[1]);
  const re2 = /\b(\d{4})-(\d{2})-(\d{2})\b/g; while ((m = re2.exec(t))) push(+m[1], +m[2], +m[3]);
  const re3 = /\b(\d{1,2})[\s-](jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s,-]+(\d{4})\b/g; while ((m = re3.exec(t))) push(+m[3], MON3.indexOf(m[2]) + 1, +m[1]);
  const re4 = /\b(january|february|march|april|may|june|july|august|september|october|november|december)[ ,]+(\d{4})\b/g; while ((m = re4.exec(t))) push(+m[2], MON3.indexOf(m[1].slice(0, 3)) + 1, 15);
  return out; };
const words = (x) => ' ' + String(x || '').toLowerCase().replace(/[_./(),:;-]+/g, ' ').replace(/\s+/g, ' ') + ' ';
const whichItem = (items, name, text) => {
  const kw = (k) => words(k).trim(); // the same cleaning for keywords and text: 'Form No. 16' and 'form no 16' match
  const byName = items.filter(it => (it.keywords || [it.label]).some(k => words(name).includes(' ' + kw(k) + ' ')));
  if (byName.length === 1) return { key: byName[0].key, how: 'name' };
  const pool = byName.length > 1 ? byName : items;
  const byText = pool.filter(it => (it.keywords || [it.label]).some(k => words(text).includes(' ' + kw(k) + ' ')));
  if (byText.length === 1) return { key: byText[0].key, how: 'text' };
  return { key: '', how: byText.length > 1 || byName.length > 1 ? 'more than one item fits' : 'no item fits' }; };
const checkFile = (f, items, period, minChars) => {
  const r = periodRange(period); const text = String(f.text || ''); const res = { name: f.name, path: f.path || '', item_key: '', status: '', reason: '' };
  const it = whichItem(items, f.name, text); res.item_key = it.key;
  if (f.locked || /password|encrypt/i.test(String(f.error || ''))) { res.status = 'flagged'; res.reason = 'locked: it needs a password'; return res; }
  if (f.error || text.replace(/\s+/g, '').length < (minChars || 40)) { res.status = 'flagged'; res.reason = 'unreadable: no text could be read (a photo or a scan)'; return res; }
  if (!it.key) { res.status = 'review'; res.reason = 'not sure which document this is (' + it.how + ')'; return res; }
  const ds = datesIn(text); if (!ds.length || !r) { res.status = 'review'; res.reason = 'no date found to check the period'; return res; }
  const inside = ds.filter(d => d >= r.from && d <= r.to).length;
  if (inside === 0) { const months = Array.from(new Set(ds.map(d => d.slice(0, 7)))).sort(); res.status = 'flagged';
    res.reason = `wrong period: its dates are in ${months.map(x => MONTHS_LONG[+x.slice(5) - 1].slice(0, 3) + ' ' + x.slice(0, 4)).join(', ')}, not ${r.label}`; return res; }
  if (inside / ds.length < 0.5) { res.status = 'review'; res.reason = 'some dates are outside ' + r.label; return res; }
  res.status = 'received'; return res; };
"""

APPROVE_CHAIN_JS = r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
"""


def _send_block(w, prefix, write_node_from, to_expr):
    """Write (CORE 54) -> to send -> ask a person? -> approve (CORE 55) / by itself -> send (CORE 56). Returns the last node name."""
    run_sub(w, f"{prefix}Write the message", "CORE_SUB_54")
    code(w, f"{prefix}Message to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(((ctx.settings.doc_chase || {}).auto_send) === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, f"{prefix}Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, f"{prefix}Approve", "CORE_SUB_55")
    code(w, f"{prefix}Approved?", APPROVE_CHAIN_JS)
    noop(w, f"{prefix}Sends by itself", notes="Lane node: the owner switched these messages to send without approval.")
    noop(w, f"{prefix}Skip approval", notes="Lane node: carries the no-approval path along the empty row to the send step.")
    run_sub(w, f"{prefix}Send", "CORE_SUB_56")
    w.chain(write_node_from, f"{prefix}Write the message", f"{prefix}Message to send", f"{prefix}Ask a person?")
    w.link(f"{prefix}Ask a person?", f"{prefix}Approve", 0)
    w.link(f"{prefix}Ask a person?", f"{prefix}Sends by itself", 1)
    w.chain(f"{prefix}Approve", f"{prefix}Approved?", f"{prefix}Send")
    w.chain(f"{prefix}Sends by itself", f"{prefix}Skip approval", f"{prefix}Send")
    return f"{prefix}Send"


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 11 Send One Request
# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("FIN3_SUB_11", "FIN3 SUB 11 Send One Request", "SUB", SYSTEM,
           "Makes one client's document request for a period: saves the request and one row per checklist item, makes the "
           "upload link (CORE SUB 66) and sends the checklist with an example of each document after approval.",
           folder=FOLDER, tables=["fin_doc_requests", "fin_doc_items"])
    start(w)
    token(w, "Make upload token")
    code(w, "Plan the request", PERIOD_JS + FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const C = ctx._each || {}; const s = ctx.settings; const D = s.doc_chase || {};
  const items = (D.checklists || {})[C.client_type] || []; const r = periodRange(C._period);
  const pt = (D.period_types || {})[C.period_type || 'monthly'] || {};
  let deadline = '';
  if (/^\d{4}-\d{2}$/.test(C._period)) { const [y, m] = C._period.split('-').map(Number); deadline = new Date(Date.UTC(y, m, pt.deadline_day_next_month || 7)).toISOString().slice(0, 10); }
  else if (r) deadline = (Number(r.to.slice(0, 4))) + '-' + (pt.deadline_month_day || '07-10');
  const key = 'R-' + C.record_key + '-' + C._period.replace(/\s+/g, '');
  ctx.request = { record_key: key, client_key: C.record_key, client_name: C.name, client_email: C.email, client_type: C.client_type, period: C._period,
    checklist: items.map(x => x.key).join(','), status: 'open', due_date: deadline, token: ctx.token, sent_at: '', reminder_count: '0', updated_at: ctx.now };
  ctx.request_items = items.map(x => ({ record_key: key + '-' + x.key, request_key: key, item: x.key, label: x.label, status: 'missing', file_ref: '', received_at: '', check_result: '' }));
  ctx.period_label = r ? r.label : C._period; ctx.record_id = key; ctx.bad = !items.length ? 'no checklist for client type ' + C.client_type : !C.email ? 'no email' : '';
  ctx.intake_request = { action: 'make_link', form_path: D.form_path || 'fin3-upload', token: ctx.token };
  return { json: ctx }; });
""")
    run_sub(w, "Make upload link", "CORE_SUB_66")
    code(w, "Rows to save", r"""
// The request row first, then one row per checklist item.
const ctx = $input.first().json;
const list = [{ action: 'insert', table: 'requests', data: Object.assign({}, ctx.request, { upload_link: ctx.intake.link }) }].concat(ctx.request_items.map(x => ({ action: 'insert', table: 'items', data: x })));
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save rows", "CORE_SUB_63", each=True)
    code(w, "Write request", FMT_TIME_JS + r"""
const ctx = Object.assign({}, $('Rows to save').first().json); const s = ctx.settings; const D = s.doc_chase || {};
const items = ((D.checklists || {})[ctx.request.client_type] || []);
ctx.draft_request = { template_key: 'fin3_request', to_name: ctx.request.client_name, fields: { period_label: ctx.period_label,
  item_lines: items.map(x => `- ${x.label} for ${ctx.period_label} (for example: ${x.example})`).join('\n'), upload_link: ctx.intake.link,
  deadline: fmtDate(ctx.request.due_date, (s.business || {}).timezone) } };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    last = _send_block(w, "", "Write request", "ctx.request.client_email")
    code(w, "Save sent time", r"""
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = { action: 'update', table: 'requests', data: { record_key: ctx.request.record_key, sent_at: ok ? ctx.now : '', status: ok ? 'open' : 'not_sent', updated_at: ctx.now } };
  ctx.result = { request_key: ctx.request.record_key, client_key: ctx.request.client_key, period: ctx.request.period, items: ctx.request_items.map(x => x.item),
    link_ok: !!(ctx.intake || {}).ok, send_status: st, token: ctx.test_mode ? ctx.request.token : undefined, text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save request", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make upload token", "Plan the request", "Make upload link", "Rows to save", "Save rows")
    w.link("Save rows", "Write request")
    w.chain(last, "Save sent time", "Save request", "Return")
    w.step("MAKE THE REQUEST", "The client type's checklist, the deadline for the period, the upload link (CORE SUB 66); "
           "the request and one row per item are saved.", "settings.doc_chase, Tables fin_doc_requests, fin_doc_items",
           "write", [["Start", "Make upload token", "Plan the request", "Make upload link", "Rows to save", "Save rows"]])
    w.step("WRITE AND SEND", "The checklist with an example of each document (CORE SUB 54); a person approves unless the owner "
           "switched it off (CORE SUB 55); CORE SUB 56 sends.", "settings.templates.fin3_request, settings.approval",
           "write", [["Write request", "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send"],
                     [None, None, None, None, "Sends by itself", "Skip approval", None]], grid=True)
    w.step("SAVE", "When it went out. Returns ctx.result.", "Table fin_doc_requests", "write",
           [["Save sent time", "Save request", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 10 Make Requests
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("FIN3_SUB_10", "FIN3 SUB 10 Make Requests", "SUB", SYSTEM,
           "Finds the clients who need a document checklist for the period (all active clients of that period type, or one "
           "client from the owner form), skips those who already have one, and runs FIN3 SUB 11 for each.",
           folder=FOLDER, tables=["fin_clients", "fin_doc_requests", "core_run_log"])
    start(w)
    code(w, "Which period?", TZ_JS + r"""
// The schedule on the 1st asks for last month's documents. The owner form names the client and the period.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const tz = ((ctx.settings || {}).business || {}).timezone;
  const l = localOf(Date.parse(ctx.now), tz); const prev = new Date(Date.UTC(l.y, l.m - 1, 1));
  ctx.period = String(r.period || r.Period || '').trim() || prev.toISOString().slice(0, 7);
  ctx.only_client = String(r.client_key || r.Client || '').trim();
  ctx.period_type = /^FY /.test(ctx.period) ? 'yearly' : 'monthly';
  ctx.store_request = { action: 'list', table: 'clients', limit: 100000 }; ctx.record_id = ctx.period;
  return { json: ctx }; });
""")
    run_sub(w, "List clients", "CORE_SUB_63")
    code(w, "Ask for requests", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'requests', where: [{ field: 'period', value: ctx.period }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List requests", "CORE_SUB_63")
    code(w, "Who needs one?", r"""
const ctx = Object.assign({}, $input.first().json);
const clients = ($('List clients').first().json.store_result || {}).rows || []; const have = new Set(((ctx.store_result || {}).rows || []).map(r => r.client_key));
const yes = (x) => !['false', 'no', '0', 'n'].includes(String(x ?? 'true').trim().toLowerCase());
ctx.todo = clients.filter(c => yes(c.active) && (c.period_type || 'monthly') === ctx.period_type && (!ctx.only_client || c.record_key === ctx.only_client) && !have.has(c.record_key))
  .map(c => ({ record_key: c.record_key, name: c.name, email: c.email, client_type: c.client_type, period_type: c.period_type || 'monthly', _period: ctx.period }));
ctx.summary = { period: ctx.period, clients: clients.length, already: have.size, new_requests: ctx.todo.length };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    if_(w, "Anyone?", "={{ ($json.todo || []).length > 0 }}")
    code(w, "One item per client", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.todo.map((C) => ({ json: Object.assign({}, slim, { _each: C }) }));
""")
    run_sub(w, "Request one client", "FIN3_SUB_11", each=True)
    noop(w, "Nobody new", notes="Lane node: every client already has a request for this period.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Who needs one?').first().json);
let made = []; try { made = $('Request one client').all().map(x => x.json.result).filter(Boolean); } catch (e) { made = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { requests: made }); ctx.path = 'requests:' + made.length; delete ctx.todo;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Which period?", "List clients", "Ask for requests", "List requests", "Who needs one?", "Anyone?")
    w.link("Anyone?", "One item per client", 0)
    w.link("Anyone?", "Nobody new", 1)
    w.chain("One item per client", "Request one client", "Build result")
    w.link("Nobody new", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.step("WHO NEEDS A CHECKLIST", "Last month (or the period on the owner form). Active clients of that period type without "
           "a request yet.", "Tables fin_clients, fin_doc_requests", "logic",
           [["Start", "Which period?", "List clients", "Ask for requests", "List requests", "Who needs one?", "Anyone?"]])
    w.step("REQUEST", "FIN3 SUB 11 once per client.", "FIN3 SUB 11", "write",
           [["One item per client", "Request one client"], [None, "Nobody new"]], grid=True)
    w.step("FINISH", "Result and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 12 Receive Upload
# ---------------------------------------------------------------------------------------------------------------
def sub12(base):
    w = WF("FIN3_SUB_12", "FIN3 SUB 12 Receive Upload", "SUB", SYSTEM,
           "Takes the files a client uploaded: saves them (CORE SUB 66), reads and checks each one (which item, right period, "
           "readable, not locked), updates the checklist (CORE SUB 60), sends a receipt and tells a person about any file "
           "the check is unsure about.", folder=FOLDER, tables=["fin_doc_requests", "fin_doc_items", "core_run_log"])
    start(w)
    code(w, "Read upload", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.upload_token = String(r.token || r.t || '').trim();
  ctx.store_request = { action: 'find', table: 'requests', where: [{ field: 'token', value: ctx.upload_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find the request", "CORE_SUB_63")
    code(w, "Request open?", r"""
// The binary files stay on the first item (CORE SUB 63 does not carry them), so they are taken from 'Read upload'.
const up = $('Read upload').first();
return $input.all().map((item) => { const ctx = item.json; const R = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.request = R; ctx.stop = !R ? 'invalid link' : R.status === 'closed' ? 'request closed' : '';
  const raw = ctx.raw || {};
  ctx.intake_request = { action: 'save', folder: `FIN-3/${(R || {}).client_key || 'unknown'}/${String((R || {}).period || '').replace(/\s+/g, '')}`,
    files: (raw.files || []).map(f => ({ name: f.name, size: f.size, mime: f.mime, text: f.text || '' })) };
  ctx._test_meta = (raw.files || []).map(f => ({ name: f.name, locked: !!f.locked, error: f.error || '' }));
  delete ctx.store_result;
  return { json: ctx, binary: up.binary }; });
""")
    if_(w, "Link valid?", "={{ !$json.stop }}")
    run_sub(w, "Save the files", "CORE_SUB_66")
    code(w, "One item per file", r"""
// Files written to disk are read back to get their text; test files carry their text in the request.
const ctx = $input.first().json; const files = (ctx.intake || {}).files || [];
const meta = Object.fromEntries((ctx._test_meta || []).map(m => [String(m.name).replace(/[^A-Za-z0-9._ -]+/g, '_').slice(0, 120), m]));
if (!files.length) return [{ json: { _none: true, path: '', name: '' } }];
return files.map((f) => ({ json: Object.assign({ path: f.path, name: f.name, mime: f.mime || '', size: f.size || 0, text: f.text || '' }, meta[f.name] || {}) }));
""")
    w.add("Read file back", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "read", "fileSelector": "={{ $json.path }}", "options": {"dataPropertyName": "data"}},
          notes="Reads each saved file back so its text can be checked. A test file (test://) gives an error item, which is fine.",
          onError="continueRegularOutput")
    w.add("Take the text", "n8n-nodes-base.extractFromFile", 1, {"operation": "pdf", "binaryPropertyName": "data", "options": {}},
          notes="PDF text. A locked PDF, a photo or a scan gives an error item, which the check marks.", onError="continueRegularOutput")
    code(w, "Check each file", CHECK_FILE_JS + r"""
// One result per file. The file name comes from the item before the read, because the PDF reader drops it.
const ctx = $('Save the files').first().json; const s = ctx.settings; const D = s.doc_chase || {}; const R = ctx.request;
const items = ((D.checklists || {})[R.client_type] || []);
let base = []; try { base = $('One item per file').all().map(x => x.json); } catch (e) { base = []; }
// Every node on the way keeps one item per file in the same order, so item i is file i. A test file keeps its own text.
const outs = $input.all().map(x => x.json);
const files = base.map((b, i) => [b, outs[i] || {}]).filter(([b]) => !b._none).map(([b, o]) => {
  if (String(b.path || '').startsWith('test://')) return b;
  return Object.assign({}, b, { text: typeof o.text === 'string' ? o.text : '', error: o.error ? String(o.error.message || o.error) : (typeof o.text === 'string' ? '' : 'no text') }); });
const checks = files.map(f => checkFile(f, items, R.period, D.min_text_chars));
ctx.file_checks = checks;
ctx.checklist_request = { items: items.map(x => ({ key: x.key, label: x.label })), received: checks.filter(c => c.status === 'received').map(c => ({ name: c.name, item_key: c.item_key })) };
return [{ json: ctx }];
""")
    code(w, "Ask for item rows", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'items', where: [{ field: 'request_key', value: ctx.request.record_key }], limit: 1000 }; return { json: ctx }; });")
    run_sub(w, "List item rows", "CORE_SUB_63")
    code(w, "Update the checklist", r"""
// Received beats review beats flagged beats missing. An item already received stays received.
const ctx = Object.assign({}, $input.first().json); const rows = (ctx.store_result || {}).rows || []; const rank = { missing: 0, flagged: 1, review: 2, received: 3 };
const ups = [];
for (const row of rows) {
  const mine = (ctx.file_checks || []).filter(c => c.item_key === row.item);
  let best = { status: row.status || 'missing' };
  for (const c of mine) if (rank[c.status] > rank[best.status] || (c.status === 'flagged' && best.status === 'missing')) best = c;
  if (best.status !== (row.status || 'missing') || (best.name && best.status !== 'received' && row.status !== 'received'))
    ups.push({ action: 'update', table: 'items', data: { record_key: row.record_key, status: best.status, file_ref: best.path || row.file_ref || '',
      received_at: best.status === 'received' || best.status === 'review' ? ctx.now : (row.received_at || ''), check_result: best.reason || (best.status === 'received' ? 'ok' : row.check_result || '') } });
}
const after = rows.map(r => { const u = ups.find(x => x.data.record_key === r.record_key); return Object.assign({}, r, u ? u.data : {}); });
ctx.items_after = after.map(r => ({ item: r.item, label: r.label, status: r.status, check_result: r.check_result }));
ctx.complete = after.length > 0 && after.every(r => r.status === 'received' || r.status === 'review');
ctx.needs_person = (ctx.file_checks || []).filter(c => c.status === 'review' || (c.status === 'flagged' && !c.item_key));
ups.push({ action: 'update', table: 'requests', data: { record_key: ctx.request.record_key, status: ctx.complete ? 'complete' : 'open', completed_at: ctx.complete ? ctx.now : '', updated_at: ctx.now } });
delete ctx.store_result;
return ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the checklist", "CORE_SUB_63", each=True)
    code(w, "Write receipt", PERIOD_JS + r"""
const ctx = Object.assign({}, $('Update the checklist').first().json); const R = ctx.request; const pr = periodRange(R.period);
const label = (k) => ((ctx.items_after || []).find(x => x.item === k) || {}).label || k;
const got = (ctx.file_checks || []).filter(c => c.status === 'received' || c.status === 'review').map(c => (c.item_key ? label(c.item_key) : c.name) + (c.status === 'review' ? ' (we will check it)' : ''));
const bad = (ctx.file_checks || []).filter(c => c.status === 'flagged').map(c => `- ${c.name}: ${c.reason}`);
const missing = (ctx.items_after || []).filter(x => x.status === 'missing' || x.status === 'flagged').map(x => `- ${x.label}`);
ctx.draft_request = { template_key: 'fin3_receipt', to_name: R.client_name, optional_fields: ['problem_lines', 'missing_lines'], fields: {
  period_label: pr ? pr.label : R.period, received_list: got.length ? got.join(', ') : 'no file we could use',
  problem_lines: bad.length ? `\n\nThere is a problem with:\n${bad.join('\n')}` : '',
  missing_lines: missing.length ? `\n\nStill needed:\n${missing.join('\n')}\n\nYou can upload them with the same link.` : '\n\nThat is everything we need for now. Thank you!' } };
ctx.alert = ctx.needs_person.length ? { kind: 'info', title: 'Please check uploaded files', text: `${R.client_name} (${R.period}):\n` + ctx.needs_person.map(c => `- ${c.name}: ${c.reason}`).join('\n') }
  : ctx.complete ? { kind: 'info', title: 'All documents in', text: `${R.client_name}: everything for ${R.period} is in.` } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    last = _send_block(w, "", "Write receipt", "ctx.request.client_email")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    for prefix in ("", "Stop: "):
        code(w, f"{prefix}Build result", r"""
const ctx = Object.assign({}, $input.first().json);
ctx.result = ctx.stop ? { status: ctx.stop } : { status: ctx.complete ? 'complete' : 'open', request_key: ctx.request.record_key,
  files: (ctx.file_checks || []).map(c => ({ name: c.name, item: c.item_key, status: c.status, reason: c.reason })), items: ctx.items_after,
  receipt_status: (ctx.sent || {}).status || '', text: ctx.test_mode ? (ctx.draft || {}).text : undefined };
ctx.path = 'upload:' + ctx.result.status; ctx.record_id = (ctx.request || {}).record_key || '';
delete ctx.intake; delete ctx.checklist_request;
return [{ json: ctx }];
""")
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read upload", "Find the request", "Request open?", "Link valid?")
    w.link("Link valid?", "Save the files", 0)
    w.link("Link valid?", "Stop: Build result", 1)
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    w.chain("Save the files", "One item per file", "Read file back", "Take the text", "Check each file")
    w.chain("Check each file", "Ask for item rows", "List item rows", "Update the checklist", "Save the checklist", "Write receipt")
    w.chain(last, "Tell a person", "Build result", "Write run log", "Return")
    N = None
    w.step("FIND THE REQUEST", "The token in the link finds the request. An unknown or closed link ends in the bottom row.",
           "Table fin_doc_requests (CORE SUB 63)", "logic",
           [["Start", "Read upload", "Find the request", "Request open?", "Link valid?", N, N, N],
            [N, N, N, N, N, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
    w.step("SAVE AND READ", "CORE SUB 66 saves the files (a folder per client and period); each file is read back for "
           "its text.", "settings.intake.files_root", "input",
           [["Save the files", "One item per file", "Read file back", "Take the text"]])
    w.step("CHECK", "Each file: which item (name, then text), readable, not locked, dates inside the period. Unsure goes to a "
           "person. The checklist rows are updated.", "settings.doc_chase, Table fin_doc_items", "logic",
           [["Check each file", "Ask for item rows", "List item rows", "Update the checklist", "Save the checklist"]])
    w.step("RECEIPT", "What arrived, what has a problem and what is still needed; approved unless switched off; a person is "
           "told about files to check.", "settings.templates.fin3_receipt, settings.alert", "write",
           [["Write receipt", "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send", "Tell a person"],
            [N, N, N, N, "Sends by itself", "Skip approval", N, N]], grid=True)
    w.step("FINISH", "Result and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 14 Send One Reminder and SUB 13 Chase Missing
# ---------------------------------------------------------------------------------------------------------------
def sub14(base):
    w = WF("FIN3_SUB_14", "FIN3 SUB 14 Send One Reminder", "SUB", SYSTEM,
           "Reminds one client about the documents still missing for a period, listing only those, with the same upload link.",
           folder=FOLDER, tables=["fin_doc_requests"])
    start(w)
    code(w, "Write reminder", PERIOD_JS + FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx._each; const pr = periodRange(R.period);
  ctx.request = R; ctx.record_id = R.record_key;
  ctx.draft_request = { template_key: 'fin3_reminder', to_name: R.client_name, fields: { period_label: pr ? pr.label : R.period,
    missing_items: R._missing.map(x => `- ${x.label}${x.status === 'flagged' && x.check_result ? ' (the file we got: ' + x.check_result + ')' : ''}`).join('\n'),
    upload_link: R.upload_link || '', deadline: fmtDate(R.due_date, (ctx.settings.business || {}).timezone) } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "Write reminder", "ctx.request.client_email")
    code(w, "Save reminder", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.request; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = ok ? { action: 'update', table: 'requests', data: { record_key: R.record_key, reminder_count: String(R._attempt), last_reminder_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP("requests") + r""";
  ctx.result = { request_key: R.record_key, reminder: R._attempt, missing: R._missing.map(x => x.item), send_status: st, outcome: ok ? 'sent' : 'waiting',
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain(last, "Save reminder", "Save it", "Return")
    w.chain("Start", "Write reminder")
    w.step("WRITE AND SEND", "Only the missing items (and why a file did not count); approved unless switched off; sent.",
           "settings.templates.fin3_reminder", "write",
           [["Start", "Write reminder", "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send"],
            [None, None, None, None, None, "Sends by itself", "Skip approval", None]], grid=True)
    w.step("SAVE", "Reminder count and time.", "Table fin_doc_requests", "write", [["Save reminder", "Save it", "Return"]])
    return w


def sub13(base):
    w = WF("FIN3_SUB_13", "FIN3 SUB 13 Chase Missing", "SUB", SYSTEM,
           "Each working morning: open requests with documents still missing get a reminder when one is due (CORE SUB 57, "
           "days from the request); near the deadline the accountant is told once.",
           folder=FOLDER, tables=["fin_doc_requests", "fin_doc_items", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : ((biz.holidays || []).includes(ctx.today_local) ? 'holiday' : 'outside business hours');
  ctx.store_request = { action: 'list', table: 'requests', where: [{ field: 'status', value: 'open' }], limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Not now: Build result", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'chase:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Not now: Write run log", "CORE_SUB_62")
    code(w, "Not now: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List open requests", "CORE_SUB_63")
    code(w, "Ask for items", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'items', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List items", "CORE_SUB_63")
    code(w, "Prepare", TZ_JS + r"""
// Requests that were sent and still miss something. Missing = 'missing' or 'flagged' (a file that did not count).
const ctx = Object.assign({}, $input.first().json); const D = ctx.settings.doc_chase || {}; const tz = (ctx.settings.business || {}).timezone;
const reqs = ($('List open requests').first().json.store_result || {}).rows || []; const items = (ctx.store_result || {}).rows || [];
const by = {}; for (const it of items) (by[it.request_key] = by[it.request_key] || []).push(it);
const list = [], escalate = [], done = [];
for (const R of reqs) {
  if (!R.sent_at) continue;
  const miss = (by[R.record_key] || []).filter(x => x.status === 'missing' || x.status === 'flagged').map(x => ({ item: x.item, label: x.label, status: x.status, check_result: x.check_result }));
  if (!miss.length) { done.push(R.record_key); continue; }
  list.push(Object.assign({}, R, { reminder_count: Number(R.reminder_count || 0), _missing: miss }));
  const left = daysBetween(Date.parse(ctx.now), Date.parse(R.due_date), tz);
  if (!R.escalated_at && left <= (D.escalate_days_before ?? 2)) escalate.push({ record_key: R.record_key, client: R.client_name, period: R.period, due: R.due_date, missing: miss.map(x => x.label) });
}
ctx.escalate = escalate; ctx.done_keys = done;
ctx.due_request = { mode: 'calendar_days', items: list, days: D.reminder_days || [3, 6, 9], anchor_field: 'sent_at', attempts_field: 'reminder_count',
  last_field: 'last_reminder_at', inbound_field: '_none', business: ctx.settings.business, now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Who is due?", "CORE_SUB_57")
    code(w, "Plan the run", r"""
const ctx = $input.first().json; const d = ctx.due || {};
const keep = ['record_key', 'client_key', 'client_name', 'client_email', 'period', 'due_date', 'upload_link', '_missing', '_attempt'];
ctx.due_requests = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_requests.length, waiting: (d.waiting || []).length, escalated: ctx.escalate.map(x => x.record_key) };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
""")
    if_(w, "Anyone due?", "={{ ($json.due_requests || []).length > 0 }}")
    code(w, "One item per request", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_requests.map((R) => ({ json: Object.assign({}, slim, { _each: R }) }));
""")
    run_sub(w, "Remind one client", "FIN3_SUB_14", each=True)
    noop(w, "Nobody due", notes="Lane node: no reminder due today.")
    code(w, "Escalations", r"""
// Near the deadline the accountant gets one message listing every client still missing documents; each request is marked.
const ctx = Object.assign({}, $('Plan the run').first().json);
ctx.sent_list = []; try { ctx.sent_list = $('Remind one client').all().map(x => x.json.result).filter(Boolean); } catch (e) { ctx.sent_list = []; }
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
ctx.alert = ctx.escalate.length ? { kind: 'info', urgent: true, title: 'Documents still missing near the deadline',
  text: ctx.escalate.map(x => `${x.client} (${x.period}, due ${x.due}): ${x.missing.join(', ')}`).join('\n') } : { skip: true };
const ups = writes ? ctx.escalate.map(x => ({ action: 'update', table: 'requests', data: { record_key: x.record_key, escalated_at: ctx.now, updated_at: ctx.now } })) : [];
const list = ups.length ? ups : [""" + NOOP("requests") + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save escalations", "CORE_SUB_63", each=True)
    code(w, "One alert", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the accountant", "CORE_SUB_61")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Escalations').first().json);
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent: ctx.sent_list }); ctx.path = 'chase:done'; ctx.record_id = ctx.today_local;
delete ctx.store_request; delete ctx.store_result; delete ctx.due_requests; delete ctx.escalate; delete ctx.alert;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List open requests", 0)
    w.link("Working time?", "Not now: Build result", 1)
    w.chain("Not now: Build result", "Not now: Write run log", "Not now: Return")
    w.chain("List open requests", "Ask for items", "List items", "Prepare", "Who is due?", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "One item per request", 0)
    w.link("Anyone due?", "Nobody due", 1)
    w.chain("One item per request", "Remind one client", "Escalations")
    w.link("Nobody due", "Escalations")
    w.chain("Escalations", "Save escalations", "One alert", "Tell the accountant", "Build result", "Write run log", "Return")
    N = None
    w.step("CHECK THE DAY", "Only on a working day, in business hours. Otherwise the bottom row ends the run.", "settings.business",
           "logic", [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Not now: Build result", "Not now: Write run log", "Not now: Return"]],
           grid=True)
    w.step("WHO IS DUE", "Open requests that were sent and still miss something. CORE SUB 57: a reminder on the set days "
           "after the request. Near the deadline: the accountant.", "Tables fin_doc_requests, fin_doc_items, settings.doc_chase",
           "logic", [["List open requests", "Ask for items", "List items", "Prepare", "Who is due?", "Plan the run", "Anyone due?"]])
    w.step("REMIND", "FIN3 SUB 14 once per due request.", "FIN3 SUB 14", "write",
           [["One item per request", "Remind one client"], [N, "Nobody due"]], grid=True)
    w.step("ESCALATE AND FINISH", "One message to the accountant for requests near the deadline (once each), then the result.",
           "settings.alert, Table core_run_log", "write",
           [["Escalations", "Save escalations", "One alert", "Tell the accountant", "Build result", "Write run log", "Return"]])
    return w


def build_fin3(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, doc_chase=DOC_CHASE,
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "base_url: the public address of this n8n. files_root must be inside N8N_RESTRICT_FILE_ACCESS_TO."})
    s["business"] = dict(base["business"], name="Mehta and Co, Chartered Accountants", industry="Accounting firm",
                         signature="Team Mehta and Co", holidays=["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"])
    month = {"make": lambda w: schedule(w, "First of each month", "55 10 1 * *",
                                        notes="10:55 on the 1st (instance time zone): asks every monthly client for last month's documents."),
             "channel": "schedule", "what": "The 1st of each month", "needs": "Nothing"}
    owner = {"make": lambda w: form_trigger(w, "Owner form: one client", "fin3-new", "Ask a client for documents",
                                            "Sends one client the checklist for a period.",
                                            [{"fieldLabel": "Client", "requiredField": True, "placeholder": "The client key, for example C-001"},
                                             {"fieldLabel": "Period", "requiredField": True, "placeholder": "2027-09, or FY 2026-27"}]),
             "channel": "form", "what": "The owner asks one client", "needs": "Nothing"}
    upload = {"make": lambda w: form_trigger(w, "Client upload form", "fin3-upload", "Upload your documents",
                                             "Add the documents we asked for. You can upload more than once.",
                                             [{"fieldLabel": "Files", "fieldType": "file", "multipleFiles": True,
                                               "acceptFileTypes": ".pdf,.jpg,.jpeg,.png", "requiredField": True},
                                              {"fieldType": "hiddenField", "fieldName": "token"}]),
              "channel": "form", "what": "The client uploads files with the link from the request", "needs": "settings.intake"}
    chase = {"make": lambda w: schedule(w, "Each working morning", "5 11 * * 1-6",
                                        notes="11:05 Monday to Saturday (instance time zone)."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    subs = [sub11(base), sub10(base), sub12(base), sub14(base), sub13(base)]
    m1 = main("FIN3_MAIN_01", "FIN3 MAIN 01 New Period", SYSTEM,
              "On the 1st of each month (or from the owner form) sends each client the checklist of documents for the period, "
              "made for their client type, with one upload link.", FOLDER, s, "FIN3_SUB_10", [month, owner],
              "fin3-main01-test", "Body: {period, client_key (optional), now}.")
    m2 = main("FIN3_MAIN_02", "FIN3 MAIN 02 Upload", SYSTEM,
              "Runs when a client uploads documents: checks each file (which document, right period, readable, not locked), "
              "updates the checklist and sends a receipt.", FOLDER, s, "FIN3_SUB_12", [upload], "fin3-main02-test",
              "Body: {token, files: [{name, text, locked}], now}.")
    m3 = main("FIN3_MAIN_03", "FIN3 MAIN 03 Chase Run", SYSTEM,
              "Each working morning reminds clients about the documents still missing (only those) and tells the accountant "
              "when a deadline is close.", FOLDER, s, "FIN3_SUB_13", [chase], "fin3-main03-test", "Body: {now}.")
    return subs + [m1, m2, m3]
