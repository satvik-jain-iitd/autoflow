"""
sup5.py - SUP-5 Feedback and reviews (TUC sheet v1, wave 2).

Expert method: a customer-experience manager asks every customer, at the right moment (a day after the visit or the
delivery), one rating question with room for a comment. Every low score gets a personal reply within a day. Every
customer, happy or not, gets the same invitation to leave a public review: Google does not allow a business to
discourage negative reviews or to ask only happy customers, and nothing is given in return for a review. Public reviews
get a reply (thanks, or an apology and an offline next step). Themes are counted each month.
  SUP5 MAIN 01 Ask Run        each working morning -> SUP5 SUB 10
  SUP5 MAIN 02 Rating         the customer's rating form (one link each) -> SUP5 SUB 12
  SUP5 MAIN 03 Review Replies a new public review (posted by a review alert or a polling tool) -> SUP5 SUB 13
  SUP5 SUB 10 Ask Run         completed items (visits attended, orders delivered, projects closed) a day old; CORE 57;
                              never twice inside the gap; SUP5 SUB 11 once per customer
  SUP5 SUB 11 Ask One         the rating link and the SAME review link for everyone (CORE 54/55/56)
  SUP5 SUB 12 Save Rating     score and comment, a theme by rules; a low score opens a ticket in SUP-2's table and tells
                              the owner (CORE 61)
  SUP5 SUB 13 Reply to Review a reply drafted from the owner's templates (CORE 54); a person approves every public reply
                              (CORE 55); only then is it posted (ALT: Google Business Profile through HTTP Request)
Tables: sup_feedback, sup_reviews; reads sal_bookings, ops_orders, ops_projects; writes sup_tickets.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, token, form_trigger, http, webhook
from sysbase import settings_for, main, TZ_JS, FORM_PAGE

SYSTEM = "SUP-5"
FOLDER = "Blueprint / SUP-5 Feedback and Reviews"
TABLES = {"feedback": "sup_feedback", "reviews": "sup_reviews", "bookings": "sal_bookings", "orders": "ops_orders",
          "projects": "ops_projects", "tickets": "sup_tickets"}

FEEDBACK = {
    "delay_days": 1, "max_days_after": 30, "min_days_between_asks": 60, "low_score_line": 3, "max_per_run": 100,
    "review_link": "", "form_path": "sup5-rating",
    "themes": {"waiting time": r"\bwait(ed|ing)?\b|\blate\b|\bdelay|\bslow\b|\btook (too )?long",
               "staff": r"\brude\b|\bstaff\b|\breceptionist\b|\bpolite\b|\bfriendly\b|\bbehaviou?r",
               "price": r"\bprice|\bexpensive|\bcost|\bcharges?\b|\bbill\b|\bvalue for money",
               "quality": r"\bquality\b|\bbroke|\bdamaged|\bpoor\b|\bdefect|\bworks? (well|great)",
               "delivery": r"\bdeliver|\bcourier|\bpackag|\barriv",
               "cleanliness": r"\bclean|\bdirty|\bhygien",
               "communication": r"\bcall(ed)? back\b|\breply|\brespon|\bupdate|\binformed\b|\bcommunicat"},
    "complaint_owner": "",
    "_doc": "delay_days: when to ask after the visit or delivery. max_days_after: older work is never asked about, also not on the first day this runs. min_days_between_asks: never ask the same customer again "
            "inside this gap. review_link: your public review link (Google: Business Profile, Ask for reviews); the SAME link "
            "goes to everyone. low_score_line: this score or lower opens a ticket. complaint_owner: who gets those tickets "
            "(empty: SUP-2's routing for complaints).",
}

TEMPLATES = {
    "sup5_ask": "Hi {name},\n\nThank you for {what}. How did we do? One question, ten seconds: {rating_link}\n\n"
                "If you have a minute, you can also review us publicly here: {review_link}\n\n{signature}",
    "sup5_ask_subject": "How did we do?",
    "sup5_review_thanks": "Thank you, {reviewer}, for your kind words. We are glad you had a good experience and look forward to seeing you again. - {business}",
    "sup5_review_sorry": "{reviewer}, we are sorry to hear this. We would like to make it right: please call or write to us at {contact} so we can talk it through. - {business}",
}

NOOP = lambda t: "{ action: 'find', table: '" + t + "', where: [{ field: 'record_key', value: '__none__' }] }"


def _approve_send(w, from_node, to_expr, auto_flag_js):
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Prepare the message", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(""" + auto_flag_js + r""") || (ctx.draft.risk_flags || []).length > 0; return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, "Skip: no yes needed", notes="Lane node: the owner switched this message to send without approval.")
    noop(w, "Skip: go to send", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, "Send the message", "CORE_SUB_56")
    w.chain(from_node, "Write the message", "Prepare the message", "Ask a person?")
    w.link("Ask a person?", "Ask the approver", 0)
    w.link("Ask a person?", "Skip: no yes needed", 1)
    w.chain("Ask the approver", "Apply the answer", "Send the message")
    w.chain("Skip: no yes needed", "Skip: go to send", "Send the message")


# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("SUP5_SUB_11", "SUP5 SUB 11 Ask One", "SUB", SYSTEM,
           "Asks one customer how it went: the rating link (one per customer) and the same public review link everyone gets.",
           folder=FOLDER, tables=["sup_feedback"])
    start(w)
    token(w, "Make private code")
    code(w, "Collect the facts", r"""
return $input.all().map((item) => { const ctx = item.json; const X = ctx._each; const F = ctx.settings.feedback || {};
  const base = String((ctx.settings.intake || {}).base_url || '').replace(/\/$/, '');
  ctx.ask = X; ctx.record_id = X.feedback_key;
  ctx.draft_request = { template_key: 'sup5_ask', to_name: X.name, fields: { what: { booking: 'visiting us', order: 'your order', project: 'working with us' }[X.kind] || 'choosing us',
    rating_link: `${base}/form/${F.form_path || 'sup5-rating'}?token=${ctx.token}`, review_link: F.review_link || '' } };
  return { json: ctx }; });
""")
    _approve_send(w, "Collect the facts", "ctx.ask.email", "((ctx.settings.feedback || {}).auto_send === true)")
    code(w, "List what to save", r"""
// A row per ask, so nobody is asked twice. asked_at only when it went out. No row when nobody answered the approval in time, or in
// a dry run outside test mode: this customer was not asked, so the next morning run takes them again.
return $input.all().map((item) => { const ctx = item.json; const X = ctx.ask; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  const keep = ok || (st !== 'dry_run' && (ctx.approval || {}).decision !== 'timed_out');
  ctx.store_request = !keep ? { action: 'find', table: 'feedback', where: [{ field: 'record_key', value: '__none__' }] } : { action: 'insert', table: 'feedback', data: { record_key: X.feedback_key, customer_key: X.customer_key, email: X.email, name: X.name, work_item: X.item_key,
    kind: X.kind, completed_at: X.completed_at, asked_at: ok ? ctx.now : '', ask_status: st, token: ctx.token, review_link_sent: ok && (ctx.settings.feedback || {}).review_link ? 'yes' : '' } };
  ctx.result = { feedback_key: X.feedback_key, email: X.email, item: X.item_key, asked: ok, review_link_in_text: !!((ctx.settings.feedback || {}).review_link) && String(ctx.draft.text).includes((ctx.settings.feedback || {}).review_link),
    token: ctx.test_mode ? ctx.token : undefined, send_status: st };
  return { json: ctx }; });
""")
    run_sub(w, "Save the question", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make private code", "Collect the facts")
    w.chain("Send the message", "List what to save", "Save the question", "Return")
    w.here = {"from": "The morning run hands over one customer at a time.", "job": "We ask one customer how it went, with one short question.",
              "person": ["Write one short question to the customer.", "Send it after a yes, and note the date."], "back": "The result goes back: asked or not.",
              "example": "A customer of the dental clinic came to a visit yesterday.", "people": "A person approves each message, unless the owner switched that off."}
    w.example = {"case": "sup5_ask", "call": 0}
    N = None
    w.step("WRITE THE QUESTION",
           ["The message asks for a score from 1 to 5.", "It has a private link, made for this customer only.", "It also has the link to our public reviews, and everyone gets the same one."],
           "settings.feedback (form_path, review_link), settings.templates.sup5_ask (CORE SUB 54), settings.intake.base_url.",
           "logic", [["Start", "Make private code", "Collect the facts", "Write the message", "Prepare the message"]],
           like="You write a short thank-you card with one question.",
           comes_in=["One customer: {in._each.name}, {in._each.email}."], card=["The subject line is \"{out.outbound.subject}\"", "The message starts: \"{out.draft.text|line:2|sentence}\""])
    w.step("GET A YES AND SEND IT",
           ["A person reads it first, unless the owner switched that off.", "After a yes, it goes to the customer by email.", "We save a row, so we do not ask about the same visit twice."],
           "settings.feedback.auto_send, CORE SUB 55, CORE SUB 56. Table sup_feedback.",
           "write", [["Ask a person?", "Ask the approver", "Apply the answer", "Send the message", "List what to save", "Save the question", "Return"], [N, "Skip: no yes needed", "Skip: go to send", N, N, N, N]], grid=True,
           like="You show the card to your boss, post it, and write down the date.",
           card=["Was it sent? {out.result.send_status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}.", "Saved in our list: {rows_added.0.row.record_key}."])
    return w


PREP_JS = TZ_JS + r"""
// Completed items: visits attended, orders delivered, projects closed. One ask per customer: the newest item. Never a
// customer asked inside min_days_between_asks (any row in sup_feedback with asked_at counts).
const ctx = Object.assign({}, $input.first().json); const F = ctx.settings.feedback || {}; const now = Date.parse(ctx.now);
const low = (x) => String(x || '').trim().toLowerCase();
const bookings = ($('List bookings').first().json.store_result || {}).rows || [];
const orders = ($('List orders').first().json.store_result || {}).rows || [];
const projects = ($('List projects').first().json.store_result || {}).rows || [];
const fb = (ctx.store_result || {}).rows || [];
const items = [];
for (const b of bookings) if (b.outcome === 'attended' && b.email) items.push({ kind: 'booking', item_key: b.record_key, email: low(b.email), name: b.name || '', customer_key: b.person_key || low(b.email), completed_at: b.outcome_at || b.end });
for (const o of orders) if (o.status === 'delivered' && o.customer_email) items.push({ kind: 'order', item_key: o.record_key, email: low(o.customer_email), name: o.customer_name || '', customer_key: low(o.customer_email), completed_at: o.delivered_at });
for (const p of projects) if (p.status === 'closed') { const em = low(String(p.customer_key || '').replace(/^CU-/, '')); if (em) items.push({ kind: 'project', item_key: p.record_key, email: em, name: String(p.name || '').split(':')[0], customer_key: p.customer_key, completed_at: p.closed_at || p.created_at }); }
const askedItems = new Set(fb.map(r => r.work_item));
const lastAsk = {}; for (const r of fb) if (r.asked_at) { const e = low(r.email); if (!lastAsk[e] || r.asked_at > lastAsk[e]) lastAsk[e] = r.asked_at; }
const gap = (F.min_days_between_asks || 60) * 864e5; const waitMs = (F.delay_days ?? 1) * 864e5;
const best = {}; const skipped = { too_old: 0, too_soon: 0, asked_recently: 0, already_asked: 0 };
for (const x of items) {
  if (askedItems.has(x.item_key)) { skipped.already_asked++; continue; }
  if (!x.completed_at || now - Date.parse(x.completed_at) < waitMs) { skipped.too_soon++; continue; }
  if (now - Date.parse(x.completed_at) > (F.max_days_after || 30) * 864e5) { skipped.too_old++; continue; }
  if (lastAsk[x.email] && now - Date.parse(lastAsk[x.email]) < gap) { skipped.asked_recently++; continue; }
  if (!best[x.email] || x.completed_at > best[x.email].completed_at) best[x.email] = x;
}
ctx.to_ask = Object.values(best).slice(0, F.max_per_run || 100).map(x => Object.assign(x, { feedback_key: 'FB-' + x.item_key }));
ctx.summary = { items: items.length, to_ask: ctx.to_ask.length, skipped };
delete ctx.store_result; delete ctx.store_request;
return [{ json: ctx }];
"""


def sub10(base):
    w = WF("SUP5_SUB_10", "SUP5 SUB 10 Ask Run", "SUB", SYSTEM,
           "Each working morning: customers whose visit, order or project was completed a day ago and who were not asked inside "
           "the gap get one ask (SUP5 SUB 11). Never the same customer twice inside the gap.", folder=FOLDER,
           tables=["sal_bookings", "ops_orders", "ops_projects", "sup_feedback", "core_run_log"])
    start(w)
    code(w, "Check the day", TZ_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const biz = (ctx.settings || {}).business || {};
  const ms = Date.parse(ctx.now); ctx.today_local = localOf(ms, biz.timezone).ymd;
  ctx.not_now = inBusinessHours(ms, biz) ? '' : 'outside business hours';
  ctx.store_request = { action: 'list', table: 'bookings', limit: 100000 }; return { json: ctx }; });
""")
    if_(w, "Working time?", "={{ !$json.not_now }}")
    code(w, "Build result (not now)", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'not now', reason: ctx.not_now }; "
         "ctx.path = 'ask:not now'; ctx.record_id = ctx.today_local; delete ctx.store_request; return { json: ctx }; });")
    run_sub(w, "Write run log (not now)", "CORE_SUB_62")
    code(w, "Return (not now)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List bookings", "CORE_SUB_63")
    code(w, "Ask for orders", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'orders', where: [{ field: 'status', value: 'delivered' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List orders", "CORE_SUB_63")
    code(w, "Ask for projects", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'projects', where: [{ field: 'status', value: 'closed' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List projects", "CORE_SUB_63")
    code(w, "Ask for old answers", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'feedback', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List old answers", "CORE_SUB_63")
    code(w, "Choose who to ask", PREP_JS)
    if_(w, "Anyone to ask?", "={{ ($json.to_ask || []).length > 0 }}")
    code(w, "Take each customer", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.to_ask.map((X) => ({ json: Object.assign({}, slim, { _each: X }) }));
""")
    run_sub(w, "Ask one customer", "SUP5_SUB_11", each=True)
    noop(w, "Skip: nobody to ask", notes="Lane node: nobody due today.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Choose who to ask').first().json);
// Live, a message waits for a person's yes, and this run goes on after the first answer: asked lists only what was done by then.
let asked = []; try { asked = $('Ask one customer').all().map(x => x.json.result).filter(Boolean); } catch (e) { asked = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { asked }); ctx.path = 'ask:' + ctx.summary.to_ask; ctx.record_id = ctx.today_local; delete ctx.to_ask;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List bookings", 0)
    w.link("Working time?", "Build result (not now)", 1)
    w.chain("Build result (not now)", "Write run log (not now)", "Return (not now)")
    w.chain("List bookings", "Ask for orders", "List orders", "Ask for projects", "List projects", "Ask for old answers", "List old answers", "Choose who to ask", "Anyone to ask?")
    w.link("Anyone to ask?", "Take each customer", 0)
    w.link("Anyone to ask?", "Skip: nobody to ask", 1)
    w.chain("Take each customer", "Ask one customer", "Build result")
    w.link("Skip: nobody to ask", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "The morning run asks us to look for new customers to ask.", "job": "We find customers whose visit or order is done, and ask each one how it went.",
              "person": ["Check that the office is open.", "Look for visits, orders and projects that are done.", "Send one short question to each customer."],
              "back": "The result goes back: who was asked, and who was left out.", "example": "A customer of the dental clinic came to a visit yesterday.",
              "people": "A person approves each message, unless the owner switched that off."}
    w.example = {"case": "sup5_ask", "call": 0}
    N = None
    w.step("CHECK THE DAY", ["We write to customers only in working hours.", "At other times the bottom row ends the run, and nobody is asked."], "settings.business (hours, timezone, holidays).",
           "logic", [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Build result (not now)", "Write run log (not now)", "Return (not now)"]], grid=True,
           like="You look at the calendar and the clock before you write to anyone.", comes_in=["The morning run, on {in.now|when}."],
           card=["Is it working time? {out.not_now|say:=Yes, the office is open;*=No, the office is closed}. The date is {out.today_local|day}."])
    w.step("CHOOSE WHO TO ASK",
           ["We look for visits, orders and projects that are done.", "We wait a little first, so the customer has time to see how it went.", "Nobody is asked again too soon, or twice about the same thing."],
           "Tables sal_bookings, ops_orders, ops_projects, sup_feedback. settings.feedback: delay_days, min_days_between_asks, max_per_run.",
           "logic", [["List bookings", "Ask for orders", "List orders", "Ask for projects", "List projects", "Ask for old answers", "List old answers", "Choose who to ask"]],
           like="You go through yesterday's diary and pick the names.", card=["Things that are done: {out.summary.items}. Customers to ask today: {out.summary.to_ask}.", "The first is {out.to_ask.0.name}, about a {out.to_ask.0.kind}."])
    w.step("ASK EACH ONE", ["Each customer gets one message, and nobody waits for the others.", "If there is nobody to ask, we only write the result.", "At the end we write one line in the log book."],
           "SUP5 SUB 11 once per customer, CORE SUB 62.", "write",
           [["Anyone to ask?", "Take each customer", "Ask one customer", N, "Build result", "Write run log", "Return"], [N, "Skip: nobody to ask", N, N, N, N, N]], grid=True,
           like="You write a card to each name on your list.", card=["Messages written: {out.result.asked|count}.", "Was the first one sent? {out.result.asked.0.send_status|say:dry_run=No, this is a test run, so nothing is really sent;sent=Yes;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
def sub12(base):
    w = WF("SUP5_SUB_12", "SUP5 SUB 12 Save Rating", "SUB", SYSTEM,
           "Saves a customer's rating and comment, gives the comment a theme by rules, and for a low score opens a ticket in "
           "SUP-2's table and tells the owner.", folder=FOLDER, tables=["sup_feedback", "sup_tickets", "core_run_log"])
    start(w)
    code(w, "Read the rating", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  ctx.rating = { token: String(r.token || '').trim(), score: Number(String(r.score ?? r['How did we do? (1 to 5)'] ?? r.Score ?? '').replace(/[^0-9]/g, '')), comment: String(r.comment ?? r['Anything to add?'] ?? r.Comment ?? '').trim().slice(0, 2000) };
  ctx.store_request = { action: 'find', table: 'feedback', where: [{ field: 'token', value: ctx.rating.token || '__none__' }] };
  return { json: ctx }; });
""")
    run_sub(w, "Find the question", "CORE_SUB_63")
    code(w, "Look at the score", r"""
// Theme: the first theme whose words are in the comment. Low score: open a ticket (SUP-2's table) and tell the owner.
return $input.all().map((item) => { const ctx = item.json; const F = ctx.settings.feedback || {}; const T = ctx.settings.triage || {}; const R = ctx.rating;
  const row = ((ctx.store_result || {}).rows || [])[0] || null;
  ctx.fb = row; ctx.stop = !row ? 'invalid link' : !(R.score >= 1 && R.score <= 5) ? 'no score' : row.score ? 'already rated' : '';
  if (!ctx.stop) {
    const theme = Object.entries(F.themes || {}).find(([k, re]) => new RegExp(re, 'i').test(R.comment));
    ctx.theme = theme ? theme[0] : (R.comment ? 'other' : '');
    ctx.low = R.score <= (F.low_score_line || 3);
    const owner = F.complaint_owner || ((T.routing || {}).complaint || [])[0] || '';
    const tk = 'FBT-' + row.record_key;
    ctx.ticket = ctx.low ? { record_key: tk, ticket_key: tk, person_key: row.customer_key, channel: 'feedback', received_at: ctx.now, sender_email: row.email, subject: `Low rating ${R.score}/5`,
      message: R.comment || `(no comment) rating ${R.score}/5 for ${row.work_item}`, status: 'open', topic: 'complaint', intent: 'complaint', urgency: 'normal', owner,
      reply_by: new Date(Date.parse(ctx.now) + 24 * 3600e3).toISOString(), thread_count: '1', decided_by: 'rules', updated_at: ctx.now } : null;
    const ups = [{ action: 'update', table: 'feedback', data: { record_key: row.record_key, score: String(R.score), comment: R.comment, theme: ctx.theme, answered_at: ctx.now, ticket_key: ctx.low ? tk : '' } }];
    if (ctx.low) ups.push({ action: 'insert', table: 'tickets', data: ctx.ticket });
    ctx._ups = ups;
    ctx.alert = ctx.low ? { kind: 'info', title: `Low rating: ${R.score}/5`, text: `${row.name || row.email} (${row.kind} ${row.work_item}): "${R.comment.slice(0, 300) || 'no comment'}". Ticket ${tk} for ${owner || 'the team'}; please call within a day.` } : { skip: true };
  }
  // The page that the customer sees after the form.
  ctx.page = !ctx.stop ? { title: 'Thank you', text: 'We have your answer, and our team reads every one.' } : ctx.stop === 'already rated' ? { title: 'Thank you', text: 'We have your answer already.' }
    : ctx.stop === 'no score' ? { title: 'One thing is missing', text: 'Please go back and pick a number from 1 to 5.' } : { title: 'This link does not work', text: 'Please open the link in our message once more.' };
  delete ctx.store_result;
  return { json: ctx }; });
""")
    if_(w, "Is the answer good?", "={{ !$json.stop }}")
    code(w, "List what to save", "const ctx = $input.first().json; return ctx._ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));")
    run_sub(w, "Save the score", "CORE_SUB_63", each=True)
    code(w, "Take one note", "return [{ json: $('Look at the score').first().json }];", notes="Back to one item after the saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    for end in ("", " (stop)"):
        code(w, f"Build result{end}", "return $input.all().map((item) => { const ctx = item.json; ctx.result = ctx.stop ? { status: ctx.stop } : "
             "{ status: 'saved', score: ctx.rating.score, theme: ctx.theme, low: ctx.low, ticket: ctx.ticket ? ctx.ticket.ticket_key : '' }; "
             "ctx.path = 'rating:' + ctx.result.status; delete ctx._ups; delete ctx.store_request; return { json: ctx }; });")
        run_sub(w, f"Write run log{end}", "CORE_SUB_62")
        code(w, f"Return{end}", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the rating", "Find the question", "Look at the score", "Is the answer good?")
    w.link("Is the answer good?", "List what to save", 0)
    w.link("Is the answer good?", "Build result (stop)", 1)
    w.chain("Build result (stop)", "Write run log (stop)", "Return (stop)")
    w.chain("List what to save", "Save the score", "Take one note", "Tell the owner", "Build result", "Write run log", "Return")
    N = None
    w.here = {"from": "A customer answers our question with a score.", "job": "We save the score, and an unhappy customer goes to the owner.",
              "person": ["Read the score and what the customer wrote.", "Save it, and tell the owner if the score is low."], "back": "The result goes back: the score, and the ticket if there is one.",
              "example": "A customer of the dental clinic gives a low score.", "people": "A person calls each unhappy customer. This workflow does not answer them."}
    w.example = {"case": "sup5_rating", "call": 0}
    N = None
    w.step("READ THE SCORE", ["The private link tells us which customer this is.", "The words show what it is about, such as staff or waiting time.", "A wrong link, no score or a second answer ends in the bottom row."],
           "Table sup_feedback, by token. settings.feedback: themes, low_score_line.", "logic",
           [["Start", "Read the rating", "Find the question", "Look at the score", "Is the answer good?", N, N, N], [N, N, N, N, N, "Build result (stop)", "Write run log (stop)", "Return (stop)"]], grid=True,
           like="You open the card and read what the customer wrote.", comes_in=["A form with the score {in.raw.How did we do? (1 to 5)}: \"{in.raw.Anything to add?}\""],
           card=["It is from {out.fb.name}, about {out.theme}.", "Is it a low score? {out.low|yesno}."])
    w.step("SAVE IT, TELL THE OWNER", ["We save the score and the words.", "A low score opens a support ticket, with a time to answer by.", "The owner gets a message and should call the customer.", "A good score is only saved."],
           "Tables sup_feedback, sup_tickets. CORE SUB 61 (alert), CORE SUB 62.", "write", [["List what to save", "Save the score", "Take one note", "Tell the owner", "Build result", "Write run log", "Return"]],
           like="You write the score in the book, and call the owner if it is bad.", card=["Saved: a score of {out.result.score}.", "The ticket is with {out.ticket.owner}, to be answered by {out.ticket.reply_by|when}."])
    return w


# ---------------------------------------------------------------------------------------------------------------
def sub13(base):
    w = WF("SUP5_SUB_13", "SUP5 SUB 13 Reply to Review", "SUB", SYSTEM,
           "Drafts a reply to one public review from the owner's templates, has a person approve it, and only then posts it "
           "(ALT: Google Business Profile). Nothing is posted without approval.", folder=FOLDER, tables=["sup_reviews"],
           credentials=["ALT Google Business Profile: OAuth2 'AutoFlow Google Business'"])
    start(w)
    code(w, "Read the review", r"""
// 4 or 5 stars: thanks. 3 or less: an apology and an offline next step. The model is not used: a public reply is a fact the
// business stands behind.
// Google sends starRating as a word (FIVE), the reviewer as {displayName} and the words as comment.
const WORDS = { one: 1, two: 2, three: 3, four: 4, five: 5 };
const stars = (x) => WORDS[String(x ?? '').trim().toLowerCase()] || Number(x || 0);
const who = (x) => (String((x && typeof x === 'object' ? x.displayName || x.name : x) || '').trim() || 'there').split(' ')[0];
return $input.all().map((item) => { const ctx = item.json; const R = ctx._each || ctx.raw || {}; const b = ctx.settings.business || {};
  if (!String(R.review_id || R.reviewId || '').trim()) throw new Error('SUP5 SUB 13: no review_id in the review');
  ctx.review = { review_id: String(R.review_id || R.reviewId || ''), rating: stars(R.rating ?? R.starRating ?? R.stars ?? R.score), reviewer: who(R.reviewer || R.author), text: String(R.text || R.comment || '') };
  if (!(ctx.review.rating >= 1 && ctx.review.rating <= 5)) throw new Error('SUP5 SUB 13: no star rating from 1 to 5 in the review');
  ctx.record_id = ctx.review.review_id;
  ctx.draft_request = { template_key: ctx.review.rating >= 4 ? 'sup5_review_thanks' : 'sup5_review_sorry', to_name: ctx.review.reviewer,
    fields: { reviewer: ctx.review.reviewer, contact: (ctx.settings.feedback || {}).contact || (ctx.settings.send || {}).reply_to || b.name } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the reply", "CORE_SUB_54")
    code(w, "Mark for a yes", "return $input.all().map((item) => { const ctx = item.json; ctx.draft.needs_approval = true; "
         "ctx.outbound = { channel: 'review', to: ctx.review.review_id, text: ctx.draft.text }; return { json: ctx }; });",
         notes="Every public reply is approved by a person. There is no switch for this.")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    if_(w, "Did they say yes?", "={{ ($json.approval || {}).decision === 'approved' }}")
    code(w, "Prepare the post", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.post = { review_id: ctx.review.review_id, comment: (ctx.approval || {}).final_text || ctx.draft.text,
  live: !ctx.settings.dry_run && !ctx.test_mode && !!(ctx.settings.feedback || {}).gbp_location }; return { json: ctx }; });
""")
    if_(w, "Post for real?", "={{ $json.post.live === true }}",
        notes="False in a dry run or a test, or when no Google location is set: the approved reply is only saved.")
    http(w, "Post on Google", "PUT",
         "={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.feedback.gbp_location + '/reviews/' + $json.post.review_id + '/reply' }}",
         body="={{ JSON.stringify({ comment: $json.post.comment }) }}", auth="oAuth2Api",
         notes="ALT. Google Business Profile API: reply to a review. Credential: OAuth2 'AutoFlow Google Business'.")
    noop(w, "Skip: save only", notes="Lane node: a dry run, a test, or no Google location.")
    code(w, "List what to save", r"""
const ctx = Object.assign({}, $('Prepare the post').first().json); let posted = false; try { const g = $('Post on Google').first(); posted = !!g && !(g.json || {}).error; } catch (e) { posted = false; }
ctx.store_request = { action: 'insert', table: 'reviews', data: { record_key: ctx.review.review_id + '-' + Date.parse(ctx.now).toString(36), review_id: ctx.review.review_id, rating: String(ctx.review.rating),
  text: ctx.review.text, reply_draft: ctx.post.comment, reply_status: posted ? 'posted' : 'approved_not_posted', approved_by: (ctx.approval || {}).by || '', posted_at: posted ? ctx.now : '' } };
// The owner said yes and thinks the reply is online. When it is not, a person puts it there.
ctx.alert = posted || ctx.settings.dry_run ? { skip: true } : { kind: 'info', title: 'A review reply is not online yet', text: `${ctx.post.live ? 'Google did not take our reply' : 'No Google page is set up here'}, so please post it yourself. ` +
  `It answers the review of ${ctx.review.rating} stars by ${ctx.review.reviewer}:\n\n${ctx.post.comment}` };
ctx.result = { review_id: ctx.review.review_id, approval: (ctx.approval || {}).decision, reply_status: posted ? 'posted' : 'approved_not_posted', text: ctx.test_mode ? ctx.post.comment : undefined };
return [{ json: ctx }];
""")
    run_sub(w, "Save the reply", "CORE_SUB_63")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    code(w, "List what to save (no)", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'insert', table: 'reviews', data: { record_key: ctx.review.review_id + '-' + Date.parse(ctx.now).toString(36), review_id: ctx.review.review_id, rating: String(ctx.review.rating),
    text: ctx.review.text, reply_draft: ctx.draft.text, reply_status: 'not_approved: ' + ((ctx.approval || {}).decision || 'no answer'), approved_by: '', posted_at: '' } };
  ctx.result = { review_id: ctx.review.review_id, approval: (ctx.approval || {}).decision || 'no answer', reply_status: 'not posted' };
  return { json: ctx }; });
""")
    run_sub(w, "Save the reply (no)", "CORE_SUB_63")
    code(w, "Return (no)", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending: nothing posted.")
    w.chain("Start", "Read the review", "Write the reply", "Mark for a yes", "Ask the approver", "Did they say yes?")
    w.link("Did they say yes?", "Prepare the post", 0)
    w.link("Did they say yes?", "List what to save (no)", 1)
    w.chain("List what to save (no)", "Save the reply (no)", "Return (no)")
    w.chain("Prepare the post", "Post for real?")
    w.link("Post for real?", "Post on Google", 0)
    w.link("Post for real?", "Skip: save only", 1)
    w.link("Post on Google", "List what to save")
    w.link("Skip: save only", "List what to save")
    w.chain("List what to save", "Save the reply", "Tell the owner", "Return")
    N = None
    w.here = {"from": "Someone writes a public review about the business.", "job": "We write a reply, and post it only after a person says yes.",
              "person": ["Read the review and write a short reply.", "Show it to the owner, and post it after a yes."], "back": "The result goes back: posted, saved only, or turned down.",
              "example": "Pia Das gives two stars because of a long wait.", "people": "A person approves every public reply. Nobody can switch that off."}
    w.example = {"case": "sup5_review", "call": 0}
    N = None
    w.step("WRITE A REPLY", ["A good review gets a thank-you.", "A bad review gets a sorry, and a way to talk to us.", "The words come from the owner, and no AI is used."],
           "settings.templates.sup5_review_thanks, sup5_review_sorry (CORE SUB 54). settings.feedback.contact.", "logic", [["Start", "Read the review", "Write the reply", "Mark for a yes"]],
           like="You read the review and write a kind answer.", comes_in=["A review of {in.raw.rating} stars from {in.raw.reviewer}: \"{in.raw.text}\""], card=["Our reply starts: \"{out.draft.text|sentence}\""])
    w.step("GET A YES AND POST IT", ["The owner reads the reply and says yes or no.", "After a yes, it goes on Google, if Google is set up here.", "If the reply cannot go online, we save it and tell the owner.", "After a no, the bottom row saves it and nothing is posted."],
           "CORE SUB 55. ALT: Google Business Profile, OAuth2 'AutoFlow Google Business', settings.feedback.gbp_location. Table sup_reviews (CORE SUB 63). CORE SUB 61 (alert).", "write",
           [["Ask the approver", "Did they say yes?", "Prepare the post", "Post for real?", "Post on Google", "List what to save", "Save the reply", "Tell the owner", "Return"], [N, N, N, N, "Skip: save only", N, N, N, N], [N, N, "List what to save (no)", "Save the reply (no)", "Return (no)", N, N, N, N]], grid=True,
           like="You show the answer to your boss, and then put it online.", card=["The owner's answer: {out.result.approval}.", "Is it on Google? {out.result.reply_status|say:posted=Yes;approved_not_posted=No, it is only saved, since this is a test run;not posted=No, the owner said no}."])
    return w


def build_sup5(base, triage):
    # review_link: a demo address under example.com; each client puts its own Google review link here.
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, feedback=dict(FEEDBACK, review_link="https://review.example.com/brightsmile", gbp_location="", contact=""),
                     triage={"routing": triage["routing"]},
                     intake={"base_url": "", "_doc": "The public address of this n8n, for the rating link."})
    daily = {"make": lambda w: schedule(w, "Each working morning", "25 11 * * 1-6", notes="11:25 Monday to Saturday (time zone of the business, in the workflow settings)."),
             "channel": "schedule", "what": "A schedule each working morning", "needs": "Nothing"}
    rating = {"make": lambda w: form_trigger(w, "Rating form", "sup5-rating", "How did we do?", "One question. Thank you!",
                                             [{"fieldLabel": "How did we do? (1 to 5)", "fieldType": "dropdown", "requiredField": True,
                                               "fieldOptions": {"values": [{"option": str(i)} for i in (5, 4, 3, 2, 1)]}},
                                              {"fieldLabel": "Anything to add?", "fieldType": "textarea"},
                                              {"fieldType": "hiddenField", "fieldName": "token"}]),
              "channel": "form", "what": "The customer's rating form", "needs": "settings.intake.base_url"}
    reviews = {"make": lambda w: webhook(w, "New review", "sup5-review", respond="onReceived", auth=True),
               "channel": "review", "what": "A new public review, posted by a review alert or a polling tool as {review_id, rating, reviewer, text}",
               "needs": "Header Auth 'AutoFlow Intake Key'"}
    subs = [sub11(base), sub10(base), sub12(base), sub13(base)]
    m1 = main("SUP5_MAIN_01", "SUP5 MAIN 01 Ask Run", SYSTEM,
              "Each working morning asks customers whose visit, order or project finished a day ago how it went, with the same "
              "public review link for everyone; never the same customer twice inside the gap.", FOLDER, s, "SUP5_SUB_10", [daily],
              "sup5-main01-test", "Body: {now}.",
              reader={
                  "story": {"job": "Each working morning we ask new customers how it went.", "person": ["Start each working morning, at the same time.", "Ask the feedback desk to find who can be asked today.", "The desk sends one short question to each of them."],
                            "example": "A customer of the dental clinic came to a visit yesterday.", "people": "A person approves each message, unless the owner switched that off."},
                  "case": "sup5_ask", "title": "START EACH MORNING", "desk": "Run the feedback desk", "like": "You begin this job at the same time each working morning.",
                  "what": ["A clock starts this workflow each morning from Monday to Saturday.", "It goes by the clock of the business, not of the server."], "needs": "Schedule Trigger, cron 25 11 * * 1-6.",
                  "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE FEEDBACK DESK", "like": "You ask someone to go through yesterday's diary.",
                           "what": ["We start a note with the time and all the settings.", "The desk finds the customers and writes to them.", "Its result comes back here at the end."],
                           "card": ["Customers to ask: {out.result.to_ask}. Messages written: {out.result.asked|count}."]}})
    m2 = main("SUP5_MAIN_02", "SUP5 MAIN 02 Rating", SYSTEM,
              "Saves a customer's rating; a low score opens a ticket and tells the owner.", FOLDER, s, "SUP5_SUB_12", [rating],
              "sup5-main02-test", "Body: {token, score, comment, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "A customer gives us a score, and we act fast if it is low.", "person": ["Take the short form from the customer.", "Pass it to the score desk, which saves it and tells the owner."],
                            "example": "A customer of the dental clinic gives a low score.", "people": "A person calls each unhappy customer. This workflow does not answer them."},
                  "case": "sup5_rating", "title": "TAKE THE SCORE", "desk": "Run the score desk", "like": "You take the card back from the customer.",
                  "what": ["Our message has a link to a very short form.", "The customer picks a score and can add a few words."], "needs": "Form Trigger, path sup5-rating, with the hidden field token.",
                  "comes_in": ["The score {in.How did we do? (1 to 5)}: \"{in.Anything to add?}\""], "card": ["The form goes on as it came, with the score {out.How did we do? (1 to 5)}."],
                  "hand": {"title": "HAND OVER TO THE SCORE DESK", "like": "You pass the card to the person who keeps the scores.",
                           "what": ["We start a note with the form and all the settings.", "The desk saves the score, and tells the owner if it is low.", "The customer sees a page with a thank-you.", "Its result comes back here at the end."],
                           "card": ["The desk's result: {out.result.status}, a score of {out.result.score}.", "Was it low? {out.result.low|yesno}. The words are about {out.result.theme}."]}})
    m3 = main("SUP5_MAIN_03", "SUP5 MAIN 03 Review Replies", SYSTEM,
              "Drafts a reply to a new public review; a person approves every one before it is posted (Google is ALT).", FOLDER, s,
              "SUP5_SUB_13", [reviews], "sup5-main03-test", "Body: {review_id, rating, reviewer, text, now}.",
              reader={
                  "story": {"job": "When a new public review comes in, we write a reply for the owner to approve.", "person": ["Take the new review from the tool that watches for them.", "Ask the review desk to write a reply and post it after a yes."],
                            "example": "Pia Das gives two stars because of a long wait.", "people": "A person approves every public reply. Nobody can switch that off."},
                  "case": "sup5_review", "title": "TAKE THE REVIEW", "desk": "Run the review desk", "like": "You see a new review about the shop online.",
                  "what": ["Another tool watches for new reviews and passes them to us.", "It sends the stars, the name and the words."], "needs": "Webhook POST sup5-review, Header Auth 'AutoFlow Intake Key'.",
                  "comes_in": ["A review of {in.body.rating} stars from {in.body.reviewer}."], "card": ["The review goes on as it came: \"{out.body.text}\""],
                  "hand": {"title": "HAND OVER TO THE REVIEW DESK", "like": "You pass the review to the person who writes the replies.",
                           "what": ["We start a note with the review and all the settings.", "The desk writes a reply and asks for a yes.", "Its result comes back here at the end."],
                           "card": ["The owner's answer: {out.result.approval}. The reply is {out.result.reply_status|say:posted=on Google;approved_not_posted=saved, not posted;not posted=not posted}."]}})
    return subs + [m1, m2, m3]
