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
from sysbase import settings_for, main, TZ_JS

SYSTEM = "SUP-5"
FOLDER = "Blueprint / SUP-5 Feedback and Reviews"
TABLES = {"feedback": "sup_feedback", "reviews": "sup_reviews", "bookings": "sal_bookings", "orders": "ops_orders",
          "projects": "ops_projects", "tickets": "sup_tickets"}

FEEDBACK = {
    "delay_days": 1, "min_days_between_asks": 60, "low_score_line": 3, "max_per_run": 100,
    "review_link": "", "form_path": "sup5-rating",
    "themes": {"waiting time": r"\bwait(ed|ing)?\b|\blate\b|\bdelay|\bslow\b|\btook (too )?long",
               "staff": r"\brude\b|\bstaff\b|\breceptionist\b|\bpolite\b|\bfriendly\b|\bbehaviou?r",
               "price": r"\bprice|\bexpensive|\bcost|\bcharges?\b|\bbill\b|\bvalue for money",
               "quality": r"\bquality\b|\bbroke|\bdamaged|\bpoor\b|\bdefect|\bworks? (well|great)",
               "delivery": r"\bdeliver|\bcourier|\bpackag|\barriv",
               "cleanliness": r"\bclean|\bdirty|\bhygien",
               "communication": r"\bcall(ed)? back\b|\breply|\brespon|\bupdate|\binformed\b|\bcommunicat"},
    "complaint_owner": "",
    "_doc": "delay_days: when to ask after the visit or delivery. min_days_between_asks: never ask the same customer again "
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
    code(w, "Message to send", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.outbound = { channel: 'email', to: """ + to_expr + r""", subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !(""" + auto_flag_js + r""") || (ctx.draft.risk_flags || []).length > 0; return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, "Approve", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, "Sends by itself", notes="Lane node: the owner switched this message to send without approval.")
    noop(w, "Skip approval", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, "Send", "CORE_SUB_56")
    w.chain(from_node, "Write the message", "Message to send", "Ask a person?")
    w.link("Ask a person?", "Approve", 0)
    w.link("Ask a person?", "Sends by itself", 1)
    w.chain("Approve", "Approved?", "Send")
    w.chain("Sends by itself", "Skip approval", "Send")


# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("SUP5_SUB_11", "SUP5 SUB 11 Ask One", "SUB", SYSTEM,
           "Asks one customer how it went: the rating link (one per customer) and the same public review link everyone gets.",
           folder=FOLDER, tables=["sup_feedback"])
    start(w)
    token(w, "Make rating token")
    code(w, "Write the ask", r"""
return $input.all().map((item) => { const ctx = item.json; const X = ctx._each; const F = ctx.settings.feedback || {};
  const base = String((ctx.settings.intake || {}).base_url || '').replace(/\/$/, '');
  ctx.ask = X; ctx.record_id = X.feedback_key;
  ctx.draft_request = { template_key: 'sup5_ask', to_name: X.name, fields: { what: { booking: 'visiting us', order: 'your order', project: 'working with us' }[X.kind] || 'choosing us',
    rating_link: `${base}/form/${F.form_path || 'sup5-rating'}?token=${ctx.token}`, review_link: F.review_link || '' } };
  return { json: ctx }; });
""")
    _approve_send(w, "Write the ask", "ctx.ask.email", "((ctx.settings.feedback || {}).auto_send === true)")
    code(w, "Save the ask", r"""
// A row per ask, saved whatever happened, so the gap rule sees it. asked_at only when it went out.
return $input.all().map((item) => { const ctx = item.json; const X = ctx.ask; const st = (ctx.sent || {}).status || '';
  const ok = st === 'sent' || (ctx.test_mode === true && st === 'dry_run');
  ctx.store_request = { action: 'insert', table: 'feedback', data: { record_key: X.feedback_key, customer_key: X.customer_key, email: X.email, name: X.name, work_item: X.item_key,
    kind: X.kind, completed_at: X.completed_at, asked_at: ok ? ctx.now : '', ask_status: st, token: ctx.token, review_link_sent: ok && (ctx.settings.feedback || {}).review_link ? 'yes' : '' } };
  ctx.result = { feedback_key: X.feedback_key, email: X.email, item: X.item_key, asked: ok, review_link_in_text: !!((ctx.settings.feedback || {}).review_link) && String(ctx.draft.text).includes((ctx.settings.feedback || {}).review_link),
    token: ctx.test_mode ? ctx.token : undefined, send_status: st };
  return { json: ctx }; });
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    w.chain("Start", "Make rating token", "Write the ask")
    w.chain("Send", "Save the ask", "Save it", "Return")
    w.step("ASK", "The rating link (its own token) and the same review link for everyone; approved unless switched off; sent.",
           "settings.feedback, settings.templates.sup5_ask", "write",
           [["Start", "Make rating token", "Write the ask", "Write the message", "Message to send", "Ask a person?", "Approve", "Approved?", "Send"],
            [None, None, None, None, None, None, "Sends by itself", "Skip approval", None]], grid=True)
    w.step("SAVE", "One feedback row per ask.", "Table sup_feedback", "write", [["Save the ask", "Save it", "Return"]])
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
const best = {}; const skipped = { too_soon: 0, asked_recently: 0, already_asked: 0 };
for (const x of items) {
  if (askedItems.has(x.item_key)) { skipped.already_asked++; continue; }
  if (!x.completed_at || now - Date.parse(x.completed_at) < waitMs) { skipped.too_soon++; continue; }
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
    code(w, "Not now: Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.result = { status: 'not now', reason: ctx.not_now }; "
         "ctx.path = 'ask:not now'; ctx.record_id = ctx.today_local; delete ctx.store_request; return { json: ctx }; });")
    run_sub(w, "Not now: Write run log", "CORE_SUB_62")
    code(w, "Not now: Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending outside working time.")
    run_sub(w, "List bookings", "CORE_SUB_63")
    code(w, "Ask for orders", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'orders', where: [{ field: 'status', value: 'delivered' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List orders", "CORE_SUB_63")
    code(w, "Ask for projects", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'projects', where: [{ field: 'status', value: 'closed' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List projects", "CORE_SUB_63")
    code(w, "Ask for feedback rows", "return $input.all().map((item) => { const ctx = item.json; ctx.store_request = { action: 'list', table: 'feedback', limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List feedback", "CORE_SUB_63")
    code(w, "Who to ask", PREP_JS)
    if_(w, "Anyone?", "={{ ($json.to_ask || []).length > 0 }}")
    code(w, "One item per customer", r"""
const ctx = $input.first().json; const slim = { system: ctx.system, channel: ctx.channel, settings: ctx.settings, test_mode: ctx.test_mode, now: ctx.now, started_at: ctx.started_at };
return ctx.to_ask.map((X) => ({ json: Object.assign({}, slim, { _each: X }) }));
""")
    run_sub(w, "Ask one customer", "SUP5_SUB_11", each=True)
    noop(w, "Nobody to ask", notes="Lane node: nobody due today.")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $('Who to ask').first().json);
let asked = []; try { asked = $('Ask one customer').all().map(x => x.json.result).filter(Boolean); } catch (e) { asked = []; }
ctx.result = Object.assign({ status: 'done' }, ctx.summary, { asked }); ctx.path = 'ask:' + asked.length; ctx.record_id = ctx.today_local; delete ctx.to_ask;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Check the day", "Working time?")
    w.link("Working time?", "List bookings", 0)
    w.link("Working time?", "Not now: Build result", 1)
    w.chain("Not now: Build result", "Not now: Write run log", "Not now: Return")
    w.chain("List bookings", "Ask for orders", "List orders", "Ask for projects", "List projects", "Ask for feedback rows", "List feedback", "Who to ask", "Anyone?")
    w.link("Anyone?", "One item per customer", 0)
    w.link("Anyone?", "Nobody to ask", 1)
    w.chain("One item per customer", "Ask one customer", "Build result")
    w.link("Nobody to ask", "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.step("CHECK THE DAY", "Only in business hours. Otherwise the bottom row ends the run.", "settings.business", "logic",
           [["Start", "Check the day", "Working time?", N, N, N], [N, N, N, "Not now: Build result", "Not now: Write run log", "Not now: Return"]], grid=True)
    w.step("WHO TO ASK", "Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap.",
           "Tables sal_bookings, ops_orders, ops_projects, sup_feedback; settings.feedback", "logic",
           [["List bookings", "Ask for orders", "List orders", "Ask for projects", "List projects", "Ask for feedback rows", "List feedback", "Who to ask", "Anyone?"]])
    w.step("ASK", "SUP5 SUB 11 once per customer.", "SUP5 SUB 11", "write", [["One item per customer", "Ask one customer"], [N, "Nobody to ask"]], grid=True)
    w.step("FINISH", "Result and a run-log row.", "Table core_run_log", "logic", [["Build result", "Write run log", "Return"]])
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
    run_sub(w, "Find the ask", "CORE_SUB_63")
    code(w, "Theme and score", r"""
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
  delete ctx.store_result;
  return { json: ctx }; });
""")
    if_(w, "Valid?", "={{ !$json.stop }}")
    code(w, "Rows to save", "const ctx = $input.first().json; return ctx._ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));")
    run_sub(w, "Save", "CORE_SUB_63", each=True)
    code(w, "One item", "return [{ json: $('Theme and score').first().json }];", notes="Back to one item after the saves.")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    for prefix in ("", "Stop: "):
        code(w, f"{prefix}Build result", "return $input.all().map((item) => { const ctx = item.json; ctx.result = ctx.stop ? { status: ctx.stop } : "
             "{ status: 'saved', score: ctx.rating.score, theme: ctx.theme, low: ctx.low, ticket: ctx.ticket ? ctx.ticket.ticket_key : '' }; "
             "ctx.path = 'rating:' + ctx.result.status; delete ctx._ups; delete ctx.store_request; return { json: ctx }; });")
        run_sub(w, f"{prefix}Write run log", "CORE_SUB_62")
        code(w, f"{prefix}Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the rating", "Find the ask", "Theme and score", "Valid?")
    w.link("Valid?", "Rows to save", 0)
    w.link("Valid?", "Stop: Build result", 1)
    w.chain("Stop: Build result", "Stop: Write run log", "Stop: Return")
    w.chain("Rows to save", "Save", "One item", "Tell the owner", "Build result", "Write run log", "Return")
    N = None
    w.step("READ", "The token finds the ask; a theme from the comment's words; low score -> a ticket. A bad link, no score or a "
           "second rating ends in the bottom row.", "Table sup_feedback, settings.feedback.themes", "logic",
           [["Start", "Read the rating", "Find the ask", "Theme and score", "Valid?", N, N, N],
            [N, N, N, N, N, "Stop: Build result", "Stop: Write run log", "Stop: Return"]], grid=True)
    w.step("SAVE AND TELL", "The rating on the ask; a ticket in sup_tickets (SUP-2 watches its reply-by time); the owner is told.",
           "Tables sup_feedback, sup_tickets, settings.alert", "write",
           [["Rows to save", "Save", "One item", "Tell the owner", "Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
def sub13(base):
    w = WF("SUP5_SUB_13", "SUP5 SUB 13 Reply to Review", "SUB", SYSTEM,
           "Drafts a reply to one public review from the owner's templates, has a person approve it, and only then posts it "
           "(ALT: Google Business Profile). Nothing is posted without approval.", folder=FOLDER, tables=["sup_reviews"],
           credentials=["ALT Google Business Profile: OAuth2 'AutoFlow Google Business'"])
    start(w)
    code(w, "Write the reply", r"""
// 4 or 5 stars: thanks. 3 or less: an apology and an offline next step. The model is not used: a public reply is a fact the
// business stands behind.
return $input.all().map((item) => { const ctx = item.json; const R = ctx._each || ctx.raw || {}; const b = ctx.settings.business || {};
  if (!String(R.review_id || R.reviewId || '').trim()) throw new Error('SUP5 SUB 13: no review_id in the review');
  ctx.review = { review_id: String(R.review_id || R.reviewId || ''), rating: Number(R.rating || 0), reviewer: String(R.reviewer || R.author || 'there').split(' ')[0], text: String(R.text || '') };
  ctx.record_id = ctx.review.review_id;
  ctx.draft_request = { template_key: ctx.review.rating >= 4 ? 'sup5_review_thanks' : 'sup5_review_sorry', to_name: ctx.review.reviewer,
    fields: { reviewer: ctx.review.reviewer, contact: (ctx.settings.feedback || {}).contact || (ctx.settings.send || {}).reply_to || b.name } };
  return { json: ctx }; });
""")
    run_sub(w, "Write the message", "CORE_SUB_54")
    code(w, "Always a person", "return $input.all().map((item) => { const ctx = item.json; ctx.draft.needs_approval = true; "
         "ctx.outbound = { channel: 'review', to: ctx.review.review_id, text: ctx.draft.text }; return { json: ctx }; });",
         notes="Every public reply is approved by a person. There is no switch for this.")
    run_sub(w, "Approve", "CORE_SUB_55")
    if_(w, "Approved?", "={{ ($json.approval || {}).decision === 'approved' }}")
    code(w, "Reply to post", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.post = { review_id: ctx.review.review_id, comment: (ctx.approval || {}).final_text || ctx.draft.text,
  live: !ctx.settings.dry_run && !ctx.test_mode && !!(ctx.settings.feedback || {}).gbp_location }; return { json: ctx }; });
""")
    if_(w, "Post for real?", "={{ $json.post.live === true }}",
        notes="False in a dry run or a test, or when no Google location is set: the approved reply is only saved.")
    http(w, "ALT: Post to Google", "PUT",
         "={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.feedback.gbp_location + '/reviews/' + $json.post.review_id + '/reply' }}",
         body="={{ JSON.stringify({ comment: $json.post.comment }) }}", auth="oAuth2Api",
         notes="ALT. Google Business Profile API: reply to a review. Credential: OAuth2 'AutoFlow Google Business'.")
    noop(w, "Saved only", notes="Lane node: a dry run, a test, or no Google location.")
    code(w, "Save the reply", r"""
const ctx = Object.assign({}, $('Reply to post').first().json); let posted = false; try { const g = $('ALT: Post to Google').first(); posted = !!g && !(g.json || {}).error; } catch (e) { posted = false; }
ctx.store_request = { action: 'insert', table: 'reviews', data: { record_key: ctx.review.review_id + '-' + Date.parse(ctx.now).toString(36), review_id: ctx.review.review_id, rating: String(ctx.review.rating),
  text: ctx.review.text, reply_draft: ctx.post.comment, reply_status: posted ? 'posted' : 'approved_not_posted', approved_by: (ctx.approval || {}).by || '', posted_at: posted ? ctx.now : '' } };
ctx.result = { review_id: ctx.review.review_id, approval: (ctx.approval || {}).decision, reply_status: posted ? 'posted' : 'approved_not_posted', text: ctx.test_mode ? ctx.post.comment : undefined };
return [{ json: ctx }];
""")
    run_sub(w, "Save it", "CORE_SUB_63")
    code(w, "Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending. ctx.result.")
    code(w, "Not approved: save", r"""
return $input.all().map((item) => { const ctx = item.json;
  ctx.store_request = { action: 'insert', table: 'reviews', data: { record_key: ctx.review.review_id + '-' + Date.parse(ctx.now).toString(36), review_id: ctx.review.review_id, rating: String(ctx.review.rating),
    text: ctx.review.text, reply_draft: ctx.draft.text, reply_status: 'not_approved: ' + ((ctx.approval || {}).decision || 'no answer'), approved_by: '', posted_at: '' } };
  ctx.result = { review_id: ctx.review.review_id, approval: (ctx.approval || {}).decision || 'no answer', reply_status: 'not posted' };
  return { json: ctx }; });
""")
    run_sub(w, "Not approved: save it", "CORE_SUB_63")
    code(w, "Not approved: Return", "return $input.all().map((item) => ({ json: { result: item.json.result } }));", notes="Ending: nothing posted.")
    w.chain("Start", "Write the reply", "Write the message", "Always a person", "Approve", "Approved?")
    w.link("Approved?", "Reply to post", 0)
    w.link("Approved?", "Not approved: save", 1)
    w.chain("Not approved: save", "Not approved: save it", "Not approved: Return")
    w.chain("Reply to post", "Post for real?")
    w.link("Post for real?", "ALT: Post to Google", 0)
    w.link("Post for real?", "Saved only", 1)
    w.link("ALT: Post to Google", "Save the reply")
    w.link("Saved only", "Save the reply")
    w.chain("Save the reply", "Save it", "Return")
    N = None
    w.step("DRAFT AND APPROVE", "Thanks for 4-5 stars, an apology and an offline next step for 3 or less (owner templates). A "
           "person approves every public reply. Not approved: saved, never posted (bottom row).", "settings.templates.sup5_review_*",
           "logic", [["Start", "Write the reply", "Write the message", "Always a person", "Approve", "Approved?", N, N, N],
                     [N, N, N, N, N, N, "Not approved: save", "Not approved: save it", "Not approved: Return"]], grid=True)
    w.step("POST", "Posted only when live (not a dry run or a test) and a Google location is set (ALT); else saved only.",
           "ALT Google Business Profile credential, settings.feedback.gbp_location", "write",
           [["Reply to post", "Post for real?", "ALT: Post to Google", N], [N, N, "Saved only", N]], grid=True)
    w.step("SAVE", "The review and its reply.", "Table sup_reviews", "write", [["Save the reply", "Save it", "Return"]])
    return w


def build_sup5(base, triage):
    # review_link: a demo address under example.com; each client puts its own Google review link here.
    s = settings_for(base, SYSTEM, TABLES, TEMPLATES, feedback=dict(FEEDBACK, review_link="https://review.example.com/brightsmile", gbp_location="", contact=""),
                     triage={"routing": triage["routing"]},
                     intake={"base_url": "", "_doc": "The public address of this n8n, for the rating link."})
    daily = {"make": lambda w: schedule(w, "Each working morning", "25 11 * * 1-6", notes="11:25 Monday to Saturday (instance time zone)."),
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
              "sup5-main01-test", "Body: {now}.")
    m2 = main("SUP5_MAIN_02", "SUP5 MAIN 02 Rating", SYSTEM,
              "Saves a customer's rating; a low score opens a ticket and tells the owner.", FOLDER, s, "SUP5_SUB_12", [rating],
              "sup5-main02-test", "Body: {token, score, comment, now}.")
    m3 = main("SUP5_MAIN_03", "SUP5 MAIN 03 Review Replies", SYSTEM,
              "Drafts a reply to a new public review; a person approves every one before it is posted (Google is ALT).", FOLDER, s,
              "SUP5_SUB_13", [reviews], "sup5-main03-test", "Body: {review_id, rating, reviewer, text, now}.")
    return subs + [m1, m2, m3]
