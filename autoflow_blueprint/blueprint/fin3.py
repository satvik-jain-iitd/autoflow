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
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS, look_again, apply_answer_js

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


def _send_block(w, prefix, write_node_from, to_expr, again=None):
    """Write (CORE 54) -> to send -> ask a person? -> approve (CORE 55) / by itself -> send (CORE 56). Returns the last node name."""
    run_sub(w, f"{prefix}Write the message", "CORE_SUB_54")
    code(w, f"{prefix}Prepare the message", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(((ctx.settings.doc_chase || {}).auto_send) === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, f"{prefix}Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, f"{prefix}Ask the approver", "CORE_SUB_55")
    code(w, f"{prefix}Apply the answer", apply_answer_js(again[0]) if again else APPROVE_CHAIN_JS)
    noop(w, f"{prefix}Skip: no yes needed", notes="Lane node: the owner switched these messages to send without approval.")
    noop(w, f"{prefix}Skip: go to send", notes="Lane node: carries the no-approval path along the empty row to the send step.")
    run_sub(w, f"{prefix}Send the message", "CORE_SUB_56")
    w.chain(write_node_from, f"{prefix}Write the message", f"{prefix}Prepare the message", f"{prefix}Ask a person?")
    w.link(f"{prefix}Ask a person?", f"{prefix}Ask the approver", 0)
    w.link(f"{prefix}Ask a person?", f"{prefix}Skip: no yes needed", 1)
    if again:  # (what to look up, why not to send any more, helpers): sysbase.look_again
        first, last = look_again(w, again[1], before=again[2])
        w.chain(f"{prefix}Ask the approver", f"{prefix}Apply the answer", first)
        w.chain(last, f"{prefix}Send the message")
    else:
        w.chain(f"{prefix}Ask the approver", f"{prefix}Apply the answer", f"{prefix}Send the message")
    w.chain(f"{prefix}Skip: no yes needed", f"{prefix}Skip: go to send", f"{prefix}Send the message")
    return f"{prefix}Send the message"


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 11 Send One Request
# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("FIN3_SUB_11", "FIN3 SUB 11 Send One Request", "SUB", SYSTEM,
           "Makes one client's document request for a period: saves the request and one row per checklist item, makes the "
           "upload link (CORE SUB 66) and sends the checklist with an example of each document after approval.",
           folder=FOLDER, tables=["fin_doc_requests", "fin_doc_items"])
    start(w)
    token(w, "Make private code")
    code(w, "Plan the request", PERIOD_JS + FMT_TIME_JS + r"""
// _old: this client has a request that never went out. It is used again, with the same private link, so nothing is there twice.
return $input.all().map((item) => { const ctx = item.json; const C = ctx._each || {}; const s = ctx.settings; const D = s.doc_chase || {};
  if (C._old && C._old.token) ctx.token = C._old.token;
  const items = (D.checklists || {})[C.client_type] || []; const r = periodRange(C._period);
  const pt = (D.period_types || {})[C.period_type || 'monthly'] || {};
  let deadline = '';
  if (/^\d{4}-\d{2}$/.test(C._period)) { const [y, m] = C._period.split('-').map(Number); deadline = new Date(Date.UTC(y, m, pt.deadline_day_next_month || 7)).toISOString().slice(0, 10); }
  else if (r) deadline = (Number(r.to.slice(0, 4))) + '-' + (pt.deadline_month_day || '07-10');
  const key = C._old ? C._old.record_key : 'R-' + C.record_key + '-' + C._period.replace(/\s+/g, '');
  ctx.request = { record_key: key, client_key: C.record_key, client_name: C.name, client_email: C.email, client_type: C.client_type, period: C._period,
    checklist: items.map(x => x.key).join(','), status: 'open', due_date: deadline, token: ctx.token, sent_at: '', reminder_count: '0', updated_at: ctx.now };
  ctx.request_items = items.map(x => ({ record_key: key + '-' + x.key, request_key: key, item: x.key, label: x.label, status: 'missing', file_ref: '', received_at: '', check_result: '' }));
  ctx.period_label = r ? r.label : C._period; ctx.record_id = key; 
  // FIN3 SUB 10 leaves these out and tells the team. A client that still comes here stops the run, and the alarm goes off.
  if (!items.length || !C.email) throw new Error('FIN3 SUB 11: ' + (!items.length ? 'no list of papers for the kind ' + C.client_type : 'no email address') + ' (' + C.record_key + ')');
  ctx.intake_request = { action: 'make_link', form_path: D.form_path || 'fin3-upload', token: ctx.token };
  return { json: ctx }; });
""")
    run_sub(w, "Make upload link", "CORE_SUB_66")
    code(w, "List what to save", r"""
// The request row first, then one row per checklist item. A request that never went out is only opened again.
const ctx = $input.first().json; const old = (ctx._each || {})._old;
const list = old ? [{ action: 'update', table: 'requests', data: { record_key: old.record_key, client_email: ctx.request.client_email, status: 'open', sent_at: '', updated_at: ctx.now } }] : [{ action: 'insert', table: 'requests', data: Object.assign({}, ctx.request, { upload_link: ctx.intake.link }) }].concat(ctx.request_items.map(x => ({ action: 'insert', table: 'items', data: x })));
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the request", "CORE_SUB_63", each=True)
    code(w, "Collect the facts", FMT_TIME_JS + r"""
const ctx = Object.assign({}, $('List what to save').first().json); const s = ctx.settings; const D = s.doc_chase || {};
const items = ((D.checklists || {})[ctx.request.client_type] || []);
ctx.draft_request = { template_key: 'fin3_request', to_name: ctx.request.client_name, fields: { period_label: ctx.period_label,
  item_lines: items.map(x => `- ${x.label} for ${ctx.period_label} (for example: ${x.example})`).join('\n'), upload_link: ctx.intake.link,
  deadline: fmtDate(ctx.request.due_date, (s.business || {}).timezone) } };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    last = _send_block(w, "", "Collect the facts", "ctx.request.client_email")
    code(w, "Note the time", r"""
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run'); const dec = (ctx.approval || {}).decision || '';
  // Not sent: no_answer is asked again by itself on the next working morning; said_no and not_sent wait for the owner form.
  const status = ok ? 'open' : dec === 'timed_out' ? 'no_answer' : dec === 'rejected' ? 'said_no' : 'not_sent';
  ctx.store_request = { action: 'update', table: 'requests', data: { record_key: ctx.request.record_key, sent_at: ok ? ctx.now : '', status, updated_at: ctx.now } };
  ctx.result = { request_key: ctx.request.record_key, client_key: ctx.request.client_key, period: ctx.request.period, items: ctx.request_items.map(x => x.item),
    link_ok: !!(ctx.intake || {}).ok, send_status: st, status, token: ctx.test_mode ? ctx.request.token : undefined, text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save the time", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make private code", "Plan the request", "Make upload link", "List what to save", "Save the request")
    w.link("Save the request", "Collect the facts")
    w.chain(last, "Note the time", "Save the time", "Return")
    w.here = {"from": "The monthly run hands over one client at a time.", "job": "We ask one client for the papers we need this month.",
              "person": ["Pick the list of papers for this kind of client.", "Write one clear email with the list and a link.", "Send it after a yes, and note the date."],
              "back": "The result goes back: which papers we asked for, and if the email went out.", "example": "Khan Logistics must send four papers for June.",
              "people": "A person approves each email, unless the owner switched that off."}
    w.example = {"case": "fin3_request", "call": 0}
    N = None
    w.step("PICK THE PAPERS",
           ["Each kind of client has its own list of papers.", "We work out the last day to send them.", "The client gets a private link to upload the files.", "We save the request, with one line for each paper."],
           "settings.doc_chase: checklists, period_types, form_path. CORE SUB 66 (upload link). Tables fin_doc_requests, fin_doc_items.", "write",
           [["Start", "Make private code", "Plan the request", "Make upload link", "List what to save", "Save the request"]],
           like="You take the right checklist from the drawer.", comes_in=["One client: {in._each.name}, for the month {in._each._period}."],
           card=["Papers to ask for: {out.request_items|count}. The first is {out.request_items.0.label}.", "The last day to send them is {out.request.due_date|day}."])
    w.step("SEND THE LIST",
           ["Each paper has a plain name and says where to find it.", "A person reads the email first, unless the owner switched that off.", "After a yes, the email goes to the client, and we note the time.", "If nobody answers in time, we ask again the next working morning."],
           "settings.templates.fin3_request (CORE SUB 54), settings.doc_chase.auto_send, CORE SUB 55, CORE SUB 56. Table fin_doc_requests: status open, no_answer, said_no or not_sent.", "write",
           [["Collect the facts", "Write the message", "Prepare the message", "Ask a person?", "Ask the approver", "Apply the answer", "Send the message", "Note the time", "Save the time", "Return"],
            [N, N, N, N, "Skip: no yes needed", "Skip: go to send", N, N, N, N]], grid=True,
           like="You send the client a letter with the list.", card=["Did the email go out? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, demo addresses are blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 10 Make Requests
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("FIN3_SUB_10", "FIN3 SUB 10 Make Requests", "SUB", SYSTEM,
           "Finds the clients who need a document checklist for the period (all active clients of that period type, or one "
           "client from the owner form), skips those who were asked already, and runs FIN3 SUB 11 for each. On the other days of "
           "the month it only asks again for clients whose email nobody approved in time.",
           folder=FOLDER, tables=["fin_clients", "fin_doc_requests", "core_run_log"])
    start(w)
    code(w, "Choose the month", TZ_JS + r"""
// The schedule on the 1st asks for last month's documents. On other working days it only takes the emails that nobody approved in
// time (status no_answer). The owner form names the client and the period.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const tz = ((ctx.settings || {}).business || {}).timezone;
  const l = localOf(Date.parse(ctx.now), tz); const prev = new Date(Date.UTC(l.y, l.m - 1, 1));
  ctx.period = String(r.period || r.Period || '').trim() || prev.toISOString().slice(0, 7);
  ctx.only_client = String(r.client_key || r.Client || '').trim();
  ctx.period_type = /^FY /.test(ctx.period) ? 'yearly' : 'monthly';
  ctx.only_again = ctx.channel === 'schedule' && l.d !== 1; ctx.closed = ctx.only_again && !inBusinessHours(Date.parse(ctx.now), (ctx.settings || {}).business || {});
  ctx.store_request = { action: 'list', table: 'clients', limit: 100000 }; ctx.record_id = ctx.period;
  return { json: ctx }; });
""")
    run_sub(w, "List clients", "CORE_SUB_63")
    code(w, "Ask for old requests", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'requests', where: [{ field: 'period', value: ctx.period }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List old requests", "CORE_SUB_63")
    code(w, "Find who needs one", r"""
const ctx = Object.assign({}, $input.first().json);
const clients = ($('List clients').first().json.store_result || {}).rows || []; 
// A request that never went out does not count as asked. After a no from a person, only the owner form asks again.
const again = { no_answer: true, not_sent: !ctx.only_again, said_no: !!ctx.only_client }; const old = {}; const have = new Set();
for (const r of (ctx.store_result || {}).rows || []) { if (again[r.status]) old[r.client_key] = { record_key: r.record_key, token: r.token }; else have.add(r.client_key); }
const yes = (x) => !['false', 'no', '0', 'n'].includes(String(x ?? 'true').trim().toLowerCase());
ctx.todo = clients.filter(c => yes(c.active) && (c.period_type || 'monthly') === ctx.period_type && (!ctx.only_client || c.record_key === ctx.only_client) && !have.has(c.record_key))
  .filter(c => !ctx.closed && (!ctx.only_again || old[c.record_key]))
  .map(c => ({ record_key: c.record_key, name: c.name, email: c.email, client_type: c.client_type, period_type: c.period_type || 'monthly', _period: ctx.period, _old: old[c.record_key] || null }));
// We cannot write to a client with no email address, or with a kind that has no list of papers. The team hears it, and the client stays "not asked".
const lists = ((ctx.settings || {}).doc_chase || {}).checklists || {}; const why = (c) => !String(c.email || '').includes('@') ? 'no email address' : !(lists[c.client_type] || []).length ? `no list of papers for the kind "${c.client_type || ''}"` : '';
ctx.cannot = ctx.todo.filter(why).map(c => `- ${c.name || c.record_key}: ${why(c)}`); ctx.todo = ctx.todo.filter(c => !why(c));
ctx.alert = ctx.cannot.length && !ctx.only_again ? { kind: 'info', title: `Papers for ${ctx.period}: ${ctx.cannot.length} client(s) not asked`, text: ctx.cannot.join('\n') + '\n\nPlease fill in what is missing in the client list, then ask them with the form.' } : { skip: true };
ctx.summary = { period: ctx.period, clients: clients.length, already: have.size, new_requests: ctx.todo.length };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    if_(w, "Anyone to ask?", "={{ ($json.todo || []).length > 0 }}")
    code(w, "Take each client", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.todo.map((C) => ({ json: Object.assign({}, slim, { _each: C }) }));
""")
    run_sub(w, "Ask one client", "FIN3_SUB_11", each=True)
    noop(w, "Skip: nobody new", notes="Lane node: every client already has a request for this period.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Find who needs one').first().json);
let made = []; try { made = $('Ask one client').all().map(x => x.json.result).filter(Boolean); } catch (e) { made = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { requests: made }); ctx.path = 'requests:' + made.length; delete ctx.todo;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Choose the month", "List clients", "Ask for old requests", "List old requests", "Find who needs one", "Tell the team", "Anyone to ask?")
    w.link("Anyone to ask?", "Take each client", 0)
    w.link("Anyone to ask?", "Skip: nobody new", 1)
    w.chain("Take each client", "Ask one client", "Build result")
    w.link("Skip: nobody new", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.here = {"from": "A new month starts, or the owner names one client.", "job": "We ask each client for the papers of last month.",
              "person": ["Choose the month we need papers for.", "Find the clients we did not ask yet.", "Send each of them a list."], "back": "The result goes back: who was asked, and for which month.",
              "example": "Khan Logistics must send four papers for June.", "people": "A person approves each email, unless the owner switched that off."}
    w.example = {"case": "fin3_request", "call": 0}
    N = None
    w.step("FIND WHO TO ASK", ["On the first of the month we ask for the month before.", "On other days we only take emails that nobody said yes to in time.", "The owner can also name one client and one month.", "Clients who left us, or have the email already, stay out.", "If a client has no email address, the team hears about it."],
           "Tables fin_clients (active, period_type), fin_doc_requests (status). CORE SUB 61 (alert).", "logic", [["Start", "Choose the month", "List clients", "Ask for old requests", "List old requests", "Find who needs one", "Tell the team"]],
           like="You go through the client list and tick who still needs a letter.", comes_in=["The monthly run, on {in.now|when}."],
           card=["The month: {out.summary.period}. Clients to ask: {out.summary.new_requests}.", "The first is {out.todo.0.name}."])
    w.step("ASK EACH ONE", ["Each client gets one email with a list, and nobody waits for the others.", "If nobody is new, we only write the result.", "At the end we write one line in the log book."],
           "FIN3 SUB 11 once per client, CORE SUB 62.", "write", [["Anyone to ask?", "Take each client", "Ask one client", N, "Build result", "Write run log", "Return"], [N, "Skip: nobody new", N, N, N, N, N]], grid=True,
           like="You write to each client on your list.", card=["Requests written: {out.result.requests|count}.", "The first one asks for {out.result.requests.0.items|count} papers."])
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
    code(w, "Read the link", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.upload_token = String(r.token || r.t || '').trim();
  ctx.store_request = { action: 'find', table: 'requests', where: [{ field: 'token', value: ctx.upload_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find the request", "CORE_SUB_63")
    code(w, "Check the request", r"""
// The binary files stay on the first item (CORE SUB 63 does not carry them), so they are taken from 'Read the link'.
const up = $('Read the link').first();
return $input.all().map((item) => { const ctx = item.json; const R = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.request = R; ctx.stop = !R ? 'invalid link' : R.status === 'closed' ? 'request closed' : '';
  const raw = ctx.raw || {};
  ctx.intake_request = { action: 'save', folder: `FIN-3/${(R || {}).client_key || 'unknown'}/${String((R || {}).period || '').replace(/\s+/g, '')}`,
    files: (raw.files || []).map(f => ({ name: f.name, size: f.size, mime: f.mime, text: f.text || '' })) };
  ctx._test_meta = (raw.files || []).map(f => ({ name: f.name, locked: !!f.locked, error: f.error || '' }));
  delete ctx.store_result;
  return { json: ctx, binary: up.binary }; });
""")
    if_(w, "Is the link good?", "={{ !$json.stop }}")
    run_sub(w, "Save the files", "CORE_SUB_66")
    code(w, "Take each file", r"""
// Files written to disk are read back to get their text; test files carry their text in the request.
const ctx = $input.first().json; const files = (ctx.intake || {}).files || [];
const meta = Object.fromEntries((ctx._test_meta || []).map(m => [String(m.name).replace(/[^A-Za-z0-9._ -]+/g, '_').slice(0, 120), m]));
if (!files.length) return [{ json: { _none: true, path: '', name: '' } }];
return files.map((f) => ({ json: Object.assign({ path: f.path, name: f.name, mime: f.mime || '', size: f.size || 0, text: f.text || '' }, meta[f.name] || {}) }));
""")
    w.add("Open the file", "n8n-nodes-base.readWriteFile", 1.1,
          {"operation": "read", "fileSelector": "={{ $json.path }}", "options": {"dataPropertyName": "data"}},
          notes="Reads each saved file back so its text can be checked. A test file (test://) gives an error item, which is fine.",
          onError="continueRegularOutput")
    w.add("Get the words", "n8n-nodes-base.extractFromFile", 1, {"operation": "pdf", "binaryPropertyName": "data", "options": {}},
          notes="PDF text. A locked PDF, a photo or a scan gives an error item, which the check marks.", onError="continueRegularOutput")
    code(w, "Check each file", CHECK_FILE_JS + r"""
// One result per file. The file name comes from the item before the read, because the PDF reader drops it.
const ctx = $('Save the files').first().json; const s = ctx.settings; const D = s.doc_chase || {}; const R = ctx.request;
const items = ((D.checklists || {})[R.client_type] || []);
let base = []; try { base = $('Take each file').all().map(x => x.json); } catch (e) { base = []; }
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
    code(w, "Ask for the checklist", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'items', where: [{ field: 'request_key', value: ctx.request.record_key }], limit: 1000 }; return { json: ctx }; });")
    run_sub(w, "Open the list", "CORE_SUB_63")
    code(w, "Tick what came", r"""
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
ctx.needs_person = (ctx.file_checks || []).filter(c => c.status === 'review' || (c.status === 'flagged' && (!c.item_key || /^unreadable/.test(c.reason)))); // a scan has no words: a person can still read it
ups.push({ action: 'update', table: 'requests', data: { record_key: ctx.request.record_key, status: ctx.complete ? 'complete' : 'open', completed_at: ctx.complete ? ctx.now : '', updated_at: ctx.now } });
delete ctx.store_result;
return ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the checklist", "CORE_SUB_63", each=True)
    code(w, "List what is missing", PERIOD_JS + r"""
const ctx = Object.assign({}, $('Tick what came').first().json); const R = ctx.request; const pr = periodRange(R.period);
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
    last = _send_block(w, "", "List what is missing", "ctx.request.client_email")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    for end in ("", " (stop)"):
        code(w, f"Build result{end}", r"""
const ctx = Object.assign({}, $input.first().json);
ctx.result = ctx.stop ? { status: ctx.stop } : { status: ctx.complete ? 'complete' : 'open', request_key: ctx.request.record_key,
  files: (ctx.file_checks || []).map(c => ({ name: c.name, item: c.item_key, status: c.status, reason: c.reason })), items: ctx.items_after,
  receipt_status: (ctx.sent || {}).status || '', text: ctx.test_mode ? (ctx.draft || {}).text : undefined };
ctx.path = 'upload:' + ctx.result.status; ctx.record_id = (ctx.request || {}).record_key || '';
delete ctx.intake; delete ctx.checklist_request;
return [{ json: ctx }];
""")
        run_sub(w, f"Write run log{end}", "CORE_SUB_62")
        code(w, f"Return{end}", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the link", "Find the request", "Check the request", "Is the link good?")
    w.link("Is the link good?", "Save the files", 0)
    w.link("Is the link good?", "Build result (stop)", 1)
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    w.chain("Save the files", "Take each file", "Open the file", "Get the words", "Check each file")
    w.chain("Check each file", "Ask for the checklist", "Open the list", "Tick what came", "Save the checklist", "List what is missing")
    w.chain(last, "Tell the team", "Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "A client uploads papers with the private link.", "job": "We check each paper, tick the list, and tell the client what is missing.",
              "person": ["Find out which client this is, and save the files.", "Look at each file: is it the right paper, for the right month?", "Tick the list, and write to the client."],
              "back": "The result goes back: which files are good, and what is still missing.", "example": "Khan Logistics uploads four files, but one is for May.",
              "people": "A person looks at each file we are not sure about, and approves each email."}
    w.example = {"case": "fin3_upload", "call": 0}
    N = None
    w.step("OPEN THE FILES", ["The private link tells us which client and which month.", "We save the files in a folder, and take out the words.", "If the link is wrong or closed, the bottom row ends the run."],
           "Table fin_doc_requests, by token. CORE SUB 66 (save), settings.intake.files_root. PDF words only; onError continues.", "input",
           [["Start", "Read the link", "Find the request", "Check the request", "Is the link good?", "Save the files", "Take each file", "Open the file", "Get the words"], [N, N, N, N, N, "Build result (stop)", "Write run log (stop)", "Return (stop)", N]], grid=True,
           like="You open the envelope and see who sent it.", comes_in=["An upload with {in.raw.Files|count} files. The first is {in.raw.Files.0.filename}."], card=["The first file starts with: \"{out.text|sentence}\""])
    w.step("CHECK EACH PAPER", ["The name and the words tell us which paper it is.", "We look at the dates, to see if the month is right.", "A photo, a scan or a locked file does not count by itself.", "If we are not sure, or cannot read it, a person looks at it.", "Then we tick the list."],
           "settings.doc_chase: checklists.keywords, min_text_chars. Tables fin_doc_items, fin_doc_requests.", "logic", [["Check each file", "Ask for the checklist", "Open the list", "Tick what came", "Save the checklist"]],
           like="You look at each paper, and tick it on the list.", card=["Files looked at: {out.file_checks|count}. The first is {out.file_checks.0.name}: {out.file_checks.0.status|say:received=good;flagged=not good;review=not sure}.", "Why: \"{out.file_checks.0.reason}\"", "Is the list complete? {out.complete|yesno}."])
    w.step("TELL THE CLIENT", ["We say thank you, and name what came.", "We say what is wrong with a file, and what is still missing.", "A person reads the email first, unless the owner switched that off.", "The team hears when a file needs a look, or when all is in."],
           "settings.templates.fin3_receipt (CORE SUB 54), settings.doc_chase.auto_send, CORE SUB 55, CORE SUB 56, CORE SUB 61.", "write",
           [["List what is missing", "Write the message", "Prepare the message", "Ask a person?", "Ask the approver", "Apply the answer", "Send the message", "Tell the team", "Build result", "Write run log", "Return"],
            [N, N, N, N, "Skip: no yes needed", "Skip: go to send", N, N, N, N, N]], grid=True,
           like="You call the client and say what you still need.", card=["The email says: \"{out.draft.text|line:2}\"", "Was it sent? {out.result.receipt_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, demo addresses are blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN3 SUB 14 Send One Reminder and SUB 13 Chase Missing
# ---------------------------------------------------------------------------------------------------------------
def sub14(base):
    w = WF("FIN3_SUB_14", "FIN3 SUB 14 Send One Reminder", "SUB", SYSTEM,
           "Reminds one client about the documents still missing for a period, listing only those, with the same upload link.",
           folder=FOLDER, tables=["fin_doc_requests"])
    start(w)
    code(w, "List what is missing", PERIOD_JS + FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx._each; const pr = periodRange(R.period);
  ctx.request = R; ctx.record_id = R.record_key;
  ctx.draft_request = { template_key: 'fin3_reminder', to_name: R.client_name, fields: { period_label: pr ? pr.label : R.period,
    missing_items: R._missing.map(x => `- ${x.label}${x.status === 'flagged' && x.check_result ? ' (the file we got: ' + x.check_result + ')' : ''}`).join('\n'),
    upload_link: R.upload_link || '', deadline: fmtDate(R.due_date, (ctx.settings.business || {}).timezone) } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "List what is missing", "ctx.request.client_email", again=(
        "{ action: 'list', table: 'items', where: [{ field: 'request_key', value: ctx.request.record_key }] }",
        "((ctx.request._missing || []).some(x => !rows.some(r => r.item === x.item && ['missing', 'flagged'].includes(r.status))) ? 'a paper on the list came in' : '')", ""))
    code(w, "Note the reminder", r"""
return $input.all().map((item) => { const ctx = item.json; const R = ctx.request; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = ok ? { action: 'update', table: 'requests', data: { record_key: R.record_key, reminder_count: String(R._attempt), last_reminder_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP("requests") + r""";
  ctx.result = { request_key: R.record_key, reminder: R._attempt, missing: R._missing.map(x => x.item), send_status: st, outcome: ok ? 'sent' : ctx.not_needed ? 'not needed: ' + ctx.not_needed : 'waiting',
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save the reminder", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain(last, "Note the reminder", "Save the reminder", "Return")
    w.chain("Start", "List what is missing")
    w.here = {"from": "The morning run hands over one client at a time.", "job": "We remind one client about the papers that are still missing.",
              "person": ["Write a short note with only the missing papers.", "Send it after a yes, and note the date."], "back": "The result goes back: which reminder it was, and if it went out.",
              "example": "Khan Logistics has not sent the bank statement for June.", "people": "A person approves each email, unless the owner switched that off."}
    w.example = {"case": "fin3_chase", "call": 0}
    N = None
    w.step("WRITE THE REMINDER", ["We name only the papers that are still missing.", "If a file was not good, we say why.", "The link to upload is the same as before."],
           "settings.templates.fin3_reminder (CORE SUB 54). Tables fin_doc_requests, fin_doc_items.", "logic", [["Start", "List what is missing", "Write the message", "Prepare the message"]],
           like="You look at the list, and write down what has no tick.", comes_in=["One client: {in._each.client_name}, with {in._each._missing|count} paper missing."], card=["The subject line is \"{out.draft.subject}\"", "Still missing: {out.request._missing.0.label}."])
    w.step("GET A YES AND SEND IT", ["A person reads it first, unless the owner switched that off.", "After a yes, we look at the list once more.", "If something came in meanwhile, nothing is sent, and the next run writes a new note.", "Otherwise it goes out by email.", "We count the reminders and note the date."],
           "settings.doc_chase.auto_send, CORE SUB 55, CORE SUB 56. Table fin_doc_requests: reminder_count, last_reminder_at.", "write",
           [["Ask a person?", "Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send the message", "Note the reminder", "Save the reminder", "Return"],
            [N, "Skip: no yes needed", N, N, "Skip: go to send", N, N, N, N]], grid=True,
           like="You show the note to your boss, and post it.", card=["This is reminder number {out.result.reminder}.", "Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, demo addresses are blocked;cancelled=No, it was cancelled}."])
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
  ctx.store_request = { action: 'list', table: 'requests', limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Build result (not now)", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'chase:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Write run log (not now)", "CORE_SUB_62")
    code(w, "Return (not now)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List open requests", "CORE_SUB_63")
    code(w, "Ask for checklists", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'items', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Open the lists", "CORE_SUB_63")
    code(w, "Find what is missing", TZ_JS + r"""
// Requests that were sent and still miss something. Missing = 'missing' or 'flagged' (a file that did not count).
const ctx = Object.assign({}, $input.first().json); const D = ctx.settings.doc_chase || {}; const tz = (ctx.settings.business || {}).timezone;
const reqs = ($('List open requests').first().json.store_result || {}).rows || []; const items = (ctx.store_result || {}).rows || [];
const by = {}; for (const it of items) (by[it.request_key] = by[it.request_key] || []).push(it);
const list = [], escalate = [], done = [];
for (const R of reqs) {
  // An email that never went out: no reminder, but near the deadline the accountant hears that this client was never asked.
  if (['no_answer', 'said_no', 'not_sent'].includes(R.status)) {
    if (!R.escalated_at && daysBetween(Date.parse(ctx.now), Date.parse(R.due_date), tz) <= (D.escalate_days_before ?? 2))
      escalate.push({ record_key: R.record_key, client: R.client_name, period: R.period, due: R.due_date, missing: ['not asked yet, the first email never went out. Use the owner form to ask'] });
    continue; }
  if ((R.status && R.status !== 'open') || !R.sent_at) continue;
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
    run_sub(w, "Check who is due", "CORE_SUB_57")
    code(w, "Plan the run", r"""
const ctx = $input.first().json; const d = ctx.due || {};
const keep = ['record_key', 'client_key', 'client_name', 'client_email', 'period', 'due_date', 'upload_link', '_missing', '_attempt'];
ctx.due_requests = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_requests.length, waiting: (d.waiting || []).length, escalated: ctx.escalate.map(x => x.record_key) };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
""")
    if_(w, "Anyone due?", "={{ ($json.due_requests || []).length > 0 }}")
    code(w, "Take each request", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_requests.map((R) => ({ json: Object.assign({}, slim, { _each: R }) }));
""")
    run_sub(w, "Remind one client", "FIN3_SUB_14", each=True)
    noop(w, "Skip: nobody due", notes="Lane node: no reminder due today.")
    code(w, "List the late ones", r"""
// Near the deadline the accountant gets one message listing every client still missing documents; each request is marked.
// Before any client is written to: a reminder may wait for a person's yes, and the accountant has no time to lose.
const ctx = Object.assign({}, $('Plan the run').first().json);
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
ctx.alert = ctx.escalate.length ? { kind: 'info', urgent: true, title: 'Documents still missing near the deadline',
  text: ctx.escalate.map(x => `${x.client} (${x.period}, due ${x.due}): ${x.missing.join(', ')}`).join('\n') } : { skip: true };
const ups = writes ? ctx.escalate.map(x => ({ action: 'update', table: 'requests', data: { record_key: x.record_key, escalated_at: ctx.now, updated_at: ctx.now } })) : [];
const list = ups.length ? ups : [""" + NOOP("requests") + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the marks", "CORE_SUB_63", each=True)
    code(w, "Join the marks", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the accountant", "CORE_SUB_61")
    code(w, "Build result", r"""
// Live, a reminder waits for a person's yes, and this run goes on after the first answer: sent lists only what was done by then. Each reminder saves its own result.
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Remind one client').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent }); ctx.path = 'chase:done'; ctx.record_id = ctx.today_local;
delete ctx.store_request; delete ctx.store_result; delete ctx.due_requests; delete ctx.escalate; delete ctx.alert;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List open requests", 0)
    w.link("Working time?", "Build result (not now)", 1)
    w.chain("Build result (not now)", "Write run log (not now)", "Return (not now)")
    w.chain("List open requests", "Ask for checklists", "Open the lists", "Find what is missing", "Check who is due", "Plan the run", "List the late ones", "Save the marks", "Join the marks", "Tell the accountant", "Anyone due?")
    w.link("Anyone due?", "Take each request", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Take each request", "Remind one client", "Build result")
    w.link("Skip: nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "The morning run asks us to look at the open requests.", "job": "We find who still owes us papers, and remind each of them.",
              "person": ["Check that the office is open.", "Find the clients with papers missing.", "Remind them, and tell the accountant if time is short."], "back": "The result goes back: who was reminded, and which ones are late.",
              "example": "Khan Logistics has not sent the bank statement for June.", "people": "A person approves each email. The accountant decides what to do close to the last day."}
    w.example = {"case": "fin3_chase", "call": 0}
    N = None
    w.step("CHECK THE DAY", ["We write to clients only in working hours.", "At other times the run ends in the bottom row, and nobody hears from us."], "settings.business: hours, timezone, holidays.", "logic",
           [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Build result (not now)", "Write run log (not now)", "Return (not now)"]], grid=True,
           like="You look at the calendar before you write to anyone.", comes_in=["The morning run, on {in.now|when}."], card=["Is it working time? {out.not_now|say:=Yes, the office is open;*=No, the office is closed}. The date is {out.today_local|day}."])
    w.step("FIND WHO IS LATE", ["We take the requests that still miss a paper.", "The settings say how many days we wait before each reminder.", "We also look for clients whose last day is very close.", "Clients we never asked, because nobody said yes, count here too."],
           "Tables fin_doc_requests (status), fin_doc_items. settings.doc_chase: reminder_days, escalate_days_before. CORE SUB 57 (calendar days).", "logic",
           [["List open requests", "Ask for checklists", "Open the lists", "Find what is missing", "Check who is due", "Plan the run"]],
           like="You go through the lists, and look for empty boxes.", card=["Clients to remind today: {out.summary.due}. The first is {out.due_requests.0.client_name}.", "Clients very close to the last day: {out.escalate|count}."])
    w.step("REMIND EACH ONE", ["First the accountant gets one message about the clients who are nearly too late.", "Each client is in that message only once.", "Then each client gets a reminder, and nobody waits for the others.", "At the end we write one line in the log book."],
           "FIN3 SUB 14 once per request. CORE SUB 61, CORE SUB 62. Table fin_doc_requests: escalated_at.", "write",
           [["List the late ones", "Save the marks", "Join the marks", "Tell the accountant", "Anyone due?", "Take each request", "Remind one client", N, "Build result", "Write run log", "Return"], [N, N, N, N, N, "Skip: nobody due", N, N, N, N, N]], grid=True,
           like="You warn your boss about the last ones, and write to each client.", card=["Reminders written: {out.result.sent|count}.", "The accountant heard about {out.result.escalated|count} client who is close to the last day."])
    return w


def build_fin3(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, doc_chase=DOC_CHASE,
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "base_url: the public address of this n8n. files_root must be inside N8N_RESTRICT_FILE_ACCESS_TO."})
    s["business"] = dict(base["business"], name="Mehta and Co, Chartered Accountants", industry="Accounting firm",
                         signature="Team Mehta and Co", holidays=["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"])
    month = {"make": lambda w: schedule(w, "Each morning", "55 10 * * *",
                                        notes="10:55 each day (time zone of the business, in the workflow settings). On the 1st: asks every monthly client for last month's documents. "
                                              "On other working days: only the emails that nobody approved in time."),
             "channel": "schedule", "what": "Each morning, the full round on the 1st", "needs": "Nothing"}
    owner = {"make": lambda w: form_trigger(w, "Owner form: one client", "fin3-new", "Ask a client for documents",
                                            "Sends one client the checklist for a period.",
                                            [{"fieldLabel": "Client", "requiredField": True, "placeholder": "The client key, for example C-001"},
                                             {"fieldLabel": "Period", "requiredField": True, "placeholder": "2027-09, or FY 2026-27"}]),
             "channel": "form", "what": "The owner asks one client", "needs": "Nothing"}
    upload = {"make": lambda w: form_trigger(w, "Client upload form", "fin3-upload", "Upload your documents",
                                             "Add the documents we asked for, as PDF files. You can upload more than once. We cannot read a photo: please use the PDF that your bank or your app gives you.",
                                             [{"fieldLabel": "Files", "fieldType": "file", "multipleFiles": True,
                                               "acceptFileTypes": ".pdf", "requiredField": True},
                                              {"fieldType": "hiddenField", "fieldName": "token"}]),
              "channel": "form", "what": "The client uploads files with the link from the request", "needs": "settings.intake"}
    chase = {"make": lambda w: schedule(w, "Each working morning", "5 11 * * 1-6",
                                        notes="11:05 Monday to Saturday (time zone of the business, in the workflow settings)."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    subs = [sub11(base), sub10(base), sub12(base), sub14(base), sub13(base)]
    m1 = main("FIN3_MAIN_01", "FIN3 MAIN 01 New Period", SYSTEM,
              "On the 1st of each month (or from the owner form) sends each client the checklist of documents for the period, "
              "made for their client type, with one upload link.", FOLDER, s, "FIN3_SUB_10", [month, owner],
              "fin3-main01-test", "Body: {period, client_key (optional), now}.",
              reader={
                  "story": {"job": "Each month we ask our clients for the papers of the month before.", "person": ["Start on the first day of the month.", "Ask the papers desk to write to each client."],
                            "example": "Khan Logistics must send four papers for June.", "people": "A person approves each email, unless the owner switched that off."},
                  "case": "fin3_request", "title": "START EACH MONTH", "desk": "Run the papers desk", "like": "You turn the page of the calendar, and a new month begins.",
                  "what": ["A clock starts this workflow each morning.", "On the first of the month, we write to all clients.", "On other days, we only ask again when nobody said yes in time.", "The owner can also use a form, for one client and one month."], "needs": "Schedule Trigger, cron 55 10 * * *. Form Trigger, path fin3-new.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE PAPERS DESK", "like": "You ask someone to write to the clients.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds the clients and sends each one a list.", "Its result comes back here at the end."], "card": ["The month: {out.result.period}. Requests written: {out.result.requests|count}."]}})
    m2 = main("FIN3_MAIN_02", "FIN3 MAIN 02 Upload", SYSTEM,
              "Runs when a client uploads documents: checks each file (which document, right period, readable, not locked), "
              "updates the checklist and sends a receipt.", FOLDER, s, "FIN3_SUB_12", [upload], "fin3-main02-test",
              "Body: {token, files: [{name, text, locked}], now}.",
              reader={
                  "story": {"job": "When a client uploads papers, we check them and say what is missing.", "person": ["Take the files from the client.", "Ask the checking desk to look at each one."],
                            "example": "Khan Logistics uploads four files, but one is for May.", "people": "A person looks at each file we are not sure about, and approves each email."},
                  "case": "fin3_upload", "title": "TAKE THE PAPERS", "desk": "Run the checking desk", "like": "You take an envelope from the client.",
                  "what": ["Our email has a private link to a simple upload form.", "The client can add files all at once, or one by one."], "needs": "Form Trigger, path fin3-upload, with the hidden field token. settings.intake.",
                  "comes_in": ["An upload with {in.Files|count} files."], "card": ["The files go on as they came. The first is {out.Files.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE CHECKING DESK", "like": "You pass the envelope to the person with the list.",
                           "what": ["We start a note with the files and all the settings.", "The desk checks each file and writes to the client.", "Its result comes back here at the end."], "card": ["Files checked: {out.result.files|count}.", "The list is {out.result.status|say:complete=complete;open=not complete yet;*=not found}."]}})
    m3 = main("FIN3_MAIN_03", "FIN3 MAIN 03 Chase Run", SYSTEM,
              "Each working morning reminds clients about the documents still missing (only those) and tells the accountant "
              "when a deadline is close.", FOLDER, s, "FIN3_SUB_13", [chase], "fin3-main03-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each working morning we remind clients about papers that are still missing.", "person": ["Start each working morning, at the same time.", "Ask the reminder desk to look at the open requests."],
                            "example": "Khan Logistics has not sent the bank statement for June.", "people": "A person approves each email. The accountant decides what to do close to the last day."},
                  "case": "fin3_chase", "title": "START EACH MORNING", "desk": "Run the reminder desk", "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Saturday.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 5 11 * * 1-6.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE REMINDER DESK", "like": "You ask someone to go through the lists.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds who is late and writes to them.", "Its result comes back here at the end."], "card": ["Clients to remind: {out.result.due}. Reminders written: {out.result.sent|count}."]}})
    return subs + [m1, m2, m3]
