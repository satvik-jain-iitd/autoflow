"""
fin1.py - FIN-1 Overdue invoices chased (TUC sheet v1, wave 1).

Expert method: a credit controller starts before the due date (a friendly note about 5 days before), a short note on the
due day, firmer notes at +3, +7 and +15 days, and a phone call by a person around +30. Before every note they check the
money has not already arrived. A promise to pay pauses the chase until that date; a dispute stops it and goes to the
owner. They never threaten. Money never moves by itself.
  FIN1 MAIN 01 Invoice Chase    a schedule each working morning -> FIN1 SUB 10
  FIN1 MAIN 02 Customer Reply   a reply in words, forwarded as {from, text} -> FIN1 SUB 12
  FIN1 SUB 10 Chase Run         open invoices; skips paid, promised and disputed ones; CORE 57 (calendar days from the
                                due date, an invoice found late gets today's stage); FIN1 SUB 11 once per due invoice
  FIN1 SUB 11 Send One Note     the stage's template with amounts and dates from the row (CORE 54), a pay link (CORE 65),
                                approval (CORE 55), send (CORE 56), saves the stage and a log row. The +30 stage is a call
                                by a person: the owner is told, nothing goes to the customer.
  FIN1 SUB 12 Read Reply        fixed rules: paid (owner checks), will pay on a date (pauses until then), dispute (stops,
                                owner told); anything else goes to a person
Invoices live in fin_invoices (filled by the client's export or FIN-2), notes in fin_reminder_log.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, switch, webhook
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS

SYSTEM = "FIN-1"
FOLDER = "Blueprint / FIN-1 Overdue Invoices Chased"
TABLES = {"invoices": "fin_invoices", "reminder_log": "fin_reminder_log"}

# Stage n = the n-th entry of chase.days. Amounts, numbers and dates come from the invoice row only.
TEMPLATES = {
    "fin1_s1": "Hi {name},\n\nA friendly note that invoice {invoice_no} for {amount_due} is due on {due_date}.{pay_line}{invoice_line}\n\n"
               "Thank you for your business.\n\n{signature}",
    "fin1_s1_subject": "Invoice {invoice_no} is due on {due_date}",
    "fin1_s2": "Hi {name},\n\nInvoice {invoice_no} for {amount_due} is due today, {due_date}.{pay_line}{invoice_line}\n\n"
               "If you have already paid, thank you, and please ignore this note.\n\n{signature}",
    "fin1_s2_subject": "Invoice {invoice_no} is due today",
    "fin1_s3": "Hi {name},\n\nInvoice {invoice_no} for {amount_due} was due on {due_date} and is now {days_overdue} days overdue."
               "{pay_line}{invoice_line}\n\nIf something about the invoice is not right, just reply and tell us.\n\n{signature}",
    "fin1_s3_subject": "Invoice {invoice_no} is overdue",
    "fin1_s4": "Hi {name},\n\nWe have not yet received {amount_due} for invoice {invoice_no}, which was due on {due_date} "
               "({days_overdue} days ago).{pay_line}{invoice_line}{msme_line}\n\nCould you let us know when we can expect the payment?\n\n{signature}",
    "fin1_s4_subject": "Payment for invoice {invoice_no}",
    "fin1_s5": "Hi {name},\n\nInvoice {invoice_no} for {amount_due} is now {days_overdue} days overdue (it was due on {due_date}). "
               "Please arrange the payment this week, or reply with the date when you will pay.{pay_line}{invoice_line}{msme_line}\n\n{signature}",
    "fin1_s5_subject": "Invoice {invoice_no}: {days_overdue} days overdue",
}

CHASE = {"days": [-5, 0, 3, 7, 15, 30], "labels": ["-5", "0", "+3", "+7", "+15", "+30"], "call_from_stage": 6,
         "max_per_run": 60, "currency": "INR",
         "msme_note": False, "msme_from_stage": 4, "udyam_no": "",
         "msme_text": "\n\nAs a registered micro or small enterprise ({udyam_no}), we would like to mention that under the MSMED "
                      "Act, 2006 payment for goods or services from an MSME is due within 45 days.",
         "_doc": "days: when each note is due, counted from the due date (minus = before). The stage at call_from_stage is a "
                 "phone call by a person: the owner is told, nothing is sent. msme_note: switch on only if the business is a "
                 "registered micro or small enterprise and the customer is a business; check the text with your CA."}

NOOP_FIND = "{ action: 'find', table: 'invoices', where: [{ field: 'record_key', value: '__none__' }] }"

BALANCE_JS = r"""
const num = (x) => { const n = Number(String(x ?? '').replace(/[^0-9.-]/g, '')); return isFinite(n) ? n : 0; };
const balanceOf = (I) => Math.round((num(I.amount) - num(I.paid_amount)) * 100) / 100;
"""


# ---------------------------------------------------------------------------------------------------------------
# FIN1 SUB 11 Send One Note
# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("FIN1_SUB_11", "FIN1 SUB 11 Send One Note", "SUB", SYSTEM,
           "Sends one invoice the note for its stage: amounts and dates from the row, a pay link, approval by a person, then "
           "the send. Saves the stage and a log row. The +30 stage is a phone call: the owner is told, nothing is sent.",
           folder=FOLDER, tables=["fin_invoices", "fin_reminder_log"])
    start(w)
    code(w, "Plan the note", BALANCE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx._each || {}; const c = ctx.settings.chase || {};
  ctx.invoice = I; ctx.record_id = I.record_key; ctx.balance = balanceOf(I);
  ctx.stage = I._attempt; ctx.stage_label = (c.labels || [])[I._attempt - 1] || String(I._attempt);
  ctx.is_call = I._attempt >= (c.call_from_stage || 99);
  ctx.payment_request = { amount: ctx.balance, currency: I.currency || c.currency || 'INR', ref: I.invoice_no, existing_link: I.pay_link || '',
    customer: { name: I.customer_name, email: I.customer_email } };
  return { json: ctx }; });
""")
    if_(w, "A call?", "={{ $json.is_call === true }}",
        notes="True for the +30 stage: a person phones the customer. Nothing is sent to the customer.")
    code(w, "Call note for the owner", FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice; const c = ctx.settings.chase || {};
  ctx.alert = { kind: 'info', urgent: true, title: 'Please call about an overdue invoice',
    text: `${I.customer_name} (${I.customer_email || 'no email'}): invoice ${I.invoice_no}, ${fmtMoney(ctx.balance, I.currency || c.currency)} due since ${fmtDate(I.due_date, (ctx.settings.business || {}).timezone)}. Please phone them and send a statement of account.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Save the call stage", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, last_stage: String(ctx.stage), last_reminder_at: ctx.now, status: 'with_owner', updated_at: ctx.now } };
  ctx.result = { record_key: I.record_key, invoice_no: I.invoice_no, stage: ctx.stage, label: ctx.stage_label, kind: 'call', balance: ctx.balance, outcome: 'owner_told' };
  return { json: ctx }; });
""")
    run_sub(w, "Save call", "CORE_SUB_63")
    code(w, "Call: Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending for the call stage.")
    run_sub(w, "Get the pay link", "CORE_SUB_65")
    code(w, "Write note", FMT_TIME_JS + TZ_JS + r"""
// Every number in the note comes from the row: the balance (amount minus paid), the invoice number, the due date.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice; const s = ctx.settings; const c = s.chase || {};
  const tz = (s.business || {}).timezone; const cur = I.currency || c.currency || 'INR';
  const overdue = Math.max(0, daysBetween(Date.parse(I.due_date), Date.parse(ctx.now), tz));
  const pay = (ctx.payment || {}).ok ? `\n\nYou can pay here: ${ctx.payment.link}` : '\n\nOur bank details are on the invoice.';
  const msme = c.msme_note === true && String(I.customer_type || '').toLowerCase() === 'business' && ctx.stage >= (c.msme_from_stage || 4) && c.udyam_no
    ? String(c.msme_text || '').replace('{udyam_no}', c.udyam_no) : '';
  ctx.draft_request = { template_key: 'fin1_s' + ctx.stage, to_name: I.customer_name, optional_fields: ['invoice_line', 'msme_line'],
    fields: { invoice_no: I.invoice_no, amount_due: fmtMoney(ctx.balance, cur), due_date: fmtDate(I.due_date, tz), days_overdue: String(overdue),
      pay_line: pay, invoice_line: I.pdf_ref ? `\n\nInvoice: ${I.pdf_ref}` : '', msme_line: msme } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Note to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.invoice.customer_email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Approve note", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send note", "CORE_SUB_56")
    code(w, "Save the stage", r"""
// Sent (or a dry run in test mode): the stage is saved. A person said no: the chase pauses with the owner. No answer: nothing
// changes, so the note is due again on the next run.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  const st = (ctx.sent || {}).status || ''; const dec = (ctx.approval || {}).decision || '';
  const moved = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  let data = null, outcome = 'waiting';
  if (moved) { data = { record_key: I.record_key, last_stage: String(ctx.stage), last_reminder_at: ctx.now, pay_link: I.pay_link || (ctx.payment || {}).link || '', updated_at: ctx.now }; outcome = 'sent'; }
  else if (dec === 'rejected') { data = { record_key: I.record_key, status: 'with_owner', updated_at: ctx.now }; outcome = 'paused'; }
  ctx.store_request = data ? { action: 'update', table: 'invoices', data } : """ + NOOP_FIND + r""";
  ctx.result = { record_key: I.record_key, invoice_no: I.invoice_no, stage: ctx.stage, label: ctx.stage_label, skipped: I._skipped || 0, kind: 'note',
    balance: ctx.balance, amount_text: ctx.draft_request.fields.amount_due, send_status: st, approval: dec, outcome,
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save invoice", "CORE_SUB_63")
    code(w, "Log the note", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.result;
  ctx.store_request = { action: 'insert', table: 'reminder_log', data: { record_key: r.record_key + '-' + r.stage + '-' + Date.parse(ctx.now).toString(36),
    invoice_key: r.record_key, invoice_no: r.invoice_no, stage: String(r.stage), stage_label: r.label, amount_due: String(r.balance),
    sent_at: r.outcome === 'sent' ? ctx.now : '', send_status: r.send_status, channel: 'email', approval: r.approval } };
  return { json: ctx }; });
""")
    run_sub(w, "Save log row", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Plan the note", "A call?")
    w.link("A call?", "Call note for the owner", 0)
    w.link("A call?", "Get the pay link", 1)
    w.chain("Call note for the owner", "Tell the owner", "Save the call stage", "Save call", "Call: Return")
    w.chain("Get the pay link", "Write note", "Write the message", "Note to send", "Approve note", "Approved?", "Send note",
            "Save the stage", "Save invoice", "Log the note", "Save log row", "Return")
    N = None
    w.step("PLAN", "The balance (amount minus paid) and the stage. The +30 stage is a call: the owner is told (bottom row) "
           "and nothing goes to the customer.", "settings.chase", "logic",
           [["Start", "Plan the note", "A call?", N, N, N, N, N],
            [N, N, N, "Call note for the owner", "Tell the owner", "Save the call stage", "Save call", "Call: Return"]], grid=True)
    w.step("WRITE", "Pay link (CORE SUB 65: the link on the row, or UPI), then the stage's template with every number "
           "from the row (CORE SUB 54).", "settings.payments, settings.templates.fin1_*", "logic",
           [["Get the pay link", "Write note", "Write the message", "Note to send"]])
    w.step("APPROVE AND SEND", "A person approves every note (CORE SUB 55); CORE SUB 56 sends.", "settings.approval, settings.send",
           "write", [["Approve note", "Approved?", "Send note"]])
    w.step("SAVE", "The stage on the invoice and one row in the note log.", "Tables fin_invoices, fin_reminder_log", "write",
           [["Save the stage", "Save invoice", "Log the note", "Save log row", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN1 SUB 10 Chase Run
# ---------------------------------------------------------------------------------------------------------------
PREPARE_JS = BALANCE_JS + r"""
// Payment check first: paid (balance 0), disputed and promised invoices get no note. A promise pauses until its date.
const ctx = Object.assign({}, $('Check the day').first().json); const s = ctx.settings; const c = s.chase || {};
const rows = ($('List invoices').first().json.store_result || {}).rows || [];
const yes = (x) => ['true', 'yes', '1', 'y'].includes(String(x || '').trim().toLowerCase());
const items = [], stops = [], promised = [];
for (const I of rows) {
  const bal = balanceOf(I);
  if (bal <= 0) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'paid', why: 'paid' }); continue; }
  if (yes(I.dispute)) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'disputed', why: 'dispute', customer: I.customer_name, balance: bal }); continue; }
  if (I.promise_date && String(I.promise_date).slice(0, 10) >= ctx.today_local) { promised.push(I.record_key); continue; }
  if (!I.customer_email) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'with_owner', why: 'no email' }); continue; }
  items.push(Object.assign({}, I, { last_stage: Number(I.last_stage || 0) }));
}
ctx.stops = stops; ctx.promised = promised;
ctx.due_request = { mode: 'calendar_days', items, days: c.days || [-5, 0, 3, 7, 15, 30], max_per_run: c.max_per_run || 0, catch_up: 'latest',
  anchor_field: 'due_date', attempts_field: 'last_stage', last_field: 'last_reminder_at', inbound_field: '_none', business: s.business, now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
"""

PLAN_JS = r"""
const ctx = $input.first().json; const d = ctx.due || {};
const keep = ['record_key', 'invoice_no', 'customer_key', 'customer_name', 'customer_email', 'customer_type', 'amount', 'paid_amount', 'currency',
  'due_date', 'pay_link', 'pdf_ref', '_attempt', '_final', '_due_day', '_skipped'];
ctx.due_invoices = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_invoices.length, held: (d.held || []).length, waiting: (d.waiting || []).length,
  done: (d.escalate || []).length, promised: ctx.promised.length, stopped: ctx.stops.map(x => ({ record_key: x.record_key, invoice_no: x.invoice_no, why: x.why })) };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
"""

STOPS_JS = r"""
// Saves the new status of paid, disputed and no-email invoices, so they are not read again. A new dispute tells the owner.
const ctx = Object.assign({}, $('Plan the run').first().json);
ctx.sent_list = []; try { ctx.sent_list = $('Chase one invoice').all().map(x => x.json.result).filter(Boolean); } catch (e) { ctx.sent_list = []; }
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
const ups = writes ? ctx.stops.map(x => ({ action: 'update', table: 'invoices', data: { record_key: x.record_key, status: x.status, updated_at: ctx.now } })) : [];
const disputes = ctx.stops.filter(x => x.why === 'dispute');
ctx.alert = disputes.length ? { kind: 'info', title: 'Disputed invoices: chase stopped', text: disputes.map(x => `${x.invoice_no} (${x.customer}): ${x.balance}`).join('\n') } : { skip: true };
const list = ups.length ? ups : [""" + NOOP_FIND + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
"""


def sub10(base):
    w = WF("FIN1_SUB_10", "FIN1 SUB 10 Chase Run", "SUB", SYSTEM,
           "The daily chase: reads open invoices, skips paid, promised and disputed ones, finds the stage each one is due "
           "for (CORE SUB 57, calendar days from the due date) and runs FIN1 SUB 11 for each.",
           folder=FOLDER, tables=["fin_invoices", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : ((biz.holidays || []).includes(ctx.today_local) ? 'holiday' : 'outside business hours');
  ctx.store_request = { action: 'list', table: 'invoices', where: [{ field: 'status', value: 'open' }], limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Not now: Build result", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'chase:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Not now: Write run log", "CORE_SUB_62")
    code(w, "Not now: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending outside working time: nothing was read or sent.")
    run_sub(w, "List invoices", "CORE_SUB_63")
    code(w, "Prepare invoices", PREPARE_JS)
    run_sub(w, "Who is due?", "CORE_SUB_57")
    code(w, "Plan the run", PLAN_JS)
    if_(w, "Anyone due?", "={{ ($json.due_invoices || []).length > 0 }}")
    code(w, "One item per invoice", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_invoices.map((I) => ({ json: Object.assign({}, slim, { _each: I }) }));
""")
    run_sub(w, "Chase one invoice", "FIN1_SUB_11", each=True)
    noop(w, "Nobody due", notes="Lane node: no note due today.")
    code(w, "Status updates", STOPS_JS)
    run_sub(w, "Save statuses", "CORE_SUB_63", each=True)
    code(w, "One alert", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Status updates').first().json);
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent: ctx.sent_list });
ctx.path = 'chase:done'; ctx.record_id = ctx.today_local;
delete ctx.store_request; delete ctx.store_result; delete ctx.due_invoices; delete ctx.stops; delete ctx.alert;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: today, due, sent, stopped, promised, waiting.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List invoices", 0)
    w.link("Working time?", "Not now: Build result", 1)
    w.chain("Not now: Build result", "Not now: Write run log", "Not now: Return")
    w.chain("List invoices", "Prepare invoices", "Who is due?", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "One item per invoice", 0)
    w.link("Anyone due?", "Nobody due", 1)
    w.chain("One item per invoice", "Chase one invoice", "Status updates")
    w.link("Nobody due", "Status updates")
    w.chain("Status updates", "Save statuses", "One alert", "Tell the owner", "Build result", "Write run log", "Return")
    N = None
    w.step("CHECK THE DAY", "Only on a working day, in business hours, not on a holiday. Otherwise the bottom row ends the run.",
           "settings.business", "logic",
           [["Start", "Check the day", "Working time?", N, N, N],
            [N, N, N, "Not now: Build result", "Not now: Write run log", "Not now: Return"]], grid=True)
    w.step("WHO IS DUE", "Open invoices. Paid, disputed or promised ones get no note. CORE SUB 57: the stage due today; an "
           "invoice found late gets today's stage, not an old one.", "Table fin_invoices, settings.chase", "logic",
           [["List invoices", "Prepare invoices", "Who is due?", "Plan the run", "Anyone due?"]])
    w.step("CHASE", "FIN1 SUB 11 once per due invoice, one after another.", "FIN1 SUB 11", "write",
           [["One item per invoice", "Chase one invoice"], [N, "Nobody due"]], grid=True)
    w.step("SAVE AND FINISH", "Paid, disputed and no-email invoices get their new status; a new dispute tells the owner. "
           "Then the result and a run-log row.", "Tables fin_invoices, core_run_log, settings.alert", "write",
           [["Status updates", "Save statuses", "One alert", "Tell the owner", "Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN1 SUB 12 Read Reply
# ---------------------------------------------------------------------------------------------------------------
READ_REPLY_JS = r"""
// Fixed rules. Dispute wins (it stops the chase), then "paid" (the owner checks), then a promise with a date we can read.
// A promise without a clear date, or anything else, goes to a person. Dates are read in the business time zone.
const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
const WD = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const ymd = (y, m, d) => { const t = new Date(Date.UTC(y, m, d)); return (t.getUTCMonth() === m && t.getUTCDate() === d) ? t.toISOString().slice(0, 10) : ''; };
const readDate = (text, today) => {
  const t = String(text || '').toLowerCase(); const [Y, M, D] = today.split('-').map(Number); const base = new Date(Date.UTC(Y, M - 1, D));
  const plus = (n) => { const x = new Date(base); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  let m;
  if ((m = t.match(/\b(\d{1,2})[\/.-](\d{1,2})(?:[\/.-](\d{2,4}))?\b/))) { const y = m[3] ? (m[3].length === 2 ? 2000 + Number(m[3]) : Number(m[3])) : Y; const r = ymd(y, Number(m[2]) - 1, Number(m[1])); if (r) return r < today && !m[3] ? ymd(y + 1, Number(m[2]) - 1, Number(m[1])) : r; }
  if ((m = t.match(/\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b/)) || (m = t.match(/\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+(\d{1,2})(?:st|nd|rd|th)?\b/))) {
    const day = Number(/\d/.test(m[1]) ? m[1] : m[2]); const mon = MON.indexOf(/\d/.test(m[1]) ? m[2] : m[1]);
    let r = ymd(Y, mon, day); if (r && r < today) r = ymd(Y + 1, mon, day); if (r) return r; }
  if (/\b(tomorrow|kal)\b/.test(t)) return plus(1);
  if (/\btoday\b|\baaj\b/.test(t)) return today;
  if (/\bnext week\b|\bagle hafte\b/.test(t)) { const wd = (base.getUTCDay() + 6) % 7; return plus(7 - wd); }
  if (/\b(end of (the |this )?month|month end|month-end)\b/.test(t)) { const r = new Date(Date.UTC(Y, M, 0)); return r.toISOString().slice(0, 10); }
  for (let i = 0; i < 7; i++) if (new RegExp('\\b' + WD[i] + '\\b').test(t)) { const wd = (base.getUTCDay() + 6) % 7; let n = (i - wd + 7) % 7; if (n === 0) n = 7; return plus(n); }
  if ((m = t.match(/\b(?:on|by|before)\s+(?:the\s+)?(\d{1,2})(?:st|nd|rd|th)\b/))) { let r = ymd(Y, M - 1, Number(m[1])); if (r && r < today) r = ymd(M === 12 ? Y + 1 : Y, M % 12, Number(m[1])); if (r) return r; }
  return '';
};
const readReply = (text, today) => {
  const t = ' ' + String(text || '').toLowerCase().replace(/[’']/g, "'") + ' ';
  const DISPUTE = /(\bdispute|\bwrong (amount|invoice|rate|bill)|\b(amount|invoice|bill|rate|price)\b[^.?!]{0,30}\b(is |are )?(wrong|incorrect)\b|\bincorrect\b|\bnot (yet )?(received|delivered)|\bnever (received|got)|\bovercharg|\bissue with (the |this )?(invoice|bill)|\bdiscrepan|\bgalat\b|\bdid not (order|receive)|\bdidn't (order|receive))/;
  const PAID = /(\balready paid|\bhave paid|\bhas been paid|\bpaid (it|this|yesterday|today|last|on|the)|\bpayment (is )?(done|made|sent|transferred|completed)|\btransferred\b|\bneft\b|\bimps\b|\butr\b|\bpaisa (bhej|de) diya|\bpayment kar (di|diya)|\bkar diya\b)/;
  const PROMISE = /(\bwill (pay|transfer|clear|release|send)|\bshall (pay|transfer)|\bpay (by|on|before)|\bpayment (by|on|before|will)|\bcan pay\b|\bde denge|\bkar denge|\bbhej denge|\brelease (it|the payment))/;
  if (DISPUTE.test(t)) return { meaning: 'dispute' };
  if (PAID.test(t)) return { meaning: 'paid' };
  if (PROMISE.test(t)) { const d = readDate(t, today); return d ? { meaning: 'promise', date: d } : { meaning: 'unclear', why: 'a promise with no clear date' }; }
  return { meaning: 'unclear' };
};
"""


def sub12(base):
    w = WF("FIN1_SUB_12", "FIN1 SUB 12 Read Reply", "SUB", SYSTEM,
           "Reads a customer's reply to an invoice note with fixed rules: a dispute stops the chase and tells the owner, "
           "'paid' asks the owner to check, a promise with a date pauses the chase until then, anything else goes to a person.",
           folder=FOLDER, tables=["fin_invoices", "core_run_log"])
    start(w)
    code(w, "Read reply", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.reply = { from: String(r.from || r.email || '').trim().toLowerCase(), text: String(r.text || r.message || '').trim(), invoice_no: String(r.invoice_no || '').trim() };
  ctx.today_local = localOf(Date.parse(ctx.now), ((ctx.settings || {}).business || {}).timezone).ymd;
  ctx.store_request = { action: 'list', table: 'invoices', where: [{ field: 'customer_email', value: ctx.reply.from || '__none__' }], limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "Find their invoices", "CORE_SUB_63")
    code(w, "Find the meaning", READ_REPLY_JS + BALANCE_JS + r"""
// The invoice: the number written in the reply, else the one named by the forwarder, else the oldest open one.
return $input.all().map((item) => { const ctx = item.json; const R = ctx.reply; const rows = ((ctx.store_result || {}).rows || []).filter(x => x.status === 'open' || x.status === 'with_owner');
  const named = rows.find(x => x.invoice_no && (R.text.toLowerCase().includes(String(x.invoice_no).toLowerCase()) || String(x.invoice_no) === R.invoice_no));
  const I = named || rows.filter(x => balanceOf(x) > 0).sort((a, b) => String(a.due_date).localeCompare(String(b.due_date)))[0] || null;
  const m = readReply(R.text, ctx.today_local);
  ctx.invoice = I; ctx.meaning = m.meaning; ctx.promise_date = m.date || ''; ctx.record_id = (I || {}).record_key || '';
  ctx.next = !I ? 'person' : m.meaning === 'unclear' ? 'person' : m.meaning;
  delete ctx.store_result;
  return { json: ctx }; });
""")
    switch(w, "What did they say?", "={{ $json.next }}", ["dispute", "paid", "promise", "person"], fallback=False)
    code(w, "Stop for dispute", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, dispute: 'yes', status: 'disputed', updated_at: ctx.now } };
  ctx.alert = { kind: 'info', urgent: true, title: 'Invoice disputed: chase stopped', text: `${I.customer_name}: invoice ${I.invoice_no}. They wrote: "${ctx.reply.text.slice(0, 300)}"` };
  ctx.reply_status = 'disputed'; return { json: ctx }; });
""")
    code(w, "Owner checks payment", r"""
// The chase stops until the owner sees the money (then marks it paid) or puts the invoice back to open.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, status: 'check_payment', updated_at: ctx.now } };
  ctx.alert = { kind: 'info', title: 'Customer says they paid: please check', text: `${I.customer_name}: invoice ${I.invoice_no}. They wrote: "${ctx.reply.text.slice(0, 300)}". Mark it paid, or set the status back to open.` };
  ctx.reply_status = 'check_payment'; return { json: ctx }; });
""")
    code(w, "Pause until the promise", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, promise_date: ctx.promise_date, updated_at: ctx.now } };
  ctx.alert = { kind: 'info', title: 'Promise to pay', text: `${I.customer_name}: invoice ${I.invoice_no} promised for ${ctx.promise_date}. The chase waits until then.` };
  ctx.reply_status = 'promised'; return { json: ctx }; });
""")
    code(w, "Hand to a person", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice || {};
  ctx.alert = { kind: 'info', title: 'Invoice reply needs a person', text: `${I.customer_name || ctx.reply.from}${I.invoice_no ? ' (invoice ' + I.invoice_no + ')' : ' (no open invoice found)'}: "${ctx.reply.text.slice(0, 300)}"` };
  ctx.reply_status = 'to_person'; ctx.store_request = """ + NOOP_FIND + r"""; return { json: ctx }; });
""")
    noop(w, "To the save step", notes="Lane node: carries the 'paid' path along its own row.")
    noop(w, "To the save step 2", notes="Lane node: carries the promise path along its own row.")
    noop(w, "To the save step 3", notes="Lane node: carries the person path along its own row.")
    run_sub(w, "Save the change", "CORE_SUB_63")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $input.first().json);
ctx.result = { status: ctx.reply_status, meaning: ctx.meaning, promise_date: ctx.promise_date, invoice_no: (ctx.invoice || {}).invoice_no || '' };
ctx.path = 'reply:' + ctx.reply_status; delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read reply", "Find their invoices", "Find the meaning", "What did they say?")
    w.link("What did they say?", "Stop for dispute", 0)
    w.link("What did they say?", "Owner checks payment", 1)
    w.link("What did they say?", "Pause until the promise", 2)
    w.link("What did they say?", "Hand to a person", 3)
    w.link("Stop for dispute", "Save the change")
    w.link("Owner checks payment", "To the save step")
    w.link("Pause until the promise", "To the save step 2")
    w.link("Hand to a person", "To the save step 3")
    w.link("To the save step", "Save the change")
    w.link("To the save step 2", "Save the change")
    w.link("To the save step 3", "Save the change")
    w.chain("Save the change", "Tell the owner", "Build result", "Write run log", "Return")
    N = None
    w.step("READ THE REPLY", "Finds the customer's open invoices and reads the reply with fixed rules (dispute, paid, "
           "a promise with a date). Anything else goes to a person.", "Table fin_invoices (CORE SUB 63)", "logic",
           [["Start", "Read reply", "Find their invoices", "Find the meaning", "What did they say?"]])
    w.step("ACT", "Dispute: the chase stops. Paid: the owner checks. Promise: the chase waits for the date. Then the owner is told.",
           "Table fin_invoices, settings.alert", "write",
           [["Stop for dispute", N, "Save the change", "Tell the owner", "Build result", "Write run log", "Return"],
            ["Owner checks payment", "To the save step", N, N, N, N, N],
            ["Pause until the promise", "To the save step 2", N, N, N, N, N],
            ["Hand to a person", "To the save step 3", N, N, N, N, N]], grid=True)
    return w


def build_fin1(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, chase=CHASE,
                     payments={"provider": "upi", "upi_id": "", "payee_name": base["business"]["name"],
                               "_doc": "upi_id: the business's UPI id (from its bank app). Empty: notes say the bank details are on the invoice."})
    s["business"] = dict(base["business"], holidays=["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"])
    sched = {"make": lambda w: schedule(w, "Each working morning", "50 10 * * 1-6",
                                        notes="10:50 Monday to Saturday (instance time zone). Hours and holidays are checked again inside."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    words = {"make": lambda w: webhook(w, "Reply in words", "fin1-reply", respond="onReceived", auth=True),
             "channel": "reply", "what": "A customer's reply, forwarded as {from, text, invoice_no}",
             "needs": "Header Auth 'AutoFlow Intake Key' (the same forwarder as SAL-1)"}
    subs = [sub11(base), sub10(base), sub12(base)]
    m1 = main("FIN1_MAIN_01", "FIN1 MAIN 01 Invoice Chase", SYSTEM,
              "Each working morning sends the invoice notes that are due (5 days before, on the due day, +3, +7, +15) after "
              "a person approves each one, and tells the owner to call at +30. Paid, promised and disputed invoices are skipped.",
              FOLDER, s, "FIN1_SUB_10", [sched], "fin1-main01-test", "Body: {now}. The result lists the notes and calls.")
    m2 = main("FIN1_MAIN_02", "FIN1 MAIN 02 Customer Reply", SYSTEM,
              "Reads a customer's reply to an invoice note: a dispute stops the chase, 'paid' goes to the owner to check, a "
              "promise with a date pauses the chase until then.", FOLDER, s, "FIN1_SUB_12", [words], "fin1-main02-test",
              "Body: {from, text, invoice_no, now}.")
    return subs + [m1, m2]
