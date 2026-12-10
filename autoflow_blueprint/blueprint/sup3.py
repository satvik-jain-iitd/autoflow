"""
sup3.py - SUP-3 Reminders and rescheduling (TUC sheet v1, wave 1).

Expert method: a clinic receptionist reminds 24 hours before with three choices (confirm, change, cancel) and sends a
short same-day reminder; never at night; adds the preparation notes; a "change" gets new times at once, a "cancel"
frees the slot; after the visit the outcome (attended, no-show) is marked so the pattern shows.
  SUP3 MAIN 01 Reminder Run     every 15 minutes -> SUP3 SUB 10
  SUP3 MAIN 02 Customer Answer  a link in the reminder (confirm, change, cancel) or a reply in words -> SUP3 SUB 11
  SUP3 MAIN 03 Visit Outcome    owner form: attended or no-show -> SUP3 SUB 12
  SUP3 SUB 10 Reminder Run      lists booked visits; CORE 57 (hours before, quiet hours) says which reminder is due;
                                SUP3 SUB 13 once per due reminder
  SUP3 SUB 13 Send One Reminder the template with prep notes and answer links (CORE 54), approval unless the owner
                                switched reminders to send by themselves (CORE 55), send (CORE 56), saves the time
  SUP3 SUB 11 Handle Answer     finds the visit; fixed word rules read confirm, change or cancel; anything unclear goes
                                to a person; change -> SAL2 SUB 10 offers new times (the old visit is cancelled only when
                                a new one is booked); cancel -> slot freed, team told
  SUP3 SUB 12 Mark Outcome      saves attended or no-show
Visits live in sal_bookings, the table SAL-2 fills.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, switch, token, form_trigger, webhook
from sysbase import settings_for, main, FMT_TIME_JS

SYSTEM = "SUP-3"
FOLDER = "Blueprint / SUP-3 Reminders and Rescheduling"
TABLES = {"bookings": "sal_bookings", "leads": "sal_leads"}

TEMPLATES = {
    "sup3_r24": "Hi {name},\n\nA reminder of your {service} visit {day_word}, {when}, at {place}.\n{prep}\n\n"
                "Please let us know:\nConfirm: {confirm_link}\nChange the time: {change_link}\nCancel: {cancel_link}\n\n"
                "Or just reply to this message.\n\n{signature}",
    "sup3_r24_subject": "Reminder: {service} {day_word}, {when}",
    "sup3_r2": "Hi {name},\n\nSee you {day_word} at {time} for your {service} visit at {place}.\n{prep}\n\n"
               "If you cannot make it, pick another time here: {change_link}\n\n{signature}",
    "sup3_r2_subject": "See you at {time}",
}

REMINDERS = {
    "stages": [{"key": "r24", "hours": 24, "latest_hours": 3, "sent_field": "reminder_24_sent_at", "template": "sup3_r24"},
               {"key": "r2", "hours": 2, "latest_hours": 0.5, "sent_field": "reminder_2_sent_at", "template": "sup3_r2"}],
    "same_day_for": "all",
    "quiet": {"start": 21, "end": 8},
    "auto_send": False,
    "prep_notes": {"Dental implant": "Please eat a light meal before you come and bring any X-rays you have.",
                   "Braces or aligners": "Please bring any earlier dental records you have."},
    "default_prep": "Please come 10 minutes early.",
    "answer_path": "sup3-answer",
    "_doc": "stages: hours before the visit, and the latest time a late reminder may still go. same_day_for: 'all' or a list "
            "of services that get the 2-hour reminder. quiet: local hours with no messages (21 to 8). auto_send: false = a "
            "person approves each reminder; true = they go by themselves (switch on only after the template is approved).",
}

NOOP_FIND = "{ action: 'find', table: 'bookings', where: [{ field: 'record_key', value: '__none__' }] }"

# Fixed rules for a reply in words. Change wins over cancel ("can't come, can we move it?" wants a new time), cancel wins
# over confirm. Anything else goes to a person: a wrong cancel costs a visit.
READ_WORDS_JS = r"""
const readWords = (text) => {
  const t = ' ' + String(text || '').toLowerCase().replace(/[’']/g, "'").replace(/\s+/g, ' ') + ' ';
  const has = (re) => re.test(t);
  const CHANGE = /(reschedul|re-schedul|\bchange (the |my )?(time|date|day|slot|appointment|visit)|another (time|day|date|slot)|different (time|day|date|slot)|\bmove (it|my|the)|\bpostpone|\bprepone|\bshift (it|my|the)|\bkisi aur (din|time)|\b(time|date|din) badal|\blater (time|date|slot)|\bnew (time|slot|date))/;
  const CANCEL = /(\bcancel|\bcall (it )?off|\bcan'?t (come|make it|attend)|\bcannot (come|make it|attend)|\bwon'?t (be able|come|make it)|\bunable to (come|attend|make it)|\bnot (be )?coming|\bnahi aa (paunga|paungi|payenge|sakta|sakti|sakte)|\bnahi aana|\bdon'?t need (it|the appointment)|\bno longer need)/;
  const CONFIRM = /(\byes\b|\byep\b|\byeah\b|\bconfirm|\bok\b|\bokay\b|\bsure\b|\bsee you\b|\bwill be there\b|\bi'?ll be there\b|\bwill come\b|\bi am coming\b|\bi'?m coming\b|\bhaan\b|\bhan ji\b|\bji haan\b|\btheek hai\b|\bthik hai\b|\bdone\b|\bperfect\b|👍)/;
  const NEG_CHANGE = /\bno (need to )?change\b/;
  let meaning = 'unclear';
  if (has(CHANGE) && !has(NEG_CHANGE)) meaning = 'change';
  else if (has(CANCEL)) meaning = 'cancel';
  else if (has(CONFIRM)) meaning = 'confirm';
  return { meaning, question: meaning === 'confirm' && t.includes('?') };
};
"""


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 13 Send One Reminder
# ---------------------------------------------------------------------------------------------------------------
def sub13(base):
    w = WF("SUP3_SUB_13", "SUP3 SUB 13 Send One Reminder", "SUB", SYSTEM,
           "Sends one visit reminder: the owner's template with the prep note and the confirm, change and cancel links. "
           "A person approves it unless the owner switched reminders to send by themselves. Saves when it went out.",
           folder=FOLDER, tables=["sal_bookings"])
    start(w)
    token(w, "Make answer token")
    code(w, "Write reminder", FMT_TIME_JS + r"""
// ctx._each = one due visit from SUP3 SUB 10. The answer token is made once per visit and kept for the second reminder.
return $input.all().map((item) => { const ctx = item.json; const B = ctx._each || {}; const s = ctx.settings; const R = s.reminders || {};
  const tz = (s.business || {}).timezone; const tok = B.answer_token || ctx.token;
  const stage = (R.stages || []).find(x => x.key === B._stage) || {};
  const base = String((s.intake || {}).base_url || '').replace(/\/$/, '') + '/webhook/' + (R.answer_path || 'sup3-answer') + '?t=' + tok + '&a=';
  const local = (ms) => new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(ms));
  const gap = Math.round((Date.parse(local(Date.parse(B.start))) - Date.parse(local(Date.parse(ctx.now)))) / 864e5);
  const day_word = gap === 0 ? 'today' : gap === 1 ? 'tomorrow' : 'on ' + fmtDate(B.start, tz);
  const time = fmtTime(B.start, tz).split(', ').pop();
  ctx.visit = Object.assign({}, B, { answer_token: tok });
  ctx.record_id = B.record_key;
  ctx.draft_request = { template_key: stage.template || 'sup3_r24', to_name: B.name, fields: { service: B.service || 'your', when: fmtTime(B.start, tz),
    time, day_word, place: (s.booking || {}).place || (s.business || {}).name, prep: (R.prep_notes || {})[B.service] || R.default_prep || '',
    confirm_link: base + 'confirm', change_link: base + 'change', cancel_link: base + 'cancel' } };
  // Mark the reminder as asked before the approval, so the next 15-minute run does not ask again.
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, answer_token: tok, [B._sent_field]: 'asked ' + ctx.now, updated_at: ctx.now } };
  delete ctx.token;
  return { json: ctx }; });
""")
    run_sub(w, "Hold the reminder", "CORE_SUB_63")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Reminder to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.visit.email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !((ctx.settings.reminders || {}).auto_send === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}",
        notes="True unless the owner set reminders.auto_send = true after approving the template once (rule 2 of the TUC sheet).")
    run_sub(w, "Approve reminder", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, "Sends by itself", notes="Lane node: the owner switched reminders to send without approval.")
    run_sub(w, "Send reminder", "CORE_SUB_56")
    code(w, "Save reminder", r"""
// The time it went out, or why it did not. Any value stops the next run from sending this stage again.
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  const val = ok ? ctx.now : st === 'dry_run' ? 'dry run ' + ctx.now : 'not sent: ' + ((ctx.outbound || {}).cancel_reason || (ctx.sent || {}).reason || st);
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, [B._sent_field]: val, updated_at: ctx.now } };
  ctx.result = { record_key: B.record_key, stage: B._stage, start: B.start, sent_at: ok ? ctx.now : '', send_status: st,
    approval: (ctx.approval || {}).decision || (ctx.ask_person ? '' : 'auto'), text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back.")
    w.chain("Start", "Make answer token", "Write reminder", "Hold the reminder", "Write the message", "Reminder to send", "Ask a person?")
    w.link("Ask a person?", "Approve reminder", 0)
    w.link("Ask a person?", "Sends by itself", 1)
    w.chain("Approve reminder", "Approved?", "Send reminder")
    w.link("Sends by itself", "Send reminder")
    w.chain("Send reminder", "Save reminder", "Save it", "Return")
    w.step("WRITE", "Answer links (one token per visit), the prep note and the owner's template (CORE SUB 54). "
           "Marked as asked first, so a slow approval is not asked twice.", "settings.reminders, settings.templates.sup3_*",
           "logic", [["Start", "Make answer token", "Write reminder", "Hold the reminder", "Write the message", "Reminder to send", "Ask a person?"]])
    w.step("APPROVE", "A person approves (CORE SUB 55) unless reminders send by themselves.", "settings.approval", "logic",
           [["Approve reminder", "Approved?"], ["Sends by itself", None]], grid=True)
    w.step("SEND AND SAVE", "CORE SUB 56 sends; the time it went out (or why not) is saved on the visit.",
           "settings.send, Table sal_bookings", "write", [["Send reminder", "Save reminder", "Save it", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 10 Reminder Run
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("SUP3_SUB_10", "SUP3 SUB 10 Reminder Run", "SUB", SYSTEM,
           "Every 15 minutes: finds the booked visits whose 24-hour or 2-hour reminder is due (CORE SUB 57, quiet hours) "
           "and runs SUP3 SUB 13 for each. Cancelled visits never get one.", folder=FOLDER, tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Ask for visits", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List booked visits", "CORE_SUB_63")
    code(w, "Prepare reminders", r"""
// Only visits in the next 25 hours. A service left out of same_day_for gets no 2-hour reminder.
return $input.all().map((item) => { const ctx = item.json; const s = ctx.settings; const R = s.reminders || {};
  const t = Date.parse(ctx.now); const rows = (ctx.store_result || {}).rows || [];
  const same = R.same_day_for === 'all' || !R.same_day_for ? null : new Set(R.same_day_for);
  const items = rows.filter(r => { const st = Date.parse(r.start); return st > t && st - t <= 25 * 3600e3; })
    .map(r => (same && !same.has(r.service)) ? Object.assign({}, r, { reminder_2_sent_at: r.reminder_2_sent_at || 'not needed' }) : r);
  ctx.due_request = { mode: 'hours_before', items, event_field: 'start', created_field: 'booked_at',
    stages: (R.stages || []).map(x => ({ key: x.key, hours: x.hours, latest_hours: x.latest_hours, sent_field: x.sent_field })),
    quiet: R.quiet, business: s.business, now: ctx.now, stop_if: [{ field: 'status', op: 'ne', value: 'booked', why: 'not booked' }] };
  delete ctx.store_result; delete ctx.store_request;
  return { json: ctx }; });
""")
    run_sub(w, "Which are due?", "CORE_SUB_57")
    code(w, "Plan the run", r"""
return $input.all().map((item) => { const ctx = item.json; const d = ctx.due || {};
  const keep = ['record_key', 'name', 'email', 'phone', 'service', 'start', 'end', 'answer_token', '_stage', '_sent_field'];
  ctx.due_visits = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
  ctx.summary = { due: ctx.due_visits.length, quiet: !!d.quiet, waiting: (d.waiting || []).length };
  delete ctx.due; delete ctx.due_request;
  return { json: ctx }; });
""")
    if_(w, "Anyone due?", "={{ ($json.due_visits || []).length > 0 }}")
    code(w, "One item per visit", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_visits.map((B) => ({ json: Object.assign({}, slim, { _each: B }) }));
""")
    run_sub(w, "Send one reminder", "SUP3_SUB_13", each=True)
    noop(w, "Nobody due", notes="Lane node: nothing due in this run.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Send one reminder').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent });
ctx.path = 'reminders:' + sent.length; ctx.record_id = ctx.now; delete ctx.due_visits;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: due, sent, waiting, quiet.")
    w.chain("Start", "Ask for visits", "List booked visits", "Prepare reminders", "Which are due?", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "One item per visit", 0)
    w.link("Anyone due?", "Nobody due", 1)
    w.chain("One item per visit", "Send one reminder", "Build result")
    w.link("Nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.step("WHO NEEDS A REMINDER", "Booked visits in the next 25 hours. CORE SUB 57 (hours before): 24-hour reminder, "
           "2-hour reminder, or wait; nothing in quiet hours; never for a cancelled visit.",
           "Table sal_bookings, settings.reminders", "logic",
           [["Start", "Ask for visits", "List booked visits", "Prepare reminders", "Which are due?", "Plan the run", "Anyone due?"]])
    w.step("SEND", "SUP3 SUB 13 once per due reminder, one after another.", "SUP3 SUB 13", "write",
           [["One item per visit", "Send one reminder"], [None, "Nobody due"]], grid=True)
    w.step("FINISH", "Result and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 11 Handle Answer
# ---------------------------------------------------------------------------------------------------------------
ANSWER_RESULT_JS = FMT_TIME_JS + r"""
const ctx = Object.assign({}, $input.first().json); const s = ctx.settings || {}; const tz = (s.business || {}).timezone;
const biz = (s.business || {}).name || 'us'; const B = ctx.visit || {}; const when = B.start ? fmtTime(B.start, tz) : '';
const status = ctx.answer_status;
const page = { confirmed: `Thank you. Your visit on ${when} is confirmed.`,
  change_offered: `We have sent you new times by email. Your visit on ${when} stays booked until you pick a new time.`,
  change_not_offered: `We will contact you to find a new time. Your visit on ${when} stays booked for now.`,
  cancelled: `Your visit on ${when} is cancelled. We hope to see you another time.`,
  already_cancelled: `This visit was already cancelled.`, past: `This visit has already taken place.`,
  to_person: `Thank you. A member of our team will get back to you.`, invalid: `This link is not valid. Please contact ${biz}.` }[status] || '';
ctx.result = { status, meaning: ctx.meaning || '', record_key: B.record_key || '', start: B.start || '', page,
  new_offer: ((ctx.offer_result || {}).offer_key) || '', alerted: !!ctx.alert_sent };
ctx.page_html = `<!doctype html><html><head><meta name="viewport" content="width=device-width"><title>${biz}</title></head><body style="font-family:sans-serif;max-width:520px;margin:48px auto;padding:0 16px"><h2>${biz}</h2><p>${page}</p></body></html>`;
ctx.path = 'answer:' + status; ctx.record_id = B.record_key || ctx.record_id || '';
return [{ json: ctx }];
"""


def sub11(base):
    w = WF("SUP3_SUB_11", "SUP3 SUB 11 Handle Answer", "SUB", SYSTEM,
           "Reads a customer's answer to a reminder (a link or words): confirm saves it, change offers new times through "
           "SAL2 SUB 10, cancel frees the slot and tells the team, anything unclear goes to a person.",
           folder=FOLDER, tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Read answer", r"""
// raw = { t, a } from a link, or { from, text } from a reply in words (WhatsApp or email, forwarded to this webhook).
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.answer = { token: String(r.t || '').trim(), action: String(r.a || '').trim().toLowerCase(), from: String(r.from || r.email || r.phone || '').trim().toLowerCase(),
    text: String(r.text || r.message || '').trim() };
  ctx.store_request = ctx.answer.token ? { action: 'find', table: 'bookings', where: [{ field: 'answer_token', value: ctx.answer.token }] }
    : { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "Find the visit", "CORE_SUB_63")
    code(w, "Find the meaning", READ_WORDS_JS + r"""
// A link says what it means. Words go through the fixed rules. A reply is matched to the person's next booked visit.
const digits = (x) => String(x || '').replace(/\D/g, '').slice(-10);
return $input.all().map((item) => { const ctx = item.json; const A = ctx.answer; const rows = (ctx.store_result || {}).rows || [];
  let B = null;
  if (A.token) B = rows[0] || null;
  else if (A.from) B = rows.filter(r => r.status === 'booked' && Date.parse(r.start) > Date.parse(ctx.now) &&
      ((r.email && r.email.toLowerCase() === A.from) || (digits(r.phone) && digits(r.phone) === digits(A.from))))
    .sort((a, b) => Date.parse(a.start) - Date.parse(b.start))[0] || null;
  let meaning = 'unclear', question = false;
  if (A.token) meaning = ['confirm', 'change', 'cancel'].includes(A.action) ? A.action : 'unclear';
  else ({ meaning, question } = readWords(A.text));
  let status = '';
  if (!B) status = A.token ? 'invalid' : 'to_person';
  else if (B.status === 'cancelled') status = 'already_cancelled';
  else if (Date.parse(B.end || B.start) < Date.parse(ctx.now)) status = 'past';
  else if (meaning === 'unclear') status = 'to_person';
  ctx.visit = B; ctx.meaning = meaning; ctx.question = question; ctx.answer_status = status;
  ctx.next = status ? (status === 'to_person' ? 'person' : 'stop') : meaning;
  ctx.record_id = (B || {}).record_key || '';
  delete ctx.store_result;
  return { json: ctx }; });
""")
    switch(w, "What do they want?", "={{ $json.next }}", ["confirm", "change", "cancel", "person", "stop"], fallback=False)
    # confirm
    code(w, "Save confirmation", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: ctx.visit.record_key, confirmed_at: ctx.now, updated_at: ctx.now } };
  ctx.answer_status = 'confirmed'; return { json: ctx }; });
""")
    run_sub(w, "Save confirmed", "CORE_SUB_63")
    # change
    code(w, "Ask for new times", r"""
// The visit stays booked until a new time is picked; SAL2 SUB 11 then cancels it (replaces_booking).
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, reschedule_count: String(Number(B.reschedule_count || 0) + 1), updated_at: ctx.now } };
  ctx.offer_raw = { name: B.name, email: B.email, phone: B.phone, service: B.service, lead_key: B.person_key, replaces_booking: B.record_key };
  return { json: ctx }; });
""")
    run_sub(w, "Count the change", "CORE_SUB_63")
    code(w, "Offer request", r"""
return $input.all().map((item) => { const ctx = item.json;
  return { json: { system: ctx.system, channel: 'change', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at, raw: ctx.offer_raw } }; });
""")
    run_sub(w, "Offer new times", "SAL2_SUB_10")
    code(w, "Read the offer", r"""
const ctx = Object.assign({}, $('Ask for new times').first().json); const o = $input.first().json.result || {};
ctx.offer_result = o; ctx.answer_status = o.status === 'offered' ? 'change_offered' : 'change_not_offered';
return [{ json: ctx }];
""")
    # cancel
    code(w, "Cancel the visit", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, status: 'cancelled', outcome: 'cancelled', outcome_at: ctx.now, updated_at: ctx.now } };
  ctx.answer_status = 'cancelled';
  ctx.alert = { kind: 'info', title: 'Visit cancelled, slot free', text: `${B.name} (${B.service}) cancelled ${B.start}. The slot is free again.` };
  return { json: ctx }; });
""")
    run_sub(w, "Save cancelled", "CORE_SUB_63")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    # person
    code(w, "Hand to a person", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit || {}; const A = ctx.answer;
  ctx.alert = { kind: 'info', title: 'Reply needs a person', text: `${B.name || A.from || 'Someone'}${B.start ? ' (visit ' + B.start + ')' : ' (no booked visit found)'}: "${A.text.slice(0, 300) || A.action}"` };
  ctx.alert_sent = true; return { json: ctx }; });
""")
    run_sub(w, "Tell a person", "CORE_SUB_61")
    for prefix in ("Confirm: ", "Change: ", "Cancel: ", "Person: ", "Stop: "):
        code(w, f"{prefix}Build result", ANSWER_RESULT_JS)
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result and ctx.page_html.")
    w.chain("Start", "Read answer", "Find the visit", "Find the meaning", "What do they want?")
    w.link("What do they want?", "Save confirmation", 0)
    w.link("What do they want?", "Ask for new times", 1)
    w.link("What do they want?", "Cancel the visit", 2)
    w.link("What do they want?", "Hand to a person", 3)
    noop(w, "Nothing to do", notes="Lane node: an unknown link, a cancelled or past visit. Carries the path along the empty row.")
    w.link("What do they want?", "Nothing to do", 4)
    w.link("Nothing to do", "Stop: Build result")
    w.chain("Save confirmation", "Save confirmed", "Confirm: Build result", "Confirm: Write run log", "Confirm: Return")
    w.chain("Ask for new times", "Count the change", "Offer request", "Offer new times", "Read the offer", "Change: Build result",
            "Change: Write run log", "Change: Return")
    w.chain("Cancel the visit", "Save cancelled", "Tell the team", "Cancel: Build result", "Cancel: Write run log", "Cancel: Return")
    w.chain("Hand to a person", "Tell a person", "Person: Build result", "Person: Write run log", "Person: Return")
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    N = None
    w.step("READ THE ANSWER", "Finds the visit by the link's token, or the person's next booked visit for a reply in words. "
           "Fixed word rules: change, cancel, confirm; anything else goes to a person.", "Table sal_bookings (CORE SUB 63)",
           "logic", [["Start", "Read answer", "Find the visit", "Find the meaning", "What do they want?"]])
    w.step("ACT", "Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. "
           "Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row.",
           "settings.booking, settings.alert", "write",
           [["Save confirmation", "Save confirmed", N, N, N, "Confirm: Build result", "Confirm: Write run log", "Confirm: Return"],
            ["Ask for new times", "Count the change", "Offer request", "Offer new times", "Read the offer", "Change: Build result", "Change: Write run log", "Change: Return"],
            ["Cancel the visit", "Save cancelled", "Tell the team", N, N, "Cancel: Build result", "Cancel: Write run log", "Cancel: Return"],
            ["Hand to a person", "Tell a person", N, N, N, "Person: Build result", "Person: Write run log", "Person: Return"],
            ["Nothing to do", N, N, N, N, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 12 Mark Outcome
# ---------------------------------------------------------------------------------------------------------------
def sub12(base):
    w = WF("SUP3_SUB_12", "SUP3 SUB 12 Mark Outcome", "SUB", SYSTEM,
           "Saves what happened at a visit (attended or no-show), so no-shows can be counted.", folder=FOLDER,
           tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Read outcome", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const key = String(r.booking || r.Booking || r.record_key || '').trim();
  const o = String(r.outcome || r.Outcome || '').trim().toLowerCase().replace(/[\s-]+/g, '_');
  ctx.outcome = ['attended', 'no_show'].includes(o) ? o : '';
  ctx.record_id = key;
  ctx.store_request = key && ctx.outcome ? { action: 'update', table: 'bookings', data: { record_key: key, outcome: ctx.outcome, outcome_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP_FIND + r""";
  return { json: ctx }; });
""")
    run_sub(w, "Save outcome", "CORE_SUB_63")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: ctx.outcome ? 'saved' : 'not saved: booking and outcome (attended or no-show) are needed', record_key: ctx.record_id, outcome: ctx.outcome };
  ctx.path = 'outcome:' + (ctx.outcome || 'none'); return { json: ctx }; });
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read outcome", "Save outcome", "Build result", "Write run log", "Return")
    w.step("SAVE THE OUTCOME", "Attended or no-show, saved on the visit.", "Table sal_bookings (CORE SUB 63)", "write",
           [["Start", "Read outcome", "Save outcome"]])
    w.step("FINISH", "Result and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
    return w


def build_sup3(base, sal2_booking):
    s = settings_for(base, SYSTEM, TABLES, dict(TEMPLATES, **__import__("sal2").TEMPLATES), reminders=REMINDERS,
                     booking=sal2_booking,
                     intake={"base_url": "", "_doc": "The public address of this n8n, for example https://n8n.yourclinic.in"})
    sched = {"make": lambda w: schedule(w, "Every 15 minutes", "*/15 * * * *",
                                        notes="Every 15 minutes, day and night. Quiet hours are checked inside (settings.reminders.quiet)."),
             "channel": "schedule", "what": "A schedule every 15 minutes", "needs": "Nothing"}
    link = {"make": lambda w: webhook(w, "Customer clicks an answer", "sup3-answer", method="GET", respond="responseNode", auth=False),
            "channel": "link", "what": "A customer clicks confirm, change or cancel in a reminder",
            "needs": "settings.intake.base_url so the links point here"}
    words = {"make": lambda w: webhook(w, "Reply in words", "sup3-reply", respond="responseNode", auth=True),
             "channel": "reply", "what": "A reply in words, forwarded as {from, text} (WhatsApp or the inbox router)",
             "needs": "Header Auth 'AutoFlow Test Key' (or your forwarder's own key)"}
    form = {"make": lambda w: form_trigger(w, "Owner form: visit outcome", "sup3-outcome", "Visit outcome",
                                           "Mark whether the customer came.",
                                           [{"fieldLabel": "Booking", "requiredField": True,
                                             "placeholder": "The booking reference, for example O-abc123-0"},
                                            {"fieldLabel": "Outcome", "fieldType": "dropdown", "requiredField": True,
                                             "fieldOptions": {"values": [{"option": "Attended"}, {"option": "No-show"}]}}]),
            "channel": "form", "what": "The owner marks attended or no-show", "needs": "Nothing"}
    subs = [sub13(base), sub10(base), sub11(base), sub12(base)]
    m1 = main("SUP3_MAIN_01", "SUP3 MAIN 01 Reminder Run", SYSTEM,
              "Every 15 minutes sends the 24-hour and 2-hour visit reminders that are due, with confirm, change and cancel "
              "links. Never in quiet hours, never for a cancelled visit.", FOLDER, s, "SUP3_SUB_10", [sched],
              "sup3-main01-test", "Body: {now}. The result lists the reminders sent.")
    m2 = main("SUP3_MAIN_02", "SUP3 MAIN 02 Customer Answer", SYSTEM,
              "Runs when a customer answers a reminder, by link or in words: confirms, offers new times, cancels, or hands "
              "an unclear reply to a person.", FOLDER, s, "SUP3_SUB_11", [link, words], "sup3-main02-test",
              "Body: {t, a, now} for a link, or {from, text, now} for words.", link_reply="={{ $json.page_html }}",
              wf_settings={"saveDataSuccessExecution": "none", "saveManualExecutions": False})
    m3 = main("SUP3_MAIN_03", "SUP3 MAIN 03 Visit Outcome", SYSTEM,
              "The owner marks a visit attended or no-show, so the no-show pattern can be seen.", FOLDER, s, "SUP3_SUB_12",
              [form], "sup3-main03-test", "Body: {booking, outcome, now}.")
    return subs + [m1, m2, m3]
