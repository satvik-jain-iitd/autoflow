"""
fin1.py - FIN-1 Overdue invoices chased (TUC sheet v1, wave 1).

Expert method: a credit controller starts before the due date (a friendly note about 5 days before), a short note on the
due day, firmer notes at +3, +7 and +15 days, and a phone call by a person around +30. Before every note they check the
money has not already arrived. A promise to pay pauses the chase until that date; a dispute stops it and goes to the
owner. They never threaten. Money never moves by itself.
  FIN1 MAIN 01 Invoice Chase    a schedule each working morning -> FIN1 SUB 10
  FIN1 MAIN 02 Customer Reply   a reply in words, forwarded as {from, text} -> FIN1 SUB 12
  FIN1 SUB 10 Chase Run         open and part-paid invoices; skips paid, promised and disputed ones; CORE 57 (calendar days from the
                                due date, an invoice found late gets today's stage); FIN1 SUB 11 once per due invoice
  FIN1 SUB 11 Send One Note     the stage's template with amounts and dates from the row (CORE 54), a pay link (CORE 65),
                                approval (CORE 55), send (CORE 56), saves the stage and a log row. The +30 stage is a call
                                by a person: the owner is told, nothing goes to the customer.
  FIN1 SUB 12 Read Reply        fixed rules: paid (owner checks), will pay on a date (pauses until then), dispute (stops,
                                owner told); anything else goes to a person
Invoices live in fin_invoices (filled by the client's export or FIN-2), notes in fin_reminder_log.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, switch, webhook
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS, look_again, apply_answer_js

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
    code(w, "Work out the balance", BALANCE_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx._each || {}; const c = ctx.settings.chase || {};
  ctx.invoice = I; ctx.record_id = I.record_key; ctx.balance = balanceOf(I);
  ctx.stage = I._attempt; ctx.stage_label = (c.labels || [])[I._attempt - 1] || String(I._attempt);
  ctx.is_call = I._attempt >= (c.call_from_stage || 99);
  ctx.payment_request = { amount: ctx.balance, currency: I.currency || c.currency || 'INR', ref: I.invoice_no, // The old link asks for the whole amount. After a part payment a new one is needed.
    existing_link: num(I.paid_amount) > 0 ? '' : I.pay_link || '',
    customer: { name: I.customer_name, email: I.customer_email } };
  return { json: ctx }; });
""")
    if_(w, "Is it a call?", "={{ $json.is_call === true }}",
        notes="True for the +30 stage: a person phones the customer. Nothing is sent to the customer.")
    code(w, "Write to the owner", FMT_TIME_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice; const c = ctx.settings.chase || {};
  ctx.alert = { kind: 'info', urgent: true, title: 'Please call about an overdue invoice',
    text: `${I.customer_name} (${I.customer_email || 'no email'}): invoice ${I.invoice_no}, ${fmtMoney(ctx.balance, I.currency || c.currency)} due since ${fmtDate(I.due_date, (ctx.settings.business || {}).timezone)}. Please phone them and send a statement of account.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "List what to save (call)", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, last_stage: String(ctx.stage), last_reminder_at: ctx.now, status: 'with_owner', updated_at: ctx.now } };
  ctx.result = { record_key: I.record_key, invoice_no: I.invoice_no, stage: ctx.stage, label: ctx.stage_label, kind: 'call', balance: ctx.balance, outcome: 'owner_told' };
  return { json: ctx }; });
""")
    run_sub(w, "Save the call", "CORE_SUB_63")
    code(w, "Return (call)", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending for the call stage.")
    run_sub(w, "Get the pay link", "CORE_SUB_65")
    code(w, "Collect the facts", BALANCE_JS + FMT_TIME_JS + TZ_JS + r"""
// Every number in the note comes from the row: the balance (amount minus paid), the invoice number, the due date.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice; const s = ctx.settings; const c = s.chase || {};
  const tz = (s.business || {}).timezone; const cur = I.currency || c.currency || 'INR';
  const overdue = Math.max(0, daysBetween(Date.parse(I.due_date), Date.parse(ctx.now), tz));
  const got = num(I.paid_amount) > 0 ? `\n\nThank you for the ${fmtMoney(num(I.paid_amount), cur)} you have already paid. ${fmtMoney(ctx.balance, cur)} is still open.` : '';
  const pay = got + ((ctx.payment || {}).ok ? `\n\nYou can pay here: ${ctx.payment.link}` : '\n\nOur bank details are on the invoice.');
  const msme = c.msme_note === true && String(I.customer_type || '').toLowerCase() === 'business' && ctx.stage >= (c.msme_from_stage || 4) && c.udyam_no
    ? String(c.msme_text || '').replace('{udyam_no}', c.udyam_no) : '';
  ctx.draft_request = { template_key: 'fin1_s' + ctx.stage, to_name: I.customer_name, optional_fields: ['invoice_line', 'msme_line'],
    fields: { invoice_no: I.invoice_no, amount_due: fmtMoney(ctx.balance, cur), due_date: fmtDate(I.due_date, tz), days_overdue: String(overdue),
      pay_line: pay, invoice_line: I.pdf_ref ? `\n\nInvoice: ${I.pdf_ref}` : '', msme_line: msme } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the reminder", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.invoice.customer_email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", apply_answer_js("{ action: 'find', table: 'invoices', where: [{ field: 'record_key', value: ctx.invoice.record_key }] }"))
    look_again(w, """!row ? 'the invoice is gone from the list' : balanceOf(row) <= 0 ? 'it is paid' : num(row.paid_amount) !== num(ctx.invoice.paid_amount) ? 'a part was paid in the meantime'
    : !['open', 'part_paid'].includes(row.status) ? 'the invoice is now ' + String(row.status).replace(/_/g, ' ') : row.promise_date && String(row.promise_date).slice(0, 10) >= new Date(nowMs).toISOString().slice(0, 10) ? 'they named a day to pay' : ''""", before=BALANCE_JS)
    run_sub(w, "Send the reminder", "CORE_SUB_56")
    code(w, "Note what happened", r"""
// Sent (or a dry run in test mode): the stage is saved. A person said no: the chase pauses with the owner. No answer: nothing
// changes, so the note is due again on the next run.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  const st = (ctx.sent || {}).status || ''; const dec = (ctx.approval || {}).decision || '';
  const moved = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  let data = null, outcome = 'waiting';
  if (moved) { data = { record_key: I.record_key, last_stage: String(ctx.stage), last_reminder_at: ctx.now, pay_link: (ctx.payment || {}).link || I.pay_link || '', updated_at: ctx.now }; outcome = 'sent'; }
  else if (ctx.not_needed) outcome = 'not needed: ' + ctx.not_needed;
  else if (dec === 'rejected') { data = { record_key: I.record_key, status: 'with_owner', updated_at: ctx.now }; outcome = 'paused'; }
  ctx.store_request = data ? { action: 'update', table: 'invoices', data } : """ + NOOP_FIND + r""";
  ctx.result = { record_key: I.record_key, invoice_no: I.invoice_no, stage: ctx.stage, label: ctx.stage_label, skipped: I._skipped || 0, kind: 'note',
    balance: ctx.balance, amount_text: ctx.draft_request.fields.amount_due, send_status: st, approval: dec, outcome,
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save on the invoice", "CORE_SUB_63")
    code(w, "Prepare the log", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.result;
  ctx.store_request = { action: 'insert', table: 'reminder_log', data: { record_key: r.record_key + '-' + r.stage + '-' + Date.parse(ctx.now).toString(36),
    invoice_key: r.record_key, invoice_no: r.invoice_no, stage: String(r.stage), stage_label: r.label, amount_due: String(r.balance),
    sent_at: r.outcome === 'sent' ? ctx.now : '', send_status: r.send_status, channel: 'email', approval: r.approval } };
  return { json: ctx }; });
""")
    run_sub(w, "Log the reminder", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Work out the balance", "Is it a call?")
    w.link("Is it a call?", "Write to the owner", 0)
    w.link("Is it a call?", "Get the pay link", 1)
    w.chain("Write to the owner", "Tell the owner", "List what to save (call)", "Save the call", "Return (call)")
    w.chain("Get the pay link", "Collect the facts", "Write the message", "Prepare the reminder", "Ask the approver", "Apply the answer", "Read it once more")
    w.chain("Check it still fits", "Send the reminder", "Note what happened", "Save on the invoice", "Prepare the log", "Log the reminder", "Return")
    N = None
    w.here = {"from": "The morning run hands over one invoice at a time.", "job": "We remind one customer about one invoice.",
              "person": ["Look up how much is still owed.", "Write a polite reminder with the right numbers.", "Send it after a yes, and note the date."],
              "back": "The result goes back: reminded, waiting, or a call for the owner.", "example": "Sunita Kumar owes Rs 11,800, and it was due three days ago.",
              "people": "A person approves each reminder. For very late invoices the owner makes a call."}
    w.example = {"case": "fin1_chase", "call": 0}
    N = None
    w.step("CHECK WHAT IS OWED",
           ["We take the amount, and subtract what is already paid.", "The number of late days tells us which reminder to use.", "If it is very late, a letter is not enough.", "Then the bottom row asks the owner to call the customer."],
           "settings.chase: days, labels, call_from_stage. CORE SUB 61 (alert). Table fin_invoices.", "logic",
           [["Start", "Work out the balance", "Is it a call?", N, N, N, N, N],
            [N, N, N, "Write to the owner", "Tell the owner", "List what to save (call)", "Save the call", "Return (call)"]], grid=True,
           like="You open the invoice and see how much is still missing.",
           comes_in=["Invoice {in._each.invoice_no} for {in._each.customer_name}."],
           card=["Still owed: Rs {out.balance}.", "Is it time for a call? {out.is_call|yesno}, a reminder is enough."])
    w.step("WRITE THE REMINDER",
           ["We add a link to pay, or say where the bank details are.", "If a part is already paid, we say thank you for it first.", "Each number comes from the invoice, and nothing is guessed.", "The later it is, the firmer the words get.", "We stay polite, and never threaten anyone."],
           "settings.payments (CORE SUB 65), settings.templates.fin1_s1 to fin1_s5 (CORE SUB 54), settings.chase.msme_note.", "logic",
           [["Get the pay link", "Collect the facts", "Write the message", "Prepare the reminder"]],
           like="You write a short and polite letter.", card=["The subject line is \"{out.outbound.subject}\"", "It says how late it is: {out.draft_request.fields.days_overdue} days."])
    w.step("GET A YES AND SEND IT",
           ["A person reads each reminder before it goes out.", "After a yes, we look at the invoice once more.", "If they paid in the meantime, nothing is sent.", "Otherwise it goes to the customer by email.", "We note the date on the invoice and in the log book.", "With no answer, we ask again on the next working day."],
           "CORE SUB 55 (approval), CORE SUB 56 (send). Tables fin_invoices, fin_reminder_log.", "write",
           [["Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send the reminder", "Note what happened", "Save on the invoice", "Prepare the log", "Log the reminder", "Return"]],
           like="You show the letter to your boss, post it, and note the date.",
           card=["Did a person say yes? {out.result.approval}.", "Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN1 SUB 10 Chase Run
# ---------------------------------------------------------------------------------------------------------------
PREPARE_JS = BALANCE_JS + r"""
// Open and part-paid invoices (FIN-4 sets part_paid) are chased; the rest of a part-paid one is still owed.
// Payment check first: paid (balance 0), disputed and promised invoices get no note. A promise pauses until its date.
const ctx = Object.assign({}, $('Check the day').first().json); const s = ctx.settings; const c = s.chase || {};
const rows = (($('List invoices').first().json.store_result || {}).rows || []).filter(x => x.status === 'open' || x.status === 'part_paid');
const yes = (x) => ['true', 'yes', '1', 'y'].includes(String(x || '').trim().toLowerCase());
const items = [], stops = [], promised = [];
for (const I of rows) {
  const bal = balanceOf(I);
  if (bal <= 0) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'paid', why: 'paid' }); continue; }
  if (yes(I.dispute)) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'disputed', why: 'dispute', customer: I.customer_name, balance: bal }); continue; }
  if (I.promise_date && String(I.promise_date).slice(0, 10) >= ctx.today_local) { promised.push(I.record_key); continue; }
  if (!I.customer_email) { stops.push({ record_key: I.record_key, invoice_no: I.invoice_no, status: 'with_owner', why: 'no email', customer: I.customer_name, balance: bal }); continue; }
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
// Saves the new status of paid, disputed and no-email invoices, so they are not read again. The owner hears about a new dispute, and about an invoice with no email address.
// Before anyone is written to: a reminder may wait for a person's yes, and the owner must hear about a dispute at once.
const ctx = Object.assign({}, $('Plan the run').first().json);
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
const ups = writes ? ctx.stops.map(x => ({ action: 'update', table: 'invoices', data: { record_key: x.record_key, status: x.status, updated_at: ctx.now } })) : [];
const disputes = ctx.stops.filter(x => x.why === 'dispute');
const noMail = ctx.stops.filter(x => x.why === 'no email'); const line = (x) => `${x.invoice_no} (${x.customer || 'no name'}): ${x.balance}`;
ctx.alert = disputes.length + noMail.length ? { kind: 'info', title: disputes.length ? 'Disputed invoices: chase stopped' : 'Invoices with no email address',
  text: [disputes.length ? disputes.map(line).join('\n') : '', noMail.length ? `No email address, so nobody gets a reminder. Please call them, or add the address and set the status back to open:\n${noMail.map(line).join('\n')}` : ''].filter(Boolean).join('\n\n') } : { skip: true };
const list = ups.length ? ups : [""" + NOOP_FIND + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
"""


def sub10(base):
    w = WF("FIN1_SUB_10", "FIN1 SUB 10 Chase Run", "SUB", SYSTEM,
           "The daily chase: reads open and part-paid invoices, skips paid, promised and disputed ones, finds the stage each one is due "
           "for (CORE SUB 57, calendar days from the due date) and runs FIN1 SUB 11 for each.",
           folder=FOLDER, tables=["fin_invoices", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : ((biz.holidays || []).includes(ctx.today_local) ? 'holiday' : 'outside business hours');
  // The list step filters on one value only, so all invoices are read and the open and part-paid ones are kept in the next Code step.
  ctx.store_request = { action: 'list', table: 'invoices', limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Build result (not now)", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'chase:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Write run log (not now)", "CORE_SUB_62")
    code(w, "Return (not now)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending outside working time: nothing was read or sent.")
    run_sub(w, "List invoices", "CORE_SUB_63")
    code(w, "Leave out paid ones", PREPARE_JS)
    run_sub(w, "Check who is due", "CORE_SUB_57")
    code(w, "Plan the run", PLAN_JS)
    if_(w, "Anyone due?", "={{ ($json.due_invoices || []).length > 0 }}")
    code(w, "Take each invoice", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_invoices.map((I) => ({ json: Object.assign({}, slim, { _each: I }) }));
""")
    run_sub(w, "Remind one customer", "FIN1_SUB_11", each=True)
    noop(w, "Skip: nobody due", notes="Lane node: no note due today.")
    code(w, "List what to save", STOPS_JS)
    run_sub(w, "Save the changes", "CORE_SUB_63", each=True)
    code(w, "Join the changes", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
// Live, a reminder waits for a person's yes, and this run goes on after the first answer: sent lists only what was done by then. Each reminder saves its own result.
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Remind one customer').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent });
ctx.path = 'chase:done'; ctx.record_id = ctx.today_local;
delete ctx.store_request; delete ctx.store_result; delete ctx.due_invoices; delete ctx.stops; delete ctx.alert;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: today, due, sent, stopped, promised, waiting.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List invoices", 0)
    w.link("Working time?", "Build result (not now)", 1)
    w.chain("Build result (not now)", "Write run log (not now)", "Return (not now)")
    w.chain("List invoices", "Leave out paid ones", "Check who is due", "Plan the run", "List what to save", "Save the changes", "Join the changes", "Tell the owner", "Anyone due?")
    w.link("Anyone due?", "Take each invoice", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Take each invoice", "Remind one customer", "Build result")
    w.link("Skip: nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "The morning run asks us to look at the open invoices.", "job": "We find who is due for a reminder today, and write to each of them.",
              "person": ["Check that the office is open.", "Look at each open invoice, and leave out the paid ones.", "Send a reminder to each customer who is due for one."],
              "back": "The result goes back: who was reminded, and who was left out.", "example": "Sunita Kumar owes Rs 11,800, and it was due three days ago.",
              "people": "A person approves each reminder. For very late invoices the owner makes a call."}
    w.example = {"case": "fin1_chase", "call": 0}
    N = None
    w.step("CHECK THE DAY", ["We write to people only in working hours.", "At other times the run ends in the bottom row, and nobody hears from us."],
           "settings.business: hours, timezone, holidays.", "logic",
           [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Build result (not now)", "Write run log (not now)", "Return (not now)"]], grid=True,
           like="You look at the calendar before you write to anyone.", comes_in=["The morning run, on {in.now|when}."],
           card=["Is it working time? {out.not_now|say:=Yes, the office is open;*=No, the office is closed}. The date is {out.today_local|day}."])
    w.step("CHOOSE WHO TO REMIND",
           ["We leave out invoices that are paid or in a dispute.", "If a customer paid only a part, we ask for the rest.", "If a customer named a day to pay, we wait for that day.", "The first note goes out a few days early, and more come after the due date."],
           "Table fin_invoices, status open or part_paid. settings.chase: days, max_per_run. CORE SUB 57 (calendar days).", "logic",
           [["List invoices", "Leave out paid ones", "Check who is due", "Plan the run"]],
           like="You go through the unpaid bills in the folder.", card=["Invoices due for a reminder today: {out.summary.due}.", "The first is {out.due_invoices.0.invoice_no}, for {out.due_invoices.0.customer_name}."])
    w.step("REMIND EACH ONE",
           ["First we mark the paid invoices, and those in a dispute.", "The owner hears about each dispute, and each missing email address.", "Then each customer gets a reminder, and nobody waits for the others.", "At the end we write one line in the log book."],
           "FIN1 SUB 11 once per invoice. CORE SUB 61, CORE SUB 62. Table fin_invoices.", "write",
           [["List what to save", "Save the changes", "Join the changes", "Tell the owner", "Anyone due?", "Take each invoice", "Remind one customer", N, "Build result", "Write run log", "Return"],
            [N, N, N, N, N, "Skip: nobody due", N, N, N, N, N]], grid=True,
           like="You tidy the folder, and write to each person on your list.",
           card=["Reminders written: {out.result.sent|count}.", "Was the first one sent? {out.result.sent.0.send_status|say:dry_run=No, this is a test run, so nothing is really sent;sent=Yes;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# FIN1 SUB 12 Read Reply
# ---------------------------------------------------------------------------------------------------------------
READ_REPLY_JS = r"""
// Fixed rules. Dispute wins (it stops the chase), then "paid" (the owner checks), then a promise with a date we can read.
// A promise without a clear date, or anything else, goes to a person. Dates are read in the business time zone.
const MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
// The names of the days and months in Hindi, in Latin and in Hindi letters, are read as the English ones.
const HI = [[/\bsomv?aa?r\b|सोमवार/g, 'monday'], [/\bmangalv?aa?r\b|मंगलवार/g, 'tuesday'], [/\bbudhv?aa?r\b|बुधवार/g, 'wednesday'], [/\b(guru|brihaspati)v?aa?r\b|गुरुवार|गुरूवार/g, 'thursday'], [/\bshukrav?aa?r\b|शुक्रवार/g, 'friday'], [/\bshaniv?aa?r\b|शनिवार/g, 'saturday'], [/\b(ravi|it)v?aa?r\b|रविवार|इतवार/g, 'sunday'],
  [/जनवरी/g, 'jan'], [/फ़?रवरी/g, 'feb'], [/मार्च/g, 'mar'], [/अप्रैल/g, 'apr'], [/मई/g, 'may'], [/जून/g, 'jun'], [/जुलाई/g, 'jul'], [/अगस्त/g, 'aug'], [/सितंबर|सितम्बर/g, 'sep'], [/अक्टूबर/g, 'oct'], [/नवंबर|नवम्बर/g, 'nov'], [/दिसंबर|दिसम्बर/g, 'dec'],
  [/(\d{1,2}) (tarikh|taarikh|tareekh|तारीख)/g, 'on $1th'], [/अगले (हफ़्ते|हफ्ते|सप्ताह)/g, 'next week'], [/महीने के (आखिर|अंत)|\b(mahine|month) (ke|k) (end|aakhir|ant)\b/g, 'end of month'], [/आज/g, 'today'], [/(^|\s)कल(?=\s|$)/g, '$1tomorrow'], [/परसों|\bparso(n)?\b/g, 'day after tomorrow']];
const WD = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
const ymd = (y, m, d) => { const t = new Date(Date.UTC(y, m, d)); return (t.getUTCMonth() === m && t.getUTCDate() === d) ? t.toISOString().slice(0, 10) : ''; };
const readDate = (text, today) => {
  let t = String(text || '').toLowerCase(); for (const [re, to] of HI) t = t.replace(re, to); const [Y, M, D] = today.split('-').map(Number); const base = new Date(Date.UTC(Y, M - 1, D));
  const plus = (n) => { const x = new Date(base); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); };
  let m;
  if ((m = t.match(/\b(\d{1,2})[\/.-](\d{1,2})(?:[\/.-](\d{2,4}))?\b/))) { const y = m[3] ? (m[3].length === 2 ? 2000 + Number(m[3]) : Number(m[3])) : Y; const r = ymd(y, Number(m[2]) - 1, Number(m[1])); if (r) return r < today && !m[3] ? ymd(y + 1, Number(m[2]) - 1, Number(m[1])) : r; }
  if ((m = t.match(/\b(\d{1,2})(?:st|nd|rd|th)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b/)) || (m = t.match(/\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+(\d{1,2})(?:st|nd|rd|th)?\b/))) {
    const day = Number(/\d/.test(m[1]) ? m[1] : m[2]); const mon = MON.indexOf(/\d/.test(m[1]) ? m[2] : m[1]);
    let r = ymd(Y, mon, day); if (r && r < today) r = ymd(Y + 1, mon, day); if (r) return r; }
  if (/\bday after tomorrow\b/.test(t)) return plus(2);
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
  const DISPUTE = /(\bnever ordered\b|\b(is|are|was) not right\b|\breturned (half|some|part|all|the|your|most)\b|\bcharged\b[^.?!]{0,20}\b(twice|two times|double)\b|\bnot (yet )?(finished|complete|completed)\b|\b(will not|won't|not going to) pay (for|this (bill|invoice))|\bmila hi nahi\b|\b(maal|samaa?n|item|delivery|order)\b[^.?!]{0,15}\bnahi (mila|mili|aaya|aayi|pahuncha)\b|\bkharab\b|\btay nahi\b|गलत|ग़लत|नहीं (मिला|आया|पहुँचा|पहुंचा)|खराब|ख़राब|\bdispute|\bwrong (amount|invoice|rate|bill)|\b(amount|invoice|bill|rate|price)\b[^.?!]{0,30}\b(is |are )?(wrong|incorrect)\b|\bincorrect\b|\bnot (yet )?(received|delivered)|\bnever (received|got)|\bovercharg|\bissue with (the |this )?(invoice|bill)|\bdiscrepan|\bgalat\b|\bdid not (order|receive)|\bdidn't (order|receive))/;
  const PAID = /(\b(money|amount|payment|cheque|check|dues?|balance) (was|were|has been|have been|is|got)( already)? (sent|paid|transferred|deposited|credited|made|done|cleared)\b|\bdeposited\b|\bpais[ae] (bhej|de|daal|dal) (diy[ae]|di|chuk[ae])\b|\b(kar|bhej|de) (diya|diye|di) (hai|hain|tha|the|thi)\b|(पेमेंट|भुगतान|पैसे|पैसा|रकम)[^।.?!]{0,15}(कर दिया|भेज दि|दे दि|हो गया|हो चुका|डाल दि)|\balready paid|\bhave paid|\bhas been paid|\bpaid (it|this|yesterday|today|last|on|the)|\bpayment (is )?(done|made|sent|transferred|completed)|\btransferred\b|\b(neft|imps|rtgs|upi) (is )?(done|made|sent|kar|kiya|ho gaya)|\b(did|done|made|sent) (the |an? )?(neft|imps|rtgs|upi)\b|\butr\b.{0,20}\d|\bpaisa (bhej|de) diya|\bpayment kar (di|diya)|\bpayment ho (gaya|gayi|chuka|chuki)|\bkar diya\b)/;
  // What will happen, or did not happen, is never a payment: those words are taken out before we look for "paid".
  const PAYWORD = '(?:paid|pay|payment|neft|rtgs|imps|upi|transfer(?:red)?|clear(?:ed)?|releas(?:e|ed)|settled?|remit(?:ted)?|process(?:ed)?)';
  const HI_NOT = /(पेमेंट|भुगतान|पैसे|पैसा|रकम)[^।.?!]{0,20}नहीं|नहीं[^।.?!]{0,15}(दिया|भेजा|हुआ|किया)/g;
  const SOON = /(\b(kar|de|bhej|daal|dal) ?(dunga|dungi|doonga|doongi|denge|dege|dunge)\b|\bho ?(jayega|jayegi|jaega|jaegi|jaayega)\b|\byou(?:'ll| will) (?:have|get|receive)\b|\bpayment is (?:scheduled|planned)\b|\breleas(?:e|es|ing) (?:all |the |our )?payments?\b|(कर|दे|भेज|डाल) ?(दू[ँं]ग|देंग)|हो जाएग|दे देंग)/;
  const FUTURE = new RegExp("(?:\\b(?:will|shall|going to|plan to|planning to|about to|expect to|expected to|should)\\b|'ll\\b)[^.?!,;]{0,30}\\b" + PAYWORD + '\\b');
  const NOTYET = new RegExp("(?:\\b(?:not|never|yet to|unable to|cannot|nahi|nahin|without)\\b|n't\\b)[^.?!,;]{0,30}\\b" + PAYWORD + '\\b|\\b(?:paid|payment|paisa|paise|transfer|neft)\\b[^.?!,;]{0,20}\\b(?:nahi|nahin|not|pending)\\b');
  const happened = t.replace(new RegExp(FUTURE.source, 'g'), ' ').replace(new RegExp(NOTYET.source, 'g'), ' ').replace(HI_NOT, ' ');
  const PROMISE = /(\bwill (pay|transfer|clear|release|send)|\bshall (pay|transfer)|\bpay (by|on|before)|\bpayment (by|on|before|will)|\bcan pay\b|\bde denge|\bkar denge|\bbhej denge|\brelease (it|the payment))/;
  // 'We have not received the invoice' asks for a copy. It says nothing about the goods, so it is not a dispute.
  const noCopy = t.replace(/\b(not (yet )?|never |did not |didn't )(received?|got|get) ((the|your|any|an?|this|our|that|tax|gst) ){0,3}(invoice|bill|copy|e-?mail|mail|attachment|(bank |account )?details|link)\b/g, ' ')
    .replace(/\b(invoice|bill|mail|copy)\b[^.?!,;]{0,12}\bnahi (mila|mili|aaya|aayi)\b|(बिल|इनवॉइस|मेल|कॉपी)[^।.?!]{0,12}नहीं (मिला|आया)/g, ' ');
  if (DISPUTE.test(noCopy)) return { meaning: 'dispute' };
  if (PAID.test(happened)) return { meaning: 'paid' };
  if (PROMISE.test(t) || FUTURE.test(t) || SOON.test(t)) { const d = readDate(t, today); return d ? { meaning: 'promise', date: d } : { meaning: 'unclear', why: 'a promise with no clear date' }; }
  return { meaning: 'unclear' };
};
"""


def sub12(base):
    w = WF("FIN1_SUB_12", "FIN1 SUB 12 Read Reply", "SUB", SYSTEM,
           "Reads a customer's reply to an invoice note with fixed rules: a dispute stops the chase and tells the owner, "
           "'paid' asks the owner to check, a promise with a date pauses the chase until then, anything else goes to a person.",
           folder=FOLDER, tables=["fin_invoices", "core_run_log"])
    start(w)
    code(w, "Read the reply", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.reply = { from: String(r.from || r.email || '').trim().toLowerCase(), text: String(r.text || r.message || '').trim(), invoice_no: String(r.invoice_no || '').trim() };
  ctx.today_local = localOf(Date.parse(ctx.now), ((ctx.settings || {}).business || {}).timezone).ymd;
  ctx.store_request = { action: 'list', table: 'invoices', where: [{ field: 'customer_email', value: ctx.reply.from || '__none__' }], limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "Find their invoices", "CORE_SUB_63")
    code(w, "Read the meaning", READ_REPLY_JS + BALANCE_JS + r"""
// The invoice: the number written in the reply, else the one named by the forwarder, else the oldest open one.
return $input.all().map((item) => { const ctx = item.json; const R = ctx.reply; const rows = ((ctx.store_result || {}).rows || []).filter(x => ['open', 'part_paid', 'with_owner'].includes(x.status));
  const named = rows.find(x => x.invoice_no && (R.text.toLowerCase().includes(String(x.invoice_no).toLowerCase()) || String(x.invoice_no) === R.invoice_no));
  const I = named || rows.filter(x => balanceOf(x) > 0).sort((a, b) => String(a.due_date).localeCompare(String(b.due_date)))[0] || null;
  const m = readReply(R.text, ctx.today_local);
  ctx.invoice = I; ctx.meaning = m.meaning; ctx.promise_date = m.date || ''; ctx.record_id = (I || {}).record_key || '';
  ctx.next = !I ? 'person' : m.meaning === 'unclear' ? 'person' : m.meaning;
  delete ctx.store_result;
  return { json: ctx }; });
""")
    switch(w, "What did they say?", "={{ $json.next }}", ["dispute", "paid", "promise", "person"], fallback=False,
           labels={"dispute": "They do not agree", "paid": "They say it is paid", "promise": "They name a day", "person": "Not clear"})
    code(w, "Stop the reminders", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, dispute: 'yes', status: 'disputed', updated_at: ctx.now } };
  ctx.alert = { kind: 'info', urgent: true, title: 'Invoice disputed: chase stopped', text: `${I.customer_name}: invoice ${I.invoice_no}. They wrote: "${ctx.reply.text.slice(0, 300)}"` };
  ctx.reply_status = 'disputed'; return { json: ctx }; });
""")
    code(w, "Ask for a check", r"""
// The chase stops until the owner sees the money (then marks it paid) or puts the invoice back to open.
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, status: 'check_payment', updated_at: ctx.now } };
  ctx.alert = { kind: 'info', title: 'Customer says they paid: please check', text: `${I.customer_name}: invoice ${I.invoice_no}. They wrote: "${ctx.reply.text.slice(0, 300)}". Mark it paid, or set the status back to open.` };
  ctx.reply_status = 'check_payment'; return { json: ctx }; });
""")
    code(w, "Wait for that day", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice;
  ctx.store_request = { action: 'update', table: 'invoices', data: { record_key: I.record_key, promise_date: ctx.promise_date, updated_at: ctx.now } };
  ctx.alert = { kind: 'info', title: 'Promise to pay', text: `${I.customer_name}: invoice ${I.invoice_no} promised for ${ctx.promise_date}. The chase waits until then.` };
  ctx.reply_status = 'promised'; return { json: ctx }; });
""")
    code(w, "Write to the team", r"""
return $input.all().map((item) => { const ctx = item.json; const I = ctx.invoice || {};
  ctx.alert = { kind: 'info', title: 'Invoice reply needs a person', text: `${I.customer_name || ctx.reply.from}${I.invoice_no ? ' (invoice ' + I.invoice_no + ')' : ' (no open invoice found)'}: "${ctx.reply.text.slice(0, 300)}"` };
  ctx.reply_status = 'to_person'; ctx.store_request = """ + NOOP_FIND + r"""; return { json: ctx }; });
""")
    noop(w, "Skip: save the check", notes="Lane node: carries the 'paid' path along its own row.")
    noop(w, "Skip: save the day", notes="Lane node: carries the promise path along its own row.")
    noop(w, "Skip: save nothing", notes="Lane node: carries the person path along its own row.")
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
    w.chain("Start", "Read the reply", "Find their invoices", "Read the meaning", "What did they say?")
    w.link("What did they say?", "Stop the reminders", 0)
    w.link("What did they say?", "Ask for a check", 1)
    w.link("What did they say?", "Wait for that day", 2)
    w.link("What did they say?", "Write to the team", 3)
    w.link("Stop the reminders", "Save the change")
    w.link("Ask for a check", "Skip: save the check")
    w.link("Wait for that day", "Skip: save the day")
    w.link("Write to the team", "Skip: save nothing")
    w.link("Skip: save the check", "Save the change")
    w.link("Skip: save the day", "Save the change")
    w.link("Skip: save nothing", "Save the change")
    w.chain("Save the change", "Tell the owner", "Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "A customer answers one of our reminders.", "job": "We read the answer and change how we follow up.",
              "person": ["Find the invoice the customer writes about.", "Work out what the customer says.", "Change the invoice, and tell the owner."],
              "back": "The result goes back: what the customer said, and what we did.", "example": "Sunita Kumar writes that the money will come on 10 October.",
              "people": "The owner checks each payment. If the words are not clear, a person takes over."}
    w.example = {"case": "fin1_reply", "call": 0}
    N = None
    w.step("READ THE REPLY",
           ["We find the open invoice of this customer.", "Fixed words tell us if they paid, will pay, or do not agree.", "For a promise, we also look for the day.", "If the words are not clear, we do not guess."],
           "Table fin_invoices, by customer_email (CORE SUB 63). The word rules are in the Code step.", "logic",
           [["Start", "Read the reply", "Find their invoices", "Read the meaning"]],
           like="You read the letter, and pull the invoice from the folder.", comes_in=["A reply from {in.raw.from}: \"{in.raw.text}\""],
           card=["It is about invoice {out.invoice.invoice_no}, for {out.invoice.customer_name}.", "What it means: {out.meaning|say:promise=they will pay later;paid=they say it is paid;dispute=they do not agree;unclear=not clear}. The day they named: {out.promise_date|day}."])
    w.step("CHANGE THE INVOICE",
           ["They do not agree: we stop the reminders at once.", "They say it is paid: we stop, and the owner checks the bank.", "They name a day: we wait until that day.", "Not clear: a person in the team answers.", "The owner gets a message each time."],
           "Table fin_invoices: status, dispute, promise_date. CORE SUB 61 (alert), CORE SUB 62.", "write",
           [["What did they say?", "Stop the reminders", N, N, "Save the change", "Tell the owner", "Build result", "Write run log", "Return"],
            [N, "Ask for a check", "Skip: save the check", N, N, N, N, N, N],
            [N, "Wait for that day", "Skip: save the day", N, N, N, N, N, N],
            [N, "Write to the team", "Skip: save nothing", N, N, N, N, N, N]], grid=True,
           like="You write it on the invoice, and tell your boss.", card=["The result: {out.result.status|say:promised=we wait for the day they named;disputed=the reminders stop;check_payment=the owner checks the bank;to_person=a person answers}.", "No reminder goes out until {out.result.promise_date|day} is over."])
    return w


def build_fin1(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, chase=CHASE,
                     payments={"provider": "upi", "upi_id": "", "payee_name": base["business"]["name"],
                               "_doc": "upi_id: the business's UPI id (from its bank app). Empty: notes say the bank details are on the invoice."})
    s["business"] = dict(base["business"], holidays=["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"])
    sched = {"make": lambda w: schedule(w, "Each working morning", "50 10 * * 1-6",
                                        notes="10:50 Monday to Saturday (time zone of the business, in the workflow settings). Hours and holidays are checked again inside."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    words = {"make": lambda w: webhook(w, "Reply in words", "fin1-reply", respond="onReceived", auth=True),
             "channel": "reply", "what": "A customer's reply, forwarded as {from, text, invoice_no}",
             "needs": "Header Auth 'AutoFlow Intake Key' (the same forwarder as SAL-1)"}
    subs = [sub11(base), sub10(base), sub12(base)]
    m1 = main("FIN1_MAIN_01", "FIN1 MAIN 01 Invoice Chase", SYSTEM,
              "Each working morning sends the invoice notes that are due (5 days before, on the due day, +3, +7, +15) after "
              "a person approves each one, and tells the owner to call at +30. Paid, promised and disputed invoices are skipped.",
              FOLDER, s, "FIN1_SUB_10", [sched], "fin1-main01-test", "Body: {now}. The result lists the notes and calls.",
              reader={
                  "story": {"job": "Each working morning we remind customers about bills they have not paid.",
                            "person": ["Start each working morning, at the same time.", "Ask the money desk to look at the open invoices.", "The desk writes to each customer who is due for a reminder."],
                            "example": "Sunita Kumar owes Rs 11,800, and it was due three days ago.", "people": "A person approves each reminder. For very late invoices the owner makes a call."},
                  "case": "fin1_chase", "title": "START EACH MORNING", "desk": "Run the money desk", "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Saturday.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 50 10 * * 1-6.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE MONEY DESK", "like": "You ask someone to go through the unpaid bills.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds who is late and writes to them.", "Its result comes back here at the end."],
                           "card": ["Invoices due for a reminder: {out.result.due}. Reminders written: {out.result.sent|count}."]}})
    m2 = main("FIN1_MAIN_02", "FIN1 MAIN 02 Customer Reply", SYSTEM,
              "Reads a customer's reply to an invoice note: a dispute stops the chase, 'paid' goes to the owner to check, a "
              "promise with a date pauses the chase until then.", FOLDER, s, "FIN1_SUB_12", [words], "fin1-main02-test",
              "Body: {from, text, invoice_no, now}.",
              reader={
                  "story": {"job": "When a customer answers a reminder, we change how we follow up.", "person": ["Take the reply from the customer.", "Ask the reply desk to read it and change the invoice."],
                            "example": "Sunita Kumar writes that the money will come on 10 October.", "people": "The owner checks each payment. If the words are not clear, a person takes over."},
                  "case": "fin1_reply", "title": "TAKE THE REPLY", "desk": "Run the reply desk", "like": "You open the letter that came back.",
                  "what": ["Another tool reads the mailbox and passes the reply to us.", "It sends the address, the words and maybe the invoice number."], "needs": "Webhook POST fin1-reply, Header Auth 'AutoFlow Intake Key'.",
                  "comes_in": ["A reply from {in.body.from}."], "card": ["The reply goes on as it came: \"{out.body.text}\""],
                  "hand": {"title": "HAND OVER TO THE REPLY DESK", "like": "You pass the letter to the person who keeps the invoices.",
                           "what": ["We start a note with the reply and all the settings.", "The desk reads it and changes the invoice.", "Its result comes back here at the end."],
                           "card": ["It is about invoice {out.result.invoice_no}.", "The day they named: {out.result.promise_date|day}. We wait until then."]}})
    return subs + [m1, m2]
