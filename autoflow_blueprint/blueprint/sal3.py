"""
sal3.py - SAL-3 Follow-up of quiet leads (TUC sheet v1, wave 1).

Expert method: follow up about the lead's own request, never "just checking in". Each touch adds one useful thing and
asks one easy question. Rhythm day 2, day 5, day 10, then a polite closing note around day 21. Any reply, booking or
"not interested" stops it at once. Only on working days, inside business hours, never on a holiday, never more than
the set number of touches.
  SAL3 MAIN 01 Follow-up Run   a schedule each working morning (and a test webhook) -> SAL3 SUB 10
  SAL3 SUB 10 Follow Up Leads  reads leads, bookings and enquiries; CORE 57 (calendar days) says who is due or stops;
                               saves the stops; runs SAL3 SUB 11 once per due lead
  SAL3 SUB 11 Send One Follow-up  the step's template (CORE 54), approval (CORE 55), send (CORE 56), saves the step;
                               after the closing note the lead is closed and the owner gets one line (CORE 61)
Leads live in sal_leads (written by SAL-1). A new inbound message from the lead (CORE 52 in SAL-1 sets last_inbound_at)
stops the sequence before the next run.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule
from sysbase import settings_for, main, TZ_JS, look_again, apply_answer_js

SYSTEM = "SAL-3"
FOLDER = "Blueprint / SAL-3 Follow-up of Quiet Leads"
TABLES = {"leads": "sal_leads", "bookings": "sal_bookings", "enquiries": "sal1_enquiries"}

# The owner's words. Each step adds one useful thing and asks one easy question. {topic} = the lead's own service or request.
TEMPLATES = {
    "sal3_step1": "Hi {name},\n\nThank you again for your enquiry about {topic}. In case it helps: the first visit is a short check-up "
                  "where we explain your options and answer your questions.\n\nWould a weekday or a Saturday suit you better?\n\n{signature}",
    "sal3_step2": "Hi {name},\n\nA quick note about {topic}: many people ask what happens after the first visit. We always share a "
                  "clear written plan before anything is done.\n\nShall we keep a time for you next week?\n\n{signature}",
    "sal3_step3": "Hi {name},\n\nWe still have a few free times next week for {topic}. Tell us a day and we will send you two or three "
                  "times to pick from.\n\nWhich day works for you?\n\n{signature}",
    "sal3_close": "Hi {name},\n\nWe have not heard back about {topic}, so this is our last reminder. If you would like to go ahead "
                  "later, just reply to this email and we will help.\n\n{signature}",
    "sal3_step1_subject": "Your {topic} enquiry", "sal3_step2_subject": "Your {topic} enquiry",
    "sal3_step3_subject": "Times for {topic}", "sal3_close_subject": "Closing your {topic} enquiry",
}

FOLLOWUP = {"days": [2, 5, 10, 21], "max_touches": 4, "max_per_run": 40,
            "open_statuses": ["new", "following_up"],
            "topic_fallback": "your enquiry",
            "_doc": "days: when each touch is due, counted from the lead's last message (or our last reply). The last touch is "
                    "the closing note. max_touches cuts the list. max_per_run: the rest wait for the next run. "
                    "Holidays: settings.business.holidays (YYYY-MM-DD)."}

# National holidays with fixed dates. The client adds its own (festivals move every year).
HOLIDAYS = ["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"]

NOOP_FIND = "{ action: 'find', table: 'leads', where: [{ field: 'record_key', value: '__none__' }] }"


# ---------------------------------------------------------------------------------------------------------------
# SAL3 SUB 11 Send One Follow-up
# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("SAL3_SUB_11", "SAL3 SUB 11 Send One Follow-up", "SUB", SYSTEM,
           "Sends one lead the follow-up step that is due: the owner's template with the lead's own service, approval by a "
           "person, then the send. Saves the step. After the closing note the lead is closed and the owner gets one line.",
           folder=FOLDER, tables=["sal_leads"])
    start(w)
    code(w, "Write follow-up", r"""
// ctx._each = one due lead from SAL3 SUB 10: { record_key, name, email, _topic, _named, _anchor, _attempt, _final, _due_day }
return $input.all().map((item) => { const ctx = item.json; const L = ctx._each || {};
  const key = L._final ? 'sal3_close' : 'sal3_step' + L._attempt;
  ctx.lead = L; ctx.record_id = L.record_key;
  ctx.draft_request = { template_key: key, to_name: L.name, fields: { topic: L._topic } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the follow-up", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.lead.email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", apply_answer_js("{ action: 'find', table: 'leads', where: [{ field: 'record_key', value: ctx.lead.record_key }] }"))
    look_again(w, """!row ? 'the lead is gone from the list' : ['true', 'yes', '1', 'y'].includes(String(row.opted_out || '').trim().toLowerCase()) ? 'they asked us to stop'
    : !((ctx.settings.followup || {}).open_statuses || ['new', 'following_up']).includes(row.status || 'new') ? 'the lead is now ' + String(row.status).replace(/_/g, ' ')
    : Date.parse(row.last_inbound_at || '') > Date.parse(ctx.now) ? 'they wrote to us' : ''""")
    run_sub(w, "Send follow-up", "CORE_SUB_56")
    code(w, "Save the step", TZ_JS + r"""
// Sent (or a dry run in test mode): the step moves on. A person said no: the lead is paused. No answer yet: nothing
// changes, so it is due again on the next run. A blocked address: paused, with the reason.
const addDays = (ymd, n) => { const d = new Date(ymd + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
return $input.all().map((item) => { const ctx = item.json; const L = ctx.lead; const s = ctx.settings; const f = s.followup || {};
  const sent = (ctx.sent || {}).status || ''; const decision = (ctx.approval || {}).decision || '';
  const moved = sent === 'sent' || (ctx.test_mode === true && sent === 'dry_run');
  let data = null, outcome = 'waiting';
  if (moved) {
    const plan = (f.days || []).slice(0, f.max_touches || undefined);
    const tz = (s.business || {}).timezone; const anchorDay = localOf(Date.parse(L._anchor), tz).ymd;
    const next = L._final ? '' : addDays(anchorDay, plan[L._attempt]);
    data = { record_key: L.record_key, followup_step: String(L._attempt), followup_started_at: L._anchor, last_outbound_at: ctx.now,
      next_followup_at: next, status: L._final ? 'closed_no_reply' : 'following_up', stop_reason: L._final ? 'no reply' : '' };
    outcome = L._final ? 'closed' : 'sent';
  } else if (ctx.not_needed) { outcome = 'not needed: ' + ctx.not_needed;
  } else if (decision === 'rejected') {
    data = { record_key: L.record_key, status: 'paused', stop_reason: 'not approved' }; outcome = 'paused';
  } else if (sent === 'blocked') {
    data = { record_key: L.record_key, status: 'paused', stop_reason: 'send blocked: ' + ((ctx.sent || {}).reason || '') }; outcome = 'paused';
  }
  ctx.store_request = data ? { action: 'update', table: 'leads', data } : """ + NOOP_FIND + r""";
  ctx.result = { lead_key: L.record_key, name: L.name, step: L._attempt, final: !!L._final, template: (ctx.draft || {}).template_key || '',
    due_day: L._due_day, topic: L._topic, named_topic: !!L._named, approval: decision, send_status: sent, outcome,
    text: ctx.test_mode ? (ctx.draft || {}).text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save lead", "CORE_SUB_63")
    if_(w, "Closed now?", "={{ $json.result.outcome === 'closed' }}")
    code(w, "Write the owner's note", r"""
return $input.all().map((item) => { const ctx = item.json; const L = ctx.lead;
  ctx.alert = { kind: 'info', title: 'Lead closed', text: `${L.name || L.email}: no reply after ${ctx.result.step} follow-ups about ${L._topic}. Closed.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Return (closed)", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back, so the caller does not carry every lead's settings.")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back.")
    w.chain("Start", "Write follow-up", "Write the message", "Prepare the follow-up", "Ask the approver", "Apply the answer", "Read it once more")
    w.chain("Check it still fits", "Send follow-up", "Save the step", "Save lead", "Closed now?")
    w.link("Closed now?", "Write the owner's note", 0)
    w.link("Closed now?", "Return", 1)
    w.chain("Write the owner's note", "Tell the owner", "Return (closed)")
    w.here = {"from": "The daily follow-up run hands over one quiet lead at a time.",
              "job": "We write one friendly reminder, send it after a yes, and note it down.",
              "person": ["Read what this lead asked about last time.", "Write a short message with one easy question in it.",
                         "Show it to the owner and send it after a yes.", "Write the date of the next reminder in the list."],
              "back": "A short result goes back: sent, paused, closed or still waiting.",
              "example": "Lalit asked about a dental implant and has been quiet since then.",
              "people": "The owner says yes before each reminder goes out."}
    w.example = {"case": "sal3_run", "call": 0}
    w.step("WRITE THE REMINDER",
           ["Each reminder has its own words, which the owner wrote in the settings.",
            "We fill in the name of the lead and the service that they asked about.",
            "The last reminder says goodbye and leaves the door open."],
           "settings.templates.sal3_step1 to 3 and sal3_close (CORE SUB 54). ctx._each = the lead from SAL3 SUB 10.",
           "logic",
           [["Start", "Write follow-up", "Write the message", "Prepare the follow-up"]],
           like="You write a short note about the thing that the person asked for.",
           comes_in=["One lead: {in._each.name}, who asked about {in._each._topic}.",
                     "This is reminder number {in._each._attempt}, due since {in._each._due_day|day}."],
           card=["The subject line is \"{out.outbound.subject}\"", "The message asks: \"{out.outbound.text|line:3}\""])
    w.step("GET A YES AND SEND IT",
           ["The owner sees the reminder first and says yes or no.",
            "After a yes, we look at the lead once more.",
            "If the lead wrote to us in the meantime, nothing is sent.",
            "Otherwise the reminder goes to the lead by email.",
            "After a no, or without any answer, nothing is sent to anyone."],
           "CORE SUB 55 (settings.approval), CORE SUB 56 (settings.send).",
           "write",
           [["Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send follow-up"]],
           like="You show the note to the owner and post it after a yes.",
           card=["It is for {out.outbound.to}.", "The owner's answer: {out.approval.decision}.", "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    w.step("NOTE IT DOWN",
           ["After a real send, we save the date and the day of the next reminder.",
            "If the owner said no, or the address is blocked, this lead is paused.",
            "If nobody answered, nothing changes, and the lead is due again on the next run.",
            "After the last reminder the lead is closed, and the owner gets a short note."],
           "Table sal_leads (CORE SUB 63): followup_step, next_followup_at, status, stop_reason. settings.followup, settings.alert (CORE SUB 61). Returns only ctx.result.",
           "write",
           [["Save the step", "Save lead", "Closed now?", "Write the owner's note", "Tell the owner", "Return (closed)"], [None, None, None, "Return", None, None]],
           grid=True,
           like="You write in the list what you did and when to write again.",
           cases=[("In a test run", ["The list does not change, because nothing was really sent."])],
           card=["Rows changed in the leads list: {rows_updated|count}.",
                 "The result that goes back: {out.result.outcome|say:sent=sent;closed=closed;paused=paused;waiting=still waiting, since nothing was really sent}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SAL3 SUB 10 Follow Up Leads
# ---------------------------------------------------------------------------------------------------------------
PREPARE_JS = r"""
// Joins leads with bookings and enquiries, picks the open leads, and asks CORE SUB 57 (calendar days) who is due.
// Anchor = when the quiet started: fixed once the first follow-up went out (followup_started_at), before that the
// latest of first contact, their last message and our last reply.
const ctx = Object.assign({}, $('Check the day').first().json); const s = ctx.settings; const f = s.followup || {};
const leads = ($('List leads').first().json.store_result || {}).rows || [];
const bookings = ($('List bookings').first().json.store_result || {}).rows || [];
const enquiries = ($('List enquiries').first().json.store_result || {}).rows || [];
const open = new Set(f.open_statuses || ['new', 'following_up']);
const low = (x) => String(x || '').trim().toLowerCase();
const yes = (x) => ['true', 'yes', '1', 'y'].includes(low(x));
const booked = new Set(); for (const b of bookings) if (b.status === 'booked') { if (b.person_key) booked.add(b.person_key); if (b.email) booked.add(low(b.email)); }
// Someone who only sent spam, an auto-reply or a job request never asked us for anything, so there is nothing to follow up.
const NOT_A_LEAD = new Set(['spam', 'auto_reply', 'empty', 'other']); const real = new Set(), labelled = new Set();
for (const e of enquiries) { if (!e.person_key || !e.intent) continue; labelled.add(e.person_key); if (!NOT_A_LEAD.has(e.intent)) real.add(e.person_key); }
const latestEnq = {}; for (const e of enquiries) { const k = e.person_key; if (!k) continue; if (!latestEnq[k] || String(e.received_at) > String(latestEnq[k].received_at)) latestEnq[k] = e; }
const items = [], skipped = { not_open: 0, no_email: 0, not_a_lead: 0 };
for (const L of leads) {
  if (!open.has(L.status || 'new')) { skipped.not_open++; continue; }
  if (!L.email) { skipped.no_email++; continue; }
  if (labelled.has(L.record_key) && !real.has(L.record_key)) { skipped.not_a_lead++; continue; }
  const step = Number(L.followup_step || 0);
  const times = [L.first_contact_at, L.last_inbound_at, L.last_outbound_at].filter(Boolean).map(t => Date.parse(t)).filter(t => !isNaN(t));
  const anchor = step > 0 && L.followup_started_at ? L.followup_started_at : (times.length ? new Date(Math.max(...times)).toISOString() : '');
  const enq = latestEnq[L.record_key] || {};
  const topic = String(L.service_interest || enq.service || '').trim();
  items.push(Object.assign({}, L, { followup_step: step, _anchor: anchor, _topic: topic || f.topic_fallback || 'your enquiry', _named: !!topic,
    _booked: booked.has(L.record_key) || booked.has(low(L.email)) ? 'yes' : 'no', _opted: yes(L.opted_out) ? 'yes' : 'no' }));
}
ctx.skipped = skipped;
ctx.due_request = { mode: 'calendar_days', items, days: f.days || [2, 5, 10, 21], max_attempts: f.max_touches || 0, max_per_run: f.max_per_run || 0,
  anchor_field: '_anchor', attempts_field: 'followup_step', last_field: 'last_outbound_at', inbound_field: 'last_inbound_at',
  stop_if: [{ field: '_opted', op: 'eq', value: 'yes', why: 'opted out' }, { field: '_booked', op: 'eq', value: 'yes', why: 'booked' }],
  business: s.business, now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
"""

PLAN_JS = r"""
// The stops are saved once (status leaves the open list, so the lead is not read again). Due leads go to SAL3 SUB 11.
const ctx = $input.first().json; const d = ctx.due || {};
const STATUS = { 'they replied': 'replied', 'booked': 'booked', 'opted out': 'opted_out', 'all attempts used': 'closed_no_reply' };
ctx.stop_updates = [].concat(d.stopped || [], d.escalate || []).filter(r => STATUS[r._why])
  .map(r => ({ action: 'update', table: 'leads', data: { record_key: r.record_key, status: STATUS[r._why], stop_reason: r._why === 'all attempts used' ? 'no reply' : r._why } }));
const keep = ['record_key', 'name', 'email', '_topic', '_named', '_anchor', '_attempt', '_final', '_due_day'];
ctx.due_leads = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_leads.length, held: (d.held || []).length, waiting: (d.waiting || []).length,
  stopped: ctx.stop_updates.map(u => ({ lead_key: u.data.record_key, why: u.data.stop_reason })), skipped: ctx.skipped };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
"""

SPREAD_JS = r"""
// One item per due lead, without the big lists, so each SAL3 SUB 11 run carries only what it needs.
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_leads.map((L) => ({ json: Object.assign({}, slim, { _each: L }) }));
"""

STOPS_JS = r"""
const ctx = Object.assign({}, $('Plan the run').first().json);
// Before anyone is written to: a reminder may wait for a person's yes, and these marks must not wait for it.
const writes = !ctx.settings.dry_run || ctx.test_mode === true;  // a dry run outside test mode writes nothing
const list = writes && ctx.stop_updates.length ? ctx.stop_updates : [""" + NOOP_FIND + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
"""

RESULT_JS = r"""
// Live, a reminder waits for a person's yes, and this run goes on after the first answer: sent lists only what was done by then. Each reminder saves its own result.
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Follow up one lead').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent });
ctx.path = 'followup:' + ctx.result.status; ctx.record_id = ctx.result.today || '';
delete ctx.store_request; delete ctx.store_result; delete ctx.due_leads; delete ctx.stop_updates;
return [{ json: ctx }];
"""


def sub10(base):
    w = WF("SAL3_SUB_10", "SAL3 SUB 10 Follow Up Leads", "SUB", SYSTEM,
           "The daily follow-up run: finds the quiet leads that are due today (CORE SUB 57, working days and holidays), "
           "saves who stopped (replied, booked, opted out), and runs SAL3 SUB 11 for each due lead.",
           folder=FOLDER, tables=["sal_leads", "sal_bookings", "sal1_enquiries", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
// Messages go out only on a working day, inside business hours, never on a holiday.
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : ((biz.holidays || []).includes(ctx.today_local) ? 'holiday' : 'outside business hours');
  ctx.store_request = { action: 'list', table: 'leads', limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    run_sub(w, "List leads", "CORE_SUB_63")
    code(w, "Ask for bookings", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List bookings", "CORE_SUB_63")
    code(w, "Ask for enquiries", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'enquiries', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List enquiries", "CORE_SUB_63")
    code(w, "Prepare leads", PREPARE_JS)
    run_sub(w, "Check who is due", "CORE_SUB_57")
    code(w, "Plan the run", PLAN_JS)
    if_(w, "Anyone due?", "={{ ($json.due_leads || []).length > 0 }}")
    code(w, "Take each lead", SPREAD_JS)
    run_sub(w, "Follow up one lead", "SAL3_SUB_11", each=True)
    noop(w, "Skip: nobody due", notes="Lane node: a day with nobody due goes straight to the result.")
    code(w, "Build result (not now)", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'followup:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Write run log (not now)", "CORE_SUB_62")
    code(w, "Return (not now)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending outside working time: nothing was read or sent.")
    code(w, "List who stopped", STOPS_JS)
    run_sub(w, "Save stops", "CORE_SUB_63", each=True)
    code(w, "Join the stops", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    code(w, "Build result", RESULT_JS)
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: today, due, sent, stopped, held, waiting.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List leads", 0)
    w.link("Working time?", "Build result (not now)", 1)
    w.chain("Build result (not now)", "Write run log (not now)", "Return (not now)")
    w.chain("List leads", "Ask for bookings", "List bookings", "Ask for enquiries", "List enquiries", "Prepare leads",
            "Check who is due", "Plan the run", "List who stopped", "Save stops", "Join the stops", "Anyone due?")
    w.link("Anyone due?", "Take each lead", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Take each lead", "Follow up one lead", "Build result")
    w.link("Skip: nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "The morning run asks us to look after the quiet leads.",
              "job": "We find the leads who are due for a reminder today, and follow up each one.",
              "person": ["Check that today is a normal working day.", "Go through the list of leads and see who has gone quiet.",
                         "Cross out everyone who answered, booked or said no thanks.", "Send a reminder to each lead who is due today."],
              "back": "The result goes back: who got a reminder, who stopped and who waits.",
              "example": "Three leads of a dental clinic, checked on a Wednesday morning.",
              "people": "The owner says yes before each reminder goes out."}
    w.example = {"case": "sal3_run", "call": 0}
    N = None
    w.step("CHECK THE DAY",
           ["Reminders go out only on a working day, inside the working hours.",
            "On a holiday, or at night, nothing is read and nothing is sent.",
            "In that case the bottom row ends the run with a short result."],
           "settings.business (hours, timezone, holidays).",
           "logic",
           [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Build result (not now)", "Write run log (not now)", "Return (not now)"]],
           grid=True,
           like="You look at the calendar and the clock before you write to anyone.",
           comes_in=["The morning run, on {in.now|when}."],
           card=["Today is {out.today_local|day}.", "Is it a good time to write? {out.not_now|say:=Yes, it is a working day and the office is open;holiday=No, it is a holiday;outside business hours=No, the office is closed}."])
    w.step("SEE WHO IS DUE",
           ["We read the leads, the booked meetings and the earlier messages.",
            "The settings say after how many quiet days a lead is due.",
            "Anyone who answered, booked or said no thanks is crossed out.",
            "People who sent spam or asked for a job are left out too.",
            "Only so many leads are written to in one day, and the rest wait."],
           "Tables sal_leads, sal_bookings, sal1_enquiries (CORE SUB 63). settings.followup (days, max_touches, max_per_run), CORE SUB 57 in calendar-day mode.",
           "logic",
           [["List leads", "Ask for bookings", "List bookings", "Ask for enquiries", "List enquiries", "Prepare leads", "Check who is due", "Plan the run"]],
           like="You go down the list and mark who has been quiet for long enough.",
           card=["Due today: {out.summary.due}. They are {out.due_leads.0.name} and {out.due_leads.1.name}.",
                 "Waiting for a later day: {out.summary.waiting}.", "Crossed out: {out.summary.stopped|count}."])
    w.step("NOTE IT AND FOLLOW UP",
           ["First we save the names we crossed out, with the reason.",
            "Then each lead who is due gets one reminder, and nobody waits for the others.",
            "At the end we write the result, and one line goes in the log book."],
           "SAL3 SUB 11 once per due lead. Tables sal_leads and core_run_log (CORE SUB 63, 62).",
           "write",
           [["List who stopped", "Save stops", "Join the stops", "Anyone due?", "Take each lead", "Follow up one lead", N, "Build result", "Write run log", "Return"], [N, N, N, N, "Skip: nobody due", N, N, N, N, N]],
           grid=True,
           like="You tidy up the list, and then write to each marked person.",
           card=["Reminders written: {out.result.sent|count}. The first is for {out.result.sent.0.name}, about {out.result.sent.0.topic}.",
                 "Was it sent? {out.result.sent.0.send_status|say:dry_run=No, this is a test run, so nothing is really sent;sent=Yes;blocked=No, it was blocked;cancelled=No, it was cancelled}.",
                 "Result: {out.result.status}. Leads that were crossed out: {out.result.stopped|count}."])
    return w


def build_sal3(base):
    biz = dict(base["business"], holidays=HOLIDAYS)
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, followup=FOLLOWUP, business=biz)
    sched = {"make": lambda w: schedule(w, "Each working morning", "40 10 * * 1-6",
                                        notes="10:40 Monday to Saturday (time zone of the business, in the workflow settings). Holidays and hours are checked "
                                              "again inside, from settings.business."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    subs = [sub11(base), sub10(base)]
    m1 = main("SAL3_MAIN_01", "SAL3 MAIN 01 Follow-up Run", SYSTEM,
              "Each working morning sends the quiet leads the follow-up step that is due (day 2, 5, 10, closing note on "
              "day 21), after a person approves each one. Stops at once when a lead replies, books or opts out.",
              FOLDER, s, "SAL3_SUB_10", [sched], "sal3-main01-test",
              "Body: {now}. The result lists who got which step, who stopped and who waits.",
              reader={
                  "story": {"job": "Each working morning we send a friendly reminder to leads who went quiet.",
                            "person": ["Start each working morning, before the day gets busy.", "Read the house rules, and stop if the owner said stop.",
                                       "Ask the follow-up desk to see who has gone quiet.", "The desk writes to each person who is due today."],
                            "example": "Three leads of a dental clinic, checked on a Wednesday morning.",
                            "people": "The owner says yes before each reminder goes out."},
                  "case": "sal3_run", "title": "START EACH MORNING", "desk": "Run the follow-up desk",
                  "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Saturday.",
                           "It goes by the clock of the business, not of the server."],
                  "needs": "Schedule Trigger, cron 40 10 * * 1-6. Holidays and hours are checked again inside.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."],
                  "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE FOLLOW-UP DESK", "like": "You ask the person who looks after quiet leads to begin.",
                           "what": ["We start a note that carries the time and all the settings.", "The follow-up desk finds the leads who are due and writes to them.",
                                    "Its result comes back here after the desk has finished."],
                           "card": ["Leads due today: {out.result.due}. Leads that wait: {out.result.waiting}.",
                                    "Reminders written: {out.result.sent|count}, but not sent in a test run."]}})
    return subs + [m1]
