"""
fin5.py - FIN-5 Deadlines tracked (TUC sheet v1, wave 2).

Expert method: a compliance manager keeps one calendar per entity: GST returns, TDS deposit and returns, PF and ESI,
advance tax, income-tax returns, company or LLP filings, and licence, insurance and trademark renewals. They plan back
from each date (when to collect, review, file), mark a filing done only with its acknowledgement number, and watch for
extensions, which the government announces by notice and which override the rule. Nothing is filed by the workflow.
  FIN5 MAIN 01 Make Calendar  the 1st of each month -> FIN5 SUB 10 (the next three months, then a digest to the owner)
  FIN5 MAIN 02 Reminder Run   each morning -> FIN5 SUB 11 (10, 5, 2 and 0 days before; daily once overdue)
  FIN5 MAIN 03 Done or Moved  owner form: the acknowledgement number (done) or a new date by notice (moved) -> FIN5 SUB 12
Rules checked on 11 Dec 2026 (see the TUC sheet sources): GSTR-1 11th and GSTR-3B 20th for monthly filers; QRMP: GSTR-1
13th after the quarter, GSTR-3B 22nd or 24th by state, PMT-06 25th for the first two months; TDS deposit 7th (30 April for
March); TDS returns 31 Jul, 31 Oct, 31 Jan, 31 May (forms 138/140/143 under the Income-tax Act, 2025); PF and ESI 15th;
advance tax 15 Jun, 15 Sep, 15 Dec, 15 Mar; ITR 31 Jul (ITR-1/2), 31 Aug (non-audit business), 31 Oct (audit), tax audit
report 30 Sep; AOC-4 30 days and MGT-7 60 days after the AGM; LLP Form 11 by 30 May and Form 8 by 30 Oct.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger
from sysbase import settings_for, main, TZ_JS, FORM_PAGE

SYSTEM = "FIN-5"
FOLDER = "Blueprint / FIN-5 Deadlines Tracked"
TABLES = {"deadlines": "fin_deadlines"}

# QRMP GSTR-3B is due on the 22nd for these states and union territories, on the 24th for the rest.
QRMP_22 = ["Chhattisgarh", "Madhya Pradesh", "Gujarat", "Daman and Diu", "Dadra and Nagar Haveli", "Maharashtra", "Karnataka", "Goa",
           "Lakshadweep", "Kerala", "Tamil Nadu", "Puducherry", "Andaman and Nicobar Islands", "Telangana", "Andhra Pradesh"]

COMPLIANCE = {
    "horizon_months": 3, "reminder_days_before": [10, 5, 2, 0], "prep_days": {"default": 5, "itr": 20, "company": 15, "tds_return": 10},
    "qrmp_22_states": QRMP_22,
    "entities": [],
    "_doc": "entities: one per business you track: {key, name, owner, state, kind (company, llp, firm, proprietor, individual), "
            "gst (monthly, qrmp or none), tds, pf, esi (true/false), itr (individual, non_audit, audit), advance_tax (true/false), "
            "agm_date (YYYY-MM-DD, companies), renewals [{name, date}]}. A date moved by a government notice is entered with "
            "the Done or Moved form and wins over the rule.",
}

ENGINE_JS = r"""
// The rule engine. From a profile and a window of months it lists every deadline: {obligation, period, due_date, group}.
// Dates are the dates in law; a weekend does not move them (an extension by notice is entered by hand and overrides).
const pad = (n) => String(n).padStart(2, '0');
const ymd = (y, m, d) => { const t = new Date(Date.UTC(y, m - 1, d)); return `${t.getUTCFullYear()}-${pad(t.getUTCMonth() + 1)}-${pad(t.getUTCDate())}`; };
const lastDay = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();
const addDays = (s, n) => { const t = new Date(s + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };
const MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const monthName = (y, m) => `${MN[m - 1]} ${y}`;
const fyOf = (y, m) => m >= 4 ? y : y - 1;   // the tax year that month belongs to (April to March)
const qOf = (m) => m >= 4 && m <= 6 ? 1 : m >= 7 && m <= 9 ? 2 : m >= 10 && m <= 12 ? 3 : 4;
const deadlinesFor = (E, fromYmd, toYmd, C) => {
  const out = []; const add = (obligation, period, due, group) => { if (due >= fromYmd && due <= toYmd) out.push({ obligation, period, due_date: due, group }); };
  const [fy0, fm0] = fromYmd.split('-').map(Number); const [ty, tm] = toYmd.split('-').map(Number);
  // walk every month that a period could end in, from 13 months before the window to its end
  let y = fy0, m = fm0 - 13; while (m < 1) { m += 12; y--; }
  while (y < ty || (y === ty && m <= tm)) {
    const ny = m === 12 ? y + 1 : y, nm = m === 12 ? 1 : m + 1;            // the month after period month (y, m)
    const P = monthName(y, m);
    if (E.gst === 'monthly') { add('GSTR-1', P, ymd(ny, nm, 11), 'gst'); add('GSTR-3B', P, ymd(ny, nm, 20), 'gst'); }
    if (E.gst === 'qrmp') {
      const q = qOf(m); const qEnd = [6, 9, 12, 3][q - 1] === m;
      const fy = fyOf(y, m); const QP = `Q${q} ${fy}-${String((fy + 1) % 100).padStart(2, '0')}`;
      if (qEnd) { add('GSTR-1 (quarterly)', QP, ymd(ny, nm, 13), 'gst');
        add('GSTR-3B (quarterly)', QP, ymd(ny, nm, (C.qrmp_22_states || []).includes(E.state) ? 22 : 24), 'gst'); }
      else add('PMT-06 GST payment', P, ymd(ny, nm, 25), 'gst');
    }
    if (E.tds) { add('TDS deposit', P, m === 3 ? ymd(y, 4, 30) : ymd(ny, nm, 7), 'tds');
      if ([6, 9, 12, 3].includes(m)) { const fy = fyOf(y, m); add('TDS return', `Q${qOf(m)} ${fy}-${String((fy + 1) % 100).padStart(2, '0')}`, m === 3 ? ymd(y, 5, 31) : ymd(ny, nm, lastDay(ny, nm)), 'tds_return'); } }
    if (E.pf) add('PF (EPF) payment and return', P, ymd(ny, nm, 15), 'payroll');
    if (E.esi) add('ESI payment', P, ymd(ny, nm, 15), 'payroll');
    if (m === 3) {   // a tax year ends: its yearly deadlines
      const fy = y - 1; const TY = `Tax year ${fy}-${String(y % 100).padStart(2, '0')}`;
      if (E.itr === 'individual') add('Income-tax return (ITR-1/ITR-2)', TY, ymd(y, 7, 31), 'itr');
      if (E.itr === 'non_audit') add('Income-tax return (non-audit business)', TY, ymd(y, 8, 31), 'itr');
      if (E.itr === 'audit') { add('Tax audit report', TY, ymd(y, 9, 30), 'itr'); add('Income-tax return (audit)', TY, ymd(y, 10, 31), 'itr'); }
      if (E.kind === 'llp') { add('LLP Form 11 (annual return)', TY, ymd(y, 5, 30), 'company'); add('LLP Form 8 (accounts)', TY, ymd(y, 10, 30), 'company'); }
      if (E.kind === 'company') { const agm = E.agm_date && E.agm_date.startsWith(String(y)) ? E.agm_date : ymd(y, 9, 30);
        add('AOC-4 (financial statements)', TY, addDays(agm, 30), 'company'); add('MGT-7 (annual return)', TY, addDays(agm, 60), 'company'); }
    }
    if (E.advance_tax) { const at = { 6: 15, 9: 15, 12: 15, 3: 15 }; if (at[m]) { const fy = fyOf(y, m); const share = { 6: '15%', 9: '45%', 12: '75%', 3: '100%' }[m];
      add(`Advance tax (${share})`, `Tax year ${fy}-${String((fy + 1) % 100).padStart(2, '0')}`, ymd(y, m, 15), 'tax'); } }
    m++; if (m > 12) { m = 1; y++; }
  }
  for (const r of E.renewals || []) add(`Renewal: ${r.name}`, r.date.slice(0, 4), r.date, 'renewal');
  return out.sort((a, b) => a.due_date.localeCompare(b.due_date) || a.obligation.localeCompare(b.obligation));
};
"""


def sub10(base):
    w = WF("FIN5_SUB_10", "FIN5 SUB 10 Make Calendar", "SUB", SYSTEM,
           "Builds the next months' deadlines for every entity from the rules and its profile, adds the new ones (never "
           "touching a row that is done or moved by hand), and sends the owner one list to check.", folder=FOLDER,
           tables=["fin_deadlines", "core_run_log"])
    start(w)
    code(w, "Choose the dates", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const C = ctx.settings.compliance || {}; const tz = (ctx.settings.business || {}).timezone;
  const l = localOf(Date.parse(ctx.now), tz); const r = ctx.raw || {};
  const months = Number(r.months || C.horizon_months || 3); const end = new Date(Date.UTC(l.y, l.m + months, 0)).toISOString().slice(0, 10);
  ctx.window = { from: String(r.from || l.ymd), to: String(r.to || end) };
  ctx.store_request = { action: 'list', table: 'deadlines', limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "List old deadlines", "CORE_SUB_63")
    code(w, "Run the rules", ENGINE_JS + r"""
// New rows only. A row already there (same entity, obligation and period) is left alone: it may be done, or moved by a notice.
const ctx = Object.assign({}, $input.first().json); const C = ctx.settings.compliance || {}; const have = new Set(((ctx.store_result || {}).rows || []).map(r => r.record_key));
const keyOf = (E, d) => `${E.key}|${d.obligation}|${d.period}`;
// In test mode the replay may pass its own entities (raw.entities); otherwise they come from Config.
const ents = (ctx.test_mode === true && Array.isArray((ctx.raw || {}).entities)) ? ctx.raw.entities : (C.entities || []);
const all = []; for (const E of ents) for (const d of deadlinesFor(E, ctx.window.from, ctx.window.to, C)) {
  const prep = (C.prep_days || {})[d.group] ?? (C.prep_days || {}).default ?? 5;
  all.push({ record_key: keyOf(E, d), entity: E.key, entity_name: E.name, obligation: d.obligation, period: d.period, due_date: d.due_date,
    prep_start: addDays(d.due_date, -prep), owner: E.owner || '', status: 'open', ack_no: '', overridden: '', reminders_sent: '0', last_alert_day: '', created_at: ctx.now }); }
ctx.calendar = all; ctx.new_rows = all.filter(r => !have.has(r.record_key));
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
const list = writes && ctx.new_rows.length ? ctx.new_rows.map(r => ({ action: 'insert', table: 'deadlines', data: r })) : [{ action: 'find', table: 'deadlines', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save new deadlines", "CORE_SUB_63", each=True)
    code(w, "Write the list", r"""
const ctx = Object.assign({}, $('Run the rules').first().json);
const lines = ctx.calendar.slice(0, 60).map(r => `${r.due_date}  ${r.entity_name}: ${r.obligation} (${r.period})${r.owner ? ' - ' + r.owner : ''}`);
ctx.alert = ctx.calendar.length ? { kind: 'info', title: `Deadlines ${ctx.window.from} to ${ctx.window.to}: please check`,
  text: lines.join('\n') + (ctx.calendar.length > 60 ? `\n...and ${ctx.calendar.length - 60} more` : '') + '\nA date moved by a notice: use the Done or Moved form.' } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'done', window: ctx.window, deadlines: ctx.calendar.map(r => ({ key: r.record_key, due: r.due_date })),
  new_rows: ctx.new_rows.length }; ctx.path = 'calendar:' + ctx.new_rows.length; ctx.record_id = ctx.window.from; delete ctx.calendar; delete ctx.new_rows; return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Choose the dates", "List old deadlines", "Run the rules", "Save new deadlines", "Write the list", "Tell the owner",
            "Build result", "Write run log", "Return")
    w.here = {"from": "A new month starts, and a clock starts this run.", "job": "We list the coming tax and office dates for each business we look after.",
              "person": ["Look at what each business must file and pay.", "Work out the last day for each of them.", "Send the owner the list to check."], "back": "The result goes back: how many dates there are, and how many are new.",
              "example": "Sharma Textiles must file and pay many things each month.", "people": "The owner checks the list. This workflow files and pays nothing."}
    w.example = {"case": "fin5_calendar", "call": 0}
    w.step("WORK OUT THE DATES", ["We take today, and look about three months ahead.", "Fixed rules give the last day for each tax, filing and renewal.", "The rules depend on the kind of business and the state.", "We add only new dates, so nothing you changed by hand is lost."],
           "settings.compliance: entities, horizon_months, prep_days, qrmp_22_states. The rules are in the Code step. Table fin_deadlines.", "write",
           [["Start", "Choose the dates", "List old deadlines", "Run the rules", "Save new deadlines"]],
           like="You take next month's calendar and write in the last days.", comes_in=["The monthly run, on {in.now|when}."],
           card=["We look from {out.window.from|day} to {out.window.to|day}.", "Dates found: {out.calendar|count}. The first is {out.calendar.0.obligation}, on {out.calendar.0.due_date|day}."])
    w.step("TELL THE OWNER", ["The owner gets one message with all the dates.", "The owner checks it, since rules can change.", "If the government moves a date, the owner tells us in a form.", "At the end we write one line in the log book."],
           "CORE SUB 61 (alert, up to 60 lines), CORE SUB 62.", "write", [["Write the list", "Tell the owner", "Build result", "Write run log", "Return"]],
           like="You hang the calendar on the wall and show it to your boss.", card=["The first date in the message: \"{would_send.0.text|line:2}\"", "New dates in our list: {out.result.new_rows}."] )
    return w


def sub11(base):
    w = WF("FIN5_SUB_11", "FIN5 SUB 11 Reminder Run", "SUB", SYSTEM,
           "Each morning: open deadlines get a reminder 10, 5, 2 and 0 days before (CORE SUB 57, catching up to today's step), "
           "and an alert every day once overdue. Done ones get nothing.", folder=FOLDER, tables=["fin_deadlines", "core_run_log"])
    start(w)
    code(w, "Ask for open deadlines", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'deadlines', where: [{ field: 'status', value: 'open' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List open ones", "CORE_SUB_63")
    code(w, "Prepare the list", TZ_JS + r"""
// Reminders count down to the due date every day of the week (deadlines do not wait for working days).
const ctx = Object.assign({}, $input.first().json); const C = ctx.settings.compliance || {};
const rows = ((ctx.store_result || {}).rows || []).map(r => Object.assign({}, r, { reminders_sent: Number(r.reminders_sent || 0) }));
ctx.today_local = localOf(Date.parse(ctx.now), (ctx.settings.business || {}).timezone).ymd;
ctx.overdue = rows.filter(r => r.due_date < ctx.today_local && r.last_alert_day !== ctx.today_local);
ctx.due_request = { mode: 'calendar_days', items: rows.filter(r => r.due_date >= ctx.today_local), days: (C.reminder_days_before || [10, 5, 2, 0]).map(x => -x),
  anchor_field: 'due_date', attempts_field: 'reminders_sent', last_field: 'last_reminder_at', inbound_field: '_none', catch_up: 'latest',
  business: Object.assign({}, ctx.settings.business, { hours: { open: 0, close: 24, days: [0, 1, 2, 3, 4, 5, 6] }, holidays: [] }), now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Check what is due", "CORE_SUB_57")
    code(w, "Write the message", r"""
// One alert per run listing every reminder and every overdue deadline; each row is marked so it is not repeated today.
const ctx = Object.assign({}, $input.first().json); const d = ctx.due || {};
const due = d.due || []; const over = ctx.overdue || [];
const days = (r) => Math.round((Date.parse(r.due_date) - Date.parse(ctx.today_local)) / 864e5);
// The code in square brackets is what the "done or moved" form asks for.
const lines = over.map(r => `OVERDUE since ${r.due_date}: ${r.entity_name} - ${r.obligation} (${r.period})${r.owner ? ' - ' + r.owner : ''} [${r.record_key}]`)
  .concat(due.map(r => `${days(r) === 0 ? 'DUE TODAY' : 'in ' + days(r) + ' days (' + r.due_date + ')'}: ${r.entity_name} - ${r.obligation} (${r.period})${r.owner ? ' - ' + r.owner : ''} [${r.record_key}]`));
ctx.alert = lines.length ? { kind: 'info', urgent: over.length > 0, title: `${over.length} overdue, ${due.length} coming up`, text: lines.join('\n') } : { skip: true };
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
const ups = writes ? due.map(r => ({ action: 'update', table: 'deadlines', data: { record_key: r.record_key, reminders_sent: String(r._attempt), last_reminder_at: ctx.now } }))
  .concat(over.map(r => ({ action: 'update', table: 'deadlines', data: { record_key: r.record_key, last_alert_day: ctx.today_local } }))) : [];
ctx.sent_now = { reminders: due.map(r => ({ key: r.record_key, step: r._attempt, due: r.due_date })), overdue: over.map(r => ({ key: r.record_key, due: r.due_date })) };
const list = ups.length ? ups : [{ action: 'find', table: 'deadlines', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.due; delete ctx.due_request; delete ctx.overdue;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the marks", "CORE_SUB_63", each=True)
    code(w, "Join the marks", "return [{ json: $('Write the message').first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.result = Object.assign({ status: 'done', today: ctx.today_local }, ctx.sent_now); "
         "ctx.path = 'deadlines:' + ctx.sent_now.overdue.length; ctx.record_id = ctx.today_local; delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for open deadlines", "List open ones", "Prepare the list", "Check what is due", "Write the message", "Save the marks", "Join the marks",
            "Tell the owner", "Build result", "Write run log", "Return")
    w.here = {"from": "The morning run asks us to look at the list of dates.", "job": "We warn the owner before a last day, and each day after it.",
              "person": ["Look at the dates that are not done yet.", "Write one message with what is close and what is late."], "back": "The result goes back: what we warned about.",
              "example": "Sharma Textiles is late with one payment, and more dates are close.", "people": "The owner files and pays. This workflow only sends reminders."}
    w.example = {"case": "fin5_reminder", "call": 0}
    w.step("FIND WHAT IS CLOSE", ["We take each date that is not done.", "The settings say how many days before we remind.", "Once a date is over, we remind every day until it is done.", "Weekends count too, since these dates do not move."],
           "Table fin_deadlines (open). settings.compliance.reminder_days_before. CORE SUB 57 (calendar days).", "logic",
           [["Start", "Ask for open deadlines", "List open ones", "Prepare the list", "Check what is due"]],
           like="You look at the calendar on the wall.", comes_in=["The morning run, on {in.now|when}."], card=["Already late: {out.overdue|count}. Close: {out.due.due|count}.", "The late one is {out.overdue.0.obligation}, due on {out.overdue.0.due_date|day}."])
    w.step("TELL THE OWNER", ["The owner gets one message a day, not one for each date.", "Late ones stand at the top.", "We mark each date, so the same reminder does not come twice.", "At the end we write one line in the log book."],
           "CORE SUB 61 (alert), CORE SUB 62. Table fin_deadlines: reminders_sent, last_reminder_at, last_alert_day.", "write",
           [["Write the message", "Save the marks", "Join the marks", "Tell the owner", "Build result", "Write run log", "Return"]],
           like="You put one note on your boss's desk.", card=["Dates in the message: {out.result.overdue|count} late and {out.result.reminders|count} close.", "The first line: \"{would_send.0.text|line:2}\""])
    return w


def sub12(base):
    w = WF("FIN5_SUB_12", "FIN5 SUB 12 Done or Moved", "SUB", SYSTEM,
           "Marks a deadline done with its acknowledgement number (reminders stop), or moves it to a new date announced by a "
           "notice (the new date wins over the rule).", folder=FOLDER, tables=["fin_deadlines", "core_run_log"])
    start(w)
    code(w, "Read the form", r"""
// Done needs an acknowledgement number. Moved needs a new date and the notice it came from.
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const key = String(r.deadline || r.Deadline || '').trim(); const ack = String(r.ack_no || r['Acknowledgement number'] || '').trim();
  const nd = String(r.new_date || r['New date (YYYY-MM-DD)'] || '').trim(); const notice = String(r.notice || r['Notice'] || '').trim();
  let data = null, status = '';
  if (key && ack) { data = { record_key: key, status: 'done', ack_no: ack, done_at: ctx.now }; status = 'done'; }
  else if (key && /^\d{4}-\d{2}-\d{2}$/.test(nd)) { data = { record_key: key, due_date: nd, overridden: notice || 'moved by hand', reminders_sent: '0', last_reminder_at: '' }; status = 'moved'; }
  else status = !key ? 'no deadline named' : 'an acknowledgement number, or a new date, is needed';
  ctx.record_id = key; ctx.change = { key, data, status }; ctx.store_request = { action: 'find', table: 'deadlines', where: [{ field: 'record_key', value: key || '__none__' }] };
  return { json: ctx }; });
""")
    run_sub(w, "Find the date", "CORE_SUB_63")
    code(w, "Write the change", r"""
// A deadline that is not in the list saves nothing: its reminders go on, the person reads that on the page, and the team is told.
return $input.all().map((item) => { const ctx = item.json; const { key, data, status } = ctx.change; const D = ((ctx.store_result || {}).rows || [])[0]; const ok = !!(D && data);
  ctx.store_request = ok ? { action: 'update', table: 'deadlines', data } : { action: 'find', table: 'deadlines', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.result = { status: key && !D ? 'no such deadline' : status, deadline: key };
  ctx.page = ok ? { title: 'Saved', text: status === 'done' ? `${key} is marked as done. The reminders stop.` : `${key} is moved to ${data.due_date}. The reminders start again for that day.` }
    : { title: 'Nothing was saved', text: key && !D ? `There is no deadline "${key}" in the list. Please copy the code in square brackets from the reminder, and send the form again.` : 'Please fill in the deadline, and the acknowledgement number or a new date.' };
  ctx.alert = key && !D ? { kind: 'info', title: `No deadline "${key}"`, text: 'Someone marked it as done or moved, but it is not in the list. Nothing was saved, and the reminders go on. Please send the form again with the code from the reminder.' } : { skip: true };
  delete ctx.change; delete ctx.store_result; return { json: ctx }; });
""")
    run_sub(w, "Save the change", "CORE_SUB_63")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "Find the date", "Write the change", "Save the change", "Tell the team", "Write run log", "Return")
    w.here = {"from": "The owner fills in a form about one date.", "job": "We mark it as done, or we move it to a new day.",
              "person": ["Find the date in the list, and tick it or move it."], "back": "The result goes back: done, moved, or what is missing in the form.",
              "example": "The owner paid the tax for Sharma Textiles, and has the number to prove it.", "people": "The owner does the filing. This workflow only writes it down."}
    w.example = {"case": "fin5_done", "call": 0}
    w.step("TICK IT OR MOVE IT", ["Done needs the number that the government gives as proof.", "Then the reminders for this date stop.", "Moved needs a new day, and the reminders start again.", "If something is missing, or the date is not in our list, nothing is saved.", "Then the owner sees that on the page, and the team hears about it."],
           "Table fin_deadlines: status, ack_no, done_at, due_date, overridden. CORE SUB 61, CORE SUB 62.", "write", [["Start", "Read the form", "Find the date", "Write the change", "Save the change", "Tell the team", "Write run log", "Return"]],
           like="You tick the date on the wall calendar.", comes_in=["A form about \"{in.raw.Deadline}\", with the number {in.raw.Acknowledgement number}."],
           card=["The result: {out.result.status}.", "Changed in our list: {rows_updated.0.changed.status}, with the number {rows_updated.0.changed.ack_no}."])
    return w


def build_fin5(base):
    s = settings_for(base, SYSTEM, TABLES, {}, compliance=COMPLIANCE)
    s["business"] = dict(base["business"], name="Mehta and Co, Chartered Accountants", industry="Accounting firm", signature="Team Mehta and Co")
    monthly = {"make": lambda w: schedule(w, "First of each month", "35 10 1 * *", notes="10:35 on the 1st (time zone of the business, in the workflow settings)."),
               "channel": "schedule", "what": "The 1st of each month", "needs": "Nothing"}
    daily = {"make": lambda w: schedule(w, "Each morning", "50 9 * * *", notes="09:50 every day (time zone of the business, in the workflow settings); deadlines do not wait for working days."),
             "channel": "schedule", "what": "Each morning", "needs": "Nothing"}
    form = {"make": lambda w: form_trigger(w, "Owner form: done or moved", "fin5-done", "Deadline done or moved",
                                           "Done: give the acknowledgement number. Moved by a notice: give the new date and the notice.",
                                           [{"fieldLabel": "Deadline", "requiredField": True, "placeholder": "As in the reminder, for example E1|GSTR-3B|Sep 2027"},
                                            {"fieldLabel": "Acknowledgement number"}, {"fieldLabel": "New date (YYYY-MM-DD)"}, {"fieldLabel": "Notice"}]),
            "channel": "form", "what": "The owner marks a deadline done or moved", "needs": "Nothing"}
    subs = [sub10(base), sub11(base), sub12(base)]
    m1 = main("FIN5_MAIN_01", "FIN5 MAIN 01 Make Calendar", SYSTEM,
              "On the 1st of each month makes the next three months' deadlines for every entity from the rules, and sends the "
              "owner one list to check.", FOLDER, s, "FIN5_SUB_10", [monthly], "fin5-main01-test", "Body: {now, from, to}.",
              reader={
                  "story": {"job": "Each month we list the tax and office dates that are coming.", "person": ["Start on the first day of the month.", "Ask the calendar desk to work out the dates."],
                            "example": "Sharma Textiles must file and pay many things each month.", "people": "The owner checks the list. This workflow files and pays nothing."},
                  "case": "fin5_calendar", "title": "START EACH MONTH", "desk": "Run the calendar desk", "like": "You turn the page of the calendar, and a new month begins.",
                  "what": ["A clock starts this workflow on the first of each month.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 35 10 1 * *.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE CALENDAR DESK", "like": "You ask someone to fill in the calendar.",
                           "what": ["We start a note with the time and all the settings.", "The desk works out the dates and tells the owner.", "Its result comes back here at the end."], "card": ["Dates in the list: {out.result.deadlines|count}. New ones: {out.result.new_rows}."]}})
    m2 = main("FIN5_MAIN_02", "FIN5 MAIN 02 Reminder Run", SYSTEM,
              "Each morning reminds the owner 10, 5, 2 and 0 days before each open deadline, and every day once one is overdue.",
              FOLDER, s, "FIN5_SUB_11", [daily], "fin5-main02-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each morning we warn the owner about dates that are close or late.", "person": ["Start each morning, also at the weekend.", "Ask the reminder desk to look at the calendar."],
                            "example": "Sharma Textiles is late with one payment, and more dates are close.", "people": "The owner files and pays. This workflow only sends reminders."},
                  "case": "fin5_reminder", "title": "START EACH MORNING", "desk": "Run the reminder desk", "like": "You look at the wall calendar with your first coffee.",
                  "what": ["A clock starts this workflow each morning.", "These dates do not wait for a working day."], "needs": "Schedule Trigger, cron 50 9 * * *.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE REMINDER DESK", "like": "You ask someone to check the calendar.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds what is close and writes one message.", "Its result comes back here at the end."], "card": ["Close: {out.result.reminders|count}. Already late: {out.result.overdue|count}."]}})
    m3 = main("FIN5_MAIN_03", "FIN5 MAIN 03 Done or Moved", SYSTEM,
              "The owner marks a deadline done (with the acknowledgement number) or moved by a notice; reminders follow.",
              FOLDER, s, "FIN5_SUB_12", [form], "fin5-main03-test", "Body: {deadline, ack_no, new_date, notice, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "The owner tells us that a date is done, or that it has moved.", "person": ["Take the short form from the owner.", "Ask the calendar desk to tick the date or move it."],
                            "example": "The owner paid the tax for Sharma Textiles, and has the number to prove it.", "people": "The owner does the filing. This workflow only writes it down."},
                  "case": "fin5_done", "title": "TAKE THE FORM", "desk": "Run the calendar desk", "like": "You hear from your boss that one job is done.",
                  "what": ["The owner fills in a short form after each filing.", "The same form is used when the government moves a date."], "needs": "Form Trigger, path fin5-done.",
                  "comes_in": ["A form about \"{in.Deadline}\""], "card": ["The form goes on as it came, with the number {out.Acknowledgement number}."],
                  "hand": {"title": "HAND OVER TO THE CALENDAR DESK", "like": "You ask someone to tick it on the calendar.",
                           "what": ["We start a note with the form and all the settings.", "The desk ticks the date or moves it.", "The owner sees a page: saved, or what is wrong.", "Its result comes back here at the end."], "card": ["The desk's result: {out.result.status}."]}})
    return subs + [m1, m2, m3]
