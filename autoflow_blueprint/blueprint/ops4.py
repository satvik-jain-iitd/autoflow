"""
ops4.py - OPS-4 Scheduling and dispatch (TUC sheet v1, wave 3).

Expert method: a dispatcher knows each job's skill, length, place (PIN code), time window and priority, and each
person's skills, shift, leave and home area. They build tomorrow's plan so that skills match, windows hold and travel
stays short, leaving a little room for urgent jobs. Each person gets their day the evening before; customers get their
time window; finished jobs are confirmed.
The workflow proposes the plan; the dispatcher approves it (one approval for the plan and the fixed notices in it), then
the workflow sends the day sheets and the customers' windows. Jobs that do not fit are listed with the reason.
  OPS4 MAIN 01 Evening Plan   each evening: tomorrow's jobs -> OPS4 SUB 10 (plan, approval, day sheets, customer windows)
  OPS4 MAIN 02 Job Done       staff form: done, or not done with the reason -> OPS4 SUB 11
Travel time comes from PIN codes (same PIN, same area, same city, other) in Config. ALT: Google Maps distance (not built).
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger
from sysbase import settings_for, main, TZ_JS, FORM_PAGE

SYSTEM = "OPS-4"
FOLDER = "Blueprint / OPS-4 Scheduling and Dispatch"
TABLES = {"jobs": "ops_jobs", "staff": "ops_staff"}
N = None

DISPATCH = {
    "travel_minutes": {"same_pin": 10, "same_area": 20, "same_city": 35, "other": 60},
    "buffer_minutes": 10, "max_jobs": 6, "urgent_room_minutes": 45, "late_allowed_minutes": 0, "dispatcher": "Meera", "country_code": "91",
    "_doc": "travel_minutes by PIN: same PIN, the same first 4 digits (area), the same first 3 (city), else other. "
            "urgent_room_minutes: kept free in each person's day for urgent jobs. late_allowed_minutes: how far past a "
            "window a job may start (0: never; the job is listed instead). country_code: put before a phone number of 10 digits, for WhatsApp.",
}

TEMPLATES = {
    "ops4_day_sheet": "Hi {name},\n\nYour jobs for {date}:\n\n{lines}\n\n{signature}",
    "ops4_day_sheet_subject": "Your jobs for {date}",
    "ops4_window": "Hi {name},\n\nYour {skill} visit is planned for {date}, between {from} and {to}. Our technician will call before coming.\n\n{signature}",
    "ops4_window_subject": "Your visit on {date}",
}

PLAN_JS = r"""
// Tomorrow's plan. Jobs in order: priority, then the earliest window, then the longest. Each job goes to the person who
// has the skill, is not on leave, and can start inside the window after the travel from their previous place; among
// them the shortest travel, then the lightest day. A person keeps urgent_room_minutes free and takes at most max_jobs.
const hm = (s) => { const m = String(s || '').match(/(\d{1,2}):(\d{2})/); return m ? Number(m[1]) * 60 + Number(m[2]) : null; };
const fmt = (t) => `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`;
const travel = (a, b, T) => { a = String(a || ''); b = String(b || ''); return a && a === b ? T.same_pin : a.slice(0, 4) === b.slice(0, 4) ? T.same_area : a.slice(0, 3) === b.slice(0, 3) ? T.same_city : T.other; };
const planDay = (jobs, staff, date, D) => {
  const T = D.travel_minutes; const buf = Number(D.buffer_minutes || 0);
  const people = staff.map(s => ({ s, skills: String(s.skills || '').split(',').map(x => x.trim().toLowerCase()).filter(Boolean),
    from: hm(s.shift_start), to: hm(s.shift_end), leave: String(s.leave || '').split(',').map(x => x.trim()).includes(date), day: [], booked: 0,
    max: Number(s.max_jobs || D.max_jobs || 6) }));
  const order = jobs.slice().sort((a, b) => Number(a.priority || 3) - Number(b.priority || 3) || ((hm(a.window_start) ?? 1440) - (hm(b.window_start) ?? 1440)) || Number(b.minutes) - Number(a.minutes));
  const assigned = [], unassigned = [];
  for (const j of order) {
    const skill = String(j.skill || '').toLowerCase(); const len = Number(j.minutes || 60); const wsJ = hm(j.window_start), weJ = hm(j.window_end);
    const withSkill = people.filter(p => p.skills.includes(skill));
    if (!withSkill.length) { unassigned.push({ job: j.record_key, reason: `nobody has the skill '${skill}'` }); continue; }
    const here = withSkill.filter(p => !p.leave);
    if (!here.length) { unassigned.push({ job: j.record_key, reason: `everyone with '${skill}' is on leave` }); continue; }
    let best = null, why = 'no free time inside the window';
    for (const p of here) {
      const ws = wsJ ?? p.from, we = weJ ?? p.to; // no window on the job: any time in the person's day is fine
      if (p.day.length >= p.max) { why = 'everyone with the skill already has the most jobs'; continue; }
      if (p.booked + len > (p.to - p.from) - Number(D.urgent_room_minutes || 0)) { why = 'the day is full (urgent room kept)'; continue; }
      // Try each gap in the person's day: after the previous stop (travel + buffer) and before the next one.
      const stops = [{ end: p.from, pin: p.s.home_pin, home: true }].concat(p.day);
      for (let i = 0; i < stops.length; i++) { const prev = stops[i], next = stops[i + 1];
        const tr = travel(prev.pin, j.pin, T); const start = Math.max(prev.end + tr + (prev.home ? 0 : buf), ws);
        const end = start + len; const late = start - (we - len);
        if (late > Number(D.late_allowed_minutes || 0)) continue;
        if (end > p.to) continue;
        if (next && end + buf + travel(j.pin, next.pin, T) > next.start) continue;
        const score = [tr, p.day.length, end];
        if (!best || score[0] < best.score[0] || (score[0] === best.score[0] && (score[1] < best.score[1] || (score[1] === best.score[1] && score[2] < best.score[2])))) best = { p, start, end, travel: tr, score, inside: start + len <= we && start >= ws };
        break; } }
    if (!best) { unassigned.push({ job: j.record_key, reason: why }); continue; }
    const stop = { job: j.record_key, start: best.start, end: best.end, pin: j.pin, travel: best.travel };
    best.p.day.push(stop); best.p.day.sort((a, b) => a.start - b.start); best.p.booked += len;
    assigned.push({ job: j.record_key, to: best.p.s.record_key, name: best.p.s.name, start: fmt(best.start), end: fmt(best.end), travel: best.travel, inside: best.inside });
  }
  return { assigned, unassigned, days: people.filter(p => p.day.length).map(p => ({ staff: p.s.record_key, name: p.s.name, jobs: p.day.map(x => ({ job: x.job, start: fmt(x.start), end: fmt(x.end) })) })) };
};
"""


def sub10(base):
    w = WF("OPS4_SUB_10", "OPS4 SUB 10 Plan the Day", "SUB", SYSTEM,
           "Plans tomorrow: each job to someone with the skill, not on leave, inside the window, with short travel and urgent "
           "room kept; jobs that do not fit are listed with the reason. The dispatcher approves the plan (CORE SUB 55); then "
           "the jobs are saved, each person gets their day sheet and each customer their time window (CORE SUB 54, 56).",
           folder=FOLDER, tables=["ops_jobs", "ops_staff", "core_run_log"])
    start(w)
    code(w, "Choose the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const tz = (ctx.settings.business || {}).timezone;
  ctx.plan_date = String(r.date || '') || localOf(Date.parse(ctx.now) + 864e5, tz).ymd;
  ctx.store_request = { action: 'list', table: 'jobs', where: [{ field: 'date', value: ctx.plan_date }], limit: 10000 }; return { json: ctx }; });
""")
    run_sub(w, "List the jobs", "CORE_SUB_63")
    code(w, "Ask who works", r"""
return $input.all().map((item) => { const ctx = item.json; ctx._jobs = ((ctx.store_result || {}).rows || []).filter(j => ['open', 'planned', '', 'not_placed', 'not_done'].includes(j.status || '')); // the last two: a job that got a new day
  ctx.store_request = { action: 'list', table: 'staff', limit: 1000 }; return { json: ctx }; });
""")
    run_sub(w, "List who works", "CORE_SUB_63")
    code(w, "Make the plan", PLAN_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const staff = (ctx.store_result || {}).rows || []; const D = ctx.settings.dispatch || {};
  ctx._staff = staff; ctx.plan = planDay(ctx._jobs, staff, ctx.plan_date, D);
  const J = Object.fromEntries(ctx._jobs.map(j => [j.record_key, j]));
  ctx.draft = { needs_approval: true, text: `Plan for ${ctx.plan_date}: ${ctx.plan.assigned.length} jobs placed, ${ctx.plan.unassigned.length} not placed.\n\n` +
    ctx.plan.days.map(d => `${d.name}: ` + d.jobs.map(x => `${x.start}-${x.end} ${x.job} (${(J[x.job] || {}).pin})`).join(', ')).join('\n') +
    (ctx.plan.unassigned.length ? '\n\nNot placed:\n' + ctx.plan.unassigned.map(u => `- ${u.job}: ${u.reason}`).join('\n') : '') +
    `\n\nApproving sends each person their day and each customer their window (${ctx.plan.assigned.length} notices, fixed wording).`,
    risk_flags: ['day plan', `Decides: ${D.dispatcher || 'the dispatcher'}`] };
  ctx.outbound = { channel: 'none', to: D.dispatcher || '' };
  delete ctx.store_result; delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Ask the planner", "CORE_SUB_55")
    if_(w, "Did they say yes?", "={{ ($json.approval || {}).decision === 'approved' }}")
    code(w, "List what to save", r"""
// Every job gets its person and time (or the reason it was not placed); then one notice per person and one per customer.
const ctx = Object.assign({}, $input.first().json); const p = ctx.plan; const by = ctx.approval.by || 'dispatcher';
const writes = p.assigned.map(a => ({ action: 'update', table: 'jobs', data: { record_key: a.job, assigned_to: a.to, start_at: `${ctx.plan_date} ${a.start}`, end_at: `${ctx.plan_date} ${a.end}`,
  status: 'scheduled', reason: a.inside ? '' : 'outside the window', planned_by: by } }))
  .concat(p.unassigned.map(u => ({ action: 'update', table: 'jobs', data: { record_key: u.job, assigned_to: '', status: 'not_placed', reason: u.reason, planned_by: by } })));
const doWrite = !ctx.settings.dry_run || ctx.test_mode === true;
const list = doWrite && writes.length ? writes : [{ action: 'find', table: 'jobs', where: [{ field: 'record_key', value: '__none__' }] }];
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the plan", "CORE_SUB_63", each=True)
    code(w, "Take each person", r"""
const ctx = Object.assign({}, $('List what to save').first().json); const p = ctx.plan; const J = Object.fromEntries(ctx._jobs.map(j => [j.record_key, j]));
const S = Object.fromEntries(ctx._staff.map(s => [s.record_key, s]));
// WhatsApp needs the full number with the country code. A number of 10 digits gets settings.dispatch.country_code.
const wa = (x) => { const d = String(x || '').replace(/\D/g, '').replace(/^0+/, ''); return d.length === 10 ? String((ctx.settings.dispatch || {}).country_code || '91') + d : d; };
const out = p.days.map(d => ({ to: S[d.staff].email || wa(S[d.staff].phone), channel: S[d.staff].email ? 'email' : 'whatsapp', name: d.name, template_key: 'ops4_day_sheet',
  fields: { date: ctx.plan_date, lines: d.jobs.map(x => { const j = J[x.job] || {}; return `${x.start}-${x.end}  ${j.customer_name || ''}, ${j.address || j.pin || ''} (${j.skill}, ${j.minutes} min)`; }).join('\n') } }))
  .concat(p.assigned.map(a => { const j = J[a.job] || {}; const win = j.window_start && j.window_end ? [j.window_start, j.window_end] : [a.start, a.end];
    return { to: j.customer_email || wa(j.customer_phone), channel: j.customer_email ? 'email' : 'whatsapp', name: j.customer_name || '', template_key: 'ops4_window',
      fields: { skill: String(j.skill || '').replace(/_/g, ' '), date: ctx.plan_date, from: win[0], to: win[1] } }; }));
ctx.notice_count = out.length;
return out.map((n) => ({ json: Object.assign({}, ctx, { _notice: n, draft_request: { template_key: n.template_key, to_name: n.name, fields: n.fields } }) }));
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the message", r"""
// The dispatcher's approval of the plan covers these fixed-wording notices (listed in the approval card).
return $input.all().map((item) => { const ctx = item.json; const n = ctx._notice;
  ctx.outbound = { channel: n.channel, to: n.to, subject: ctx.draft.subject, text: ctx.draft.text }; return { json: ctx }; });
""")
    run_sub(w, "Send the message", "CORE_SUB_56")
    code(w, "Build result", r"""
const outs = $input.all().map(x => x.json); const ctx = Object.assign({}, outs[0] || $('List what to save').first().json);
ctx.result = { status: 'planned', date: ctx.plan_date, assigned: ctx.plan.assigned, unassigned: ctx.plan.unassigned, days: ctx.plan.days,
  notices: outs.map(o => (o.sent || {}).status || '').filter(Boolean).length };
ctx.path = `plan:${ctx.plan.assigned.length}:${ctx.plan.unassigned.length}`; ctx.record_id = ctx.plan_date;
// A worker or a customer whose message did not go out knows nothing about the visit. The planner calls them.
const lost = outs.filter(o => o._notice && !['sent', 'dry_run'].includes((o.sent || {}).status || ''));
ctx.alert = lost.length ? { kind: 'info', title: `Plan for ${ctx.plan_date}: ${lost.length} message(s) did not go out`, text: 'Please call them:\n' + lost.map(o => { const n = o._notice; const f = n.fields || {};
  return `- ${n.name || 'no name'} (${n.to || 'no email and no phone'}): ` + (n.template_key === 'ops4_day_sheet' ? 'the jobs of the day' : `visit between ${f.from} and ${f.to}`); }).join('\n') } : { skip: true };
delete ctx._jobs; delete ctx._staff; delete ctx._notice; delete ctx.draft; delete ctx.outbound; delete ctx.sent; delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the planner", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    code(w, "Note the answer", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'not_approved', date: ctx.plan_date, decision: (ctx.approval || {}).decision || '', assigned: ctx.plan.assigned, unassigned: ctx.plan.unassigned };
  // After a no, the planner makes another plan. With no answer at all, somebody must hear that the day has no plan.
  ctx.alert = ctx.result.decision === 'rejected' ? { skip: true } : { kind: 'info', urgent: true, title: `No plan yet for ${ctx.plan_date}`, text: `Nobody said yes or no to the plan, so no worker and no customer got a message. ${ctx.plan.assigned.length + ctx.plan.unassigned.length} jobs wait. Please look at that day now.` };
  delete ctx._jobs; delete ctx._staff; return { json: ctx }; });
""")
    run_sub(w, "Tell the planner (no)", "CORE_SUB_61")
    code(w, "Return (no)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending when the plan is not approved. Nothing saved or sent.")
    w.chain("Start", "Choose the day", "List the jobs", "Ask who works", "List who works", "Make the plan", "Ask the planner", "Did they say yes?")
    w.link("Did they say yes?", "List what to save", 0)
    w.link("Did they say yes?", "Note the answer", 1)
    w.chain("Note the answer", "Tell the planner (no)", "Return (no)")
    w.chain("List what to save", "Save the plan", "Take each person", "Write the message", "Prepare the message", "Send the message", "Build result", "Tell the planner", "Write run log", "Return")
    w.here = {"from": "The evening run asks us to plan the next day.", "job": "We decide who goes where tomorrow, and tell them all.",
              "person": ["Look at the jobs of tomorrow, and who is at work.", "Give each job to a person who can do it and is close by.", "Show the plan to the planner, then send it out."],
              "back": "The result goes back: who does what, and which jobs have no place.", "example": "Four jobs are waiting for Monday, and one of them nobody can do.",
              "people": "The planner says yes before anything goes out, and looks after jobs with no place."}
    w.example = {"case": "ops4_plan", "call": 0}
    N = None
    w.step("MAKE THE PLAN",
           ["We take the open jobs of that day, also the ones that got a new day.", "The most important jobs come first.", "The person must know the work, and must not be on leave.", "They must get there in the time we told the customer.", "We pick the person with the shortest way.", "Each person keeps a little time free, for urgent jobs."],
           "Tables ops_jobs, ops_staff. settings.dispatch: travel_minutes (by PIN), buffer_minutes, urgent_room_minutes, max_jobs.", "logic",
           [["Start", "Choose the day", "List the jobs", "Ask who works", "List who works", "Make the plan"]],
           like="You lay the job cards on the table, next to the names.", comes_in=["The evening run, on {in.now|when}."],
           card=["The plan is for {out.plan_date|day}. Jobs with a person: {out.plan.assigned|count}. With no person: {out.plan.unassigned|count}.",
                 "The first job goes to {out.plan.assigned.0.name}, from {out.plan.assigned.0.start} to {out.plan.assigned.0.end}.", "Why one has no person: \"{out.plan.unassigned.0.reason}\""])
    w.step("GET A YES", ["The planner sees the plan, and the jobs that have no place.", "One yes is enough for the plan and all its messages.", "After a no, nothing is saved, and nobody gets a message.", "With no answer, the planner hears that the day has no plan."],
           "settings.dispatch.dispatcher. CORE SUB 55 (approval), CORE SUB 61 (alert).", "logic", [["Ask the planner", "Did they say yes?", N, N, N], [N, N, "Note the answer", "Tell the planner (no)", "Return (no)"]], grid=True,
           like="You show the table to the person who plans the day.", card=["The planner's answer: {out.approval.decision}."])
    w.step("SAVE IT, TELL THEM ALL", ["Each job gets its person and its time.", "Each worker gets a list of jobs for the day.", "Each customer hears between which hours we come.", "If a message cannot go out, the planner gets the names to call."],
           "Table ops_jobs. settings.templates.ops4_day_sheet, ops4_window (CORE SUB 54). CORE SUB 56, CORE SUB 62.", "write",
           [["List what to save", "Save the plan", "Take each person", "Write the message", "Prepare the message", "Send the message", "Build result", "Tell the planner", "Write run log", "Return"]],
           like="You give each worker a list, and call the customers.", card=["Messages written: {out.result.notices}.", "One of them says: \"{would_send.0.text|line:3}\""])
    return w


def sub11(base):
    w = WF("OPS4_SUB_11", "OPS4 SUB 11 Job Done", "SUB", SYSTEM,
           "A staff member marks a job done, or not done with the reason (the dispatcher is told).", folder=FOLDER, tables=["ops_jobs"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const done = !/^n/i.test(String(r.done ?? r.Done ?? 'yes'));
  ctx.done = { job: String(r.job || r.Job || '').trim(), done, note: String(r.note || r.Note || '').trim() };
  ctx.store_request = { action: 'find', table: 'jobs', where: [{ field: 'record_key', value: ctx.done.job || '__none__' }] }; return { json: ctx }; });
""")
    run_sub(w, "Find the job", "CORE_SUB_63")
    code(w, "Write the change", r"""
// A job number that is not in the list saves nothing. The worker reads that on the page, and the planner hears about it.
return $input.all().map((item) => { const ctx = item.json; const { job, done, note } = ctx.done; const J = ((ctx.store_result || {}).rows || [])[0]; const status = done ? 'done' : 'not_done';
  ctx.store_request = J ? { action: 'update', table: 'jobs', data: { record_key: job, status, reason: note, done_at: ctx.now } } : { action: 'find', table: 'jobs', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.alert = !J ? { kind: 'info', title: `No job with the number "${job}"`, text: `Someone reported it as ${done ? 'done' : 'not done'}${note ? ': ' + note : ''}. It is not in the list, so nothing was saved. Please find out which job they mean.` }
    : done ? { skip: true } : { kind: 'info', title: `Job ${job} not done`, text: note || 'no reason given' };
  ctx.page = J ? { title: 'Saved', text: `Job ${job} is marked as ${done ? 'done' : 'not done, and the planner knows'}.` } : { title: 'Nothing was saved', text: `There is no job with the number "${job}". Please check the number and send the form again.` };
  ctx.result = { status: J ? status : 'no such job', job }; delete ctx.store_result; return { json: ctx }; });
""")
    run_sub(w, "Save the change", "CORE_SUB_63")
    run_sub(w, "Tell the planner", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the form", "Find the job", "Write the change", "Save the change", "Tell the planner", "Return")
    w.here = {"from": "A worker fills in a short form after a job.", "job": "We mark the job as done, or as not done.", "person": ["Find the job, and write down how it went."], "back": "The result goes back: done, not done, or no such job.",
              "example": "Nobody was at home, so the job could not be done.", "people": "The planner looks after each job that was not done."}
    w.example = {"case": "ops4_not_done", "call": 0}
    w.step("WRITE DOWN HOW IT WENT", ["Done: we save the time.", "Not done: we save the reason, and the planner gets a message.", "The planner can then find a new day.", "A wrong job number: nothing is saved, and the planner hears about it."], "Table ops_jobs: status, reason, done_at. CORE SUB 61 (alert).", "write",
           [["Start", "Read the form", "Find the job", "Write the change", "Save the change", "Tell the planner", "Return"]], like="You write on the job card how it went.", comes_in=["A form about job {in.raw.Job}. Done? {in.raw.Done}."],
           card=["Saved on the job: {rows_updated.0.changed.status|words}.", "The planner reads: \"{would_send.0.text|line:2}\""])
    return w


def build_ops4(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, dispatch=DISPATCH)
    s["business"] = dict(base["business"], name="CoolFix Home Services", industry="Home services", city="Pune", signature="Team CoolFix")
    evening = {"make": lambda w: schedule(w, "Each evening", "10 18 * * *", notes="18:10 every day (time zone of the business, in the workflow settings): plans tomorrow."),
               "channel": "schedule", "what": "Each evening: tomorrow's plan", "needs": "Nothing"}
    done = {"make": lambda w: form_trigger(w, "Job done form", "ops4-done", "Job done", "Mark a job done, or say why it could not be done.",
                                           [{"fieldLabel": "Job", "requiredField": True}, {"fieldLabel": "Done", "placeholder": "yes or no", "requiredField": True}, {"fieldLabel": "Note"}]),
            "channel": "form", "what": "Staff mark a job", "needs": "Nothing"}
    subs = [sub10(base), sub11(base)]
    m1 = main("OPS4_MAIN_01", "OPS4 MAIN 01 Evening Plan", SYSTEM,
              "Each evening plans tomorrow's jobs (skill, leave, window, travel, urgent room), shows the dispatcher the plan and "
              "the jobs not placed, and after approval sends day sheets and customer windows.", FOLDER, s, "OPS4_SUB_10", [evening],
              "ops4-main01-test", "Body: {date, now}.",
              reader={
                  "story": {"job": "Each evening we plan who goes where the next day.", "person": ["Start each evening, at the same time.", "Ask the planning desk to make the plan for tomorrow."],
                            "example": "Four jobs are waiting for Monday, and one of them nobody can do.", "people": "The planner says yes before anything goes out, and looks after jobs with no place."},
                  "case": "ops4_plan", "title": "START EACH EVENING", "desk": "Run the planning desk", "like": "You sit down in the evening and think about tomorrow.",
                  "what": ["A clock starts this workflow each evening.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 10 18 * * *.", "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE PLANNING DESK", "like": "You ask someone to lay out the job cards.",
                           "what": ["We start a note with the time and all the settings.", "The desk makes the plan, and sends it after a yes.", "Its result comes back here at the end."], "card": ["Jobs with a person: {out.result.assigned|count}. With no person: {out.result.unassigned|count}.", "Messages written: {out.result.notices}."]}})
    m2 = main("OPS4_MAIN_02", "OPS4 MAIN 02 Job Done", SYSTEM, "Staff mark a job done, or not done with the reason.", FOLDER, s, "OPS4_SUB_11",
              [done], "ops4-main02-test", "Body: {job, done, note, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "After each job, the worker tells us how it went.", "person": ["Take the short form from the worker.", "Ask the planning desk to write it on the job."],
                            "example": "Nobody was at home, so the job could not be done.", "people": "The planner looks after each job that was not done."},
                  "case": "ops4_not_done", "title": "TAKE THE FORM", "desk": "Run the planning desk", "like": "You take a call from the worker.",
                  "what": ["The worker opens a form on the phone.", "It asks for the job, yes or no, and a note."], "needs": "Form Trigger, path ops4-done.", "comes_in": ["A form about job {in.Job}."], "card": ["The form goes on as it came: \"{out.Note}\""],
                  "hand": {"title": "HAND OVER TO THE PLANNING DESK", "like": "You ask someone to write it on the job card.",
                           "what": ["We start a note with the form and all the settings.", "The desk writes it on the job.", "The worker sees a page: saved, or no such job.", "Its result comes back here at the end."], "card": ["Job {out.result.job} is {out.result.status|words}."]}})
    return subs + [m1, m2]
