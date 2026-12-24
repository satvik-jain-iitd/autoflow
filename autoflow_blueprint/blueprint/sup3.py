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
from sysbase import settings_for, main, FMT_TIME_JS, FORM_PAGE, look_again, apply_answer_js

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
  // Hindi letters have no word edges in a pattern, so Hindi words stand apart from the rest (without \b).
  const CHANGE = /(reschedul|re-schedul|\bchange (the |my )?(time|date|day|slot|appointment|visit)|another (time|day|date|slot)|different (time|day|date|slot)|\b(move|push|shift) (it|this|my|the)\b|\bpostpone|\bprepone|\b(kisi aur|dusre|doosre) (din|time|slot|samay)|\b(time|date|din|slot|samay|tarikh)\b[^.?!]{0,25}\b(badal|aage|peeche|change|mil (sak|jay)|milega|chahiye)|\blater (time|date|slot|in the (week|month|day))|\bnew (time|slot|date)|(समय|टाइम|तारीख|दिन)[^।?!]{0,15}(बदल|मिल सक|आगे|पीछे)|(किसी और|दूसरे) (दिन|समय))/;
  const HEDGE = /(\bnot (so |very |too |really |fully )?(sure|certain|confirmed)\b|\bunsure\b|\bmaybe\b|\bmay ?be\b|\bperhaps\b|\bmight\b|\bshayad\b|\b(pata|pakka|sure|confirm) (nahi|nahin|nai)\b|शायद|पता नहीं|पक्का नहीं)/;
  const CANCEL = /(\bcancel|\bcall (it )?off|\bcan'?t (come|make it|attend)|\bcannot (come|make it|attend)|\bwon'?t (be able|come|make it)|\bunable to (come|attend|make it)|\bnot (be )?coming|\b(drop|remove|delete) (my|the|this) (appointment|booking|visit|slot)|\balready (had|got|did) (this|it|that) done|\bno need (now|any ?more|for (it|this))\b|\bnahi aa (pa+u?nga|pa+u?ngi|pa+yenge|sakt[aie]|rah[aei])|\bnahi (aaunga|aaungi|aayenge|aana|karwana|karvana)|\b(rehne|rahne) (do|dijiye|dein)|\bhata (do|dijiye|dein)|\bdon'?t need (it|the appointment)|\bno longer need|रद्द|कैंस[िल]|नहीं आ (पा|सक|रह)|नहीं आऊ|नहीं आए[ँं]गे|नहीं करवा|रहने द|हटा द)/;
  const CONFIRM = /(\byes\b|\byep\b|\byeah\b|\bconfirm|\bok\b|\bokay\b|\bsure\b|\bsee you\b|\b(will|shall) (be there|come|reach)\b|\bi'?ll (be there|come|reach)\b|\bi am coming\b|\bi'?m coming\b|\bon my way\b|\bhaan\b|\bhan ji\b|\bji haan\b|\bbilkul\b|\bpakka\b|\btheek hai\b|\bthik hai\b|\b(kal )?milte hain\b|\baa ?(jaunga|jaungi|jayenge|unga|ungi|yenge)\b|\baa rah[aei]\b|\bpahu(n)?ch (jaunga|jaungi|jayenge)\b|\bdone\b|\bperfect\b|👍|हाँ|हां|ठीक है|आ जाऊ|आऊ[ँं]?ग|आ जाए[ँं]गे|आए[ँं]गे|आ रह|पहु[ँं]च जा|मिलते हैं|बिल्कुल)/;
  // "I'm not sure I can come" holds the word sure, and "Not ok for me" holds the word ok. Neither is a yes.
  const DOUBT = /(\bnot (so |very |too |really )?(ok|okay|possible|good|fine|convenient)\b|\bdon'?t (think|know)\b|\b(doesn'?t|does not|won'?t|will not) (work|suit)\b|\bif i (can|could|am|get)\b|\b(theek|thik) (nahi|nahin|nai)\b|\binstead of me\b|\bon my behalf\b|\bmer[ei] (jagah|badle)\b|मेरी जगह)/;
  const NO = /(\bnahi\b|\bnahin\b|नहीं)/;
  const NEG_CHANGE = /\bno (need to )?change\b/;
  let meaning = 'unclear';
  if (has(CHANGE) && !has(NEG_CHANGE)) meaning = 'change';
  else if (has(HEDGE)) meaning = 'unclear';
  else if (has(CANCEL)) meaning = 'cancel';
  else if (has(DOUBT) || has(NO)) meaning = 'unclear';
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
    token(w, "Make private code")
    code(w, "Collect the facts", FMT_TIME_JS + r"""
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
    run_sub(w, "Mark as asked", "CORE_SUB_63")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the reminder", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.visit.email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !((ctx.settings.reminders || {}).auto_send === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}",
        notes="True unless the owner set reminders.auto_send = true after approving the template once (rule 2 of the TUC sheet).")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", apply_answer_js("{ action: 'find', table: 'bookings', where: [{ field: 'record_key', value: ctx.visit.record_key }] }"))
    look_again(w, """!row ? 'the visit is gone from the diary' : row.status !== 'booked' ? 'the visit is ' + String(row.status) : row.start !== ctx.visit.start ? 'the visit has a new time'
    : Date.parse(row.start) <= nowMs ? 'the visit has begun' : dayOf(nowMs, ctx) !== dayOf(Date.parse(ctx.now), ctx) ? 'the yes came a day late, and the note says "today" or "tomorrow"' : ''""", before=r"""
const dayOf = (ms, ctx) => new Intl.DateTimeFormat('en-CA', { timeZone: ((ctx.settings || {}).business || {}).timezone || 'UTC', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(ms));
""")
    noop(w, "Skip: no yes needed", notes="Lane node: the owner switched reminders to send without approval.")
    noop(w, "Skip: go to send", notes="Lane node: carries the no-approval path along the empty row to the send step.")
    run_sub(w, "Send reminder", "CORE_SUB_56")
    code(w, "Note what happened", r"""
// The time it went out, or why it did not. Any value stops the next run from sending this stage again.
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  const val = ok ? ctx.now : st === 'dry_run' ? 'dry run ' + ctx.now : 'not sent: ' + ((ctx.outbound || {}).cancel_reason || (ctx.sent || {}).reason || st);
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, [B._sent_field]: val, updated_at: ctx.now } };
  ctx.result = { record_key: B.record_key, stage: B._stage, start: B.start, sent_at: ok ? ctx.now : '', send_status: st,
    approval: (ctx.approval || {}).decision || (ctx.ask_person ? '' : 'auto'), text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save on the visit", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back.")
    w.chain("Start", "Make private code", "Collect the facts", "Mark as asked", "Write the message", "Prepare the reminder", "Ask a person?")
    w.link("Ask a person?", "Ask the approver", 0)
    w.link("Ask a person?", "Skip: no yes needed", 1)
    w.chain("Ask the approver", "Apply the answer", "Read it once more")
    w.chain("Check it still fits", "Send reminder")
    w.chain("Skip: no yes needed", "Skip: go to send", "Send reminder")
    w.chain("Send reminder", "Note what happened", "Save on the visit", "Return")
    w.here = {"from": "The reminder run hands over one visit at a time.", "job": "We write one short reminder, and the customer can answer it with a click.",
              "person": ["Look up the visit and write a short reminder.", "Send it after a yes, and note the time."],
              "back": "The result goes back: sent or not, and when.", "example": "Chitra Shah has a visit tomorrow at the dental clinic.",
              "people": "A person approves each reminder, unless the owner switched that off."}
    w.example = {"case": "sup3_run", "call": 0}
    w.step("WRITE THE REMINDER",
           ["We fill in the day, the time, the place and how to get ready.", "The note has three links: I will come, change the time, or cancel.",
            "The links carry a private code that belongs to this visit.", "We mark the visit first, so the next run does not ask again."],
           "settings.reminders (stages, prep_notes, default_prep), settings.templates.sup3_* (CORE SUB 54). Table sal_bookings: answer_token, reminder_*_sent_at.",
           "logic", [["Start", "Make private code", "Collect the facts", "Mark as asked", "Write the message", "Prepare the reminder"]],
           like="You look in the diary and write a short note to the customer.",
           comes_in=["One visit: {in._each.name}, {in._each.service}, on {in._each.start|when}."],
           card=["The subject line is \"{out.outbound.subject}\"", "How to get ready: \"{out.draft_request.fields.prep}\""])
    N = None
    w.step("GET A YES AND SEND IT",
           ["A person reads the reminder first, unless the owner switched that off.", "After a yes, we look in the diary once more.", "If the visit is off or has a new time, nothing is sent.", "Otherwise it goes to the customer by email.",
            "We save the time on the visit, or the reason why it was not sent."],
           "settings.reminders.auto_send, CORE SUB 55 (approval), CORE SUB 56 (send). Table sal_bookings.",
           "write", [["Ask a person?", "Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send reminder", "Note what happened", "Save on the visit", "Return"],
                     [N, "Skip: no yes needed", N, N, "Skip: go to send", N, N, N, N]], grid=True,
           like="You show the note to your boss, post it, and tick it off.",
           card=["It was for the visit on {out.result.start|when}.", "Did a person say yes? {out.result.approval}.", "Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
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
// Only visits that the earliest reminder can reach (settings.reminders.stages), one hour more to be safe. A service left out of same_day_for gets no 2-hour reminder.
return $input.all().map((item) => { const ctx = item.json; const s = ctx.settings; const R = s.reminders || {};
  const t = Date.parse(ctx.now); const rows = (ctx.store_result || {}).rows || [];
  const same = R.same_day_for === 'all' || !R.same_day_for ? null : new Set(R.same_day_for);
  // "dry run <time>" stops a dry run from asking again every 15 minutes. Once we are live it does not count as sent.
  const live = (r) => { const o = Object.assign({}, r); if (!s.dry_run) for (const x of R.stages || []) if (/^dry run/.test(String(o[x.sent_field] || ''))) o[x.sent_field] = ''; return o; };
  const reach = (Math.max(24, ...(R.stages || []).map(x => Number(x.hours) || 0)) + 1) * 3600e3;
  const items = rows.map(live).filter(r => { const st = Date.parse(r.start); return st > t && st - t <= reach; })
    .map(r => (same && !same.has(r.service)) ? Object.assign({}, r, { reminder_2_sent_at: r.reminder_2_sent_at || 'not needed' }) : r);
  ctx.due_request = { mode: 'hours_before', items, event_field: 'start', created_field: 'booked_at',
    stages: (R.stages || []).map(x => ({ key: x.key, hours: x.hours, latest_hours: x.latest_hours, sent_field: x.sent_field })),
    quiet: R.quiet, business: s.business, now: ctx.now, stop_if: [{ field: 'status', op: 'ne', value: 'booked', why: 'not booked' }] };
  delete ctx.store_result; delete ctx.store_request;
  return { json: ctx }; });
""")
    run_sub(w, "Check what is due", "CORE_SUB_57")
    code(w, "Plan the run", r"""
return $input.all().map((item) => { const ctx = item.json; const d = ctx.due || {};
  const keep = ['record_key', 'name', 'email', 'phone', 'service', 'start', 'end', 'answer_token', '_stage', '_sent_field'];
  ctx.due_visits = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
  ctx.summary = { due: ctx.due_visits.length, quiet: !!d.quiet, waiting: (d.waiting || []).length };
  delete ctx.due; delete ctx.due_request;
  return { json: ctx }; });
""")
    if_(w, "Anyone due?", "={{ ($json.due_visits || []).length > 0 }}")
    code(w, "Take each visit", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_visits.map((B) => ({ json: Object.assign({}, slim, { _each: B }) }));
""")
    run_sub(w, "Send one reminder", "SUP3_SUB_13", each=True)
    noop(w, "Skip: nobody due", notes="Lane node: nothing due in this run.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Plan the run').first().json);
// Live, a reminder waits for a person's yes, and this run goes on after the first answer: sent lists only what was done by then.
let sent = []; try { sent = $('Send one reminder').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent });
ctx.path = 'reminders:' + ctx.summary.due; ctx.record_id = ctx.now; delete ctx.due_visits;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: due, sent, waiting, quiet.")
    w.chain("Start", "Ask for visits", "List booked visits", "Prepare reminders", "Check what is due", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "Take each visit", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Take each visit", "Send one reminder", "Build result")
    w.link("Skip: nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    w.here = {"from": "A clock asks us to look at the coming visits.", "job": "We find who has a visit soon, and send each of them a reminder.",
              "person": ["Look in the diary for visits that are coming up.", "Send a reminder to each person who should get one now."],
              "back": "The result goes back: how many reminders were written, and for whom.", "example": "Chitra Shah has a visit tomorrow at the dental clinic.",
              "people": "A person approves each reminder, unless the owner switched that off."}
    w.example = {"case": "sup3_run", "call": 0}
    N = None
    w.step("FIND WHO NEEDS A REMINDER",
           ["We take the booked visits, and leave out the cancelled ones.", "Each visit gets two reminders: one early and one shortly before.",
            "The settings say how many hours before.", "Late at night nothing goes out."],
           "Table sal_bookings. settings.reminders: stages, quiet, same_day_for. CORE SUB 57 (hours before).",
           "logic", [["Start", "Ask for visits", "List booked visits", "Prepare reminders", "Check what is due", "Plan the run"]],
           like="You open the diary and look at the next day.",
           comes_in=["The clock rang on {in.now|when}."],
           card=["Reminders due now: {out.summary.due}.", "The first is for {out.due_visits.0.name}, who comes on {out.due_visits.0.start|when}."])
    w.step("SEND EACH ONE",
           ["Each visit gets its own reminder, and nobody waits for the others.", "If nobody is due, we only write the result.", "At the end we write one line in the log book."],
           "SUP3 SUB 13 once per visit, CORE SUB 62.",
           "write", [["Anyone due?", "Take each visit", "Send one reminder", N, "Build result", "Write run log", "Return"], [N, "Skip: nobody due", N, N, N, N, N]], grid=True,
           like="You write to each person on your short list.",
           card=["Reminders written: {out.result.sent|count}.", "Was the first one sent? {out.result.sent.0.send_status|say:dry_run=No, this is a test run, so nothing is really sent;sent=Yes;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 11 Handle Answer
# ---------------------------------------------------------------------------------------------------------------
ANSWER_RESULT_JS = FMT_TIME_JS + r"""
const ctx = Object.assign({}, $input.first().json); const s = ctx.settings || {}; const tz = (s.business || {}).timezone;
const biz = (s.business || {}).name || 'us'; const B = ctx.visit || {}; const when = B.start ? fmtTime(B.start, tz) : '';
const status = ctx.answer_status;
const page = { confirmed: `Thank you. Your visit on ${when} is confirmed.`,
  change_asked: `Thank you. We will send you new times by email. Your visit on ${when} stays booked until you pick one.`,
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
    code(w, "Read the answer", r"""
// raw = { t, a } from a link, or { from, text } from a reply in words (WhatsApp or email, forwarded to this webhook).
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.answer = { token: String(r.t || '').trim(), action: String(r.a || '').trim().toLowerCase(), from: String(r.from || r.email || r.phone || '').trim().toLowerCase(),
    text: String(r.text || r.message || '').trim() };
  ctx.store_request = ctx.answer.token ? { action: 'find', table: 'bookings', where: [{ field: 'answer_token', value: ctx.answer.token }] }
    : { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "Find the visit", "CORE_SUB_63")
    code(w, "Find out the meaning", READ_WORDS_JS + r"""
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
    switch(w, "What do they want?", "={{ $json.next }}", ["confirm", "change", "cancel", "person", "stop"], fallback=False,
           labels={"confirm": "I will come", "change": "Change the time", "cancel": "Please cancel", "person": "Not clear", "stop": "Skip: nothing to do"})
    # confirm
    code(w, "Mark as coming", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: ctx.visit.record_key, confirmed_at: ctx.now, updated_at: ctx.now } };
  ctx.answer_status = 'confirmed';
  // "Yes, but where do I park?": the visit is confirmed, and a person answers the question.
  ctx.alert_sent = ctx.question === true;
  ctx.alert = ctx.question ? { kind: 'info', title: 'Coming, with a question', text: `${ctx.visit.name || ctx.answer.from} (visit ${ctx.visit.start}) said yes and asks: "${String(ctx.answer.text).slice(0, 300)}"` } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Save the yes", "CORE_SUB_63")
    run_sub(w, "Tell about a question", "CORE_SUB_61")
    # change
    code(w, "Ask for new times", r"""
// The visit stays booked until a new time is picked; SAL2 SUB 11 then cancels it (replaces_booking).
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, reschedule_count: String(Number(B.reschedule_count || 0) + 1), updated_at: ctx.now } };
  ctx.offer_raw = { name: B.name, email: B.email, phone: B.phone, service: B.service, lead_key: B.person_key, replaces_booking: B.record_key };
  return { json: ctx }; });
""")
    run_sub(w, "Save the change", "CORE_SUB_63")
    code(w, "Prepare the request", r"""
return $input.all().map((item) => { const ctx = item.json;
  return { json: { system: ctx.system, channel: 'change', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at, raw: ctx.offer_raw } }; });
""")
    run_sub(w, "Offer new times", "SAL2_SUB_10", wait="={{ $json.test_mode === true }}",
            notes="Calls SAL2 SUB 10. The offer needs a yes first, which can take hours, and the customer is looking at a page: so we do not wait, except in test mode.")
    code(w, "Read the offer", r"""
// Outside test mode nobody waits for the offer, so there is no result to read: the new times come later, by email.
const ctx = Object.assign({}, $('Ask for new times').first().json); const o = $input.first().json.result || {};
ctx.offer_result = o; ctx.answer_status = ctx.test_mode !== true ? 'change_asked' : o.status === 'offered' ? 'change_offered' : 'change_not_offered';
return [{ json: ctx }];
""")
    # cancel
    code(w, "Mark as cancelled", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit;
  ctx.store_request = { action: 'update', table: 'bookings', data: { record_key: B.record_key, status: 'cancelled', outcome: 'cancelled', outcome_at: ctx.now, updated_at: ctx.now } };
  ctx.answer_status = 'cancelled';
  ctx.alert = { kind: 'info', title: 'Visit cancelled, slot free', text: `${B.name} (${B.service}) cancelled ${B.start}. The slot is free again.` };
  return { json: ctx }; });
""")
    run_sub(w, "Save the cancel", "CORE_SUB_63")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    # person
    code(w, "Write to the team", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.visit || {}; const A = ctx.answer;
  ctx.alert = { kind: 'info', title: 'Reply needs a person', text: `${B.name || A.from || 'Someone'}${B.start ? ' (visit ' + B.start + ')' : ' (no booked visit found)'}: "${A.text.slice(0, 300) || A.action}"` };
  ctx.alert_sent = true; return { json: ctx }; });
""")
    run_sub(w, "Call the team", "CORE_SUB_61")
    for end in (" (confirm)", " (change)", " (cancel)", " (person)", " (stop)"):
        code(w, f"Build result{end}", ANSWER_RESULT_JS)
        run_sub(w, f"Write run log{end}", "CORE_SUB_62")
        code(w, f"Return{end}", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
             notes="Ending. ctx.result and ctx.page_html.")
    w.chain("Start", "Read the answer", "Find the visit", "Find out the meaning", "What do they want?")
    w.link("What do they want?", "Mark as coming", 0)
    w.link("What do they want?", "Ask for new times", 1)
    w.link("What do they want?", "Mark as cancelled", 2)
    w.link("What do they want?", "Write to the team", 3)
    noop(w, "Skip: nothing to do", notes="Lane node: an unknown link, a cancelled or past visit. Carries the path along the empty row.")
    w.link("What do they want?", "Skip: nothing to do", 4)
    w.link("Skip: nothing to do", "Build result (stop)")
    w.chain("Mark as coming", "Save the yes", "Tell about a question", "Build result (confirm)", "Write run log (confirm)", "Return (confirm)")
    w.chain("Ask for new times", "Save the change", "Prepare the request", "Offer new times", "Read the offer", "Build result (change)",
            "Write run log (change)", "Return (change)")
    w.chain("Mark as cancelled", "Save the cancel", "Tell the team", "Build result (cancel)", "Write run log (cancel)", "Return (cancel)")
    w.chain("Write to the team", "Call the team", "Build result (person)", "Write run log (person)", "Return (person)")
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    N = None
    w.here = {"from": "A customer answers a reminder, with a click or in words.", "job": "We read the answer and do what the customer asks.",
              "person": ["Find the visit, and see what the customer wants.", "Do it: note the yes, offer new times, or cancel."],
              "back": "The result goes back, with a short page for the person who clicked.", "example": "Chitra Shah clicks the link to change the time.",
              "people": "If we are not sure what the customer means, a person takes over."}
    w.example = {"case": "sup3_change", "call": 0}
    N = None
    w.step("READ THE ANSWER",
           ["A click tells us what they want, and which visit it is.", "For an answer in words, we look for the next visit of this person.",
            "Fixed words tell us if they come, cancel or want a new time.", "If the words are not clear, we do not guess."],
           "Table sal_bookings (CORE SUB 63), by answer_token, or by email or phone. Word rules are in the Code step.",
           "logic", [["Start", "Read the answer", "Find the visit", "Find out the meaning"]],
           like="You read the answer and open the diary at that visit.",
           comes_in=["A click on a link that says: {in.raw.a}."],
           card=["It is the visit of {out.visit.name}, on {out.visit.start|when}.", "They want to: {out.meaning}."])
    w.step("CHANGE THE DIARY",
           ["I will come: we note the yes on the visit, and the team gets any question.", "Change: we send new times, and the old visit stays until they pick one.",
            "Cancel: the time is free again, and the team is told.", "Not clear: a person in the team gets the message.",
            "Nothing to do: the link is wrong, or the visit is over or cancelled.", "Each answer has its own row, and only one row runs."],
           "Table sal_bookings. SAL2 SUB 10 offers new times (replaces_booking). CORE SUB 61 (alert), CORE SUB 62.",
           "write",
           [["What do they want?", "Mark as coming", "Save the yes", "Tell about a question", N, N, "Build result (confirm)", "Write run log (confirm)", "Return (confirm)"],
            [N, "Ask for new times", "Save the change", "Prepare the request", "Offer new times", "Read the offer", "Build result (change)", "Write run log (change)", "Return (change)"],
            [N, "Mark as cancelled", "Save the cancel", "Tell the team", N, N, "Build result (cancel)", "Write run log (cancel)", "Return (cancel)"],
            [N, "Write to the team", "Call the team", N, N, N, "Build result (person)", "Write run log (person)", "Return (person)"],
            [N, "Skip: nothing to do", N, N, N, N, "Build result (stop)", "Write run log (stop)", "Return (stop)"]], grid=True,
           like="You change the diary the way they asked.",
           card=["The answer was: {out.result.meaning}. New times were sent for approval.", "The old visit is still {out.visit.status}, until a new time is picked.", "The page says: \"{out.result.page|sentence}\""])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP3 SUB 12 Mark Outcome
# ---------------------------------------------------------------------------------------------------------------
def sub12(base):
    w = WF("SUP3_SUB_12", "SUP3 SUB 12 Mark Outcome", "SUB", SYSTEM,
           "Saves what happened at a visit (attended or no-show), so no-shows can be counted.", folder=FOLDER,
           tables=["sal_bookings", "core_run_log"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const key = String(r.booking || r.Booking || r.record_key || '').trim();
  const o = String(r.outcome || r.Outcome || '').trim().toLowerCase().replace(/[\s-]+/g, '_');
  ctx.outcome = ['attended', 'no_show'].includes(o) ? o : '';
  ctx.record_id = key; ctx.store_request = { action: 'find', table: 'bookings', where: [{ field: 'record_key', value: key || '__none__' }] };
  return { json: ctx }; });
""")
    run_sub(w, "Find the visit", "CORE_SUB_63")
    code(w, "Write the outcome", r"""
// A visit that is not in the list saves nothing. The person reads that on the page, and the team hears about it.
return $input.all().map((item) => { const ctx = item.json; const key = ctx.record_id; const B = ((ctx.store_result || {}).rows || [])[0]; ctx.found = !!B;
  ctx.store_request = B && ctx.outcome ? { action: 'update', table: 'bookings', data: { record_key: key, outcome: ctx.outcome, outcome_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP_FIND + r""";
  ctx.page = !B ? { title: 'Nothing was saved', text: `There is no visit with the number "${key}". Please check the number and send the form again.` }
    : !ctx.outcome ? { title: 'Nothing was saved', text: 'Please say if the customer came: attended or no-show.' } : { title: 'Saved', text: `Visit ${key}: the customer ${ctx.outcome === 'attended' ? 'came' : 'did not come'}.` };
  ctx.alert = B ? { skip: true } : { kind: 'info', title: `No visit with the number "${key}"`, text: 'Someone reported how it went, but it is not in the list. Nothing was saved. Please send the form again with the right number.' };
  delete ctx.store_result; return { json: ctx }; });
""")
    run_sub(w, "Save on the visit", "CORE_SUB_63")
    code(w, "Build result", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: !ctx.found && ctx.record_id ? 'not saved: no such visit' : ctx.outcome ? 'saved' : 'not saved: booking and outcome (attended or no-show) are needed', record_key: ctx.record_id, outcome: ctx.outcome };
  ctx.path = 'outcome:' + (ctx.found && ctx.outcome || 'none'); delete ctx.found; return { json: ctx }; });
""")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "Find the visit", "Write the outcome", "Save on the visit", "Tell the team", "Build result", "Write run log", "Return")
    w.here = {"from": "After a visit, the owner tells us if the customer came.", "job": "We write it on the visit, so missed visits can be counted.",
              "person": ["Find the visit and write down if the customer came."], "back": "The result goes back: saved, or what was missing in the form.",
              "example": "Chitra Shah came to the visit.", "people": "Only a person at the desk knows who came, so a person fills in the form."}
    w.example = {"case": "sup3_outcome", "call": 0}
    w.step("WRITE DOWN WHO CAME",
           ["The form has the number of the visit, and came or did not come.", "We save the answer on the visit.", "If something is missing in the form, or the number is wrong, nothing is saved.", "Then the owner sees that on the page, and the team hears of a wrong number."],
           "Table sal_bookings: outcome, outcome_at (CORE SUB 63). CORE SUB 61, CORE SUB 62.", "write", [["Start", "Read the form", "Find the visit", "Write the outcome", "Save on the visit", "Tell the team", "Build result", "Write run log", "Return"]],
           like="You put a tick or a cross next to the name in the diary.",
           comes_in=["A form about visit {in.raw.Booking}: {in.raw.Outcome}."], card=["Saved on the visit: {rows_updated.0.changed.outcome|words}.", "The result: {out.result.status}."])
    return w


def build_sup3(base, sal2_booking):
    s = settings_for(base, SYSTEM, TABLES, dict(TEMPLATES, **__import__("sal2").TEMPLATES), reminders=REMINDERS,
                     booking=sal2_booking,
                     intake={"base_url": "", "_doc": "The public address of this n8n, for example https://n8n.yourclinic.in"})
    sched = {"make": lambda w: schedule(w, "Every 15 minutes", "*/15 * * * *",
                                        notes="Every 15 minutes, day and night. Quiet hours are checked inside (settings.reminders.quiet)."),
             "channel": "schedule", "what": "A schedule every 15 minutes", "needs": "Nothing"}
    link = {"make": lambda w: webhook(w, "Customer clicks an answer", "sup3-answer", method=["GET", "POST"], respond="responseNode", auth=False),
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
              "sup3-main01-test", "Body: {now}. The result lists the reminders sent.",
              reader={
                  "story": {"job": "We remind people of their visit, once early and once just before.",
                            "person": ["Look at the clock every few minutes.", "Ask the reminder desk to look at the next visits.", "The desk writes to each person who comes soon."],
                            "example": "Chitra Shah has a visit tomorrow at the dental clinic.", "people": "A person approves each reminder, unless the owner switched that off."},
                  "case": "sup3_run", "title": "START EVERY FEW MINUTES", "desk": "Run the reminder desk",
                  "like": "You look up at the clock on the wall.", "what": ["A clock starts this workflow again and again, day and night."],
                  "needs": "Schedule Trigger, cron */15 * * * *. Quiet hours are checked inside (settings.reminders.quiet).", "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE REMINDER DESK", "like": "You ask someone to look at the coming visits.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds who needs a reminder and writes to them.", "Its result comes back here at the end."],
                           "card": ["Reminders due: {out.result.due}. Reminders written: {out.result.sent|count}."]}})
    m2 = main("SUP3_MAIN_02", "SUP3 MAIN 02 Customer Answer", SYSTEM,
              "Runs when a customer answers a reminder, by link or in words: confirms, offers new times, cancels, or hands "
              "an unclear reply to a person.", FOLDER, s, "SUP3_SUB_11", [link, words], "sup3-main02-test",
              "Body: {t, a, now} for a link, or {from, text, now} for words.", link_reply="={{ $json.page_html }}",
              link_ask={"confirm": ["Press the button to tell us that you will come.", "I will come"],
                        "change": ["Press the button, and we send you new times by email.", "Send me new times"],
                        "cancel": ["Press the button to cancel your visit.", "Cancel my visit"]},
              wf_settings={"saveDataSuccessExecution": "none", "saveManualExecutions": False},
              reader={
                  "story": {"job": "When a customer answers a reminder, we do what the customer asks.",
                            "person": ["Take the click, or the answer in words.", "Ask the answer desk to change the diary.", "Show a short page to the person who clicked."],
                            "example": "Chitra Shah opens the link to change the time and presses the button.", "people": "If we are not sure what the customer means, a person takes over."},
                  "case": "sup3_change", "title": "TAKE THE ANSWER", "desk": "Run the answer desk",
                  "like": "You pick up the phone, and the customer talks about the visit.", "what": ["The reminder has three links, and each one opens a page with a button.", "An answer in words can come from another tool, such as a chat box."],
                  "needs": "Webhook GET and POST sup3-answer, open to everyone. Webhook POST sup3-reply, Header Auth. settings.intake.base_url so the links point here.",
                  "comes_in": ["The button was pressed on the page for: {in.query.a}."], "card": ["The click goes on as it came, with its private code."],
                  "hand": {"title": "HAND OVER AND ANSWER THE PERSON", "like": "You change the diary and tell the customer.",
                           "what": ["Opening the link shows one button and changes nothing.", "Some mail programs open every link by themselves, so only the button counts.", "Then the desk does what the customer asked.", "The person who clicked sees a short page.", "A run from the test link gets the result as data."],
                           "card": ["The desk's result: {out.result.status|words}.", "The page says: \"{out.result.page|sentence}\""]}})
    m3 = main("SUP3_MAIN_03", "SUP3 MAIN 03 Visit Outcome", SYSTEM,
              "The owner marks a visit attended or no-show, so the no-show pattern can be seen.", FOLDER, s, "SUP3_SUB_12",
              [form], "sup3-main03-test", "Body: {booking, outcome, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "After a visit, the owner tells us if the customer came.",
                            "person": ["Take the short form from the front desk.", "Ask the diary desk to write it on the visit."],
                            "example": "Chitra Shah came to the visit.", "people": "Only a person at the desk knows who came, so a person fills in the form."},
                  "case": "sup3_outcome", "title": "TAKE THE FORM", "desk": "Run the diary desk",
                  "like": "You hear from the front desk who came today.", "what": ["The front desk fills in a short form after each visit.", "It asks for the number of the visit, and if the customer came."],
                  "needs": "Form Trigger, path sup3-outcome.", "comes_in": ["A form about visit {in.Booking}."], "card": ["The form goes on as it came: {out.Outcome}."],
                  "hand": {"title": "HAND OVER TO THE DIARY DESK", "like": "You pass it to the person who keeps the diary.",
                           "what": ["We start a note with the form and all the settings.", "The desk writes the answer on the visit.", "The person sees a page: saved, or no such visit.", "Its result comes back here at the end."],
                           "card": ["The desk's result: {out.result.status}, {out.result.outcome|words}."]}})
    return subs + [m1, m2, m3]
