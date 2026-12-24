"""
ops2.py - OPS-2 Customer onboarding (TUC sheet v1, wave 1).

Expert method: a good onboarding coordinator welcomes the customer within a day of signing, sends one pack (what happens
next, who is who, the timeline) and one form that collects every input and file the work needs. They check it is
complete, book the kickoff, open the project from a template of tasks with an owner each, and remind until everything is
in. Work starts only when the "ready to start" list is complete: the customer's inputs AND the owner's checks (contract
signed, advance paid). Financial documents belong to FIN-3.
  OPS2 MAIN 01 New Customer   owner form, or a commitment from another system (SAL-4, a won deal, a first payment) -> SUB 10
  OPS2 MAIN 02 Intake         one intake form per service (with a hidden token) -> SUB 11
  OPS2 MAIN 03 Owner Check    owner form: contract signed, advance paid -> SUB 12
  OPS2 MAIN 04 Reminder Run   each working morning -> SUB 13
  OPS2 SUB 10 Start Onboarding  saves the onboarding row, makes the intake link (CORE 66), welcome pack (CORE 54/55/56)
  OPS2 SUB 11 Receive Intake    saves fields and files (CORE 66), CORE 60 says what is missing; when the customer's part is
                                complete -> SUB 15; then the ready check
  OPS2 SUB 12 Owner Check       saves the owner's tick; then the ready check
  OPS2 SUB 13 Remind Missing    CORE 57 (calendar days from the welcome) -> SUB 14 once per due customer
  OPS2 SUB 14 Send One Reminder lists only the missing items
  OPS2 SUB 15 Open Project      the project and its template tasks (each with an owner), kickoff times (SAL2 SUB 10), owner told
Tables: ops_onboarding, ops_projects, ops_tasks.
"""
import copy

from lib import WF, code, if_, noop, run_sub, start, schedule, token, form_trigger, webhook
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS, look_again, apply_answer_js

SYSTEM = "OPS-2"
FOLDER = "Blueprint / OPS-2 Customer Onboarding"
TABLES = {"onboarding": "ops_onboarding", "projects": "ops_projects", "tasks": "ops_tasks", "bookings": "sal_bookings"}

# The demo business is a marketing agency. Every intake item: key, label, kind (text or file), required.
SERVICES = {
    "Website build": {
        "intake": [{"key": "business_description", "label": "What your business does", "kind": "text", "required": True},
                   {"key": "domain_name", "label": "Domain name", "kind": "text", "required": True},
                   {"key": "pages_wanted", "label": "Pages you want", "kind": "text", "required": True},
                   {"key": "logo", "label": "Logo", "kind": "file", "required": True},
                   {"key": "photos", "label": "Photos", "kind": "file", "required": False}],
        "timeline": ["Kickoff call in the first week", "Site map and design draft in week 2", "Build in weeks 3 and 4", "Launch in week 5"],
        "tasks": [{"title": "Kickoff call", "role": "Account manager", "days": 0}, {"title": "Site map", "role": "Designer", "days": 3},
                  {"title": "Design draft", "role": "Designer", "days": 10}, {"title": "Build the site", "role": "Developer", "days": 21},
                  {"title": "Customer review", "role": "Account manager", "days": 25}, {"title": "Launch", "role": "Developer", "days": 30}]},
    "Paid ads": {
        "intake": [{"key": "monthly_budget", "label": "Monthly ad budget", "kind": "text", "required": True},
                   {"key": "target_locations", "label": "Where your customers are", "kind": "text", "required": True},
                   {"key": "ad_account_access", "label": "Ad account id (we will send an access request)", "kind": "text", "required": True},
                   {"key": "logo", "label": "Logo", "kind": "file", "required": True}],
        "timeline": ["Kickoff call in the first week", "Account audit and plan in week 1", "First ads live in week 2", "First report after 30 days"],
        "tasks": [{"title": "Kickoff call", "role": "Account manager", "days": 0}, {"title": "Account audit", "role": "Ads specialist", "days": 3},
                  {"title": "Campaign plan", "role": "Ads specialist", "days": 5}, {"title": "Ads live", "role": "Ads specialist", "days": 10},
                  {"title": "First report", "role": "Account manager", "days": 30}]},
    "Social media management": {
        "intake": [{"key": "brand_voice", "label": "How you want to sound", "kind": "text", "required": True},
                   {"key": "posting_days", "label": "Days you want posts", "kind": "text", "required": True},
                   {"key": "logo", "label": "Logo", "kind": "file", "required": True},
                   {"key": "sample_posts", "label": "Posts you like", "kind": "file", "required": False}],
        "timeline": ["Kickoff call in the first week", "Content plan in week 2", "First posts in week 3"],
        "tasks": [{"title": "Kickoff call", "role": "Account manager", "days": 0}, {"title": "Content plan", "role": "Content writer", "days": 7},
                  {"title": "First posts", "role": "Designer", "days": 14}, {"title": "Monthly review", "role": "Account manager", "days": 30}]},
}

ONBOARDING = {
    "services": SERVICES,
    "owner_checks": [{"key": "contract_signed", "label": "Contract signed"}, {"key": "advance_paid", "label": "Advance paid"}],
    "team": {"Account manager": "Riya Sen", "Designer": "Kabir Das", "Developer": "Arjun Rao", "Ads specialist": "Meera Iyer",
             "Content writer": "Tara Gill"},
    "reminder_days": [2, 4, 7, 10], "auto_send": False,
    "form_paths": {"Website build": "ops2-intake-website", "Paid ads": "ops2-intake-ads", "Social media management": "ops2-intake-social"},
    "_doc": "services: what each service needs from the customer (intake), the timeline in the welcome pack and the task "
            "template of its project (role -> team). The intake forms are made from the same list at build time: change a "
            "service here AND in blueprint/ops2.py, then build again. owner_checks: ticked by the owner; work starts only "
            "when these and every required intake item are in.",
}

TEMPLATES = {
    "ops2_welcome": "Hi {name},\n\nWelcome to {business}! We are glad to start your {service} with you.\n\nWhat happens next:\n{next_steps}\n\n"
                    "Who is who:\n{team_lines}\n\nPlease fill in this one form with everything we need (you can come back to it): "
                    "{intake_link}\n\nOnce it is complete we will send you times for the kickoff call.\n\n{signature}",
    "ops2_welcome_subject": "Welcome to {business}: next steps for your {service}",
    "ops2_reminder": "Hi {name},\n\nTo start your {service}, we still need:\n\n{missing_items}\n\nYou can add them here: {intake_link}\n\n{signature}",
    "ops2_reminder_subject": "A few things we still need for your {service}",
    # The kickoff offer reuses SAL2 SUB 10 with these words.
    "sal2_offer": "Hi {name},\n\nThank you, we have everything we need. Please pick a time for your kickoff call:\n\n{slot_lines}\n\n"
                  "Open the link of the time you want and press the button, and it is yours. The first person to pick a time gets it. The links work for {hold_hours} hours.\n\n{signature}",
    "sal2_offer_subject": "Pick a time for your kickoff call",
    "sal2_confirm": "Hi {name},\n\nYour kickoff call is booked for {when} ({timezone}).\nPlace: {place}\n\n{signature}",
    "sal2_confirm_subject": "Kickoff call booked: {when}",
}

BOOKING = {"default_duration_min": 45, "durations": {"Kickoff call": 45}, "buffer_min": 15, "max_per_day": 4, "days_ahead": 7,
           "min_notice_hours": 24, "slots_to_offer": 3, "hold_hours": 48, "place": "Video call (the link comes in the invite)",
           "pick_path": "sal2-pick"}

NOOP = lambda t: "{ action: 'find', table: '" + t + "', where: [{ field: 'record_key', value: '__none__' }] }"

STATUS_JS = r"""
// Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check.
// ready = both parts complete. project_open = customer part complete, owner part not yet.
const statusOf = (row, cfg) => {
  const svc = ((cfg || {}).services || {})[row.service] || { intake: [] };
  let got = {}; try { got = JSON.parse(row.received || '{}') || {}; } catch (e) { got = {}; }
  const ticks = String(row.owner_checks || '').split(',').map(x => x.trim()).filter(Boolean);
  const missing = svc.intake.filter(x => x.required && !(got[x.key] && String(got[x.key]).trim())).map(x => ({ key: x.key, label: x.label }));
  const owner_missing = ((cfg || {}).owner_checks || []).filter(c => !ticks.includes(c.key)).map(c => ({ key: c.key, label: c.label }));
  const customer_done = missing.length === 0;
  return { missing, owner_missing, customer_done, ready: customer_done && owner_missing.length === 0 };
};
"""


def _send_block(w, prefix, from_node, to_expr, again=None):
    run_sub(w, f"{prefix}Write the message", "CORE_SUB_54")
    code(w, f"{prefix}Prepare the message", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(((ctx.settings.onboarding || {}).auto_send) === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, f"{prefix}Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, f"{prefix}Ask the approver", "CORE_SUB_55")
    code(w, f"{prefix}Apply the answer", apply_answer_js(again[0]) if again else r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, f"{prefix}Skip: no yes needed", notes="Lane node: the owner switched these messages to send without approval.")
    noop(w, f"{prefix}Skip: go to send", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, f"{prefix}Send the message", "CORE_SUB_56")
    w.chain(from_node, f"{prefix}Write the message", f"{prefix}Prepare the message", f"{prefix}Ask a person?")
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
# OPS2 SUB 10 Start Onboarding
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("OPS2_SUB_10", "OPS2 SUB 10 Start Onboarding", "SUB", SYSTEM,
           "Starts a new customer's onboarding: saves the onboarding row, makes the intake link (CORE SUB 66) and sends the "
           "welcome pack (what happens next, who is who, the one form) after approval.",
           folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    token(w, "Make private code")
    code(w, "Read the customer", r"""
// raw = { name, email, service, owner, customer_key, source } from the owner form or another system (a won deal, a payment).
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const O = ctx.settings.onboarding || {};
  const c = { name: String(r.name || r.Name || '').trim(), email: String(r.email || r.Email || '').trim().toLowerCase(),
    service: String(r.service || r.Service || '').trim(), owner: String(r.owner || r.Owner || '').trim(), source: String(r.source || ctx.channel || '').trim() };
  c.customer_key = String(r.customer_key || '').trim() || ('CU-' + (c.email || 'unknown'));
  const svc = (O.services || {})[c.service];
  ctx.customer = c; ctx.record_id = 'OB-' + c.customer_key;
  ctx.bad = !c.email ? 'no email' : !svc ? 'unknown service: ' + c.service : '';
  ctx.intake_request = { action: 'make_link', form_path: ((O.form_paths || {})[c.service]) || 'ops2-intake', token: ctx.token };
  ctx.store_request = { action: 'find', table: 'onboarding', where: [{ field: 'customer_key', value: c.customer_key }] };
  return { json: ctx }; });
""")
    run_sub(w, "Look for them", "CORE_SUB_63")
    code(w, "Pick the right file", r"""
// One file for each service. The same service is not started twice, but a second service gets its own file, and a welcome
// that never went out (nobody said yes in time) is started again with the same private link.
return $input.all().map((item) => { const ctx = item.json; const rows = (ctx.store_result || {}).rows || []; const same = rows.find(r => r.service === ctx.customer.service);
  ctx.old_file = same || null; ctx.again = !!same && same.status === 'not_sent';
  if (same) { ctx.record_id = same.record_key; if (ctx.again && same.token) { ctx.token = same.token; ctx.intake_request.token = same.token; } }
  else if (rows.length) ctx.record_id += '-' + ctx.customer.service.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 30);
  ctx.can_start = !ctx.bad && (!same || ctx.again);
  return { json: ctx }; });
""")
    if_(w, "Can we start?", "={{ $json.can_start === true }}")
    run_sub(w, "Make the form link", "CORE_SUB_66")
    code(w, "Open their file", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx.customer;
  ctx.onboarding = { record_key: ctx.record_id, customer_key: c.customer_key, name: c.name, email: c.email, service: c.service, owner: c.owner,
    status: 'welcome_sent', missing: '', received: '{}', owner_checks: '', token: ctx.token, intake_link: ctx.intake.link, welcome_sent_at: '',
    reminder_count: '0', started_at: ctx.now, source: c.source, updated_at: ctx.now };
  ctx.store_request = { action: ctx.again ? 'update' : 'insert', table: 'onboarding', data: ctx.onboarding };
  return { json: ctx }; });
""")
    run_sub(w, "Save their file", "CORE_SUB_63")
    code(w, "Collect the facts", r"""
return $input.all().map((item) => { const ctx = item.json; const O = ctx.settings.onboarding || {}; const c = ctx.customer; const svc = O.services[c.service];
  const roles = Array.from(new Set(svc.tasks.map(t => t.role)));
  ctx.draft_request = { template_key: 'ops2_welcome', to_name: c.name, fields: { service: c.service,
    next_steps: svc.timeline.map((x, i) => `${i + 1}. ${x}`).join('\n'),
    team_lines: roles.map(r => `- ${r}: ${(O.team || {})[r] || 'to be named'}`).join('\n'), intake_link: ctx.intake.link } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "Collect the facts", "ctx.customer.email")
    code(w, "Note the time", r"""
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = { action: 'update', table: 'onboarding', data: { record_key: ctx.record_id, welcome_sent_at: ok ? ctx.now : '', status: ok ? 'waiting_intake' : 'not_sent', updated_at: ctx.now } };
  ctx.result = { status: ok ? 'welcome_sent' : 'not sent', onboarding_key: ctx.record_id, service: ctx.customer.service, token: ctx.test_mode ? ctx.token : undefined,
    send_status: st, text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save the time", "CORE_SUB_63")
    code(w, "Write to the owner", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: ctx.bad ? 'not started: ' + ctx.bad : 'already onboarding', onboarding_key: ctx.record_id };
  ctx.alert = ctx.bad ? { kind: 'info', title: 'Onboarding not started', text: `${ctx.customer.name || ctx.customer.email || 'A customer'}: ${ctx.bad}.` } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    for end in ("", " (stop)"):
        code(w, f"Build result{end}", "return $input.all().map((item) => { const ctx = item.json; ctx.path = 'start:' + ctx.result.status; "
             "delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });")
        run_sub(w, f"Write run log{end}", "CORE_SUB_62")
        code(w, f"Return{end}", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make private code", "Read the customer", "Look for them", "Pick the right file", "Can we start?")
    w.link("Can we start?", "Make the form link", 0)
    w.link("Can we start?", "Write to the owner", 1)
    w.chain("Write to the owner", "Tell the owner", "Build result (stop)", "Write run log (stop)", "Return (stop)")
    w.chain("Make the form link", "Open their file", "Save their file", "Collect the facts")
    w.chain(last, "Note the time", "Save the time", "Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "A new customer says yes, and we start.", "job": "We welcome a new customer, and ask for all we need in one form.",
              "person": ["Look if we know this customer already.", "Open a file for them.", "Send a warm letter with the next steps and one form."], "back": "The result goes back: the welcome went out, or why not.",
              "example": "Arjun Nair wants a new website.", "people": "A person approves the letter, unless the owner switched that off."}
    w.example = {"case": "ops2_start", "call": 0}
    N = None
    w.step("CHECK THE CUSTOMER", ["We need an email, and a service that we offer.", "If we have a file for this service, we do not start again.", "A second service gets a file of its own.", "If the first letter never went out, we start again.", "If something is missing, the bottom row tells the owner."],
           "settings.onboarding.services. Table ops_onboarding (CORE SUB 63).", "logic",
           [["Start", "Make private code", "Read the customer", "Look for them", "Pick the right file", "Can we start?", N, N, N, N, N], [N, N, N, N, N, N, "Write to the owner", "Tell the owner", "Build result (stop)", "Write run log (stop)", "Return (stop)"]], grid=True,
           like="You look in the drawer for a file with this name.", comes_in=["A new customer: {in.raw.Name}, for {in.raw.Service}."], card=["The customer is {out.customer.name}. The service: {out.customer.service}.", "Problems: {out.bad|say:=none;*=yes}."])
    w.step("OPEN A FILE FOR THEM", ["The file keeps all we get from this customer.", "Their form has a private link, made only for them."], "CORE SUB 66 (link), settings.intake.base_url. Table ops_onboarding.", "write",
           [["Make the form link", "Open their file", "Save their file"]], like="You take a new file and write the name on it.", card=["Saved in our list: {rows_added.0.row.name}, {rows_added.0.row.service}."])
    w.step("SEND THE WELCOME LETTER", ["The letter says what happens next, and who does what.", "It has one form for all we need, and they can fill it in slowly.", "A person reads the letter first, unless the owner switched that off.", "We note the time, since later reminders count from it."],
           "settings.templates.ops2_welcome (CORE SUB 54), settings.onboarding: team, auto_send. CORE SUB 55, CORE SUB 56, CORE SUB 62.", "write",
           [["Collect the facts", "Write the message", "Prepare the message", "Ask a person?", "Ask the approver", "Apply the answer", "Send the message", "Note the time", "Save the time", "Build result", "Write run log", "Return"],
            [N, N, N, N, "Skip: no yes needed", "Skip: go to send", N, N, N, N, N, N]], grid=True,
           like="You write a warm letter to the new customer.", card=["What happens first: \"{would_send.1.text|line:4}\"", "Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, demo addresses are blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# OPS2 SUB 15 Open Project
# ---------------------------------------------------------------------------------------------------------------
def sub15(base):
    w = WF("OPS2_SUB_15", "OPS2 SUB 15 Open Project", "SUB", SYSTEM,
           "Opens the project once the customer's part is complete: the project row and every template task with its owner "
           "and due date, kickoff times offered (SAL2 SUB 10), and the owner told.",
           folder=FOLDER, tables=["ops_projects", "ops_tasks"])
    start(w)
    code(w, "Plan the project", TZ_JS + r"""
const addDays = (ymd, n) => { const d = new Date(ymd + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const ctx = $input.first().json; const O = ctx.settings.onboarding || {}; const B = ctx.onboarding; const svc = O.services[B.service];
const day = localOf(Date.parse(ctx.now), (ctx.settings.business || {}).timezone).ymd; const key = 'PR-' + String(B.record_key).replace(/^OB-/, '');
ctx.project = { record_key: key, onboarding_key: B.record_key, customer_key: B.customer_key, name: `${B.name}: ${B.service}`, service: B.service,
  owner: B.owner || (O.team || {})['Account manager'] || '', status: 'open', created_at: ctx.now };
ctx.tasks = svc.tasks.map((t, i) => ({ record_key: `${key}-T${String(i + 1).padStart(2, '0')}`, project_key: key, title: t.title, role: t.role,
  owner: (O.team || {})[t.role] || '', due_date: addDays(day, t.days || 0), status: 'todo', order: String(i + 1) }));
const list = [{ action: 'insert', table: 'projects', data: ctx.project }].concat(ctx.tasks.map(t => ({ action: 'insert', table: 'tasks', data: t })));
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save the project", "CORE_SUB_63", each=True)
    code(w, "Write to the owner", r"""
// The owner hears about the project now. The call times need a yes of their own, and that can take hours.
const ctx = Object.assign({}, $('Plan the project').first().json);
ctx.alert = { kind: 'info', title: 'Project opened', text: `${ctx.project.name}: ${ctx.tasks.length} tasks created (${ctx.tasks.map(t => t.title + ' - ' + (t.owner || 'no owner')).join('; ')}). Next, you get a card with times for the first call.` };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Prepare the call", r"""
const ctx = $('Plan the project').first().json; const B = ctx.onboarding;
return [{ json: { system: ctx.system, channel: 'kickoff', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at,
  raw: { name: B.name, email: B.email, service: 'Kickoff call', lead_key: B.customer_key } } }];
""")
    run_sub(w, "Offer times to call", "SAL2_SUB_10", wait="={{ $json.test_mode === true }}",
            notes="Started and not waited for: the owner's yes to the times can take hours. In test mode it waits, so that the result shows the offer.")
    code(w, "Return", r"""
const ctx = $('Plan the project').first().json; const o = ($input.first().json || {}).result || {};
return [{ json: { project: ctx.project, tasks: ctx.tasks, kickoff: { status: o.status || 'asked', offer_key: o.offer_key || '' } } }];
""", notes="Ending. The project, its tasks and the kickoff offer.")
    w.chain("Start", "Plan the project", "Save the project", "Write to the owner", "Tell the owner", "Prepare the call", "Offer times to call", "Return")
    w.here = {"from": "A customer has sent all that we asked for.", "job": "We open the project, share out the tasks, and set up the first call.",
              "person": ["Write down each task, with a name and a day.", "Offer the customer times for the first call, and tell the owner."], "back": "The project and its tasks go back.",
              "example": "Arjun Nair has sent everything for the new website.", "people": "A person approves the email with the times."}
    w.example = {"case": "ops2_form_rest", "call": 0}
    w.step("OPEN THE PROJECT", ["Each service has a list of tasks that is always the same.", "Each task gets a person from the team, and a day to finish.", "We save the project and all its tasks."],
           "settings.onboarding: services.tasks (role, days), team. Tables ops_projects, ops_tasks.", "write", [["Start", "Plan the project", "Save the project"]],
           like="You write the tasks on cards, and put a name on each.", comes_in=["The file of {in.onboarding.name}, for {in.onboarding.service}."], card=["Tasks: {out.tasks|count}. The first is \"{out.tasks.0.title}\", for {out.tasks.0.owner}, by {out.tasks.0.due_date|day}."])
    w.step("SET UP THE FIRST CALL", ["The owner hears that the project is open.", "Then we look for a few free times, and ask the owner for a yes.", "The customer gets the times by email, and books the call."],
           "SAL2 SUB 10 (offer times), settings.booking, templates sal2_*. CORE SUB 61.", "write", [["Write to the owner", "Tell the owner", "Prepare the call", "Offer times to call", "Return"]],
           like="You ask the customer when they have time to talk.", card=["The offer for the call is {out.kickoff.status|say:asked=with the owner for a yes;*=made}.", "The project is called \"{out.project.name}\", and {out.project.owner} looks after it."])
    return w


# ---------------------------------------------------------------------------------------------------------------
# OPS2 SUB 11 Receive Intake and SUB 12 Owner Check share the ready step
# ---------------------------------------------------------------------------------------------------------------
READY_JS = STATUS_JS + r"""
// After a change: what is missing now, the new status, and whether the project must open now (the first time the
// customer's part is complete).
return $input.all().map((item) => { const ctx = item.json; const O = ctx.settings.onboarding || {}; const B = ctx.onboarding;
  const st = statusOf(B, O);
  const status = st.ready ? 'ready' : st.customer_done ? 'project_open' : 'waiting_intake';
  ctx.open_project = st.customer_done && !B.project_key;
  ctx.became_ready = st.ready && B.status !== 'ready';
  ctx.state = Object.assign({ status }, st);
  ctx.store_request = { action: 'update', table: 'onboarding', data: { record_key: B.record_key, received: B.received, owner_checks: B.owner_checks,
    missing: st.missing.map(x => x.key).concat(st.owner_missing.map(x => x.key)).join(','), status, ready_at: st.ready ? (B.ready_at || ctx.now) : '',
    project_key: B.project_key || (st.customer_done ? 'PR-' + String(B.record_key).replace(/^OB-/, '') : ''), updated_at: ctx.now } };
  return { json: ctx }; });
"""


def _ready_tail(w, from_node):
    """Shared end: save -> open the project if due -> tell the owner when ready -> result."""
    code(w, "Check what is missing", READY_JS)
    run_sub(w, "Save the status", "CORE_SUB_63")
    if_(w, "Is their part done?", "={{ $json.open_project === true }}")
    run_sub(w, "Open the project", "OPS2_SUB_15")
    noop(w, "Skip: no new project", notes="Lane node: the customer's part is not complete, or the project is already open.")
    code(w, "Write to the owner", r"""
const ctx = Object.assign({}, $('Save the status').first().json); let p = null; try { p = $('Open the project').first().json; } catch (e) { p = null; }
ctx.project_opened = p ? { project: p.project.record_key, tasks: p.tasks.length, kickoff: p.kickoff.status } : null;
ctx.alert = ctx.became_ready ? { kind: 'info', title: 'Ready to start', text: `${ctx.onboarding.name} (${ctx.onboarding.service}): every input and every owner check is in. Work can start.` } : { skip: true };
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $input.first().json);
ctx.result = { status: ctx.state.status, onboarding_key: ctx.onboarding.record_key, missing: ctx.state.missing.map(x => x.key), owner_missing: ctx.state.owner_missing.map(x => x.key),
  project: ctx.project_opened, saved: ctx.saved_items || [] };
ctx.path = 'onboarding:' + ctx.state.status; ctx.record_id = ctx.onboarding.record_key; delete ctx.store_request; delete ctx.store_result; delete ctx.intake;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain(from_node, "Check what is missing", "Save the status", "Is their part done?")
    w.link("Is their part done?", "Open the project", 0)
    w.link("Is their part done?", "Skip: no new project", 1)
    w.link("Open the project", "Write to the owner")
    w.link("Skip: no new project", "Write to the owner")
    w.chain("Write to the owner", "Tell the owner", "Build result", "Write run log", "Return")


def _ready_steps(w):
    N = None
    w.step("SEE IF WE CAN START",
           ["We look at what the customer still has to send.", "When their part is done, we open the project with all its tasks.", "We also look at the owner's part: contract and first payment.",
            "The owner hears from us when both parts are done."],
           "settings.onboarding.services (intake), owner_checks. Table ops_onboarding. OPS2 SUB 15, CORE SUB 61, CORE SUB 62.", "write",
           [["Check what is missing", "Save the status", "Is their part done?", "Open the project", N, "Write to the owner", "Tell the owner", "Build result", "Write run log", "Return"],
            [N, N, N, "Skip: no new project", N, N, N, N, N, N]], grid=True,
           like="You go down the start list and look for empty boxes.",
           card=["Still missing from the customer: {out.result.missing|count}. From the owner: {out.result.owner_missing|count}.",
                 "Where we are: {out.result.status|say:waiting_intake=we wait for the customer;project_open=the project is open, but the owner's part is missing;ready=all is in, and the work can start}."])


def sub11(base):
    w = WF("OPS2_SUB_11", "OPS2 SUB 11 Receive Intake", "SUB", SYSTEM,
           "Takes what a customer sent through the intake form: saves the answers and the files (CORE SUB 66), works out "
           "what is still missing, opens the project when the customer's part is complete, and says when work can start.",
           folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    code(w, "Read the form", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.intake_token = String(r.token || r.t || '').trim();
  ctx.store_request = { action: 'find', table: 'onboarding', where: [{ field: 'token', value: ctx.intake_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find their file", "CORE_SUB_63")
    code(w, "Match the answers", r"""
// Form answers come under each field's label; files come as binary keys named after the field. Test mode: raw.fields and raw.files.
const up = $('Read the form').first(); const norm = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
return $input.all().map((item) => { const ctx = item.json; const B = ((ctx.store_result || {}).rows || [])[0] || null; const r = ctx.raw || {};
  ctx.onboarding = B; ctx.stop = !B ? 'invalid link' : '';
  if (B) {
    const svc = ((ctx.settings.onboarding || {}).services || {})[B.service] || { intake: [] };
    let got = {}; try { got = JSON.parse(B.received || '{}') || {}; } catch (e) { got = {}; }
    const fields = Object.assign({}, r.fields || {}); const saved = [];
    for (const f of svc.intake.filter(x => x.kind === 'text')) { const v = fields[f.key] ?? r[f.label]; if (v != null && String(v).trim()) { got[f.key] = String(v).trim().slice(0, 2000); saved.push(f.key); } }
    const keys = Object.keys(up.binary || {});
    for (const f of svc.intake.filter(x => x.kind === 'file')) {
      const fromTest = (r.files || []).filter(x => x.item === f.key).map(x => x.name);
      const fromForm = keys.filter(k => norm(k).startsWith(norm(f.label))).map(k => (up.binary[k] || {}).fileName || k);
      const names = fromTest.concat(fromForm); if (names.length) { got[f.key] = 'file: ' + names.join(', '); saved.push(f.key); } }
    B.received = JSON.stringify(got); ctx.saved_items = saved;
    ctx.intake_request = { action: 'save', folder: `OPS-2/${B.customer_key}`, files: (r.files || []).map(x => ({ name: x.name, size: x.size || 0, mime: x.mime || '' })) };
  }
  delete ctx.store_result;
  return { json: ctx, binary: up.binary }; });
""")
    if_(w, "Is the link good?", "={{ !$json.stop }}")
    run_sub(w, "Save the files", "CORE_SUB_66")
    code(w, "Build result (stop)", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: ctx.stop }; ctx.path = 'intake:' + ctx.stop; return { json: ctx }; });")
    run_sub(w, "Write run log (stop)", "CORE_SUB_62")
    code(w, "Return (stop)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for an unknown link.")
    w.chain("Start", "Read the form", "Find their file", "Match the answers", "Is the link good?")
    w.link("Is the link good?", "Save the files", 0)
    w.link("Is the link good?", "Build result (stop)", 1)
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    _ready_tail(w, "Save the files")
    N = None
    w.here = {"from": "A customer fills in the form with their answers and files.", "job": "We put it in their file, and see if the work can start.",
              "person": ["Find the file of this customer.", "Put the answers and the pictures in it.", "See what is still missing."], "back": "The result goes back: what came, and what is still missing.",
              "example": "Arjun Nair sends the last answers and the logo.", "people": "The owner ticks the contract and the first payment."}
    w.example = {"case": "ops2_form_rest", "call": 0}
    N = None
    w.step("PUT IT IN THEIR FILE", ["The private link tells us which customer this is.", "New answers are added to what came before.", "The files go in a folder for this customer.", "If the link is wrong, the bottom row ends the run."],
           "Table ops_onboarding, by token. settings.onboarding.services (intake). CORE SUB 66 (save).", "input",
           [["Start", "Read the form", "Find their file", "Match the answers", "Is the link good?", "Save the files", N, N], [N, N, N, N, N, "Build result (stop)", "Write run log (stop)", "Return (stop)"]], grid=True,
           like="You open the envelope and sort the papers into the file.", comes_in=["A form that says: pages wanted, \"{in.raw.Pages you want}\""], card=["The file belongs to {out.onboarding.name}.", "Things that came with this form: {out.saved_items|count}."])
    _ready_steps(w)
    return w


def sub12(base):
    w = WF("OPS2_SUB_12", "OPS2 SUB 12 Owner Check", "SUB", SYSTEM,
           "Saves an owner's tick on the ready-to-start list (contract signed, advance paid) and works out whether work can start.",
           folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    code(w, "Read the tick", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const O = ctx.settings.onboarding || {};
  const key = String(r.customer_key || r.Customer || '').trim(); const label = String(r.check || r.Check || '').trim().toLowerCase();
  const c = (O.owner_checks || []).find(x => x.key === label || x.label.toLowerCase() === label);
  ctx.tick = c ? c.key : ''; ctx.record_id = key.startsWith('OB-') ? key : 'OB-' + key;
  ctx.store_request = { action: 'find', table: 'onboarding', where: [{ field: 'record_key', value: ctx.record_id }] };
  return { json: ctx }; });
""")
    run_sub(w, "Find their file", "CORE_SUB_63")
    code(w, "Add the tick", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.onboarding = B; ctx.stop = !B ? 'no onboarding for ' + ctx.record_id : !ctx.tick ? 'unknown check' : '';
  if (B && ctx.tick) { const t = new Set(String(B.owner_checks || '').split(',').map(x => x.trim()).filter(Boolean)); t.add(ctx.tick); B.owner_checks = Array.from(t).join(','); }
  delete ctx.store_result; return { json: ctx }; });
""")
    if_(w, "Is the form right?", "={{ !$json.stop }}")
    noop(w, "Skip: go on", notes="Lane node: on to the shared status step.")
    code(w, "Build result (stop)", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: ctx.stop }; ctx.path = 'check:' + ctx.stop; return { json: ctx }; });")
    run_sub(w, "Write run log (stop)", "CORE_SUB_62")
    code(w, "Return (stop)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for a bad tick.")
    w.chain("Start", "Read the tick", "Find their file", "Add the tick", "Is the form right?")
    w.link("Is the form right?", "Skip: go on", 0)
    w.link("Is the form right?", "Build result (stop)", 1)
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    _ready_tail(w, "Skip: go on")
    N = None
    w.here = {"from": "The owner ticks one point on the start list.", "job": "We save the tick, and see if the work can start.", "person": ["Find the file of this customer.", "Put the tick in it.", "See what is still missing."],
              "back": "The result goes back: what is still missing, or that we can start.", "example": "The first payment of Arjun Nair is in.", "people": "Only the owner can say that a contract is signed or a payment is in."}
    w.example = {"case": "ops2_tick_paid", "call": 0}
    N = None
    w.step("PUT THE TICK IN THEIR FILE", ["The owner names the customer and what is done.", "It is the signed contract, or the first payment.", "If we do not know the customer, the bottom row ends the run."],
           "settings.onboarding.owner_checks. Table ops_onboarding: owner_checks.", "input",
           [["Start", "Read the tick", "Find their file", "Add the tick", "Is the form right?", "Skip: go on", N, N], [N, N, N, N, N, "Build result (stop)", "Write run log (stop)", "Return (stop)"]], grid=True,
           like="You tick a box on the first page of the file.", comes_in=["The owner says: \"{in.raw.Check}\""], card=["The file belongs to {out.onboarding.name}.", "Ticks in it now: {out.onboarding.owner_checks|words}."])
    _ready_steps(w)
    return w


# ---------------------------------------------------------------------------------------------------------------
# OPS2 SUB 14 Send One Reminder and SUB 13 Remind Missing
# ---------------------------------------------------------------------------------------------------------------
def sub14(base):
    w = WF("OPS2_SUB_14", "OPS2 SUB 14 Send One Reminder", "SUB", SYSTEM,
           "Reminds one customer about the intake items still missing, listing only those, with the same form link.",
           folder=FOLDER, tables=["ops_onboarding"])
    start(w)
    code(w, "List what is missing", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx._each;
  ctx.onboarding = B; ctx.record_id = B.record_key;
  ctx.draft_request = { template_key: 'ops2_reminder', to_name: B.name, fields: { service: B.service, missing_items: B._missing.map(x => `- ${x.label}`).join('\n'), intake_link: B.intake_link || '' } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "List what is missing", "ctx.onboarding.email", again=(
        "{ action: 'find', table: 'onboarding', where: [{ field: 'record_key', value: ctx.onboarding.record_key }] }",
        "!row ? 'the file is gone from the list' : row.status !== 'waiting_intake' ? 'the file is now ' + String(row.status).replace(/_/g, ' ')"
        " : (ctx.onboarding._missing || []).some(x => !statusOf(row, ctx.settings.onboarding || {}).missing.some(m => m.key === x.key)) ? 'something on the list came in' : ''", STATUS_JS))
    code(w, "Note the reminder", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.onboarding; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = ok ? { action: 'update', table: 'onboarding', data: { record_key: B.record_key, reminder_count: String(B._attempt), last_reminder_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP("onboarding") + r""";
  ctx.result = { onboarding_key: B.record_key, reminder: B._attempt, missing: B._missing.map(x => x.key), send_status: st, outcome: ok ? 'sent' : ctx.not_needed ? 'not needed: ' + ctx.not_needed : 'waiting',
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save the reminder", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "List what is missing")
    w.chain(last, "Note the reminder", "Save the reminder", "Return")
    w.here = {"from": "The morning run hands over one customer at a time.", "job": "We remind one customer about the things we still need.", "person": ["Write a short note with only what is missing.", "Send it after a yes, and note the date."],
              "back": "The result goes back: which reminder it was, and if it went out.", "example": "Arjun Nair has not sent the logo yet.", "people": "A person approves each email, unless the owner switched that off."}
    w.example = {"case": "ops2_remind", "call": 0}
    N = None
    w.step("WRITE THE REMINDER", ["We name only the things that are still missing.", "The link to the form is the same as before."], "settings.templates.ops2_reminder (CORE SUB 54). Table ops_onboarding.", "logic",
           [["Start", "List what is missing", "Write the message", "Prepare the message"]], like="You look in the file, and write down what is not there.",
           comes_in=["One customer: {in._each.name}, with {in._each._missing|count} things missing."], card=["The subject line is \"{out.draft.subject}\"", "The first thing missing: {out.onboarding._missing.0.label}."])
    w.step("GET A YES AND SEND IT", ["A person reads it first, unless the owner switched that off.", "After a yes, we look at the list once more.", "If something came in meanwhile, nothing is sent, and the next run writes a new note.", "Otherwise it goes out by email.", "We count the reminders and note the date."],
           "settings.onboarding.auto_send, CORE SUB 55, CORE SUB 56. Table ops_onboarding: reminder_count, last_reminder_at.", "write",
           [["Ask a person?", "Ask the approver", "Apply the answer", "Read it once more", "Check it still fits", "Send the message", "Note the reminder", "Save the reminder", "Return"],
            [N, "Skip: no yes needed", N, N, "Skip: go to send", N, N, N, N]], grid=True,
           like="You show the note to your boss, and post it.", card=["This is reminder number {out.result.reminder}.", "Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, demo addresses are blocked;cancelled=No, it was cancelled}."])
    return w


def sub13(base):
    w = WF("OPS2_SUB_13", "OPS2 SUB 13 Remind Missing", "SUB", SYSTEM,
           "Each working morning: customers whose intake is not complete get a reminder when one is due (CORE SUB 57, days "
           "from the welcome), listing only what is missing.", folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : ((biz.holidays || []).includes(ctx.today_local) ? 'holiday' : 'outside business hours');
  ctx.store_request = { action: 'list', table: 'onboarding', where: [{ field: 'status', value: 'waiting_intake' }], limit: 100000 };
  return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Build result (not now)", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'remind:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Write run log (not now)", "CORE_SUB_62")
    code(w, "Return (not now)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List open files", "CORE_SUB_63")
    code(w, "Find what is missing", STATUS_JS + r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.onboarding || {};
const items = ((ctx.store_result || {}).rows || []).filter(B => B.welcome_sent_at).map(B => Object.assign({}, B, { reminder_count: Number(B.reminder_count || 0),
  _missing: statusOf(B, O).missing })).filter(B => B._missing.length);
ctx.due_request = { mode: 'calendar_days', items, days: O.reminder_days || [2, 4, 7, 10], anchor_field: 'welcome_sent_at', attempts_field: 'reminder_count',
  last_field: 'last_reminder_at', inbound_field: '_none', business: ctx.settings.business, now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Check who is due", "CORE_SUB_57")
    code(w, "Plan the run", r"""
const ctx = $input.first().json; const d = ctx.due || {};
const keep = ['record_key', 'name', 'email', 'service', 'intake_link', '_missing', '_attempt'];
ctx.due_list = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_list.length, waiting: (d.waiting || []).length, all_used: (d.escalate || []).map(x => x.record_key) };
// The owner hears this before anyone is written to: a reminder may wait for a person's yes.
ctx.alert = ctx.summary.all_used.length ? { kind: 'info', title: 'Intake still not complete after every reminder', text: ctx.summary.all_used.join(', ') } : { skip: true };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
""")
    if_(w, "Anyone due?", "={{ ($json.due_list || []).length > 0 }}")
    code(w, "Take each customer", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_list.map((B) => ({ json: Object.assign({}, slim, { _each: B }) }));
""")
    run_sub(w, "Remind one customer", "OPS2_SUB_14", each=True)
    noop(w, "Skip: nobody due", notes="Lane node: no reminder due today.")
    code(w, "Build result", r"""
// Live, a reminder waits for a person's yes, and this run goes on after the first answer: sent lists only what was done by then. Each reminder saves its own result.
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Remind one customer').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent }); ctx.path = 'remind:done'; ctx.record_id = ctx.today_local; delete ctx.due_list; delete ctx.alert;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List open files", 0)
    w.link("Working time?", "Build result (not now)", 1)
    w.chain("Build result (not now)", "Write run log (not now)", "Return (not now)")
    w.chain("List open files", "Find what is missing", "Check who is due", "Plan the run", "Tell the owner", "Anyone due?")
    w.link("Anyone due?", "Take each customer", 0)
    w.link("Anyone due?", "Skip: nobody due", 1)
    w.chain("Take each customer", "Remind one customer", "Build result")
    w.link("Skip: nobody due", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "The morning run asks us to look at the open files.", "job": "We find who still has to send us something, and remind each of them.", "person": ["Check that the office is open.", "Find the files with something missing.", "Remind each customer who is due."],
              "back": "The result goes back: who was reminded.", "example": "Arjun Nair has not sent the logo yet.", "people": "A person approves each email. After the last reminder the owner takes over."}
    w.example = {"case": "ops2_remind", "call": 0}
    N = None
    w.step("CHECK THE DAY", ["We write to customers only in working hours.", "At other times the run ends in the bottom row, and nobody hears from us."], "settings.business: hours, timezone, holidays.", "logic",
           [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Build result (not now)", "Write run log (not now)", "Return (not now)"]], grid=True,
           like="You look at the calendar before you write to anyone.", comes_in=["The morning run, on {in.now|when}."], card=["Is it working time? {out.not_now|say:=Yes, the office is open;*=No, the office is closed}. The date is {out.today_local|day}."])
    w.step("FIND WHO TO REMIND", ["We take the customers who still have to send something.", "The settings say how many days we wait before each reminder."], "Table ops_onboarding (waiting_intake). settings.onboarding.reminder_days. CORE SUB 57 (calendar days).", "logic",
           [["List open files", "Find what is missing", "Check who is due", "Plan the run"]], like="You go through the files, and look for empty places.", card=["Customers to remind today: {out.summary.due}. The first is {out.due_list.0.name}."])
    w.step("REMIND EACH ONE", ["After the last reminder, the owner hears about it and calls the customer.", "Each customer who is due gets a reminder, and nobody waits for the others.", "At the end we write one line in the log book."], "OPS2 SUB 14 once per customer. CORE SUB 61, CORE SUB 62.", "write",
           [["Tell the owner", "Anyone due?", "Take each customer", "Remind one customer", N, "Build result", "Write run log", "Return"], [N, N, "Skip: nobody due", N, N, N, N, N]], grid=True,
           like="You write to each customer on your list.", card=["Reminders written: {out.result.sent|count}. Customers with no reminders left: {out.result.all_used|count}."])
    return w


def _intake_form(service, path):
    fields = []
    for f in SERVICES[service]["intake"]:
        if f["kind"] == "file":
            fields.append({"fieldLabel": f["label"], "fieldType": "file", "multipleFiles": True,
                           "acceptFileTypes": ".pdf,.jpg,.jpeg,.png,.svg,.zip", "requiredField": False})
        else:
            fields.append({"fieldLabel": f["label"], "fieldType": "textarea", "requiredField": False})
    fields.append({"fieldType": "hiddenField", "fieldName": "token"})
    return {"make": lambda w: form_trigger(w, f"Form: {service.replace(' management', '')}", path, f"{service}: what we need from you",
                                           "Fill in what you have now; you can come back with the same link for the rest.", fields),
            "channel": "form", "what": f"The customer fills the {service} intake form", "needs": "settings.intake"}


def build_ops2(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, onboarding=copy.deepcopy(ONBOARDING), booking=BOOKING,
                     intake={"base_url": "", "files_root": "/home/node/.n8n-files/autoflow", "store": "disk",
                             "_doc": "base_url: the public address of this n8n. files_root must be inside N8N_RESTRICT_FILE_ACCESS_TO."})
    s["business"] = dict(base["business"], name="Brightside Creative", industry="Marketing agency", city="Pune",
                         signature="Team Brightside Creative", holidays=["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"],
                         hours={"open": 10, "close": 19, "days": [0, 1, 2, 3, 4]})
    owner_form = {"make": lambda w: form_trigger(w, "Owner form: new customer", "ops2-new", "New customer",
                                                 "Starts onboarding: the welcome pack and the intake form go to the customer.",
                                                 [{"fieldLabel": "Name", "requiredField": True},
                                                  {"fieldLabel": "Email", "fieldType": "email", "requiredField": True},
                                                  {"fieldLabel": "Service", "fieldType": "dropdown", "requiredField": True,
                                                   "fieldOptions": {"values": [{"option": k} for k in SERVICES]}},
                                                  {"fieldLabel": "Owner"}]),
                  "channel": "form", "what": "The owner starts an onboarding", "needs": "Nothing"}
    commit = {"make": lambda w: webhook(w, "Another system", "ops2-commitment", respond="onReceived", auth=True),
              "channel": "commitment", "what": "Another system reports a commitment (a quote accepted, a deal won, a first payment)",
              "needs": "Header Auth 'AutoFlow Intake Key'"}
    ticks = {"make": lambda w: form_trigger(w, "Owner form: ready check", "ops2-check", "Ready-to-start check",
                                            "Tick one item of a customer's ready-to-start list.",
                                            [{"fieldLabel": "Customer", "requiredField": True, "placeholder": "The customer key, for example CU-name@company.com"},
                                             {"fieldLabel": "Check", "fieldType": "dropdown", "requiredField": True,
                                              "fieldOptions": {"values": [{"option": c["label"]} for c in ONBOARDING["owner_checks"]]}}]),
             "channel": "form", "what": "The owner ticks contract signed or advance paid", "needs": "Nothing"}
    daily = {"make": lambda w: schedule(w, "Each working morning", "15 11 * * 1-5", notes="11:15 Monday to Friday (time zone of the business, in the workflow settings)."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    forms = [_intake_form(sv, ONBOARDING["form_paths"][sv]) for sv in SERVICES]
    subs = [sub10(base), sub15(base), sub11(base), sub12(base), sub14(base), sub13(base)]
    m1 = main("OPS2_MAIN_01", "OPS2 MAIN 01 New Customer", SYSTEM,
              "When a customer signs (owner form, or a commitment from another system) sends the welcome pack and one intake "
              "form after approval.", FOLDER, s, "OPS2_SUB_10", [owner_form, commit], "ops2-main01-test",
              "Body: {name, email, service, owner, now}.",
              reader={
                  "story": {"job": "When a customer says yes, we welcome them and ask for all we need.", "person": ["Take the name and the service from the owner.", "Ask the welcome desk to write to the customer."],
                            "example": "Arjun Nair wants a new website.", "people": "A person approves the letter, unless the owner switched that off."},
                  "case": "ops2_start", "title": "TAKE THE NEW CUSTOMER", "desk": "Run the welcome desk", "like": "You hear from your boss that a new customer said yes.",
                  "what": ["The owner fills in a short form.", "Or another tool tells us, when a quote is accepted or a deal is won."], "needs": "Form Trigger, path ops2-new. Webhook POST ops2-commitment, Header Auth 'AutoFlow Intake Key'.",
                  "comes_in": ["A form about {in.Name}, for {in.Service}."], "card": ["The form goes on as it came, for {out.Email}."],
                  "hand": {"title": "HAND OVER TO THE WELCOME DESK", "like": "You ask someone to write a warm letter.",
                           "what": ["We start a note with the customer and all the settings.", "The desk opens a file and sends the letter.", "Its result comes back here at the end."], "card": ["The desk's result: {out.result.status|words}."]}})
    m2 = main("OPS2_MAIN_02", "OPS2 MAIN 02 Intake", SYSTEM,
              "Runs when a customer fills the intake form: saves answers and files, works out what is missing, opens the project "
              "with its tasks when the customer's part is complete.", FOLDER, s, "OPS2_SUB_11", forms, "ops2-main02-test",
              "Body: {token, fields: {key: value}, files: [{item, name}], now}.",
              reader={
                  "story": {"job": "When a customer fills in our form, we save it and see if we can start.", "person": ["Take the answers and files from the customer.", "Ask the file desk to put them in the right file."],
                            "example": "Arjun Nair sends the last answers and the logo.", "people": "The owner ticks the contract and the first payment."},
                  "case": "ops2_form_rest", "title": "TAKE THE FORM", "desk": "Run the file desk", "like": "You take an envelope from the customer.",
                  "what": ["Each service has its own form.", "The customer can come back with the same link and add the rest."], "needs": "One Form Trigger per service, with the hidden field token. settings.intake.",
                  "comes_in": ["A form that says: pages wanted, \"{in.Pages you want}\""], "card": ["The form goes on as it came, with the file {out.Logo.0.filename}."],
                  "hand": {"title": "HAND OVER TO THE FILE DESK", "like": "You pass the envelope to the person with the files.",
                           "what": ["We start a note with the form and all the settings.", "The desk saves it, and opens the project when all is in.", "Its result comes back here at the end."],
                           "card": ["Things saved: {out.result.saved|count}. Still missing from the customer: {out.result.missing|count}.", "The project has {out.result.project.tasks} tasks."]}})
    m3 = main("OPS2_MAIN_03", "OPS2 MAIN 03 Owner Check", SYSTEM,
              "The owner ticks contract signed or advance paid; when every input and check is in, the customer is ready to start.",
              FOLDER, s, "OPS2_SUB_12", [ticks], "ops2-main03-test", "Body: {customer_key, check, now}.",
              reader={
                  "story": {"job": "The owner tells us that the contract is signed, or that the first payment is in.", "person": ["Take the short form from the owner.", "Ask the file desk to put the tick in the file."],
                            "example": "The first payment of Arjun Nair is in.", "people": "Only the owner can say that a contract is signed or a payment is in."},
                  "case": "ops2_tick_paid", "title": "TAKE THE TICK", "desk": "Run the file desk", "like": "You hear from your boss that the money is in.",
                  "what": ["The owner picks the customer and one point in a form."], "needs": "Form Trigger, path ops2-check.", "comes_in": ["A form about customer {in.Customer}."], "card": ["The form goes on as it came: \"{out.Check}\""],
                  "hand": {"title": "HAND OVER TO THE FILE DESK", "like": "You ask someone to tick the box in the file.",
                           "what": ["We start a note with the tick and all the settings.", "The desk saves it, and sees if the work can start.", "Its result comes back here at the end."],
                           "card": ["Still missing from the owner: {out.result.owner_missing|count}.", "Where we are: {out.result.status|say:waiting_intake=we wait for the customer;project_open=the project is open, but the owner's part is missing;ready=all is in, and the work can start}."]}})
    m4 = main("OPS2_MAIN_04", "OPS2 MAIN 04 Reminder Run", SYSTEM,
              "Each working morning reminds customers about the intake items still missing (only those).",
              FOLDER, s, "OPS2_SUB_13", [daily], "ops2-main04-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each working morning we remind new customers about things we still need.", "person": ["Start each working morning, at the same time.", "Ask the reminder desk to look at the open files."],
                            "example": "Arjun Nair has not sent the logo yet.", "people": "A person approves each email. After the last reminder the owner takes over."},
                  "case": "ops2_remind", "title": "START EACH MORNING", "desk": "Run the reminder desk", "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Friday.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 15 11 * * 1-5.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE REMINDER DESK", "like": "You ask someone to go through the files.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds who is due and writes to them.", "Its result comes back here at the end."], "card": ["Customers to remind: {out.result.due}. Reminders written: {out.result.sent|count}."]}})
    return subs + [m1, m2, m3, m4]
