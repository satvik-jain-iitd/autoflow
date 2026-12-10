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
from sysbase import settings_for, main, TZ_JS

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
    code(w, "Follow-up to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.lead.email, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Approve follow-up", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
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
    code(w, "Note for the owner", r"""
return $input.all().map((item) => { const ctx = item.json; const L = ctx.lead;
  ctx.alert = { kind: 'info', title: 'Lead closed', text: `${L.name || L.email}: no reply after ${ctx.result.step} follow-ups about ${L._topic}. Closed.` };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Closed: Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back, so the caller does not carry every lead's settings.")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));",
         notes="Ending. Only ctx.result goes back.")
    w.chain("Start", "Write follow-up", "Write the message", "Follow-up to send", "Approve follow-up", "Approved?",
            "Send follow-up", "Save the step", "Save lead", "Closed now?")
    w.link("Closed now?", "Note for the owner", 0)
    w.link("Closed now?", "Return", 1)
    w.chain("Note for the owner", "Tell the owner", "Closed: Return")
    w.step("WRITE", "The owner's template for this step (CORE SUB 54), with the lead's own service or request. "
           "Facts come from the record.", "settings.templates.sal3_*", "logic",
           [["Start", "Write follow-up", "Write the message", "Follow-up to send"]])
    w.step("APPROVE AND SEND", "A person approves (CORE SUB 55), then CORE SUB 56 sends.", "settings.approval, settings.send",
           "write", [["Approve follow-up", "Approved?", "Send follow-up"]])
    w.step("SAVE THE STEP", "Sent: step and dates saved. Said no: paused. No answer: nothing changes, due again next run.",
           "Table sal_leads (CORE SUB 63)", "write", [["Save the step", "Save lead", "Closed now?"]])
    w.step("FINISH", "After the closing note the owner gets one line. Returns ctx.result.", "settings.alert", "logic",
           [["Note for the owner", "Tell the owner", "Closed: Return"], [None, None, "Return"]], grid=True)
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
const latestEnq = {}; for (const e of enquiries) { const k = e.person_key; if (!k) continue; if (!latestEnq[k] || String(e.received_at) > String(latestEnq[k].received_at)) latestEnq[k] = e; }
const items = [], skipped = { not_open: 0, no_email: 0 };
for (const L of leads) {
  if (!open.has(L.status || 'new')) { skipped.not_open++; continue; }
  if (!L.email) { skipped.no_email++; continue; }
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
ctx.sent_list = []; try { ctx.sent_list = $('Follow up one lead').all().map(x => x.json.result).filter(Boolean); } catch (e) { ctx.sent_list = []; }
const writes = !ctx.settings.dry_run || ctx.test_mode === true;  // a dry run outside test mode writes nothing
const list = writes && ctx.stop_updates.length ? ctx.stop_updates : [""" + NOOP_FIND + r"""];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
"""

RESULT_JS = r"""
const ctx = Object.assign({}, $('Stop updates').first().json);
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent: ctx.sent_list });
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
    run_sub(w, "Who is due?", "CORE_SUB_57")
    code(w, "Plan the run", PLAN_JS)
    if_(w, "Anyone due?", "={{ ($json.due_leads || []).length > 0 }}")
    code(w, "One item per lead", SPREAD_JS)
    run_sub(w, "Follow up one lead", "SAL3_SUB_11", each=True)
    noop(w, "Nobody due", notes="Lane node: a day with nobody due goes straight to saving the stops.")
    code(w, "Not now: Build result", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'followup:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Not now: Write run log", "CORE_SUB_62")
    code(w, "Not now: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending outside working time: nothing was read or sent.")
    code(w, "Stop updates", STOPS_JS)
    run_sub(w, "Save stops", "CORE_SUB_63", each=True)
    code(w, "Build result", RESULT_JS)
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));",
         notes="Ending. ctx.result: today, due, sent, stopped, held, waiting.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List leads", 0)
    w.link("Working time?", "Not now: Build result", 1)
    w.chain("Not now: Build result", "Not now: Write run log", "Not now: Return")
    w.chain("List leads", "Ask for bookings", "List bookings", "Ask for enquiries", "List enquiries", "Prepare leads",
            "Who is due?", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "One item per lead", 0)
    w.link("Anyone due?", "Nobody due", 1)
    w.chain("One item per lead", "Follow up one lead", "Stop updates")
    w.link("Nobody due", "Stop updates")
    w.chain("Stop updates", "Save stops", "Build result", "Write run log", "Return")
    N = None
    w.step("CHECK THE DAY", "Only on a working day, in business hours, not on a holiday. Otherwise nothing is read or sent: "
           "the bottom row ends the run.",
           "settings.business (hours, timezone, holidays)", "logic",
           [["Start", "Check the day", "Working time?", N, N, N],
            [N, N, N, "Not now: Build result", "Not now: Write run log", "Not now: Return"]], grid=True)
    w.step("READ RECORDS", "Leads, booked meetings and enquiries (for the lead's own service).",
           "Tables sal_leads, sal_bookings, sal1_enquiries (CORE SUB 63)", "logic",
           [["List leads", "Ask for bookings", "List bookings", "Ask for enquiries", "List enquiries"]])
    w.step("WHO IS DUE", "Open leads only. CORE SUB 57 in calendar-day mode: due today, stopped (replied, booked, opted out), "
           "closed, held by the daily cap, or waiting.", "settings.followup", "logic",
           [["Prepare leads", "Who is due?", "Plan the run", "Anyone due?"]])
    w.step("FOLLOW UP", "SAL3 SUB 11 once per due lead, one after another.", "SAL3 SUB 11", "write",
           [["One item per lead", "Follow up one lead"], [N, "Nobody due"]], grid=True)
    w.step("SAVE STOPS AND FINISH", "Saves who stopped and why, then the result and a run-log row.",
           "Tables sal_leads, core_run_log", "write",
           [["Stop updates", "Save stops", "Build result", "Write run log", "Return"]])
    return w


def build_sal3(base):
    biz = dict(base["business"], holidays=HOLIDAYS)
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, followup=FOLLOWUP, business=biz)
    sched = {"make": lambda w: schedule(w, "Each working morning", "40 10 * * 1-6",
                                        notes="10:40 Monday to Saturday (instance time zone). Holidays and hours are checked "
                                              "again inside, from settings.business."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    subs = [sub11(base), sub10(base)]
    m1 = main("SAL3_MAIN_01", "SAL3 MAIN 01 Follow-up Run", SYSTEM,
              "Each working morning sends the quiet leads the follow-up step that is due (day 2, 5, 10, closing note on "
              "day 21), after a person approves each one. Stops at once when a lead replies, books or opts out.",
              FOLDER, s, "SAL3_SUB_10", [sched], "sal3-main01-test",
              "Body: {now}. The result lists who got which step, who stopped and who waits.")
    return subs + [m1]
