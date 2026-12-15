"""
sup1.py - SUP-1 Status questions answered (TUC sheet v1, wave 2).

Expert method: a good agent first finds the exact order, booking or project. If the customer has more than one and gave
no number, they ask which one instead of guessing. They read the live status and answer in plain words: where it is,
what happens next and by when. If it is late, they say so, say why if known, and give the new date. If the system has no
answer, they say they are checking and pass it on.
  SUP1 MAIN 01 Status Question  a status ticket handed over by SUP-2 (or the test webhook) -> SUP1 SUB 10
  SUP1 SUB 10 Answer Status     reads the person's items (orders, bookings, projects); a number in the message picks one
                                (only if it is theirs); several and no number: a fixed question; one: the owner's template
                                filled from the record (CORE 54), approval (CORE 55), send (CORE 56); no record, a stale
                                record or a late one with no new date: the ticket's owner gets a note (CORE 61)
Status, dates and tracking links come only from the record. Orders live in ops_orders (OPS-3 fills it later), bookings in
sal_bookings, projects in ops_projects with their tasks in ops_tasks.
"""
from lib import WF, code, if_, noop, run_sub, start, switch, webhook
from sysbase import settings_for, main, FMT_TIME_JS

SYSTEM = "SUP-1"
FOLDER = "Blueprint / SUP-1 Status Questions Answered"
TABLES = {"orders": "ops_orders", "bookings": "sal_bookings", "projects": "ops_projects", "tasks": "ops_tasks", "tickets": "sup_tickets"}

STATUS = {
    "number_patterns": {"order": r"#?\b([A-Z]{1,3}\d{3,7})\b"},
    "order_words": {"placed": "has been received and is being prepared", "packed": "is packed and will leave our warehouse soon",
                    "shipped": "is on its way", "out_for_delivery": "is out for delivery today", "delivered": "was delivered",
                    "cancelled": "was cancelled"},
    "open_order_statuses": ["placed", "packed", "shipped", "out_for_delivery"],
    "stale_hours": 72,
    "_doc": "number_patterns: how an order number looks (the first group is the number). order_words: the plain words for each "
            "status. stale_hours: a record not updated for this long goes to a person instead of the customer.",
}

TEMPLATES = {
    "sup1_order": "Hi {name},\n\nYour order {order_no} {status_words}.{date_line}{late_line}{tracking_line}\n\n{signature}",
    "sup1_order_subject": "Your order {order_no}",
    "sup1_booking": "Hi {name},\n\nYour {service} visit is booked for {when}.{confirm_line}\n\nIf you need to change it, just reply to this message.\n\n{signature}",
    "sup1_booking_subject": "Your visit on {when}",
    "sup1_project": "Hi {name},\n\nYour project {project} is under way. The next step is {next_task}, planned for {next_date}.\n\n{signature}",
    "sup1_project_subject": "Your project: next step",
    "sup1_which": "Hi {name},\n\nThank you for your message. We found more than one item open for you:\n\n{item_lines}\n\nWhich one would you like an update on? Just reply with its number.\n\n{signature}",
    "sup1_which_subject": "Which one do you mean?",
}

FIND_JS = FMT_TIME_JS + r"""
// The customer's items from every work-item table. Only their own items: a number that belongs to someone else is
// treated as not found (never another customer's status).
const low = (x) => String(x || '').trim().toLowerCase();
const ctx = Object.assign({}, $('Read the question').first().json); const C = ctx.settings.status || {}; const em = low(ctx.q.email);
const orders = ($('List orders').first().json.store_result || {}).rows || [];
const bookings = ($('List bookings').first().json.store_result || {}).rows || [];
const projects = ($('List projects').first().json.store_result || {}).rows || [];
const tasks = ($input.first().json.store_result || {}).rows || [];
const now = Date.parse(ctx.now); const tz = (ctx.settings.business || {}).timezone;
const mine = [];
for (const o of orders) if (low(o.customer_email) === em) mine.push({ kind: 'order', key: o.record_key, label: `order ${o.record_key} (placed ${fmtDate(o.placed_at, tz)})`, open: (C.open_order_statuses || []).includes(o.status), row: o });
for (const b of bookings) if (low(b.email) === em && b.status === 'booked' && Date.parse(b.start) > now) mine.push({ kind: 'booking', key: b.record_key, label: `${b.service || 'visit'} on ${fmtTime(b.start, tz)}`, open: true, row: b });
for (const p of projects) if (low(String(p.customer_key || '').replace(/^CU-/, '')) === em && p.status !== 'closed') {
  const next = tasks.filter(t => t.project_key === p.record_key && t.status !== 'done').sort((a, b) => String(a.due_date).localeCompare(String(b.due_date)))[0];
  mine.push({ kind: 'project', key: p.record_key, label: `project ${p.name}`, open: true, row: p, next }); }
let pick = null, reason = '';
const nums = Object.values(C.number_patterns || {}).flatMap(re => Array.from(String(ctx.q.text || '').toUpperCase().matchAll(new RegExp(re, 'g'))).map(m => m[1]));
if (nums.length) {
  pick = mine.find(x => nums.includes(String(x.key).toUpperCase())) || null;
  reason = pick ? 'number given' : 'number not found for this customer';
} else {
  const open = mine.filter(x => x.open);
  if (open.length === 1) { pick = open[0]; reason = 'their only open item'; }
  else if (open.length > 1) reason = 'more than one open item';
  else reason = mine.length ? 'nothing open' : 'no record';
}
ctx.items = mine.map(x => ({ kind: x.kind, key: x.key, label: x.label, open: x.open })); ctx.pick = pick; ctx.find_reason = reason; ctx.numbers = nums;
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
"""

DECIDE_JS = FMT_TIME_JS + r"""
// answer: one item with a usable status. ask: several open items and no number. owner: no record, a number that is not
// theirs, a stale record, or a late order with no new date in the record (the system has no answer).
const ctx = $input.first().json; const C = ctx.settings.status || {}; const now = Date.parse(ctx.now); const tz = (ctx.settings.business || {}).timezone;
const P = ctx.pick; let next = 'owner', note = '';
if (!P) { next = ctx.find_reason === 'more than one open item' ? 'ask' : 'owner'; note = ctx.find_reason; }
else if (P.kind === 'order') {
  const o = P.row; const stale = o.status !== 'delivered' && o.status !== 'cancelled' && o.updated_at && now - Date.parse(o.updated_at) > (C.stale_hours || 72) * 3600e3;
  const late = !['delivered', 'cancelled'].includes(o.status) && o.expected_at && Date.parse(o.expected_at) < now;
  if (!(C.order_words || {})[o.status]) note = 'unknown status: ' + o.status;
  else if (stale) note = `record not updated since ${o.updated_at}`;
  else if (late && !(o.new_expected_at && Date.parse(o.new_expected_at) >= now)) note = `late (expected ${o.expected_at}) and no new date in the record`;
  else {
    next = 'answer';
    const dateLine = o.status === 'delivered' && o.delivered_at ? ` on ${fmtDate(o.delivered_at, tz)}` :
      (o.status === 'cancelled' ? '' : (o.new_expected_at || o.expected_at) ? `\n\nExpected delivery: ${fmtDate(o.new_expected_at || o.expected_at, tz)}.` : '');
    ctx.draft_request = { template_key: 'sup1_order', to_name: ctx.q.name, optional_fields: ['date_line', 'late_line', 'tracking_line'], fields: {
      order_no: o.record_key, status_words: C.order_words[o.status] + (o.status === 'shipped' && o.courier ? ` with ${o.courier}` : ''),
      date_line: o.status === 'delivered' ? dateLine.trim() ? ` ${dateLine.trim()}` : '' : dateLine,
      late_line: late ? `\n\nIt is running later than we first said${o.delay_reason ? ' (' + o.delay_reason + ')' : ''}. Sorry for the wait.` : '',
      tracking_line: o.tracking_link && !['delivered', 'cancelled'].includes(o.status) ? `\n\nTrack it here: ${o.tracking_link}` : '' } };
    ctx.answer_facts = { status: o.status, dates: [o.delivered_at, o.new_expected_at || o.expected_at].filter(Boolean), link: o.tracking_link || '' };
  }
} else if (P.kind === 'booking') {
  const b = P.row; next = 'answer';
  ctx.draft_request = { template_key: 'sup1_booking', to_name: ctx.q.name, optional_fields: ['confirm_line'], fields: { service: b.service || 'your', when: fmtTime(b.start, tz),
    confirm_line: b.confirmed_at ? ' You confirmed it already, thank you.' : '' } };
  ctx.answer_facts = { status: 'booked', dates: [b.start], link: '' };
} else if (P.kind === 'project') {
  if (!P.next) note = 'project has no open task';
  else { next = 'answer'; ctx.draft_request = { template_key: 'sup1_project', to_name: ctx.q.name, fields: { project: P.row.name, next_task: P.next.title, next_date: fmtDate(P.next.due_date, tz) } };
    ctx.answer_facts = { status: 'open', dates: [P.next.due_date], link: '' }; }
}
if (next === 'ask') ctx.draft_request = { template_key: 'sup1_which', to_name: ctx.q.name, fields: { item_lines: ctx.items.filter(x => x.open).map(x => '- ' + x.label).join('\n') } };
ctx.next = next; ctx.owner_note = note;
return [{ json: ctx }];
"""


def sub10(base):
    w = WF("SUP1_SUB_10", "SUP1 SUB 10 Answer Status", "SUB", SYSTEM,
           "Answers a 'where is my ...' question from the record: finds the customer's order, booking or project (a number "
           "picks one; several and no number: asks which), writes the answer from the record only, approval, send. No record, "
           "a stale record or a late order with no new date goes to the ticket's owner.",
           folder=FOLDER, tables=["ops_orders", "sal_bookings", "ops_projects", "ops_tasks", "sup_tickets", "core_run_log"])
    start(w)
    code(w, "Read the question", r"""
// From SUP-2: ctx.message, ctx.person and ctx.ticket. From the test webhook: raw = { name, email, text, ticket_key }.
return $input.all().map((item) => { const ctx = item.json; const m = ctx.message || {}; const r = ctx.raw || {};
  ctx.q = { name: (m.sender || {}).name || r.name || '', email: String((m.sender || {}).email || r.email || '').toLowerCase(), text: m.text || r.text || '',
    ticket_key: (ctx.ticket || {}).ticket_key || r.ticket_key || '', owner: (ctx.ticket || {}).owner || r.owner || '' };
  ctx.record_id = ctx.q.ticket_key || ctx.q.email;
  ctx.store_request = { action: 'list', table: 'orders', limit: 100000 };
  return { json: ctx }; });
""")
    run_sub(w, "List orders", "CORE_SUB_63")
    code(w, "Ask for bookings", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'bookings', where: [{ field: 'status', value: 'booked' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List bookings", "CORE_SUB_63")
    code(w, "Ask for projects", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'projects', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List projects", "CORE_SUB_63")
    code(w, "Ask for tasks", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'tasks', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List tasks", "CORE_SUB_63")
    code(w, "Find the item", FIND_JS)
    code(w, "Decide", DECIDE_JS)
    switch(w, "Answer, ask or owner?", "={{ $json.next }}", ["answer", "ask", "owner"], fallback=False)
    noop(w, "Ask which one", notes="Lane node: several open items and no number. The fixed question goes the same way as an answer.")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Message to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: ctx.q.email, subject: ctx.draft.subject, text: ctx.draft.text }; ctx.draft.needs_approval = true; return { json: ctx }; });
""")
    run_sub(w, "Approve", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    run_sub(w, "Send", "CORE_SUB_56")
    code(w, "Save on the ticket", r"""
// Answered: first reply time on the ticket; a delivered or cancelled order closes it. Asked: the ticket stays open.
return $input.all().map((item) => { const ctx = item.json; const st = (ctx.sent || {}).status || ''; const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  const closes = ctx.next === 'answer' && ctx.pick && ctx.pick.kind === 'order' && ['delivered', 'cancelled'].includes(ctx.pick.row.status);
  ctx.store_request = ok && ctx.q.ticket_key ? { action: 'update', table: 'tickets', data: Object.assign({ record_key: ctx.q.ticket_key, first_reply_at: ctx.now, updated_at: ctx.now }, closes ? { status: 'closed' } : {}) }
    : { action: 'find', table: 'tickets', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.result = { action: ctx.next, item: ctx.pick ? ctx.pick.key : '', kind: ctx.pick ? ctx.pick.kind : '', why: ctx.find_reason, items: ctx.items.map(x => x.key),
    send_status: st, facts: ctx.answer_facts || null, text: ctx.test_mode ? ctx.draft.text : undefined };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Note for the owner", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.alert = { kind: 'info', title: `Status question for ${ctx.q.owner || 'the team'}`, text: `${ctx.q.name || ctx.q.email} (ticket ${ctx.q.ticket_key || 'none'}): ${ctx.owner_note}. They asked: "${String(ctx.q.text).slice(0, 300)}"` };
  ctx.result = { action: 'owner', item: ctx.pick ? ctx.pick.key : '', kind: ctx.pick ? ctx.pick.kind : '', why: ctx.owner_note, items: ctx.items.map(x => x.key), send_status: '', facts: null };
  return { json: ctx }; });
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    for prefix in ("", "Owner: "):
        code(w, f"{prefix}Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.path = 'status:' + ctx.result.action; "
             "delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });")
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the question", "List orders", "Ask for bookings", "List bookings", "Ask for projects", "List projects",
            "Ask for tasks", "List tasks", "Find the item", "Decide", "Answer, ask or owner?")
    w.link("Answer, ask or owner?", "Write the message", 0)
    w.link("Answer, ask or owner?", "Ask which one", 1)
    w.link("Ask which one", "Write the message")
    w.link("Answer, ask or owner?", "Note for the owner", 2)
    w.chain("Write the message", "Message to send", "Approve", "Approved?", "Send", "Save on the ticket", "Save it", "Build result", "Write run log", "Return")
    w.chain("Note for the owner", "Tell the owner", "Owner: Build result", "Owner: Write run log", "Owner: Return")
    N = None
    w.step("READ", "The question, and every order, booking, project and task (CORE SUB 63).",
           "Tables ops_orders, sal_bookings, ops_projects, ops_tasks", "input",
           [["Start", "Read the question", "List orders", "Ask for bookings", "List bookings", "Ask for projects", "List projects", "Ask for tasks", "List tasks"]])
    w.step("FIND AND DECIDE", "Only the customer's own items. A number picks one; one open item is the one; several: ask; "
           "none, stale, or late with no new date: the owner.", "settings.status", "logic",
           [["Find the item", "Decide", "Answer, ask or owner?", N], [N, N, N, "Ask which one"]], grid=True)
    w.step("ANSWER OR HAND OVER", "Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent "
           "(CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason.",
           "settings.templates.sup1_*, settings.alert, Table sup_tickets", "write",
           [["Write the message", "Message to send", "Approve", "Approved?", "Send", "Save on the ticket", "Save it", "Build result", "Write run log", "Return"],
            ["Note for the owner", "Tell the owner", N, N, N, N, N, "Owner: Build result", "Owner: Write run log", "Owner: Return"]], grid=True)
    return w


def build_sup1(base):
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, status=STATUS)
    s["business"] = dict(base["business"], name="Kaveri Home Store", industry="Online store", signature="Team Kaveri Home Store")
    hook = {"make": lambda w: webhook(w, "Status ticket", "sup1-status", respond="onReceived", auth=True),
            "channel": "handoff", "what": "A status ticket handed over (SUP-2 calls SUP1 SUB 10 directly; this is for other tools)",
            "needs": "Header Auth 'AutoFlow Intake Key'"}
    subs = [sub10(base)]
    m1 = main("SUP1_MAIN_01", "SUP1 MAIN 01 Status Question", SYSTEM,
              "Answers a 'where is my order / booking / project' question from the record, asks which one when there are "
              "several, and passes it to the owner when the record has no answer.", FOLDER, s, "SUP1_SUB_10", [hook],
              "sup1-main01-test", "Body: {name, email, text, ticket_key, owner, now}.")
    return subs + [m1]
