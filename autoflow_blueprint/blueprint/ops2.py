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
from sysbase import settings_for, main, FMT_TIME_JS, TZ_JS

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
                  "Each link books that time straight away. These times are held for {hold_hours} hours.\n\n{signature}",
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


def _send_block(w, prefix, from_node, to_expr):
    run_sub(w, f"{prefix}Write the message", "CORE_SUB_54")
    code(w, f"{prefix}Message to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(((ctx.settings.onboarding || {}).auto_send) === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, f"{prefix}Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, f"{prefix}Approve", "CORE_SUB_55")
    code(w, f"{prefix}Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, f"{prefix}Sends by itself", notes="Lane node: the owner switched these messages to send without approval.")
    noop(w, f"{prefix}Skip approval", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, f"{prefix}Send", "CORE_SUB_56")
    w.chain(from_node, f"{prefix}Write the message", f"{prefix}Message to send", f"{prefix}Ask a person?")
    w.link(f"{prefix}Ask a person?", f"{prefix}Approve", 0)
    w.link(f"{prefix}Ask a person?", f"{prefix}Sends by itself", 1)
    w.chain(f"{prefix}Approve", f"{prefix}Approved?", f"{prefix}Send")
    w.chain(f"{prefix}Sends by itself", f"{prefix}Skip approval", f"{prefix}Send")
    return f"{prefix}Send"


def _send_rows(first):
    return [[first, "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send"],
            [None, None, None, None, "Sends by itself", "Skip approval", None]]


# ---------------------------------------------------------------------------------------------------------------
# OPS2 SUB 10 Start Onboarding
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("OPS2_SUB_10", "OPS2 SUB 10 Start Onboarding", "SUB", SYSTEM,
           "Starts a new customer's onboarding: saves the onboarding row, makes the intake link (CORE SUB 66) and sends the "
           "welcome pack (what happens next, who is who, the one form) after approval.",
           folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    token(w, "Make intake token")
    code(w, "Read customer", r"""
// raw = { name, email, service, owner, customer_key, source } from the owner form or another system (a won deal, a payment).
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {}; const O = ctx.settings.onboarding || {};
  const c = { name: String(r.name || r.Name || '').trim(), email: String(r.email || r.Email || '').trim().toLowerCase(),
    service: String(r.service || r.Service || '').trim(), owner: String(r.owner || r.Owner || '').trim(), source: String(r.source || ctx.channel || '').trim() };
  c.customer_key = String(r.customer_key || '').trim() || ('CU-' + (c.email || 'unknown'));
  const svc = (O.services || {})[c.service];
  ctx.customer = c; ctx.record_id = 'OB-' + c.customer_key;
  ctx.bad = !c.email ? 'no email' : !svc ? 'unknown service: ' + c.service : '';
  ctx.intake_request = { action: 'make_link', form_path: ((O.form_paths || {})[c.service]) || 'ops2-intake', token: ctx.token };
  ctx.store_request = { action: 'find', table: 'onboarding', where: [{ field: 'record_key', value: ctx.record_id }] };
  return { json: ctx }; });
""")
    run_sub(w, "Already onboarding?", "CORE_SUB_63")
    if_(w, "New and valid?", "={{ !$json.bad && !(($json.store_result || {}).rows || []).length }}")
    run_sub(w, "Make intake link", "CORE_SUB_66")
    code(w, "Save onboarding", r"""
return $input.all().map((item) => { const ctx = item.json; const c = ctx.customer;
  ctx.onboarding = { record_key: ctx.record_id, customer_key: c.customer_key, name: c.name, email: c.email, service: c.service, owner: c.owner,
    status: 'welcome_sent', missing: '', received: '{}', owner_checks: '', token: ctx.token, intake_link: ctx.intake.link, welcome_sent_at: '',
    reminder_count: '0', started_at: ctx.now, source: c.source, updated_at: ctx.now };
  ctx.store_request = { action: 'insert', table: 'onboarding', data: ctx.onboarding };
  return { json: ctx }; });
""")
    run_sub(w, "Save the row", "CORE_SUB_63")
    code(w, "Write welcome", r"""
return $input.all().map((item) => { const ctx = item.json; const O = ctx.settings.onboarding || {}; const c = ctx.customer; const svc = O.services[c.service];
  const roles = Array.from(new Set(svc.tasks.map(t => t.role)));
  ctx.draft_request = { template_key: 'ops2_welcome', to_name: c.name, fields: { service: c.service,
    next_steps: svc.timeline.map((x, i) => `${i + 1}. ${x}`).join('\n'),
    team_lines: roles.map(r => `- ${r}: ${(O.team || {})[r] || 'to be named'}`).join('\n'), intake_link: ctx.intake.link } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "Write welcome", "ctx.customer.email")
    code(w, "Save welcome time", r"""
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = { action: 'update', table: 'onboarding', data: { record_key: ctx.record_id, welcome_sent_at: ok ? ctx.now : '', status: ok ? 'waiting_intake' : 'not_sent', updated_at: ctx.now } };
  ctx.result = { status: ok ? 'welcome_sent' : 'not sent', onboarding_key: ctx.record_id, service: ctx.customer.service, token: ctx.test_mode ? ctx.token : undefined,
    send_status: st, text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Not started", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.result = { status: ctx.bad ? 'not started: ' + ctx.bad : 'already onboarding', onboarding_key: ctx.record_id };
  ctx.alert = ctx.bad ? { kind: 'info', title: 'Onboarding not started', text: `${ctx.customer.name || ctx.customer.email || 'A customer'}: ${ctx.bad}.` } : { skip: true };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    for prefix in ("", "Stop: "):
        code(w, f"{prefix}Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.path = 'start:' + ctx.result.status; "
             "delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });")
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make intake token", "Read customer", "Already onboarding?", "New and valid?")
    w.link("New and valid?", "Make intake link", 0)
    w.link("New and valid?", "Not started", 1)
    w.chain("Not started", "Tell the owner", "Stop: Build result", "Stop: Write run log", "Stop: Return")
    w.chain("Make intake link", "Save onboarding", "Save the row", "Write welcome")
    w.chain(last, "Save welcome time", "Save it", "Build result", "Write run log", "Return")
    N = None
    w.step("CHECK", "A known service, an email, and no onboarding yet for this customer. Otherwise the owner is told (bottom row).",
           "settings.onboarding, Table ops_onboarding", "logic",
           [["Start", "Make intake token", "Read customer", "Already onboarding?", "New and valid?", N, N, N, N, N],
            [N, N, N, N, N, "Not started", "Tell the owner", "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
    w.step("SAVE", "The intake link (CORE SUB 66) and the onboarding row.", "settings.intake, Table ops_onboarding", "write",
           [["Make intake link", "Save onboarding", "Save the row"]])
    w.step("WELCOME", "The welcome pack: what happens next, who is who, the one form. Approved unless switched off; sent.",
           "settings.templates.ops2_welcome, settings.onboarding.team", "write", _send_rows("Write welcome"), grid=True)
    w.step("FINISH", "Welcome time saved, result and a run-log row.", "Tables ops_onboarding, core_run_log", "write",
           [["Save welcome time", "Save it", "Build result", "Write run log", "Return"]])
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
const day = localOf(Date.parse(ctx.now), (ctx.settings.business || {}).timezone).ymd; const key = 'PR-' + B.customer_key;
ctx.project = { record_key: key, onboarding_key: B.record_key, customer_key: B.customer_key, name: `${B.name}: ${B.service}`, service: B.service,
  owner: B.owner || (O.team || {})['Account manager'] || '', status: 'open', created_at: ctx.now };
ctx.tasks = svc.tasks.map((t, i) => ({ record_key: `${key}-T${String(i + 1).padStart(2, '0')}`, project_key: key, title: t.title, role: t.role,
  owner: (O.team || {})[t.role] || '', due_date: addDays(day, t.days || 0), status: 'todo', order: String(i + 1) }));
const list = [{ action: 'insert', table: 'projects', data: ctx.project }].concat(ctx.tasks.map(t => ({ action: 'insert', table: 'tasks', data: t })));
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save project and tasks", "CORE_SUB_63", each=True)
    code(w, "Kickoff request", r"""
const ctx = $('Plan the project').first().json; const B = ctx.onboarding;
return [{ json: { system: ctx.system, channel: 'kickoff', settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at,
  raw: { name: B.name, email: B.email, service: 'Kickoff call', lead_key: B.customer_key } } }];
""")
    run_sub(w, "Offer kickoff times", "SAL2_SUB_10")
    code(w, "Owner note", r"""
const ctx = Object.assign({}, $('Plan the project').first().json); const o = $input.first().json.result || {};
ctx.kickoff = { status: o.status || '', offer_key: o.offer_key || '' };
ctx.alert = { kind: 'info', title: 'Project opened', text: `${ctx.project.name}: ${ctx.tasks.length} tasks created (${ctx.tasks.map(t => t.title + ' - ' + (t.owner || 'no owner')).join('; ')}). Kickoff times: ${ctx.kickoff.status}.` };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Return", r"""
return $input.all().map((item) => { const ctx = item.json;
  return { json: { project: ctx.project, tasks: ctx.tasks, kickoff: ctx.kickoff } }; });
""", notes="Ending. The project, its tasks and the kickoff offer.")
    w.chain("Start", "Plan the project", "Save project and tasks", "Kickoff request", "Offer kickoff times", "Owner note",
            "Tell the owner", "Return")
    w.step("PROJECT AND TASKS", "The service's task template: each task with its owner (from the team list) and a due date.",
           "settings.onboarding.services[].tasks, Tables ops_projects, ops_tasks", "write",
           [["Start", "Plan the project", "Save project and tasks"]])
    w.step("KICKOFF AND OWNER", "Kickoff times offered through SAL2 SUB 10 (approval, then send); the owner is told.",
           "settings.booking, settings.alert", "write",
           [["Kickoff request", "Offer kickoff times", "Owner note", "Tell the owner", "Return"]])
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
    project_key: B.project_key || (st.customer_done ? 'PR-' + B.customer_key : ''), updated_at: ctx.now } };
  return { json: ctx }; });
"""


def _ready_tail(w, from_node):
    """Shared end: save -> open the project if due -> tell the owner when ready -> result."""
    code(w, "Work out the status", READY_JS)
    run_sub(w, "Save the status", "CORE_SUB_63")
    if_(w, "Open the project now?", "={{ $json.open_project === true }}")
    run_sub(w, "Open the project", "OPS2_SUB_15")
    noop(w, "No project yet", notes="Lane node: the customer's part is not complete, or the project is already open.")
    code(w, "Ready note", r"""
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
    w.chain(from_node, "Work out the status", "Save the status", "Open the project now?")
    w.link("Open the project now?", "Open the project", 0)
    w.link("Open the project now?", "No project yet", 1)
    w.link("Open the project", "Ready note")
    w.link("No project yet", "Ready note")
    w.chain("Ready note", "Tell the owner", "Build result", "Write run log", "Return")


def _ready_steps(w):
    w.step("STATUS", "What is still missing (customer and owner parts). The first time the customer's part is complete the "
           "project opens (OPS2 SUB 15).", "Table ops_onboarding, OPS2 SUB 15", "write",
           [["Work out the status", "Save the status", "Open the project now?", "Open the project"], [None, None, None, "No project yet"]], grid=True)
    w.step("READY AND FINISH", "When every input and every owner check is in: ready, and the owner is told. Result and a run-log row.",
           "settings.alert, Table core_run_log", "write", [["Ready note", "Tell the owner", "Build result", "Write run log", "Return"]])


def sub11(base):
    w = WF("OPS2_SUB_11", "OPS2 SUB 11 Receive Intake", "SUB", SYSTEM,
           "Takes what a customer sent through the intake form: saves the answers and the files (CORE SUB 66), works out "
           "what is still missing, opens the project when the customer's part is complete, and says when work can start.",
           folder=FOLDER, tables=["ops_onboarding", "core_run_log"])
    start(w)
    code(w, "Read intake", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.intake_token = String(r.token || r.t || '').trim();
  ctx.store_request = { action: 'find', table: 'onboarding', where: [{ field: 'token', value: ctx.intake_token || '__none__' }] };
  return { json: ctx, binary: item.binary }; });
""")
    run_sub(w, "Find the onboarding", "CORE_SUB_63")
    code(w, "Match the answers", r"""
// Form answers come under each field's label; files come as binary keys named after the field. Test mode: raw.fields and raw.files.
const up = $('Read intake').first(); const norm = (x) => String(x || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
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
    if_(w, "Link valid?", "={{ !$json.stop }}")
    run_sub(w, "Save the files", "CORE_SUB_66")
    code(w, "Stop: Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: ctx.stop }; ctx.path = 'intake:' + ctx.stop; return { json: ctx }; });")
    run_sub(w, "Stop: Write run log", "CORE_SUB_62")
    code(w, "Stop: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for an unknown link.")
    w.chain("Start", "Read intake", "Find the onboarding", "Match the answers", "Link valid?")
    w.link("Link valid?", "Save the files", 0)
    w.link("Link valid?", "Stop: Build result", 1)
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    _ready_tail(w, "Save the files")
    N = None
    w.step("READ THE INTAKE", "The token finds the onboarding; answers and files are matched to the service's intake items and "
           "the files saved (CORE SUB 66). An unknown link ends in the bottom row.", "Table ops_onboarding, settings.onboarding",
           "input", [["Start", "Read intake", "Find the onboarding", "Match the answers", "Link valid?", "Save the files", N, N],
                     [N, N, N, N, N, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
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
    run_sub(w, "Find the onboarding", "CORE_SUB_63")
    code(w, "Add the tick", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.onboarding = B; ctx.stop = !B ? 'no onboarding for ' + ctx.record_id : !ctx.tick ? 'unknown check' : '';
  if (B && ctx.tick) { const t = new Set(String(B.owner_checks || '').split(',').map(x => x.trim()).filter(Boolean)); t.add(ctx.tick); B.owner_checks = Array.from(t).join(','); }
  delete ctx.store_result; return { json: ctx }; });
""")
    if_(w, "Valid?", "={{ !$json.stop }}")
    noop(w, "Tick added", notes="Lane node: on to the shared status step.")
    code(w, "Stop: Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: ctx.stop }; ctx.path = 'check:' + ctx.stop; return { json: ctx }; });")
    run_sub(w, "Stop: Write run log", "CORE_SUB_62")
    code(w, "Stop: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for a bad tick.")
    w.chain("Start", "Read the tick", "Find the onboarding", "Add the tick", "Valid?")
    w.link("Valid?", "Tick added", 0)
    w.link("Valid?", "Stop: Build result", 1)
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    _ready_tail(w, "Tick added")
    N = None
    w.step("READ THE TICK", "Contract signed or advance paid, for one onboarding. A bad one ends in the bottom row.",
           "settings.onboarding.owner_checks, Table ops_onboarding", "input",
           [["Start", "Read the tick", "Find the onboarding", "Add the tick", "Valid?", "Tick added", N, N],
            [N, N, N, N, N, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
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
    code(w, "Write reminder", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx._each;
  ctx.onboarding = B; ctx.record_id = B.record_key;
  ctx.draft_request = { template_key: 'ops2_reminder', to_name: B.name, fields: { service: B.service, missing_items: B._missing.map(x => `- ${x.label}`).join('\n'), intake_link: B.intake_link || '' } };
  return { json: ctx }; });
""")
    last = _send_block(w, "", "Write reminder", "ctx.onboarding.email")
    code(w, "Save reminder", r"""
return $input.all().map((item) => { const ctx = item.json; const B = ctx.onboarding; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = ok ? { action: 'update', table: 'onboarding', data: { record_key: B.record_key, reminder_count: String(B._attempt), last_reminder_at: ctx.now, updated_at: ctx.now } }
    : """ + NOOP("onboarding") + r""";
  ctx.result = { onboarding_key: B.record_key, reminder: B._attempt, missing: B._missing.map(x => x.key), send_status: st, outcome: ok ? 'sent' : 'waiting',
    text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Write reminder")
    w.chain(last, "Save reminder", "Save it", "Return")
    w.step("WRITE AND SEND", "Only the missing items; approved unless switched off; sent.", "settings.templates.ops2_reminder", "write",
           [["Start", "Write reminder", "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send"],
            [None, None, None, None, None, "Sends by itself", "Skip approval", None]], grid=True)
    w.step("SAVE", "Reminder count and time.", "Table ops_onboarding", "write", [["Save reminder", "Save it", "Return"]])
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
    code(w, "Not now: Build result", r"""
return $input.all().map((item) => { const ctx = Object.assign({}, item.json);
  ctx.result = { status: 'not now', reason: ctx.not_now, today: ctx.today_local }; ctx.path = 'remind:not now'; ctx.record_id = ctx.today_local;
  delete ctx.store_request; return { json: ctx }; });
""")
    run_sub(w, "Not now: Write run log", "CORE_SUB_62")
    code(w, "Not now: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List waiting customers", "CORE_SUB_63")
    code(w, "Prepare", STATUS_JS + r"""
const ctx = Object.assign({}, $input.first().json); const O = ctx.settings.onboarding || {};
const items = ((ctx.store_result || {}).rows || []).filter(B => B.welcome_sent_at).map(B => Object.assign({}, B, { reminder_count: Number(B.reminder_count || 0),
  _missing: statusOf(B, O).missing })).filter(B => B._missing.length);
ctx.due_request = { mode: 'calendar_days', items, days: O.reminder_days || [2, 4, 7, 10], anchor_field: 'welcome_sent_at', attempts_field: 'reminder_count',
  last_field: 'last_reminder_at', inbound_field: '_none', business: ctx.settings.business, now: ctx.now };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
""")
    run_sub(w, "Who is due?", "CORE_SUB_57")
    code(w, "Plan the run", r"""
const ctx = $input.first().json; const d = ctx.due || {};
const keep = ['record_key', 'name', 'email', 'service', 'intake_link', '_missing', '_attempt'];
ctx.due_list = (d.due || []).map(r => Object.fromEntries(keep.map(k => [k, r[k]])));
ctx.summary = { today: d.today, due: ctx.due_list.length, waiting: (d.waiting || []).length, all_used: (d.escalate || []).map(x => x.record_key) };
delete ctx.due; delete ctx.due_request;
return [{ json: ctx }];
""")
    if_(w, "Anyone due?", "={{ ($json.due_list || []).length > 0 }}")
    code(w, "One item per customer", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.due_list.map((B) => ({ json: Object.assign({}, slim, { _each: B }) }));
""")
    run_sub(w, "Remind one customer", "OPS2_SUB_14", each=True)
    noop(w, "Nobody due", notes="Lane node: no reminder due today.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Plan the run').first().json);
let sent = []; try { sent = $('Remind one customer').all().map(x => x.json.result).filter(Boolean); } catch (e) { sent = []; }
ctx.alert = ctx.summary.all_used.length ? { kind: 'info', title: 'Intake still not complete after every reminder', text: ctx.summary.all_used.join(', ') } : { skip: true };
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { sent }); ctx.path = 'remind:done'; ctx.record_id = ctx.today_local; delete ctx.due_list;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List waiting customers", 0)
    w.link("Working time?", "Not now: Build result", 1)
    w.chain("Not now: Build result", "Not now: Write run log", "Not now: Return")
    w.chain("List waiting customers", "Prepare", "Who is due?", "Plan the run", "Anyone due?")
    w.link("Anyone due?", "One item per customer", 0)
    w.link("Anyone due?", "Nobody due", 1)
    w.chain("One item per customer", "Remind one customer", "Build result")
    w.link("Nobody due", "Build result")
    w.chain("Build result", "Tell the owner", "Write run log", "Return")
    N = None
    w.step("CHECK THE DAY", "Only on a working day, in business hours. Otherwise the bottom row ends the run.", "settings.business",
           "logic", [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Not now: Build result", "Not now: Write run log", "Not now: Return"]],
           grid=True)
    w.step("WHO IS DUE", "Customers still missing intake items. CORE SUB 57: a reminder on the set days after the welcome.",
           "Table ops_onboarding, settings.onboarding.reminder_days", "logic",
           [["List waiting customers", "Prepare", "Who is due?", "Plan the run", "Anyone due?"]])
    w.step("REMIND", "OPS2 SUB 14 once per due customer.", "OPS2 SUB 14", "write",
           [["One item per customer", "Remind one customer"], [N, "Nobody due"]], grid=True)
    w.step("FINISH", "The owner hears about customers who got every reminder and are still not complete. Result and a run-log row.",
           "settings.alert, Table core_run_log", "logic", [["Build result", "Tell the owner", "Write run log", "Return"]])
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
    return {"make": lambda w: form_trigger(w, f"Intake form: {service}", path, f"{service}: what we need from you",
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
    commit = {"make": lambda w: webhook(w, "Commitment from a system", "ops2-commitment", respond="onReceived", auth=True),
              "channel": "commitment", "what": "Another system reports a commitment (a quote accepted, a deal won, a first payment)",
              "needs": "Header Auth 'AutoFlow Intake Key'"}
    ticks = {"make": lambda w: form_trigger(w, "Owner form: ready check", "ops2-check", "Ready-to-start check",
                                            "Tick one item of a customer's ready-to-start list.",
                                            [{"fieldLabel": "Customer", "requiredField": True, "placeholder": "The customer key, for example CU-name@company.com"},
                                             {"fieldLabel": "Check", "fieldType": "dropdown", "requiredField": True,
                                              "fieldOptions": {"values": [{"option": c["label"]} for c in ONBOARDING["owner_checks"]]}}]),
             "channel": "form", "what": "The owner ticks contract signed or advance paid", "needs": "Nothing"}
    daily = {"make": lambda w: schedule(w, "Each working morning", "15 11 * * 1-5", notes="11:15 Monday to Friday (instance time zone)."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    forms = [_intake_form(sv, ONBOARDING["form_paths"][sv]) for sv in SERVICES]
    subs = [sub10(base), sub15(base), sub11(base), sub12(base), sub14(base), sub13(base)]
    m1 = main("OPS2_MAIN_01", "OPS2 MAIN 01 New Customer", SYSTEM,
              "When a customer signs (owner form, or a commitment from another system) sends the welcome pack and one intake "
              "form after approval.", FOLDER, s, "OPS2_SUB_10", [owner_form, commit], "ops2-main01-test",
              "Body: {name, email, service, owner, now}.")
    m2 = main("OPS2_MAIN_02", "OPS2 MAIN 02 Intake", SYSTEM,
              "Runs when a customer fills the intake form: saves answers and files, works out what is missing, opens the project "
              "with its tasks when the customer's part is complete.", FOLDER, s, "OPS2_SUB_11", forms, "ops2-main02-test",
              "Body: {token, fields: {key: value}, files: [{item, name}], now}.")
    m3 = main("OPS2_MAIN_03", "OPS2 MAIN 03 Owner Check", SYSTEM,
              "The owner ticks contract signed or advance paid; when every input and check is in, the customer is ready to start.",
              FOLDER, s, "OPS2_SUB_12", [ticks], "ops2-main03-test", "Body: {customer_key, check, now}.")
    m4 = main("OPS2_MAIN_04", "OPS2 MAIN 04 Reminder Run", SYSTEM,
              "Each working morning reminds customers about the intake items still missing (only those).",
              FOLDER, s, "OPS2_SUB_13", [daily], "ops2-main04-test", "Body: {now}.")
    return subs + [m1, m2, m3, m4]
