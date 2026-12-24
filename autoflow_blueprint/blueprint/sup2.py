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
from sysbase import settings_for, main, FMT_TIME_JS, FORM_PAGE
import sup1
import sup4

SYSTEM = "SUP-2"
FOLDER = "Blueprint / SUP-2 Messages Sorted and Routed"
TABLES = {"leads": "sal_leads", "tickets": "sup_tickets", "orders": "ops_orders", "bookings": "sal_bookings", "projects": "ops_projects",
          "tasks": "ops_tasks", "returns": "sup_returns", "refunds": "fin_refund_requests"}

TRIAGE = {
    "topics": ["status", "complaint", "refund_or_return", "booking_change", "how_to", "billing", "other"],
    "topic_words": {
        "status": r"\bkab (tak )?(aayega|aayegi|milega|milegi|hoga|pahuchega|pahunchega)\b|\b(ho|aa|pahunch) gaya kya\b|\bkahan (hai|pahuncha|tak)\b|कब (तक )?(आएगा|आयेगा|मिलेगा|मिलेगी|होगा|पहुँचेगा)|कहाँ है|\bwhere is my\b|\bis my [a-z0-9 ]{1,25} (filed|done|ready|approved|shipped|dispatched)\b|\bhas my [a-z0-9 ]{1,25} been\b|\bstatus of\b|\btrack(ing)?\b|\bnot (yet )?(been )?(delivered|received|arrived|dispatched|shipped)\b|\bwhen will (it|my|the)\b[^.?!]{0,40}\b(arrive|reach|be delivered|be ready|ship)|\bany update on\b|\bupdate on my\b|\b(has|is) (the|my) [a-z0-9 ]{1,30} (moved forward|progressed|processed)\b|\b(refund|application|claim) status\b|\bstill (waiting|not received)\b|\bhasn'?t (arrived|come)\b",
        "refund_or_return": r"\bpais[ae] wapas\b|\bwapas (karna|kar do|le lo|lena|chahiye)\b|\bbadal (ke|kar) (do|dijiye|dein)\b|पैसे वापस|पैसा वापस|रिफंड|रिफ़ंड|वापस (कर|ले)|\bgive (it|this|that|the|these)\b[^.?!]{0,25}\bback\b|\bsend me (another|a new) one\b|\brefund|\breturn (it|this|the|my|them)\b|\bsend (it|this|them|these) back\b|\breplace(ment)?\b|\bexchange\b|\bmoney back\b|\bdamaged\b|\bwrong (item|size|product|colou?r)\b|\bbroken (on arrival|item|product)\b",
        "booking_change": r"\b(appointment|booking|slot|visit)\b[^.?!]{0,25}\b(badal|parso|aage|shift|change kar)\b|(अपॉइंटमेंट|अपॉइन्टमेंट|बुकिंग)[^।?!]{0,25}(बदल|कैंस|रद्द|आगे)|\breschedul|\b(change|move|shift) my (appointment|booking|slot|visit|session)\b|\bcancel my (appointment|booking|visit|session)\b|\bpostpone\b|\bprepone\b|\bdifferent (time|slot|date) for my\b",
        "billing": r"\b(took|taken) (the )?money[^.?!]{0,20}\b(two times|twice)\b|\bbill\b[^.?!]{0,20}\bzyada\b|बिल|इनवॉइस|रसीद|\binvoice\b|\bbill(ed|ing)?\b|\bcharged (twice|two times|extra|more)\b|\bdouble charged\b|\bpayment (failed|deducted|debited)\b|\bamount (was )?deducted\b|\bgst (number|invoice|bill)\b|\breceipt\b|\bovercharg",
        "complaint": r"\bbad ?tameez|\bshouted at\b|\bkoi (uthata|sunta|jawab)[^.?!]{0,12}\bnahi\b|बदतमीज|बुरा व्यवहार|शिकायत|\brude\b|\bworst\b|\bunacceptable\b|\bdisappointed\b|\bnot happy\b|\bcomplain|\bterrible\b|\bhorrible\b|\bbad (service|experience|behaviou?r)\b|\bunprofessional\b|\bwaited (for )?(\d+|over an?|more than an?|almost an?) (minutes?|mins?|hours?)\b|\bkeeps (on )?happening\b|\bhappens every time\b|\b(nobody|no one)\b[^.?!]{0,25}\b(has )?(answered|replied|responded|called back|calls back)\b|\bkeeps? calling\b|\bplease stop (this|calling)\b",
        "how_to": r"\bkaise (karu|karun|karoon|kare|karein|karen|hota|dekhu|change|badlu)\b|कैसे (करूँ|करूं|करें|होता|देखूँ|बदलूँ)|\bhow (do|can|should) (i|we)\b|\bhow to\b|\bwhere (can|do) i (find|see|change|download|get)\b|\bis it possible to\b|\bcan i (change|update|add|use|download)\b|\bcan (i|we) pay( you| for (it|this))? (by|through|with|using|via|in)\b|\bwhat is the (process|procedure|way) to\b|\bwhich (documents|papers)\b|\bwhat (do|should) (i|we) (need to )?(bring|carry)\b",
    },
    "urgent_words": r"\brash(es)?\b|\btrouble breathing\b|\bcan'?t breathe\b|\bsaa?ns\b[^.?!]{0,25}\b(dikkat|taklif|takleef|nahi|problem)\b|\bcurrent (lag|maar|aa) rah|\bjhatka\b|\bdhu[an]+\b|\baag lag|\bbehosh|\bkhoon\b|\b(aaj|kal) (hi )?(last|aakhri) (date|din)\b|\blast date (is )?(today|tomorrow)\b|\b(none|nobody|no one)\b[^.?!]{0,25}\bcan (sign|log) ?in\b|\bwork has stopped\b|\b(website|site|app|portal)\b[^.?!]{0,15}\b(khul|chal)( hi)? nahi rah|साँस|सांस|धुआँ|धुआं|आग लग|करंट|झटका|बेहोश|खून|ख़ून|(आज|कल) (ही )?(आखिरी|अंतिम) (तारीख|दिन)|\binjur|\bfaint(ed|ing)?\b|\bdizzy\b|\bunconscious\b|\bcollapsed\b|\bcannot breathe\b|\bchest pain\b|\bbleed|\bfire\b|\bsmok(e|ing|ed)\b|\bshock\b|\bspark(s|ed|ing)?\b|\belectric shock|\bburn(ed|t|s)?\b|\ballerg|\bswell(ing|ed)?\b|\bswollen\b|\b(severe|bad|unbearable|a lot of) pain\b|\bpain is (getting )?(worse|severe|unbearable)\b|\bunsafe\b|\bdanger|\bhospital|\bemergency\b|\bnot working at all\b|\b(site|website|app|portal|system|server) (is )?(down|not opening|not loading|crash)|\bcan(no|')?t (log ?in|login|access)\b|\bnothing works\b|\boutage\b|\b(page|portal|site|website|app|login)\b[^.?!]{0,30}\b(not (loading|opening|working)|is down|fails|failing)\b|\bfor (anyone|everyone)\b[^.?!]{0,30}\bcannot\b|\b(officer|department|inspector|inspection|notice)\b[^.?!]{0,50}\b(today|tomorrow)\b|\b(by|before) \d{1,2} ?(am|pm) today\b|\blawyer\b|\blegal (notice|action)\b|\bconsumer (court|forum)\b|\bpolice\b|\bsue\b",
    # An urgent message with no topic words is an incident: a legal threat is a complaint, anything else (safety, an outage,
    # a notice from an authority) is 'other' with high urgency. The small model is not asked to force it into a service topic.
    "threat_words": r"\bconsumer court\b|\bkanooni\b|कानूनी|उपभोक्ता (कोर्ट|फोरम|अदालत)|\blawyer\b|\badvocate\b|\bnotice from (my|our) (lawyer|advocate|ca)\b|\blegal action\b|\bconsumer (court|forum)\b|\bpolice complaint\b|\bsue\b|\bcourt\b",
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
    code(w, "Prepare the message", r"""
// In test mode the message arrives at the replay's clock, so joining and reply-by times use the same clock.
return $input.all().map((item) => { const ctx = item.json; ctx.started_at = ctx.started_at || Date.now();
  if (ctx.test_mode && ctx.raw && !ctx.raw.submittedAt) ctx.raw.submittedAt = ctx.now;
  ctx.match_request = { people_table: 'leads', messages_table: 'tickets', follow_up_days: (ctx.settings.triage || {}).join_days || 7 };
  return { json: ctx }; });
""")
    run_sub(w, "Tidy the message", "CORE_SUB_51")
    if_(w, "Did a person write it?", "={{ ($json.message || {}).is_auto_reply !== true }}")
    code(w, "Note the auto-reply", r"""
// An out-of-office or a failed-delivery note: no ticket, and no thank-you (two machines would write to each other for ever).
return $input.all().map((item) => { const ctx = item.json; ctx.path = 'triage:auto_reply';
  ctx.result = { status: 'auto_reply', record_key: '', topic: '', subject: String((ctx.message || {}).subject || '').slice(0, 200) };
  return { json: ctx }; });
""")
    run_sub(w, "Write run log (machine)", "CORE_SUB_62")
    code(w, "Return (machine)", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending for a message that a machine wrote. ctx.result.")
    run_sub(w, "Find the customer", "CORE_SUB_52")
    code(w, "Look for clear words", LABEL_RULES_JS + r"""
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
    noop(w, "Skip: topic is clear", notes="Lane node: the rules found one clear topic.")
    # 19 Dec 2026 (Satvik): the mix. A decision model answers first (settings.decision.route box or api); the text model only
    # when it is off, failed or not sure. Check the label stays as it is.
    if_(w, "Use the small AI?", "={{ ['box', 'api'].includes(((($json.settings || {}).decision) || {}).route) }}")
    code(w, "Write the questions", r"""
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
    run_sub(w, "Ask the small AI", "CORE_SUB_71")
    code(w, "Read its answer", r"""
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
    noop(w, "Skip: no small AI", notes="Lane node: settings.decision.route is off, so the text model is asked as before.")
    run_sub(w, "Ask the AI", "CORE_SUB_50")
    code(w, "Check the topic", r"""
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
    run_sub(w, "List their tickets", "CORE_SUB_63")
    code(w, "Ask for open tickets", "return $input.all().map((item) => { const ctx = item.json; ctx.their_tickets = (ctx.store_result || {}).rows || []; "
         "ctx.store_request = { action: 'list', table: 'tickets', where: [{ field: 'status', value: 'open' }], limit: 100000 }; return { json: ctx }; });")
    run_sub(w, "List open tickets", "CORE_SUB_63")
    code(w, "Choose the owner", FMT_TIME_JS + r"""
// Join: an open ticket of this person on the same topic, inside join_days. Else a new ticket: the key-customer owner,
// or the least loaded person for the topic (open tickets counted now; a tie keeps the order in the routing table).
return $input.all().flatMap((item) => { const ctx = item.json; const T = ctx.settings.triage || {}; const tr = ctx.triage; const now = Date.parse(ctx.now);
  const open = (ctx.store_result || {}).rows || [];
  const head = (ctx.their_tickets || []).filter(r => r.status === 'open' && r.topic === tr.topic && r.record_key === r.ticket_key && now - Date.parse(r.received_at || r.updated_at || ctx.now) <= (T.join_days || 7) * 864e5)
    .sort((a, b) => String(b.received_at).localeCompare(String(a.received_at)))[0];
  let owner, joined = !!head, again = false, ticket_key, reply_by;
  if (joined) { owner = head.owner; ticket_key = head.ticket_key;
    // The ticket was answered already: this is a new question, so the clock starts again.
    again = !!head.first_reply_at;
    if (again) reply_by = new Date(now + ((T.reply_by_hours || {})[tr.urgency] || 24) * 3600e3).toISOString();
    else reply_by = tr.urgency === 'high' ? new Date(Math.min(Date.parse(head.reply_by), now + (T.reply_by_hours || {}).high * 3600e3)).toISOString() : head.reply_by; }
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
    reply_by, urgency: tr.urgency === 'high' ? 'high' : head.urgency, updated_at: ctx.now, ...(again ? { first_reply_at: '', alerted_at: '' } : {}) } });
  ctx.draft_request = { template_key: joined ? 'sup2_ack_joined' : 'sup2_ack', to_name: (ctx.message.sender || {}).name, optional_fields: ['urgent_line'],
    fields: { ticket_key, owner: owner || 'our team',
      // A late ticket keeps its old time, so the team still sees it as late. The letter never names a time that is already gone.
      reply_by: fmtTime(Date.parse(reply_by) > now ? reply_by : new Date(now + ((T.reply_by_hours || {})[tr.urgency] || 24) * 3600e3).toISOString(), tz), urgent_line: tr.urgency === 'high' ? '\n\nWe have marked it urgent and told the team now.' : '' } };
  delete ctx.store_result; delete ctx.their_tickets;
  return ups.map((sr) => ({ json: Object.assign({}, ctx, { store_request: sr }) }));
});
""")
    run_sub(w, "Save the ticket", "CORE_SUB_63", each=True)
    code(w, "Write the alert", r"""
// An urgent ticket goes to its owner now, before the thank-you: the thank-you may wait for a person's yes.
const ctx = Object.assign({}, $('Choose the owner').first().json); const tr = ctx.triage; const m = ctx.message;
ctx.alert = tr.urgency === 'high' ? { kind: 'info', urgent: true, title: `Urgent ticket for ${ctx.ticket.owner}`,
  text: `${ctx.ticket.ticket_key} (${tr.topic}, ${tr.urgent_why || 'urgent'}): ${(m.sender || {}).name || (m.sender || {}).email}: "${String(m.text || '').slice(0, 300)}"\nReply by ${ctx.ticket.reply_by}.` } : { skip: true };
delete ctx.store_request; delete ctx.store_result;
return [{ json: ctx }];
""")
    run_sub(w, "Tell the owner", "CORE_SUB_61")
    code(w, "Start the thank-you", "return $input.all().map((item) => { const ctx = item.json; ctx.ack_started = Date.now(); return { json: ctx }; });")
    run_sub(w, "Write the thank-you", "CORE_SUB_54")
    code(w, "Prepare the thank-you", r"""
return $input.all().map((item) => { const ctx = item.json; const m = ctx.message;
  const to = (m.sender || {}).email || (m.sender || {}).phone || '';
  ctx.outbound = { channel: (m.sender || {}).email ? 'email' : m.channel, to, subject: ctx.draft.subject, text: ctx.draft.text };
  ctx.ask_person = !((ctx.settings.triage || {}).auto_send_ack === true) || (ctx.draft.risk_flags || []).length > 0;
  return { json: ctx }; });
""")
    if_(w, "Ask a person?", "={{ $json.ask_person === true }}")
    run_sub(w, "Ask the approver", "CORE_SUB_55")
    code(w, "Apply the answer", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  return { json: ctx }; });
""")
    noop(w, "Skip: no yes needed", notes="Lane node: the owner switched the acknowledgement to send without approval.")
    noop(w, "Skip: go to send", notes="Lane node: carries the no-approval path along the empty row.")
    run_sub(w, "Send the thank-you", "CORE_SUB_56")
    code(w, "Note the thank-you", r"""
return $input.all().map((item) => { const ctx = item.json;
  const st = (ctx.sent || {}).status || ''; ctx.ack_status = st; ctx.ack_seconds = Math.round((Date.now() - ctx.started_at) / 100) / 10;
  ctx.store_request = { action: 'update', table: 'tickets', data: { record_key: ctx.record_id, ack_status: st, ack_at: st === 'sent' || (ctx.test_mode === true && st === 'dry_run') ? ctx.now : '', updated_at: ctx.now } };
  return { json: ctx }; });
""")
    run_sub(w, "Save on the ticket", "CORE_SUB_63")
    code(w, "Check who takes it", r"""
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
    switch(w, "Pass it on?", "={{ $json.handoff_to || 'none' }}", ["none", "SUP-1", "SUP-4"], fallback=False,
           labels={"none": "Stays with owner", "SUP-1": "A status question", "SUP-4": "A return or refund"})
    noop(w, "Skip: stays with owner", notes="Lane node: no other system takes this topic, or the ticket joined an open one.")
    run_sub(w, "Answer the question", "SUP1_SUB_10")
    run_sub(w, "Check the return", "SUP4_SUB_10")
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
    w.chain("Start", "Prepare the message", "Tidy the message", "Did a person write it?")
    w.link("Did a person write it?", "Find the customer", 0)
    w.link("Did a person write it?", "Note the auto-reply", 1)
    w.chain("Note the auto-reply", "Write run log (machine)", "Return (machine)")
    w.chain("Find the customer", "Look for clear words", "Clear by rules?")
    w.link("Clear by rules?", "Skip: topic is clear", 0)
    w.link("Clear by rules?", "Use the small AI?", 1)
    w.link("Use the small AI?", "Write the questions", 0)
    w.link("Use the small AI?", "Skip: no small AI", 1)
    w.chain("Write the questions", "Ask the small AI", "Read its answer", "Sure enough?")
    w.link("Sure enough?", "Check the topic", 0)
    w.link("Sure enough?", "Ask the AI", 1)
    w.link("Skip: no small AI", "Ask the AI")
    w.link("Skip: topic is clear", "Check the topic")
    w.link("Ask the AI", "Check the topic")
    w.chain("Check the topic", "List their tickets", "Ask for open tickets", "List open tickets", "Choose the owner", "Save the ticket", "Write the alert", "Tell the owner", "Start the thank-you",
            "Write the thank-you", "Prepare the thank-you", "Ask a person?")
    w.link("Ask a person?", "Ask the approver", 0)
    w.link("Ask a person?", "Skip: no yes needed", 1)
    w.chain("Ask the approver", "Apply the answer", "Send the thank-you")
    w.chain("Skip: no yes needed", "Skip: go to send", "Send the thank-you")
    w.chain("Send the thank-you", "Note the thank-you", "Save on the ticket", "Check who takes it", "Pass it on?")
    w.link("Pass it on?", "Skip: stays with owner", 0)
    w.link("Pass it on?", "Answer the question", 1)
    w.link("Pass it on?", "Check the return", 2)
    for n in ("Skip: stays with owner", "Answer the question", "Check the return"):
        w.link(n, "Build result")
    w.chain("Build result", "Write run log", "Return")
    N = None
    N = None
    w.here = {"from": "A customer writes to our support desk.",
              "job": "We sort each message, give it to one person, and tell the customer we have it.",
              "person": ["Read the message and find the customer in our list.", "Work out what it is about, and how urgent it is.", "Give it to one person, with a time to answer by.",
                         "Alert that person at once if it is urgent.", "Tell the customer that we have the message.", "Hand it to another desk, if it belongs there."],
              "back": "The result goes back: the topic, the owner and the time to answer by.",
              "example": "Arjun writes that a charger from the shop caught fire.",
              "people": "A person approves the thank-you, unless the owner switched that off."}
    w.example = {"case": "sup2_urgent", "call": 0}
    w.step("READ THE MESSAGE",
           ["We tidy the message, so each one looks the same.", "If a machine wrote it, such as an out-of-office note, the bottom row ends the run.", "Then we look for the customer in our list, and save the message as a ticket."],
           "CORE SUB 51 (read any channel), CORE SUB 52 (find the person). Tables sal_leads, sup_tickets.",
           "input", [["Start", "Prepare the message", "Tidy the message", "Did a person write it?", N, N, "Find the customer"], [N, N, N, N, "Note the auto-reply", "Write run log (machine)", "Return (machine)"]], grid=True,
           like="You open the letter and write the name on a card.",
           comes_in=["A message from {in.raw.Name}: \"{in.raw.Message}\""],
           card=["The customer is {out.message.sender.name}, {out.message.sender.email}.", "The message is saved as ticket {out.record_id}."])
    w.step("WORK OUT WHAT IT IS ABOUT",
           ["First we look for clear words, such as refund, invoice or fire.",
            "If the words show one topic, we use it, and no AI is asked.",
            "If not, a small AI may choose first, when it is switched on.",
            "If it is off or not sure, the main AI picks one of our topics.",
            "Words about danger, or a threat to go to court, always make it urgent."],
           "settings.triage (topics, topic_words, urgent_words, threat_words, key_customers), settings.decision (CORE SUB 71), settings.ai (CORE SUB 50).",
           "model",
           [["Look for clear words", "Clear by rules?", "Skip: topic is clear", N, N, N, N, N, "Check the topic"],
            [N, N, "Use the small AI?", "Write the questions", "Ask the small AI", "Read its answer", "Sure enough?", N, N],
            [N, N, N, "Skip: no small AI", N, N, N, "Ask the AI", N]], grid=True,
           like="You read it once and put it on the right pile.",
           card=["The topic is {out.triage.topic|words}, and {out.triage.decided_by|say:rules=clear words showed it, so no AI was asked;model=the AI chose it;fallback=nobody was sure}.",
                 "Is it urgent? {out.triage.urgency|say:high=Yes, because of the words in it;normal=No}."])
    w.step("GIVE IT TO ONE PERSON",
           ["If this customer has an open ticket on this topic, the message joins it.",
            "If not, we choose who knows this topic and has the least work.",
            "A key customer always goes to the same person.",
            "We set a time to answer by, and it is sooner for an urgent message."],
           "settings.triage: routing, key_customer_owner, reply_by_hours, join_days. Table sup_tickets (CORE SUB 63).",
           "write", [["List their tickets", "Ask for open tickets", "List open tickets", "Choose the owner", "Save the ticket"]],
           like="You put the card on the desk of the right person.",
           card=["{out.ticket.owner} gets the ticket.", "The customer must hear back by {out.ticket.reply_by|when}.", "Did it join an older ticket? {out.ticket.joined|yesno}."])
    w.step("ALERT THE OWNER IF URGENT",
           ["An urgent ticket goes to its owner at once, in the team chat.",
            "This does not wait for anyone to say yes.",
            "If it is not urgent, nobody gets an alert."],
           "settings.alert (CORE SUB 61). Only for urgency high.",
           "write", [["Write the alert", "Tell the owner"]],
           like="You run to the owner if it is urgent.",
           card=["The alert says: \"{would_send.0.text|plain|line:1}\"", "It went to the team by {out.alerted.channel}."])
    w.step("TELL THE CUSTOMER WE HAVE IT",
           ["We fill in a fixed thank-you note, with the ticket number and the time.",
            "A person approves it first, unless the owner switched that off.",
            "Then it goes out by email, or on the channel the customer used."],
           "settings.templates.sup2_ack (CORE SUB 54), settings.triage.auto_send_ack, CORE SUB 55 (approval), CORE SUB 56 (send).",
           "write",
           [["Start the thank-you", "Write the thank-you", "Prepare the thank-you", "Ask a person?", "Ask the approver", "Apply the answer", "Send the thank-you"],
            [N, N, N, N, "Skip: no yes needed", "Skip: go to send", N]], grid=True,
           like="You call back and say when someone will answer.",
           card=["The note says: \"{out.draft.text|line:3}\"", "Did a person say yes? {out.approval.decision}.", "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    w.step("SEND IT TO ANOTHER DESK",
           ["We note on the ticket that the customer heard from us.",
            "A question about an order can go straight to the look-up desk.",
            "A return can go straight to the returns desk.",
            "Both are off until the owner switches them on.",
            "At the end we write one line in the log book."],
           "settings.triage.handoff (SUP1 SUB 10, SUP4 SUB 10), CORE SUB 62.",
           "write",
           [["Note the thank-you", "Save on the ticket", "Check who takes it", "Pass it on?", "Skip: stays with owner", N, "Build result", "Write run log", "Return"],
            [N, N, N, N, "Answer the question", N, N, N, N], [N, N, N, N, "Check the return", N, N, N, N]], grid=True,
           like="You hand the card to another desk, if it belongs there.",
           card=["Did another desk take it? {out.handoff_to|say:=No, it stays with the owner;SUP-1=Yes, the look-up desk;SUP-4=Yes, the returns desk}.",
                 "The result: {out.result.topic|words}, owner {out.result.owner}."])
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
    run_sub(w, "List open tickets", "CORE_SUB_63")
    code(w, "Check who is late", r"""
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
    code(w, "Take one alert", "return [{ json: $input.first().json }];", notes="Back to one item after the per-row saves.")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    code(w, "Build result", "const ctx = Object.assign({}, $input.first().json); ctx.result = Object.assign({ status: 'done' }, ctx.late); "
         "ctx.path = 'clock:' + ctx.late.missed.length; ctx.record_id = ctx.now; delete ctx.store_request; return [{ json: ctx }];")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result.")
    w.chain("Start", "Ask for open tickets", "List open tickets", "Check who is late", "Save alert marks", "Take one alert", "Tell the team",
            "Build result", "Write run log", "Return")
    w.here = {"from": "A clock asks us to look at the open tickets.", "job": "We warn the team before an answer is late, and again when it is late.",
              "person": ["Go through the open tickets and look at the time to answer by.", "Tell the team which ones are late or nearly late."],
              "back": "The result goes back: which tickets are nearly late, and which are late.", "example": "The ticket about the charger that caught fire has no answer yet.",
              "people": "This workflow only warns the team. People still write the answers."}
    w.example = {"case": "sup2_clock", "call": 0}
    w.step("CHECK WHO IS LATE",
           ["We take the open tickets that have no answer yet.", "A ticket close to its time gets one warning.", "A ticket past its time gets one alert.",
            "We mark the ticket, so nobody is warned twice about the same thing."],
           "Table sup_tickets (reply_by, first_reply_at, alerted_at). settings.triage.warn_minutes_before.",
           "logic", [["Start", "Ask for open tickets", "List open tickets", "Check who is late", "Save alert marks"]],
           like="You go down the pile and look at the clock.",
           comes_in=["The clock rang at {in.now|when}."],
           card=["Nearly late: {out.late.warn|count}. Late: {out.late.missed|count}.", "The late one is with {out.late.missed.0.owner}, and was due at {out.late.missed.0.reply_by|when}."])
    w.step("TELL THE TEAM",
           ["One message lists all the late tickets and their owners.", "If no ticket is late, no message goes out.", "At the end we write one line in the log book."],
           "settings.alert (CORE SUB 61), CORE SUB 62.", "write", [["Take one alert", "Tell the team", "Build result", "Write run log", "Return"]],
           like="You call out the names of the people who must answer now.",
           card=["The message to the team starts: \"{would_send.0.text|plain|line:1}\"", "It went by {out.alerted.channel}."])
    return w


def sub12(base):
    w = WF("SUP2_SUB_12", "SUP2 SUB 12 Mark Replied", "SUB", SYSTEM,
           "Saves the time of the first reply on a ticket, so the clock stops watching it.", folder=FOLDER,
           tables=["sup_tickets", "core_run_log"])
    start(w)
    code(w, "Read the ticket", r"""
return $input.all().map((item) => { const ctx = item.json; const r = ctx.raw || {};
  const key = String(r.ticket_key || r.Ticket || '').trim(); const close = /^(true|yes|closed?)$/i.test(String(r.close || r['Close it'] || '').trim());
  ctx.record_id = key; ctx.reply = { key, close };
  ctx.store_request = { action: 'find', table: 'tickets', where: [{ field: 'record_key', value: key || '__none__' }] };
  return { json: ctx }; });
""")
    run_sub(w, "Find the ticket", "CORE_SUB_63")
    code(w, "Write the answer", r"""
// A number that is not in the list saves nothing. The person reads that on the page, and the team hears that the clock still runs.
return $input.all().map((item) => { const ctx = item.json; const { key, close } = ctx.reply; const T = ((ctx.store_result || {}).rows || [])[0];
  ctx.store_request = T ? { action: 'update', table: 'tickets', data: Object.assign({ record_key: key, first_reply_at: ctx.now, updated_at: ctx.now }, close ? { status: 'closed' } : {}) }
    : { action: 'find', table: 'tickets', where: [{ field: 'record_key', value: '__none__' }] };
  ctx.result = { status: T ? (close ? 'replied and closed' : 'replied') : key ? 'no such ticket' : 'no ticket key', ticket_key: key };
  ctx.page = T ? { title: 'Saved', text: `Ticket ${key} is marked as answered${close ? ' and closed' : ''}.` }
    : { title: 'Nothing was saved', text: `There is no ticket with the number "${key}". Please check the number and send the form again.` };
  ctx.alert = T ? { skip: true } : { kind: 'info', title: `No ticket with the number "${key}"`, text: 'Someone marked it as answered, but it is not in the list. Nothing was saved, and the clock of the real ticket still runs. Please send the form again with the right number.' };
  delete ctx.reply; delete ctx.store_result; return { json: ctx }; });
""")
    run_sub(w, "Save on the ticket", "CORE_SUB_63")
    run_sub(w, "Tell the team", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return", "return $input.all().map((item) => ({ json: Object.assign({}, item.json) }));", notes="Ending. ctx.result, ctx.page.")
    w.chain("Start", "Read the ticket", "Find the ticket", "Write the answer", "Save on the ticket", "Tell the team", "Write run log", "Return")
    w.here = {"from": "The owner of a ticket says that the customer got an answer.", "job": "We write down the time of the answer, so the clock stops.",
              "person": ["Find the ticket and write the time of the answer on it."], "back": "The result goes back: answered, closed, or no such ticket.",
              "example": "The owner answers the ticket about the charger.", "people": "Only the owner knows if the answer was given, so a person fills in the form."}
    w.example = {"case": "sup2_replied", "call": 0}
    w.step("WRITE DOWN THE ANSWER",
           ["First we look for the ticket in our list.", "We save the time of the first answer on the ticket.", "If the owner ticked close it, the ticket is closed too.", "From now on the clock leaves this ticket alone.", "If the number is wrong, nothing is saved, and the team hears about it."],
           "Table sup_tickets: first_reply_at, status (CORE SUB 63). CORE SUB 61, CORE SUB 62.", "write", [["Start", "Read the ticket", "Find the ticket", "Write the answer", "Save on the ticket", "Tell the team", "Write run log", "Return"]],
           like="You write the time on the card and put it on the done pile.",
           comes_in=["A form about ticket {in.raw.Ticket}. Close it? {in.raw.Close it}."],
           card=["The ticket is now {rows_updated.0.changed.status}.", "The first answer was at {rows_updated.0.changed.first_reply_at|when}."])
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
              "Body: {channel: 'form', Name, Email, Message, now}.",
              reader={
                  "story": {"job": "Each support message gets a topic, one owner and a time to answer by.",
                            "person": ["Take the message from the form or from another tool.", "Pass it to the sorting desk.", "The desk gives it to one person and thanks the customer."],
                            "example": "Arjun writes that a charger from the shop caught fire.",
                            "people": "A person approves the thank-you, unless the owner switched that off."},
                  "case": "sup2_urgent", "title": "TAKE THE MESSAGE", "desk": "Run the sorting desk",
                  "like": "You open the letter box and take out one letter.",
                  "what": ["The customer fills in the support form.", "Another tool, such as a chat box, can also pass a message to us."],
                  "needs": "Form Trigger, path sup2-support. Webhook POST sup2-in, Header Auth 'AutoFlow Intake Key'.",
                  "comes_in": ["The form from {in.Name}: \"{in.Message}\""],
                  "card": ["The form goes on as it came, from {out.Email}."],
                  "hand": {"title": "HAND OVER TO THE SORTING DESK", "like": "You pass the letter to the person who sorts the post.",
                           "what": ["We start a note with the message and all the settings.", "The desk finds the topic, the owner and the time to answer by.", "Its result comes back here at the end."],
                           "card": ["The topic: {out.result.topic|words}. The owner: {out.result.owner}.", "Urgent? {out.result.urgency|say:high=Yes;normal=No}. Answer by {out.result.reply_by|when}."]}})
    m2 = main("SUP2_MAIN_02", "SUP2 MAIN 02 Reply Clock", SYSTEM,
              "Every 15 minutes warns before a reply-by time is missed and alerts when it is.", FOLDER, s, "SUP2_SUB_11",
              [clock], "sup2-main02-test", "Body: {now}.",
              reader={
                  "story": {"job": "We watch the open tickets, and warn the team before an answer is late.",
                            "person": ["Look at the clock every few minutes.", "Ask the clock desk to check the open tickets.", "The desk tells the team which ones are late."],
                            "example": "The ticket about the charger that caught fire has no answer yet.", "people": "This workflow only warns the team. People still write the answers."},
                  "case": "sup2_clock", "title": "START EVERY FEW MINUTES", "desk": "Run the clock desk",
                  "like": "You look up at the clock on the wall.", "what": ["A clock starts this workflow again and again, day and night."],
                  "needs": "Schedule Trigger, cron */15 * * * *.", "comes_in": ["Nothing comes in. The clock starts the run by itself."], "card": ["The run started on {case.started|when}."],
                  "hand": {"title": "HAND OVER TO THE CLOCK DESK", "like": "You ask someone to go through the open tickets.",
                           "what": ["We start a note with the time and all the settings.", "The desk checks each open ticket and warns the team.", "Its result comes back here at the end."],
                           "card": ["Late now: {out.result.missed|count}. Nearly late: {out.result.warn|count}."]}})
    m3 = main("SUP2_MAIN_03", "SUP2 MAIN 03 Replied", SYSTEM,
              "The owner marks a ticket answered, so the reply clock stops.", FOLDER, s, "SUP2_SUB_12", [replied],
              "sup2-main03-test", "Body: {ticket_key, close, now}.", form_reply=FORM_PAGE,
              reader={
                  "story": {"job": "The owner tells us that a ticket is answered, and the clock stops.",
                            "person": ["Take the short form from the owner of the ticket.", "Ask the desk to write the time on the ticket."],
                            "example": "The owner answers the ticket about the charger.", "people": "Only the owner knows if the answer was given, so a person fills in the form."},
                  "case": "sup2_replied", "title": "TAKE THE FORM", "desk": "Run the ticket desk",
                  "like": "You hear from a colleague that the customer has an answer.", "what": ["The owner of the ticket fills in a short form.", "It asks for the ticket number, and if the ticket can be closed."],
                  "needs": "Form Trigger, path sup2-replied.", "comes_in": ["A form about ticket {in.Ticket}."], "card": ["The form goes on as it came. Close it? {out.Close it}."],
                  "hand": {"title": "HAND OVER TO THE TICKET DESK", "like": "You pass it to the person who keeps the cards.",
                           "what": ["We start a note with the form and all the settings.", "The desk writes the time on the ticket.", "The owner sees a page: saved, or no such ticket.", "Its result comes back here at the end."],
                           "card": ["The ticket is now marked {out.result.status}."]}})
    return subs + [m1, m2, m3]
