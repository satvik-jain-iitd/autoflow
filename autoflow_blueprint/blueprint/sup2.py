"""
sup2.py - SUP-2 Messages sorted and routed (TUC sheet v1, wave 2).

Expert method: a support lead reads each message once and decides four things: what it is about, how urgent it is, who
the customer is (and how much they matter), and how they feel. Safety issues, outages, legal threats and an angry key
customer jump the queue. A follow-up joins the ticket it belongs to. Each ticket gets one owner, by skill and current
load, and a reply-by time. The customer hears at once that the message arrived and when to expect an answer. Triage
does not try to solve hard cases.
  SUP2 MAIN 01 Support Intake   support form, a forwarded message (webhook) and the support inbox (ALT) -> SUP2 SUB 10
  SUP2 MAIN 02 Reply Clock      every 15 minutes -> SUP2 SUB 11
  SUP2 MAIN 03 Replied          the owner marks a ticket answered (form) -> SUP2 SUB 12
  SUP2 SUB 10 Triage            CORE 51 reads, CORE 52 finds the customer and saves the message; fixed rules label the
                                topic and the urgency, the model (CORE 50) only when the words are not clear; joins an
                                open ticket on the same topic; routing table + least load; acknowledgement (CORE 54/55/56);
                                an urgent ticket alerts its owner at once (CORE 61)
  SUP2 SUB 11 Watch the Clock   alerts before a reply-by time is missed, and again when it is missed
  SUP2 SUB 12 Mark Replied      saves the first reply time
The people are in sal_leads (the same register SAL-1 uses); tickets in sup_tickets (one row per message; the first row of
a ticket carries its owner, reply-by time and status).
CORE 53's prompt is built for sales enquiries (services and details), so support uses its own label prompt through CORE 50.
"""
from lib import WF, code, if_, noop, run_sub, start, schedule, form_trigger, webhook, imap, switch
from sysbase import settings_for, main, FMT_TIME_JS
import sup1
import sup4

SYSTEM = "SUP-2"
FOLDER = "Blueprint / SUP-2 Messages Sorted and Routed"
TABLES = {"leads": "sal_leads", "tickets": "sup_tickets", "orders": "ops_orders", "bookings": "sal_bookings", "projects": "ops_projects",
          "tasks": "ops_tasks", "returns": "sup_returns", "refunds": "fin_refund_requests"}

TRIAGE = {
    "topics": ["status", "complaint", "refund_or_return", "booking_change", "how_to", "billing", "other"],
    "topic_words": {
        "status": r"\bwhere is my\b|\bis my [a-z0-9 ]{1,25} (filed|done|ready|approved|shipped|dispatched)\b|\bhas my [a-z0-9 ]{1,25} been\b|\bstatus of\b|\btrack(ing)?\b|\bnot (yet )?(been )?(delivered|received|arrived|dispatched|shipped)\b|\bwhen will (it|my|the)\b[^.?!]{0,40}\b(arrive|reach|be delivered|be ready|ship)|\bany update on\b|\bupdate on my\b|\b(has|is) (the|my) [a-z0-9 ]{1,30} (moved forward|progressed|processed)\b|\b(refund|application|claim) status\b|\bstill (waiting|not received)\b|\bhasn'?t (arrived|come)\b",
        "refund_or_return": r"\brefund|\breturn (it|this|the|my|them)\b|\bsend (it|this|them|these) back\b|\breplace(ment)?\b|\bexchange\b|\bmoney back\b|\bdamaged\b|\bwrong (item|size|product|colou?r)\b|\bbroken (on arrival|item|product)\b",
        "booking_change": r"\breschedul|\b(change|move|shift) my (appointment|booking|slot|visit|session)\b|\bcancel my (appointment|booking|visit|session)\b|\bpostpone\b|\bprepone\b|\bdifferent (time|slot|date) for my\b",
        "billing": r"\binvoice\b|\bbill(ed|ing)?\b|\bcharged (twice|two times|extra|more)\b|\bdouble charged\b|\bpayment (failed|deducted|debited)\b|\bamount (was )?deducted\b|\bgst (number|invoice|bill)\b|\breceipt\b|\bovercharg",
        "complaint": r"\brude\b|\bworst\b|\bunacceptable\b|\bdisappointed\b|\bnot happy\b|\bcomplain|\bterrible\b|\bhorrible\b|\bbad (service|experience|behaviou?r)\b|\bunprofessional\b|\bwaited (for )?(\d+|over an?|more than an?|almost an?) (minutes?|mins?|hours?)\b|\bkeeps (on )?happening\b|\bhappens every time\b|\b(nobody|no one)\b[^.?!]{0,25}\b(has )?(answered|replied|responded|called back|calls back)\b|\bkeeps? calling\b|\bplease stop (this|calling)\b",
        "how_to": r"\bhow (do|can|should) (i|we)\b|\bhow to\b|\bwhere (can|do) i (find|see|change|download|get)\b|\bis it possible to\b|\bcan i (change|update|add|use|download)\b|\bcan (i|we) pay( you| for (it|this))? (by|through|with|using|via|in)\b|\bwhat is the (process|procedure|way) to\b|\bwhich (documents|papers)\b|\bwhat (do|should) (i|we) (need to )?(bring|carry)\b",
    },
    "urgent_words": r"\binjur|\bfaint(ed|ing)?\b|\bdizzy\b|\bunconscious\b|\bcollapsed\b|\bcannot breathe\b|\bchest pain\b|\bbleed|\bfire\b|\bsmok(e|ing|ed)\b|\bshock\b|\bspark(s|ed|ing)?\b|\belectric shock|\bburn(ed|t|s)?\b|\ballerg|\bswell(ing|ed)?\b|\bswollen\b|\b(severe|bad|unbearable|a lot of) pain\b|\bpain is (getting )?(worse|severe|unbearable)\b|\bunsafe\b|\bdanger|\bhospital|\bemergency\b|\bnot working at all\b|\b(site|website|app|portal|system|server) (is )?(down|not opening|not loading|crash)|\bcan(no|')?t (log ?in|login|access)\b|\bnothing works\b|\boutage\b|\b(page|portal|site|website|app|login)\b[^.?!]{0,30}\b(not (loading|opening|working)|is down|fails|failing)\b|\bfor (anyone|everyone)\b[^.?!]{0,30}\bcannot\b|\b(officer|department|inspector|inspection|notice)\b[^.?!]{0,50}\b(today|tomorrow)\b|\b(by|before) \d{1,2} ?(am|pm) today\b|\blawyer\b|\blegal (notice|action)\b|\bconsumer (court|forum)\b|\bpolice\b|\bsue\b",
    # An urgent message with no topic words is an incident: a legal threat is a complaint, anything else (safety, an outage,
    # a notice from an authority) is 'other' with high urgency. The small model is not asked to force it into a service topic.
    "threat_words": r"\blawyer\b|\badvocate\b|\bnotice from (my|our) (lawyer|advocate|ca)\b|\blegal action\b|\bconsumer (court|forum)\b|\bpolice complaint\b|\bsue\b|\bcourt\b",
    # A general question (before buying, about us, a greeting or thanks) with no topic words is 'other' by rule.
    "general_words": r"^\W*(hi|hello|hey)\W*(is anyone there|anyone there)?\W*$|^\W*(ok |okay )?(thanks|thank you)\b|\b(thanks|thank you) (so much|a lot|for the)\b|\bdo you (have|offer|provide|sell|ship|deliver|do|accept|take|work)\b|\bare you (open|closed|hiring|available)\b|\bis (dr\.?|doctor|the doctor|the clinic|the shop|the store|the office) ?\w* (available|open|in)\b|\bwhat (are your|time do you)\b|\bcan you (also )?help (me |us )?with\b",
    "angry_words": r"\bworst\b|\bunacceptable\b|\bfurious\b|\bangry\b|\bfraud\b|\bcheat(ed|ing)?\b|\bdisgust|\bpathetic\b|\bridiculous\b|!!+",
    "routing": {"status": ["Asha", "Ravi"], "complaint": ["Meera"], "refund_or_return": ["Ravi", "Asha"], "booking_change": ["Asha"],
                "how_to": ["Asha", "Ravi"], "billing": ["Kiran"], "other": ["Asha", "Ravi"]},
    "key_customer_owner": "Meera",
    "key_customers": ["@globex.example.com"],
    "reply_by_hours": {"high": 2, "normal": 24},
    "warn_minutes_before": 30,
    "join_days": 7,
    "auto_send_ack": False,
    "handoff": {"status": False, "refund_or_return": False,
                "_doc": "Turn on when SUP-1 (status answers) or SUP-4 (returns and refunds) is installed: those tickets then go on to it."},
    "_doc": "topics and topic_words: the label set and the words that decide a topic by rule; anything else goes to the model. "
            "urgent_words and angry_words: they never lower a label. routing: topic -> people, least loaded first; a key "
            "customer goes to key_customer_owner. key_customers: emails or @domains (the example.com one is demo data: replace it). auto_send_ack: false = a person approves "
            "the acknowledgement; switch on once the template is approved so it goes within a minute.",
}

TEMPLATES = {
    "sup2_ack": "Hi {name},\n\nThank you for writing to us. We have your message (ticket {ticket_key}) and {owner} will reply by {reply_by}."
                "{urgent_line}\n\n{signature}",
    "sup2_ack_subject": "We have your message: ticket {ticket_key}",
    "sup2_ack_joined": "Hi {name},\n\nThank you. We have added your message to ticket {ticket_key}; {owner} will reply by {reply_by}.\n\n{signature}",
    "sup2_ack_joined_subject": "Added to ticket {ticket_key}",
}

LABEL_RULES_JS = r"""
// Fixed rules first. One clear topic by its words: done. No topic words but urgent words: an incident (a legal threat is a
// complaint, the rest 'other'). No topic words but a general question, a greeting or thanks: 'other'. None or more than one: the model chooses (from those words when there are several). Urgency: rule words, or an angry key customer. A rule only raises urgency, never lowers it.
const labelByRules = (text, T, isKey) => {
  const t = ' ' + String(text || '').toLowerCase().replace(/[’']/g, "'") + ' ';
  let hits = Object.entries(T.topic_words || {}).filter(([k, re]) => new RegExp(re, 'i').test(t)).map(([k]) => k);
  // A how-to question that names a bill or an invoice ("where do I see my invoices?") is a how-to.
  if (hits.length === 2 && hits.includes('how_to') && hits.includes('billing')) hits = ['how_to'];
  // "Any update on my tax refund?" asks where a refund stands: that is a status question, not a request for money back.
  if (hits.includes('status') && hits.includes('refund_or_return') && /\b(status|update|progress|moved forward)\b/.test(t)) hits = ['status'];
  const angry = new RegExp(T.angry_words, 'i').test(t);
  const general = !hits.length && T.general_words && new RegExp(T.general_words, 'i').test(String(text || '').trim());
  const threat = T.threat_words && new RegExp(T.threat_words, 'i').test(t);
  // A legal threat against us is urgent by itself ("Expect a notice from my advocate").
  const urgent = new RegExp(T.urgent_words, 'i').test(t) || !!threat;
  // Harm caused by something we sold, sent or fitted ("the charger you sold me caught fire") is a complaint.
  const ourFault = /\bthe [a-z0-9 -]{1,30} (you|your [a-z]+) (sold|sent|installed|delivered|fitted|fixed|repaired|serviced|gave|supplied)\b/i.test(t);
  const incident = !hits.length && urgent ? ((threat || ourFault) ? 'complaint' : 'other') : '';
  return { hits, topic: hits.length === 1 ? hits[0] : incident || (general ? 'other' : ''), urgent: urgent || (angry && isKey), angry, why: urgent ? 'urgent words' : (angry && isKey) ? 'angry key customer' : '' };
};
"""


# ---------------------------------------------------------------------------------------------------------------
# SUP2 SUB 10 Triage
# ---------------------------------------------------------------------------------------------------------------
def sub10(base):
    w = WF("SUP2_SUB_10", "SUP2 SUB 10 Triage", "SUB", SYSTEM,
           "Sorts one support message: finds the customer, labels topic and urgency (rules first, the model only when "
           "unclear), joins an open ticket on the same topic, picks the owner by skill and load, sets the reply-by time, "
           "acknowledges, and alerts the owner at once when it is urgent.",
           folder=FOLDER, tables=["sal_leads", "sup_tickets", "core_run_log", "core_decision_log"])
    start(w)
    code(w, "Prepare", r"""
// In test mode the message arrives at the replay's clock, so joining and reply-by times use the same clock.
return $input.all().map((item) => { const ctx = item.json; ctx.started_at = ctx.started_at || Date.now();
  if (ctx.test_mode && ctx.raw && !ctx.raw.submittedAt) ctx.raw.submittedAt = ctx.now;
  ctx.match_request = { people_table: 'leads', messages_table: 'tickets', follow_up_days: (ctx.settings.triage || {}).join_days || 7 };
  return { json: ctx }; });
""")
    run_sub(w, "Read the message", "CORE_SUB_51")
    run_sub(w, "Find the customer", "CORE_SUB_52")
    code(w, "Label by rules", LABEL_RULES_JS + r"""
return $input.all().map((item) => { const ctx = item.json; const T = ctx.settings.triage || {}; const m = ctx.message || {};
  const email = String((m.sender || {}).email || '').toLowerCase();
  const isKey = (T.key_customers || []).some(k => k.startsWith('@') ? email.endsWith(k.toLowerCase()) : email === k.toLowerCase()) || (ctx.person || {}).status === 'key_customer';
  const r = labelByRules(`${m.subject || ''} ${m.text || ''}`, T, isKey);
  ctx.triage = { topic: r.topic, rule_hits: r.hits, urgency: r.urgent ? 'high' : 'normal', urgent_why: r.why, angry: r.angry, key_customer: isKey, decided_by: r.topic ? 'rules' : '' };
  if (!r.topic) {
    const choices = r.hits.length > 1 ? r.hits : (T.topics || []);
    ctx.llm_request = { json: true, max_tokens: 120, temperature: 0,
      system: `You sort customer support messages for ${(ctx.settings.business || {}).name || 'a small business'}. You never answer the customer.`,
      // A small model almost never answers 'other', so 'other' comes first, with what it covers and three plain examples.
      user: `Message:\n'''${(m.subject ? m.subject + '\n' : '') + (m.text || '')}'''\n\nPick the topic, one of: ${(choices.includes('other') ? ['other'].concat(choices.filter(c => c !== 'other')) : choices).join(', ')}.\n` +
        `other = NOT about one of their own orders, bookings, bills or cases: a general question (opening hours, location, staff, what we offer, where we deliver), a thank-you, a greeting, or a notice or problem from someone else. ` +
        `Examples of other: "What are your opening hours?", "Do you offer home visits?", "Thank you!".\n` +
        `status = asks where THEIR order, booking, case, application or delivery is, or when it will be done. complaint = unhappy with how they were treated, poor quality, or a mistake we made. ` +
        `refund_or_return = wants money back from us, a return, a replacement or an exchange. booking_change = wants to move or cancel THEIR appointment or meeting. ` +
        `how_to = asks how to do something with our product, service, app or portal. billing = a problem with our invoice, a charge, a payment or a receipt.\n` +
        `Urgency: high only for safety, injury, an outage, a legal threat, or something that must be fixed today. Otherwise normal.\n` +
        `Return JSON: {"topic": "...", "urgency": "high" or "normal", "reason": "under 12 words"}` };
  }
  return { json: ctx }; });
""")
    if_(w, "Clear by rules?", "={{ !!$json.triage.topic }}")
    noop(w, "Skip the model", notes="Lane node: the rules found one clear topic.")
    # 19 Dec 2026 (Satvik): the mix. A decision model answers first (settings.decision.route box or api); the text model only
    # when it is off, failed or not sure. Check the label stays as it is.
    if_(w, "Use a decision model?", "={{ ['box', 'api'].includes(((($json.settings || {}).decision) || {}).route) }}")
    code(w, "Build decision questions", r"""
// The same topics and words as the text prompt in Label by rules, as typed questions ('other' first, as there).
const TOPICS = {
  other: 'NOT about one of their own orders, bookings, bills or cases: a general question (opening hours, location, staff, what we offer, where we deliver), a thank-you, a greeting, or a notice or problem from someone else.',
  status: 'asks where THEIR order, booking, case, application or delivery is, or when it will be done.',
  complaint: 'unhappy with how they were treated, poor quality, or a mistake we made.',
  refund_or_return: 'wants money back from us, a return, a replacement or an exchange.',
  booking_change: 'wants to move or cancel THEIR appointment or meeting.',
  how_to: 'asks how to do something with our product, service, app or portal.',
  billing: 'a problem with our invoice, a charge, a payment or a receipt.',
};
return $input.all().map((item) => { const ctx = item.json; const T = ctx.settings.triage || {}; const m = ctx.message || {}; const tr = ctx.triage || {};
  const ch = (tr.rule_hits || []).length > 1 ? tr.rule_hits : (T.topics || Object.keys(TOPICS));
  const choices = ch.includes('other') ? ['other'].concat(ch.filter(c => c !== 'other')) : ch;
  const b = (ctx.settings || {}).business || {};
  ctx.decision_request = { state: `Customer support message to ${b.name || 'a small business'}:\n` + (m.subject ? m.subject + '\n' : '') + (m.text || ''),
    questions: { topic: { type: 'choice', instructions: 'Sort this customer support message. What is it about?',
      criteria: Object.fromEntries(choices.map(c => [c, TOPICS[c] || c.replace(/_/g, ' ')])) },
      urgent: { type: 'noul', instructions: 'Safety, injury, an outage, a legal threat, or something that must be fixed today.' } } };
  return { json: ctx }; });
""")
    run_sub(w, "Ask the decision model", "CORE_SUB_71")
    code(w, "Decision to answer", r"""
// Sure = the call worked, the topic is one of those asked, and its confidence reaches settings.decision.threshold (0.5).
// Then the answer goes to Check the label in the text model's JSON; otherwise the text model is asked.
return $input.all().map((item) => { const ctx = item.json; const d = Object.assign({ threshold: 0.5 }, ctx.settings.decision || {});
  const dec = ctx.decision || {}; const a = dec.answers || {}; const T = ctx.settings.triage || {}; const tr = ctx.triage || {};
  // The same allowed topics as Check the label.
  const allowed = (tr.rule_hits || []).length > 1 ? tr.rule_hits : (T.topics || []);
  const topic = (a.topic || {}).choice; const conf = Number((a.topic || {}).confidence ?? 0);
  let why = '';
  if (!dec.ok) why = 'decision call failed: ' + (dec.error || 'no answer');
  else if (!allowed.includes(topic)) why = 'topic not allowed: ' + topic;
  else if (conf < Number(d.threshold)) why = `not sure (${conf.toFixed(2)} below ${d.threshold})`;
  ctx.decision_sure = !why;
  ctx.decision_note = why || 'decided by the decision model';
  if (ctx.decision_sure) ctx.llm = { ok: true, text: '', error: null, provider: 'decision:' + d.route, model_used: dec.model_used, usage: dec.usage || {}, ms: dec.ms,
    data: { topic, urgency: Number((a.urgent || {}).noul || 0) >= 0.5 ? 'high' : 'normal', reason: 'decision model' } };
  delete ctx.decision_request;
  return { json: ctx }; });
""")
    if_(w, "Sure enough?", "={{ $json.decision_sure === true }}")
    noop(w, "Skip: no decision model", notes="Lane node: settings.decision.route is off, so the text model is asked as before.")
    run_sub(w, "Ask the model", "CORE_SUB_50")
    code(w, "Check the label", r"""
// The model's topic must be one of the allowed ones; a bad answer gives 'other' and a person sorts it. Urgency only goes up.
return $input.all().map((item) => { const ctx = item.json; const T = ctx.settings.triage || {}; const tr = ctx.triage;
  if (!tr.topic) {
    const d = (ctx.llm || {}).data || {}; const allowed = tr.rule_hits.length > 1 ? tr.rule_hits : (T.topics || []);
    const topic = String(d.topic || '').trim().toLowerCase().replace(/[\s-]+/g, '_');
    tr.topic = allowed.includes(topic) ? topic : (tr.rule_hits[0] || 'other');
    tr.decided_by = allowed.includes(topic) ? 'model' : 'fallback';
    if (String(d.urgency || '').toLowerCase() === 'high' && tr.urgency !== 'high') { tr.urgency = 'high'; tr.urgent_why = 'model: ' + String(d.reason || '').slice(0, 80); }
    tr.model_used = (ctx.llm || {}).model_used || '';
  }
  delete ctx.llm_request; delete ctx.llm;
  ctx.store_request = { action: 'list', table: 'tickets', where: [{ field: 'person_key', value: (ctx.person || {}).record_key || '__none__' }], limit: 1000 };
  return { json: ctx }; });
""")
    run_sub(w, "Their tickets", "CORE_SUB_63")
    code(w, "Ask for open tickets", "return $input.all().map((item) => { const ctx = item.json; ctx.their_tickets = (ctx.store_result || {}).rows || []; "
         "ctx.store_request = { action: 'list', table: 'tickets', where: [{ field: 'status', value: 'open' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "All open tickets", "CORE_SUB_63")
    code(w, "Route", FMT_TIME_JS + r"""
// Join: an open ticket of this person on the same topic, inside join_days. Else a new ticket: the key-customer owner,
// or the least loaded person for the topic (open tickets counted now; a tie keeps the order in the routing table).
return $input.all().flatMap((item) => { const ctx = item.json; const T = ctx.settings.triage || {}; const tr = ctx.triage; const now = Date.parse(ctx.now);
  const open = (ctx.store_result || {}).rows || [];
  const head = (ctx.their_tickets || []).filter(r => r.status === 'open' && r.topic === tr.topic && r.record_key === r.ticket_key && now - Date.parse(r.received_at || r.updated_at || ctx.now) <= (T.join_days || 7) * 864e5)
    .sort((a, b) => String(b.received_at).localeCompare(String(a.received_at)))[0];
  let owner, joined = !!head, ticket_key, reply_by;
  if (joined) { owner = head.owner; ticket_key = head.ticket_key;
    reply_by = tr.urgency === 'high' ? new Date(Math.min(Date.parse(head.reply_by), now + (T.reply_by_hours || {}).high * 3600e3)).toISOString() : head.reply_by; }
  else {
    const cands = tr.key_customer && T.key_customer_owner ? [T.key_customer_owner] : ((T.routing || {})[tr.topic] || (T.routing || {}).other || []);
    const load = (p) => open.filter(r => r.owner === p && r.record_key === r.ticket_key).length;
    owner = cands.slice().sort((a, b) => load(a) - load(b) || cands.indexOf(a) - cands.indexOf(b))[0] || '';
    ticket_key = ctx.record_id; reply_by = new Date(now + ((T.reply_by_hours || {})[tr.urgency] || 24) * 3600e3).toISOString();
  }
  ctx.ticket = { ticket_key, owner, reply_by, joined, head_key: joined ? head.record_key : ctx.record_id };
  const tz = (ctx.settings.business || {}).timezone;
  const ups = [{ action: 'update', table: 'tickets', data: { record_key: ctx.record_id, ticket_key, topic: tr.topic, intent: tr.topic, urgency: tr.urgency, owner,
    reply_by: joined ? '' : reply_by, status: joined ? 'joined' : 'open', key_customer: tr.key_customer ? 'yes' : '', sentiment: tr.angry ? 'negative' : '',
    decided_by: tr.decided_by, thread_count: joined ? '' : '1', updated_at: ctx.now } }];
  if (joined) ups.push({ action: 'update', table: 'tickets', data: { record_key: head.record_key, thread_count: String(Number(head.thread_count || 1) + 1),
    reply_by, urgency: tr.urgency === 'high' ? 'high' : head.urgency, updated_at: ctx.now } });
  ctx.draft_request = { template_key: joined ? 'sup2_ack_joined' : 'sup2_ack', to_name: (ctx.message.sender || {}).name, optional_fields: ['urgent_line'],
    fields: { ticket_key, owner: owner || 'our team', reply_by: fmtTime(reply_by, tz), urgent_line: tr.urgency === 'high' ? '\n\nWe have marked it urgent and told the team now.' : '' } };
  delete ctx.store_result; delete ctx.their_tickets;
  return ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
});
""")
    run_sub(w, "Save the ticket", "CORE_SUB_63", each=True)
    code(w, "Acknowledge", r"""
const ctx = Object.assign({}, $('Route').first().json); const T = ctx.settings.triage || {};
ctx.ack_started = Date.now(); delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Write the acknowledgement", "CORE_SUB_54")
    code(w, "Acknowledgement to send", r"""
return $input.all().map((item) => { const ctx = item.json; const m = ctx.message;
  const to = (m.sender || {}).email || (m.sender || {}).phone || '';
  ctx.outbound = { channel: (m.sender || {}).email ? 'email' : m.channel, to, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !((ctx.settings.triage || {}).auto_send_ack === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, "Approve", "CORE_SUB_55")
    code(w, "Approved?", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, "Sends by itself", notes="Lane node: the owner switched the acknowledgement to send without approval.")
    noop(w, "Skip approval", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, "Send", "CORE_SUB_56")
    code(w, "Urgent alert", r"""
return $input.all().map((item) => { const ctx = item.json; const tr = ctx.triage; const m = ctx.message;
  const st = (ctx.sent || {}).status || ''; ctx.ack_status = st; ctx.ack_seconds = Math.round((Date.now() - ctx.started_at) / 100) / 10;
  ctx.alert = tr.urgency === 'high' ? { kind: 'info', urgent: true, title: `Urgent ticket for ${ctx.ticket.owner}`,
    text: `${ctx.ticket.ticket_key} (${tr.topic}, ${tr.urgent_why || 'urgent'}): ${(m.sender || {}).name || (m.sender || {}).email}: "${String(m.text || '').slice(0, 300)}"\nReply by ${ctx.ticket.reply_by}.` } : { skip: true };
  ctx.store_request = { action: 'update', table: 'tickets', data: { record_key: ctx.record_id, ack_status: st, ack_at: ['sent', 'dry_run'].includes(st) ? ctx.now : '', updated_at: ctx.now } };
  return { json: ctx }; });
""")
    run_sub(w, "Save the acknowledgement", "CORE_SUB_63")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Hand over?", r"""
// A status question goes on to SUP-1 and a return or refund to SUP-4, when this client has them (settings.triage.handoff).
// A ticket joined to an open one is not handed over again. In test mode raw.handoff can switch it on.
return $input.all().map((item) => { const ctx = item.json; const T = ctx.settings.triage || {};
  const H = Object.assign({}, T.handoff || {}, ctx.test_mode === true && ctx.raw && ctx.raw.handoff ? ctx.raw.handoff : {});
  const topic = (ctx.triage || {}).topic; const joined = (ctx.ticket || {}).joined;
  ctx.handoff_to = !joined && H[topic] ? (topic === 'status' ? 'SUP-1' : topic === 'refund_or_return' ? 'SUP-4' : '') : '';
  if (ctx.handoff_to) ctx._sup2 = { record_id: ctx.record_id, draft: ctx.draft };
  delete ctx.store_request; delete ctx.store_result;
  return { json: ctx }; });
""")
    switch(w, "Which system?", "={{ $json.handoff_to || 'none' }}", ["none", "SUP-1", "SUP-4"], fallback=False)
    noop(w, "No hand-over", notes="Lane node: no other system takes this topic, or the ticket joined an open one.")
    run_sub(w, "Status answer (SUP-1)", "SUP1_SUB_10")
    run_sub(w, "Return check (SUP-4)", "SUP4_SUB_10")
    code(w, "Build result", r"""
const ctx = Object.assign({}, $input.first().json); const tr = ctx.triage;
// After a hand-over the other system's result is kept under 'handoff'; this ticket's own key and acknowledgement come back.
const handed = ctx.handoff_to ? { to: ctx.handoff_to, result: ctx.result || null } : null;
if (ctx._sup2) { ctx.record_id = ctx._sup2.record_id; ctx.draft = ctx._sup2.draft; delete ctx._sup2; }
ctx.result = { ticket_key: ctx.ticket.ticket_key, record_key: ctx.record_id, joined: ctx.ticket.joined, topic: tr.topic, urgency: tr.urgency, urgent_why: tr.urgent_why,
  owner: ctx.ticket.owner, reply_by: ctx.ticket.reply_by, decided_by: tr.decided_by, model_used: tr.model_used || '', key_customer: tr.key_customer,
  ack_status: ctx.ack_status, ack_seconds: ctx.ack_seconds, text: ctx.test_mode ? (ctx.draft || {}).text : undefined, handoff: handed };
ctx.path = 'triage:' + tr.topic; ctx.classification = { intent: tr.topic, urgency: tr.urgency, source: tr.decided_by };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Prepare", "Read the message", "Find the customer", "Label by rules", "Clear by rules?")
    w.link("Clear by rules?", "Skip the model", 0)
    w.link("Clear by rules?", "Use a decision model?", 1)
    w.link("Use a decision model?", "Build decision questions", 0)
    w.link("Use a decision model?", "Skip: no decision model", 1)
    w.chain("Build decision questions", "Ask the decision model", "Decision to answer", "Sure enough?")
    w.link("Sure enough?", "Check the label", 0)
    w.link("Sure enough?", "Ask the model", 1)
    w.link("Skip: no decision model", "Ask the model")
    w.link("Skip the model", "Check the label")
    w.link("Ask the model", "Check the label")
    w.chain("Check the label", "Their tickets", "Ask for open tickets", "All open tickets", "Route", "Save the ticket", "Acknowledge",
            "Write the acknowledgement", "Acknowledgement to send", "Ask a person?")
    w.link("Ask a person?", "Approve", 0)
    w.link("Ask a person?", "Sends by itself", 1)
    w.chain("Approve", "Approved?", "Send")
    w.chain("Sends by itself", "Skip approval", "Send")
    w.chain("Send", "Urgent alert", "Save the acknowledgement", "Tell the owner", "Hand over?", "Which system?")
    w.link("Which system?", "No hand-over", 0)
    w.link("Which system?", "Status answer (SUP-1)", 1)
    w.link("Which system?", "Return check (SUP-4)", 2)
    for n in ("No hand-over", "Status answer (SUP-1)", "Return check (SUP-4)"):
        w.link(n, "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    w.step("READ AND FIND", "CORE SUB 51 reads any channel; CORE SUB 52 finds the customer and saves the message as a ticket row.",
           "Tables sal_leads, sup_tickets", "input", [["Start", "Prepare", "Read the message", "Find the customer"]])
    w.step("LABEL", "Fixed rules decide a clear topic and any urgent words. When they cannot, a decision model answers first "
           "(CORE SUB 71) and the text model (CORE SUB 50) only when it is off, failed or not sure; the answer is checked against "
           "the label set.", "settings.triage, settings.decision, settings.ai", "model",
           [["Label by rules", "Clear by rules?", "Skip the model", N, N, N, N, N, "Check the label"],
            [N, N, "Use a decision model?", "Build decision questions", "Ask the decision model", "Decision to answer", "Sure enough?", N, N],
            [N, N, N, "Skip: no decision model", N, N, N, "Ask the model", N]], grid=True)
    w.step("ROUTE", "Joins an open ticket on the same topic, or opens a new one: key-customer owner, else the least loaded "
           "person for the topic; reply-by time from the urgency.", "settings.triage.routing, Table sup_tickets", "write",
           [["Their tickets", "Ask for open tickets", "All open tickets", "Route", "Save the ticket"]])
    w.step("ACKNOWLEDGE", "The fixed acknowledgement with the ticket number, the owner and the reply-by time. A person approves "
           "unless auto_send_ack is on.", "settings.templates.sup2_ack, settings.approval", "write",
           [["Acknowledge", "Write the acknowledgement", "Acknowledgement to send", "Ask a person?", "Approve", "Approved?", "Send"],
            [N, N, N, N, "Sends by itself", "Skip approval", N]], grid=True)
    w.step("ALERT", "An urgent ticket alerts its owner now.", "settings.alert", "write",
           [["Urgent alert", "Save the acknowledgement", "Tell the owner"]])
    w.step("HAND OVER", "A status question goes to SUP-1, a return or refund to SUP-4, when settings.triage.handoff says so.",
           "settings.triage.handoff, SUP1 SUB 10, SUP4 SUB 10", "logic",
           [["Hand over?", "Which system?", "No hand-over"], [None, None, "Status answer (SUP-1)"], [None, None, "Return check (SUP-4)"]], grid=True)
    w.step("FINISH", "Result (with the hand-over's result) and a run-log row.", "Table core_run_log", "write",
           [["Build result", "Write run log", "Return"]])
    return w


# ---------------------------------------------------------------------------------------------------------------
# SUP2 SUB 11 Watch the Clock, SUB 12 Mark Replied
# ---------------------------------------------------------------------------------------------------------------
def sub11(base):
    w = WF("SUP2_SUB_11", "SUP2 SUB 11 Watch the Clock", "SUB", SYSTEM,
           "Every 15 minutes: open tickets with no reply yet. Alerts the owner shortly before the reply-by time, and the "
           "team when it is missed. Each alert once per ticket.", folder=FOLDER, tables=["sup_tickets", "core_run_log"])
    start(w)
    code(w, "Ask for open tickets", "return $input.all().map((item) => { const ctx = item.json; "
         "ctx.store_request = { action: 'list', table: 'tickets', where: [{ field: 'status', value: 'open' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "Open tickets", "CORE_SUB_63")
    code(w, "Who is late?", r"""
// warn: reply-by inside warn_minutes_before and no warning yet. missed: reply-by passed and no 'missed' alert yet.
const ctx = Object.assign({}, $input.first().json); const T = ctx.settings.triage || {}; const now = Date.parse(ctx.now);
const rows = ((ctx.store_result || {}).rows || []).filter(r => r.record_key === r.ticket_key && !r.first_reply_at && r.reply_by);
const warn = [], missed = [];
for (const r of rows) { const due = Date.parse(r.reply_by); const flags = String(r.alerted_at || '');
  if (due < now && !flags.includes('missed')) missed.push(r);
  else if (due >= now && due - now <= (T.warn_minutes_before || 30) * 60e3 && !flags.includes('warned')) warn.push(r); }
const writes = !ctx.settings.dry_run || ctx.test_mode === true;
const ups = writes ? warn.map(r => ({ action: 'update', table: 'tickets', data: { record_key: r.record_key, alerted_at: (r.alerted_at ? r.alerted_at + ',' : '') + 'warned ' + ctx.now } }))
  .concat(missed.map(r => ({ action: 'update', table: 'tickets', data: { record_key: r.record_key, alerted_at: (r.alerted_at ? r.alerted_at + ',' : '') + 'missed ' + ctx.now } }))) : [];
ctx.late = { warn: warn.map(r => ({ ticket_key: r.ticket_key, owner: r.owner, reply_by: r.reply_by })), missed: missed.map(r => ({ ticket_key: r.ticket_key, owner: r.owner, reply_by: r.reply_by })) };
ctx.alert = (warn.length || missed.length) ? { kind: 'info', urgent: missed.length > 0, title: missed.length ? `${missed.length} reply-by time(s) missed` : 'Reply-by time coming up',
  text: missed.map(r => `MISSED ${r.ticket_key} (${r.owner}, was due ${r.reply_by})`).concat(warn.map(r => `Soon: ${r.ticket_key} (${r.owner}, due ${r.reply_by})`)).join('\n') } : { skip: true };
const list = ups.length ? ups : [{ action: 'find', table: 'tickets', where: [{ field: 'record_key', value: '__none__' }] }];
delete ctx.store_result;
return list.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
""")
    run_sub(w, "Save alert marks", "CORE_SUB_63", each=True)
    code(w, "One alert", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Build result", "const ctx = Object.assign({}, $input.first().json); ctx.result = Object.assign({ status: 'done' }, ctx.late); "
         "ctx.path = 'clock:' + ctx.late.missed.length; ctx.record_id = ctx.now; delete ctx.store_request; return [{ json: ctx }];")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for open tickets", "Open tickets", "Who is late?", "Save alert marks", "One alert", "Tell the team",
            "Build result", "Write run log", "Return")
    w.step("WHO IS LATE", "Open tickets with no reply: due soon (warn) or past their reply-by time (missed). Each once.",
           "Table sup_tickets, settings.triage.warn_minutes_before", "logic",
           [["Start", "Ask for open tickets", "Open tickets", "Who is late?", "Save alert marks"]])
    w.step("ALERT AND FINISH", "One alert listing them; result and a run-log row.", "settings.alert, Table core_run_log", "write",
           [["One alert", "Tell the team", "Build result", "Write run log", "Return"]])
    return w


def sub12(base):
    w = WF("SUP2_SUB_12", "SUP2 SUB 12 Mark Replied", "SUB", SYSTEM,
           "Saves the time of the first reply on a ticket, so the clock stops watching it.", folder=FOLDER,
           tables=["sup_tickets", "core_run_log"])
    start(w)
    code(w, "Read the ticket", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const key = String(r.ticket_key || r.Ticket || '').trim(); const close = /^(true|yes|closed?)$/i.test(String(r.close || r['Close it'] || '').trim());
  ctx.record_id = key;
  ctx.store_request = key ? { action: 'update', table: 'tickets', data: Object.assign({ record_key: key, first_reply_at: ctx.now, updated_at: ctx.now }, close ? { status: 'closed' } : {}) }
    : { action: 'find', table: 'tickets', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.result = { status: key ? (close ? 'replied and closed' : 'replied') : 'no ticket key', ticket_key: key };
  return { json: ctx }; });
""")
    run_sub(w, "Save", "CORE_SUB_63")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Read the ticket", "Save", "Write run log", "Return")
    w.step("SAVE THE REPLY TIME", "First reply time (and closed, if ticked) on the ticket.", "Table sup_tickets", "write",
           [["Start", "Read the ticket", "Save", "Write run log", "Return"]])
    return w


def build_sup2(base):
    # SUP-2 hands tickets to SUP-1 and SUP-4, which run with this Config: it carries their sections and templates too.
    s = settings_for(base, SYSTEM, TABLES, dict(TEMPLATES, **sup1.TEMPLATES, **sup4.TEMPLATES), triage=TRIAGE, status=sup1.STATUS, returns=sup4.RETURNS)
    s["rules"] = dict(base["rules"])
    form = {"make": lambda w: form_trigger(w, "Support form", "sup2-support", "Contact support", "Tell us what happened. We reply by the time in our acknowledgement.",
                                           [{"fieldLabel": "Name", "requiredField": True},
                                            {"fieldLabel": "Email", "fieldType": "email", "requiredField": True},
                                            {"fieldLabel": "Phone"},
                                            {"fieldLabel": "Message", "fieldType": "textarea", "requiredField": True}]),
            "channel": "form", "what": "The support form", "needs": "Nothing"}
    hook = {"make": lambda w: webhook(w, "Forwarded message", "sup2-in", respond="onReceived", auth=True),
            "channel": "form", "what": "A message forwarded by another tool (WhatsApp router, chat widget) as {name, email, phone, message}",
            "needs": "Header Auth 'AutoFlow Intake Key'"}
    clock = {"make": lambda w: schedule(w, "Every 15 minutes", "*/15 * * * *"), "channel": "schedule",
             "what": "A schedule every 15 minutes", "needs": "Nothing"}
    replied = {"make": lambda w: form_trigger(w, "Owner form: replied", "sup2-replied", "Ticket answered",
                                              "Mark a ticket as answered.", [{"fieldLabel": "Ticket", "requiredField": True},
                                                                             {"fieldLabel": "Close it", "fieldType": "dropdown",
                                                                              "fieldOptions": {"values": [{"option": "No"}, {"option": "Yes"}]}}]),
               "channel": "form", "what": "The owner marks a ticket answered", "needs": "Nothing"}
    subs = [sub10(base), sub11(base), sub12(base)]
    m1 = main("SUP2_MAIN_01", "SUP2 MAIN 01 Support Intake", SYSTEM,
              "Every support message gets a topic, an urgency, one owner and a reply-by time; the customer is acknowledged and "
              "an urgent one alerts its owner at once.", FOLDER, s, "SUP2_SUB_10", [form, hook], "sup2-main01-test",
              "Body: {channel: 'form', Name, Email, Message, now}.")
    m2 = main("SUP2_MAIN_02", "SUP2 MAIN 02 Reply Clock", SYSTEM,
              "Every 15 minutes warns before a reply-by time is missed and alerts when it is.", FOLDER, s, "SUP2_SUB_11",
              [clock], "sup2-main02-test", "Body: {now}.")
    m3 = main("SUP2_MAIN_03", "SUP2 MAIN 03 Replied", SYSTEM,
              "The owner marks a ticket answered, so the reply clock stops.", FOLDER, s, "SUP2_SUB_12", [replied],
              "sup2-main03-test", "Body: {ticket_key, close, now}.")
    return subs + [m1, m2, m3]
