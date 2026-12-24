"""
sal1.py - SAL-1 Enquiry Desk.

MAIN path (demo): SAL1 MAIN 01 Form Enquiry.
ALT intake paths: SAL1 MAIN 02 Email Enquiry, SAL1 MAIN 04 WhatsApp Enquiry, SAL1 MAIN 05 Any Webhook Enquiry.
Every intake MAIN hands the same context to SAL1 SUB 10 Process Enquiry.
"""
import copy
from lib import WF, code, config, if_, switch, run_sub, start, noop, webhook, form_trigger, imap, schedule, gmail_trigger, whatsapp_trigger
from lib import SETTINGS_WHAT, SETTINGS_NEEDS, SETTINGS_CARD, TEST_DOOR, first_rows

SYSTEM = "SAL-1"
# The known tools (blueprint/tools.py): what each one does here, and what a setting can pick instead.
ASKS_AND_TELLS = ("Telegram", "asks the owner for a yes, and tells the team.")
OTHER_TOOLS = ["Slack", "Google Sheets", "Supabase"]

TABLES = {"leads": "@@TABLE:sal_leads@@", "enquiries": "@@TABLE:sal1_enquiries@@",
          "run_log": "@@TABLE:core_run_log@@", "decision_log": "@@TABLE:core_decision_log@@",
          "bookings": "@@TABLE:sal_bookings@@"}


def settings_for(base):
    s = copy.deepcopy(base)
    s["system"] = SYSTEM
    s["store"]["tables"] = TABLES
    s["classify"] = {"intents": ["new_enquiry", "pricing_question", "advice_question", "existing_customer", "spam", "other"],
                     "extra_spam_patterns": []}
    s["templates"] = {"default": "Hi {name},\n\nThank you for contacting {business}. We have your message and will reply "
                                 "within one working day.{ask}\n\n{signature}",
                      "subject": "We have your enquiry"}
    return s


def start_box(does, test, channel_note):
    return {"does": does,
            "target": "Render + Supabase first (n8n on Render, its database on Supabase). Laptop Docker or Oracle as fallback.",
            "config": "Config node: business, services, owners, ai, store, alert, approval, send, switches. " + channel_note,
            "test": test, "stop": "Set kill_switch = true in Config, or deactivate the workflow.", "owner": "Satvik"}


HAND_OVER_JS = r"""
// Builds the context every SAL-1 run carries. raw = what the trigger received.
const out = [];
for (const item of $input.all()) {
  const j = Object.assign({}, item.json); const settings = j.settings; delete j.settings;
  let fromTest = false; try { fromTest = $('Test link').isExecuted; } catch (e) { fromTest = false; }
  const raw = fromTest ? (j.body || j) : (j.body && j.headers ? j.body : j);
  out.push({ json: { system: 'SAL-1', channel: fromTest ? 'webhook' : '__CHANNEL__', raw, settings,
    test_mode: fromTest && settings.test_mode_on_test_webhook !== false, started_at: Date.now() } });
}
return out;
"""


def intake_main(key, num, title, demo, desc, trig_builder, channel, base_settings, extra_note=""):
    name = f"SAL1 MAIN {num:02d} {title}"
    w = WF(key, name, "MAIN", SYSTEM, desc,
           start=start_box(desc, f"POST a dataset row to the test webhook sal1-main{num:02d}-test (see demo_data/README). "
                                 "Test mode: nothing is sent, approvals are automatic.", extra_note),
           folder=f"Blueprint / SAL-1 Enquiry Desk / {'MAIN' if demo else 'ALT'} intake",
           credentials=["Header Auth 'AutoFlow Test Key' on the test webhook"] + trig_builder.get("creds", []))
    trig = trig_builder["make"](w)
    doors = [trig] + ([trig_builder["other_door"](w)] if trig_builder.get("other_door") else [])
    webhook(w, "Test link", f"sal1-main{num:02d}-test")
    config(w, "Config", settings_for(base_settings))
    if_(w, "Stop switch on?", "={{ $json.settings.kill_switch }}")
    noop(w, "Stop: switch is on")
    code(w, "Start the note", HAND_OVER_JS.replace("__CHANNEL__", channel))
    run_sub(w, "Run the enquiry desk", "SAL1_SUB_10", each=channel == "email")  # several mails can arrive in one run
    for d in doors:
        w.link(d, "Config")
    w.link("Test link", "Config")
    w.chain("Config", "Stop switch on?")
    w.link("Stop switch on?", "Stop: switch is on", 0)
    w.link("Stop switch on?", "Start the note", 1)
    w.chain("Start the note", "Run the enquiry desk")
    w.start.update({"job": trig_builder["job"], "person": trig_builder["person"], "example": trig_builder["example"],
                    "people": "The owner approves each reply that the AI writes before it is sent."})
    w.example = {"case": trig_builder["case"], "call": 0}
    w.step(trig_builder["title"], trig_builder["what"] + SETTINGS_WHAT + [TEST_DOOR],
           trig_builder["needs"] + f" Test webhook sal1-main{num:02d}-test: Header Auth 'AutoFlow Test Key'." + SETTINGS_NEEDS, "input",
           first_rows(doors, "Stop switch on?", "Stop: switch is on", "Test link"), grid=True,
           like=trig_builder["like"], comes_in=trig_builder["comes_in"], card=trig_builder["card"] + SETTINGS_CARD)
    w.step("HAND OVER TO THE ENQUIRY DESK",
           ["We start a note for this message, with the channel and the raw message.",
            "We pass the note to the enquiry desk, which does all the work.",
            "The desk reads, labels, answers and saves the message.",
            "Its short result comes back here when the desk is done."],
           "Code node sets ctx {system, channel, raw, settings, test_mode, started_at}. Calls SAL1 SUB 10 (the installer fills its id). "
           "A run from the test webhook gets the result back.", "logic", [["Start the note", "Run the enquiry desk"]],
           like="You write a cover note and pass the message to the desk that does the work.",
           card=["The desk's result: kind {out.result.intent|words}, urgent {out.result.urgency|say:high=yes;*=no}.",
                 "The path it took: {out.result.path|say:sales_reply=a new enquiry;support_handoff=a customer we know;log_only=not a sales message;fallback=the AI did not answer}.",
                 "The reply: {out.result.status|say:dry_run=written, but not sent in a test run;sent=sent;sent_to_support=none, the support team takes over;logged=none, the message is only noted;blocked=blocked;cancelled=cancelled;drafted=written, not sent yet}.",
                 "Rows added to our lists: {rows_added|count}. Team messages: {would_send|count}."])
    return w


def form_fields():
    return [{"fieldLabel": "Name", "requiredField": True},
            {"fieldLabel": "Email", "fieldType": "email", "requiredField": True},
            {"fieldLabel": "Phone"},
            {"fieldLabel": "Service", "fieldType": "dropdown",
             "fieldOptions": {"values": [{"option": "Not sure yet"}, {"option": "Teeth cleaning"}, {"option": "Braces or aligners"},
                                         {"option": "Dental implant"}, {"option": "Teeth whitening"}]}},
            {"fieldLabel": "Message", "fieldType": "textarea", "requiredField": True}]


def sub10(base):
    w = WF("SAL1_SUB_10", "SAL1 SUB 10 Process Enquiry", "SUB", SYSTEM,
           "Runs the enquiry through every step: read, record, classify, choose a path, draft, approve, send, alert, log. "
           "Returns ctx.result for scoring.", folder="Blueprint / SAL-1 Enquiry Desk",
           tables=["sal_leads", "sal1_enquiries", "core_run_log", "core_decision_log"],
           tools=[("Gmail", "sends the reply by email."),
                  ("WhatsApp", "takes the reply back to people who wrote there."), ASKS_AND_TELLS], also=OTHER_TOOLS,
           example={"case": "sal1_arjun_email", "call": 0},
           here={"from": "One of the four entry workflows passes one new message to this one.",
                 "job": "We save the message, read it and get a reply ready for the owner.",
                 "person": ["Pick up the new message from the inbox.",
                            "Write the person down in the leads list.",
                            "Work out what the person wants and what is still missing.",
                            "Write a short reply that asks for the missing detail.",
                            "Ask the owner to say yes, and then send the reply.",
                            "Tell the team and note down what was done."],
                 "back": "The result goes back: what kind of message it was and what we did.",
                 "example": "Arjun asks for full home interiors, and the cards under the boxes follow that message.",
                 "people": "The owner says yes before a written reply goes out."})
    start(w)
    code(w, "Prepare the note", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.started_at = ctx.started_at || Date.now();
  ctx.match_request = { people_table: 'leads', messages_table: 'enquiries', follow_up_days: (ctx.settings.rules || {}).follow_up_days || 14 };
  return { json: ctx }; });
""")
    run_sub(w, "Tidy the message", "CORE_SUB_51")
    run_sub(w, "Match and save lead", "CORE_SUB_52")
    run_sub(w, "Label the message", "CORE_SUB_53")
    code(w, "Choose path", r"""
// Path rules, in order. One place to change routing for a client.
return $input.all().map((item) => {
  const ctx = item.json; const c = ctx.classification || {}; const s = ctx.settings; const m = ctx.message; const r = s.rules || {};
  const svc = (s.services || []).find(x => x.name === c.service) || {};
  ctx.owner = svc.owner || (s.owners || {}).default || '';
  if (['spam', 'auto_reply', 'empty', 'other'].includes(c.intent)) ctx.path = 'log_only';
  else if (c.intent === 'existing_customer') ctx.path = 'support_handoff';
  else if (c.source === 'fallback' || c.intent === 'unknown') ctx.path = 'fallback';
  else ctx.path = 'sales_reply';
  const labels = s.field_labels || {};
  // Someone who writes again is a follow-up, whatever the message asks. A question about a price or for advice still keeps its own rules.
  const words = `${m.subject || ''} ${m.text || ''}`; const again = c.intent === 'follow_up';
  const price = c.intent === 'pricing_question' || (again && /\b(price|prices|pricing|cost|costs|fees?|charges?|rates?|quote|quotation|discount|how much|kitna|kitne|kitni|kharcha|daam)\b|कितन|कीमत|दाम|खर्च|फीस/i.test(words));
  const advice = !price && (c.intent === 'advice_question' || (again && /\b(should i|is it (safe|ok|okay|legal|allowed)|can i (still )?(take|eat|drink|claim|deduct|use)|what (should|do) i do|side effects?|dose|dosage)\b/i.test(words)));
  ctx.draft_request = { purpose: again ? 'follow_up_reply' : 'enquiry_reply', to_name: m.sender.name,
    ask_for: (c.missing_fields || []).map(f => f === 'service' ? 'which service you are interested in' : (labels[f] || f).toLowerCase()),
    context: `Service: ${c.service || 'not clear'}. Intent: ${c.intent}. Urgency: ${c.urgency}.` +
      (price ? ' They asked about price: say a team member will share the details; do not state any price.' : '') +
      (advice ? ' They asked for advice: say the right person will reply; give no advice.' : '') +
      (c.urgency === 'high' ? ' It is urgent: say the team has been told and will contact them as soon as possible.' : ''),
    force_approval: (price && r.price_needs_approval !== false) || (advice && r.advice_needs_approval !== false),
    // A price or advice question is answered by a fixed template (settings.templates.price_reply, advice_reply). The model is not called.
    risk: price ? 'price' : advice ? 'advice' : '',
    template_only: (price || advice) && r.risky_reply_by_template !== false };
  return { json: ctx };
});
""")
    switch(w, "Which path?", "={{ $json.path }}", ["log_only", "support_handoff", "fallback", "sales_reply"], fallback=False,
           labels={"log_only": "Not a sales message", "support_handoff": "A customer we know", "fallback": "The AI did not answer", "sales_reply": "A new enquiry"})
    run_sub(w, "Draft reply", "CORE_SUB_54")
    code(w, "Prepare the reply", r"""
const REPLY = { form: 'email', email: 'email', whatsapp: 'whatsapp', telegram: 'telegram', webhook: 'email' };
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message; const s = ctx.settings; const d = ctx.draft || {};
  const ch = REPLY[m.channel] || 'email';
  // On WhatsApp the handle is the full number with the country code, just as WhatsApp gave it. phone_digits is only its last 10 digits.
  ctx.outbound = { channel: ch, to: ch === 'email' ? m.sender.email : m.sender.handle,
    subject: d.subject || '', text: d.text || '' };
  ctx.needs_approval = !!d.needs_approval || !(s.rules || {}).auto_send_simple_ack;
  return { json: ctx };
});
""")
    if_(w, "Needs approval?", "={{ $json.needs_approval }}")
    code(w, "Use the fixed reply", r"""
// The model failed. A safe fixed message goes out and the team gets the raw message.
return $input.all().map((item) => { const ctx = item.json; const s = ctx.settings; const b = s.business || {}; const m = ctx.message;
  const text = `Hi ${(m.sender.name || '').split(' ')[0] || 'there'},\n\nThank you for contacting ${b.name || 'us'}. We have your message and a member of our team will reply shortly.\n\n${b.signature || 'Team ' + (b.name || '')}`;
  ctx.draft = { subject: `We have your message`, text, risk_flags: [], needs_approval: false, used_fallback: true, source: 'template_fallback', purpose: 'fallback' };
  ctx.outbound = { channel: m.channel === 'whatsapp' ? 'whatsapp' : 'email', to: m.channel === 'whatsapp' ? m.sender.handle : m.sender.email, subject: ctx.draft.subject, text };
  ctx.needs_approval = false; return { json: ctx }; });
""")
    run_sub(w, "Ask approver", "CORE_SUB_55")
    code(w, "Apply decision", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision === 'approved') ctx.outbound.text = a.final_text || ctx.outbound.text;
  else { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'approval ' + (a.decision || 'missing'); }
  return { json: ctx }; });
""")
    run_sub(w, "Send email or WhatsApp", "CORE_SUB_56")
    code(w, "Prepare support alert", r"""
return $input.all().map((item) => { const ctx = item.json; const r = (ctx.classification || {}).risk;
  // 17 Dec 2026: a price cue in an existing customer's message is named, so the right person answers it.
  ctx.support_note = 'Existing customer. No sales reply sent. Support should pick this up.' +
    (r === 'price' ? ' They ask about a price or fee: the right person should answer.' : '');
  return { json: ctx }; });
""")
    noop(w, "Skip: no reply needed", notes="Spam, auto-replies, job applications and sales pitches. No reply, no alert.")
    code(w, "Finish record", r"""
// Works out the final status and the result row, then updates the enquiry.
return $input.all().map((item) => {
  const ctx = item.json; const c = ctx.classification || {}; const sent = ctx.sent || {}; const a = ctx.approval;
  let action = 'log_only';
  if (ctx.path === 'support_handoff') action = 'alert_support';
  else if (ctx.path === 'sales_reply') action = (ctx.draft || {}).needs_approval ? 'reply_after_approval' : 'reply_auto';
  else if (ctx.path === 'fallback') action = 'reply_auto';
  const status = ctx.path === 'log_only' ? 'logged' : ctx.path === 'support_handoff' ? 'sent_to_support' : (sent.status || 'drafted');
  ctx.result = { record_id: ctx.record_id, enquiry_id: ctx.message.external_id || ctx.record_id, intent: c.intent, urgency: c.urgency || 'normal',
    service: c.service || '', missing_fields: c.missing_fields || [], action, path: ctx.path, status, approval: a ? a.decision : '',
    sent: sent.status || '', used_fallback: !!(ctx.draft || {}).used_fallback, reply_source: (ctx.draft || {}).source || '', seconds: Math.round((Date.now() - ctx.started_at) / 1000) };
  ctx.store_request = { action: 'update', table: 'enquiries', data: { record_key: ctx.record_id, status, intent: c.intent || '', urgency: c.urgency || '',
    service: c.service || '', missing_fields: (c.missing_fields || []).join('|'), reply_text: (ctx.outbound || {}).text || '',
    reply_status: sent.status || '', approved_by: a ? (a.by || '') : '', replied_at: sent.status === 'sent' ? sent.at : '',
    seconds_to_first_reply: sent.status === 'sent' ? ctx.result.seconds : '' } };
  return { json: ctx };
});
""")
    run_sub(w, "Update enquiry", "CORE_SUB_63")
    code(w, "Build team alert", r"""
return $input.all().map((item) => {
  const ctx = item.json; const c = ctx.classification || {}; const m = ctx.message; const r = ctx.result;
  if (ctx.path === 'log_only' && c.intent === 'empty' && m.not_text) {
    // A voice message or a picture is a customer too. We cannot read it, so a person must open it.
    ctx.alert = { kind: 'enquiry', urgent: true, title: `Someone sent ${m.not_text}`,
      text: `${m.sender.name || 'Someone'} (${m.sender.email || m.sender.phone || m.sender.handle}) sent ${m.not_text} with no words, by ${m.channel}.\nWe cannot read it here and have not answered. Please open it and write back.` };
    return { json: ctx }; }
  if (ctx.path === 'log_only') { ctx.alert = { skip: true }; return { json: ctx }; }
  const title = ctx.path === 'support_handoff' ? 'Existing customer wrote in' : ctx.path === 'fallback' ? 'Enquiry needs a person (AI was down)' : 'New enquiry';
  ctx.alert = { kind: 'enquiry', urgent: c.urgency === 'high', title,
    text: `${m.sender.name || 'Someone'} (${m.sender.email || m.sender.phone || m.sender.handle})\nService: ${c.service || 'not clear'} | Intent: ${c.intent}\n` +
      `Owner: ${ctx.owner || 'not set'} | Reply: ${r.sent || r.status}\n\n"${m.text.slice(0, 300)}"` };
  return { json: ctx };
});
""")
    run_sub(w, "Alert team", "CORE_SUB_61")
    run_sub(w, "Write run log", "CORE_SUB_62")
    code(w, "Return result", r"""
return $input.all().map((item) => { const j = item.json; const al = j.alerted || {};
  if (j.result) j.result.team_alert = al.skipped ? ('skipped: ' + (al.reason || 'no reason given')) : al.channel ? ('sent: ' + al.channel) : '';
  return { json: Object.assign({ result: j.result }, { record_id: j.record_id, path: j.path }) }; });
""")
    w.chain("Start", "Prepare the note", "Tidy the message", "Match and save lead", "Label the message", "Choose path", "Which path?")
    w.link("Which path?", "Skip: no reply needed", 0)
    w.link("Which path?", "Prepare support alert", 1)
    w.link("Which path?", "Use the fixed reply", 2)
    w.link("Which path?", "Draft reply", 3)
    w.chain("Draft reply", "Prepare the reply", "Needs approval?")
    w.link("Needs approval?", "Ask approver", 0)
    w.link("Needs approval?", "Send email or WhatsApp", 1)
    w.chain("Ask approver", "Apply decision", "Send email or WhatsApp")
    w.link("Use the fixed reply", "Send email or WhatsApp")
    for n in ("Send email or WhatsApp", "Prepare support alert", "Skip: no reply needed"):
        w.link(n, "Finish record")
    w.chain("Finish record", "Update enquiry", "Build team alert", "Alert team", "Write run log", "Return result")
    w.step("TAKE THE MESSAGE",
           ["The message comes from the web form, email, WhatsApp or another tool.",
            "We start one note for this message, and every later step adds to that note."],
           "ctx from SAL1 MAIN 01, 02, 04 or 05. Sets ctx.match_request (tables leads and enquiries).", "logic",
           [["Start", "Prepare the note"]],
           like="You pick up a new message from the inbox.",
           comes_in=["One new message from {in.raw.from.value.0.name}, sent by {in.channel}.",
                     "{in.raw.from.value.0.name|first} wrote: \"{in.raw.text|line:2}\""],
           card=["One note is open for this message, and it holds the message as it came.",
                 "The sender will be looked up in the {out.match_request.people_table} list."])
    w.step("SAVE WHO WROTE",
           ["The message is put in one clean shape, with a place for each detail.",
            "We look for the person in the leads list by email first, and then by phone.",
            "A new person gets a new row, and a person we know keeps the old row.",
            "The message is saved in its own row and linked to that person."],
           "CORE SUB 51, CORE SUB 52, tables sal_leads and sal1_enquiries", "write",
           [["Tidy the message", "Match and save lead"]],
           like="You tidy the message and check if this person is already in the leads list.",
           cases=[("If the same person writes again within two weeks",
                   ["No second lead is made, and the team sees the message as urgent."])],
           card=["The message is tidy: from {out.message.sender.name}, {out.message.sender.email}, received on {out.message.received_at|when}.",
                 "{out.message.sender.name|first} {out.person.is_new|say:true=is new, so the leads list gets a new row;false=is already in the leads list, so no new row is made}.",
                 "The message is saved in its own row with the status {rows_added.-1.row.status}."])
    w.step("WORK OUT WHAT THEY WANT",
           ["Fixed rules look at the message first, and they catch spam and auto-replies.",
            "Then the AI reads the message and gives it a few labels.",
            "We check every label, and a price or advice question is always marked for a person.",
            "At the end we pick one of four paths for the message."],
           "CORE SUB 53, settings.rules, settings.services (owner of each service)", "model",
           [["Label the message", "Choose path", "Which path?"]],
           like="You read the message and note what they want and what is still missing.",
           card=["Kind: {out.classification.intent|words}. Urgent: {out.classification.urgency|say:high=yes;*=no}. Service: {out.classification.service}.",
                 "{out.message.sender.name|first} told us: {out.classification.given_details|values|list}.",
                 "Still missing: {out.classification.missing_fields|list}.",
                 "Path: {out.path|say:sales_reply=a new enquiry;support_handoff=a customer we know;fallback=the AI did not answer;log_only=not a sales message}. Owner of the lead: {out.owner}."])
    w.step("WRITE, ASK, SEND",
           ["Each message takes one of four paths, and each path has its own row."],
           "CORE SUB 54, 55, 56. settings.rules: auto_send_simple_ack, price_needs_approval, advice_needs_approval. settings.dry_run.", "write",
           [["Skip: no reply needed", None, None, None, None, None],
            ["Prepare support alert", None, None, None, None, None],
            ["Use the fixed reply", None, None, None, None, "Send email or WhatsApp"],
            ["Draft reply", "Prepare the reply", "Needs approval?", None, None, None],
            [None, None, None, "Ask approver", "Apply decision", None]], grid=True,
           like="You write a short reply, show it to the owner and send it after a yes.", tools=["Gmail", "WhatsApp", "Telegram"],
           cases=[("The four paths, from the top row down",
                   ["Spam or not a sales message: we note it down, and send no reply.",
                    "A customer we know: we tell the support person, and send no sales reply.",
                    "The AI did not answer: a safe fixed reply goes out, and nobody is asked.",
                    "A new enquiry: the AI writes two lines, and we add a greeting and a question."]),
                  ("Before a written reply goes out",
                   ["The owner must say yes first, unless the settings let short replies go alone.",
                    "A reply about price or advice always waits for a yes."]),
                  ("In a test run", ["Nothing is really sent, and the reply is only saved for you to read."])],
           card=["The reply says: \"{out.outbound.text|line:2}\"",
                 "Then it asks: \"{out.outbound.text|line:3}\"",
                 "It is for {out.outbound.to}, by {out.outbound.channel}.",
                 "Must the owner say yes first? {out.needs_approval|yesno}. The owner's answer: {out.approval.decision}.",
                 "Was it sent? {out.sent.status|say:sent=Yes;dry_run=No, this is a test run, so nothing is really sent;blocked=No, it was blocked;cancelled=No, it was cancelled}."])
    w.step("TELL THE TEAM, NOTE IT DOWN",
           ["The message row gets its final status and the full text of the reply.",
            "The team gets one alert with the name, the service and the owner of the lead.",
            "One line goes in the run log, with what happened and how long it took.",
            "The result goes back to the workflow that handed the message over."],
           "CORE SUB 63, 61, 62. Returns ctx.result (used for scoring a demo run).", "write",
           [["Finish record", "Update enquiry", "Build team alert", "Alert team", "Write run log", "Return result"]],
           like="You update the message row, tell the team and write one line in the log book.", tools=["Telegram"],
           card=["The message row is updated: {rows_updated.0.changed.status|say:dry_run=the reply was written in a test run, not sent;sent=the reply was sent;blocked=the reply was blocked;cancelled=the reply was cancelled}.",
                 "The team alert starts: \"{would_send.-1.text|plain|line:1}\"",
                 "It names the sender: \"{would_send.-1.text|plain|line:2}\"",
                 "{rows_added|count} new rows go in the log books.",
                 "What goes back: kind {out.result.intent|words}. The team was told by {would_send.-1.by}."])
    return w


def scorecard(base):
    w = WF("SAL1_MAIN_03", "SAL1 MAIN 03 Daily Scorecard", "MAIN", SYSTEM,
           "Once a day: counts enquiries by status and intent, the ones not finished yet (waiting for approval, or stopped) "
           "and the average time to first reply, and posts the numbers to the team.",
           start=start_box("Posts yesterday's SAL-1 numbers to the team at 9:00.", "Run it by hand once from the editor.", ""),
           folder="Blueprint / SAL-1 Enquiry Desk / MAIN intake")
    schedule(w, "Every day at 9:00", "0 9 * * *")
    config(w, "Config", settings_for(base))
    if_(w, "Stop switch on?", "={{ $json.settings.kill_switch }}")
    noop(w, "Stop: switch is on")
    code(w, "Ask for enquiries", r"""
const j = $input.first().json; return [{ json: { system: 'SAL-1', settings: j.settings, store_request: { action: 'list', table: 'enquiries' } } }];
""")
    run_sub(w, "Read enquiries", "CORE_SUB_63")
    code(w, "Count the day", r"""
const ctx = $input.first().json; const rows = (ctx.store_result || {}).rows || [];
const since = Date.now() - 864e5; const day = rows.filter(r => new Date(r.received_at || r.createdAt || 0).getTime() >= since);
const by = (k) => day.reduce((a, r) => { a[r[k] || 'none'] = (a[r[k] || 'none'] || 0) + 1; return a; }, {});
const secs = day.map(r => Number(r.seconds_to_first_reply)).filter(n => n > 0);
const avg = secs.length ? Math.round(secs.reduce((a, b) => a + b, 0) / secs.length) : null;
ctx.alert = { kind: 'scorecard', title: 'Daily scorecard', text: `Enquiries in the last 24 hours: ${day.length}\n` +
  `By status: ${JSON.stringify(by('status'))}\nBy intent: ${JSON.stringify(by('intent'))}\n` +
  // A row keeps the status 'received' until its run finishes: it is waiting for an approval, or its run stopped.
  `Not finished yet (waiting for approval, or stopped): ${day.filter(r => !r.status || r.status === 'received').length}\nAverage seconds to first reply: ${avg ?? 'no replies sent'}` };
delete ctx.store_result; return [{ json: ctx }];
""")
    run_sub(w, "Post scorecard", "CORE_SUB_61")
    w.chain("Every day at 9:00", "Config", "Stop switch on?")
    w.link("Stop switch on?", "Stop: switch is on", 0)
    w.link("Stop switch on?", "Ask for enquiries", 1)
    w.chain("Ask for enquiries", "Read enquiries", "Count the day", "Post scorecard")
    w.start.update({"job": "Each morning we count yesterday's enquiries and post the numbers to the team.",
                    "person": ["Look at the clock, and start at the same time each morning.",
                     "Read the list of enquiries from the last day.",
                     "Count them by status and by kind of message.",
                     "Post the numbers where the whole team can see them."],
                    "example": "The four demo enquiries of 2 December, counted the next morning.",
                    "people": "Nobody has to approve this, since it only counts and reports."})
    w.example = {"case": "sal1_scorecard",
                 "call": 0}
    w.step("START EACH MORNING",
           ["A clock starts this workflow once a day, in the morning.",
            "It goes by the clock of the business, not of the server."] + SETTINGS_WHAT,
           "Schedule Trigger, cron 0 9 * * * (time zone of the business, in the workflow settings)." + SETTINGS_NEEDS,
           "input",
           first_rows(["Every day at 9:00"], "Stop switch on?", "Stop: switch is on"), grid=True,
           like="You begin this job at the same time each morning, before the day gets busy.",
           comes_in=['Nothing comes in. The clock starts the run by itself.'],
           card=['The run started on {case.started|when}.'] + SETTINGS_CARD)
    w.step("COUNT AND TELL THE TEAM",
           ["We read every enquiry row and keep those of the last day.",
            "We count them by status and by kind of message.",
            "We count the ones still waiting for a yes.",
            "We work out the usual time to a first reply.",
            "The numbers go to the team as one short post."],
           "CORE SUB 63 (list all enquiries), CORE SUB 61 (alert). Counts rows whose received_at is in the last 24 hours.",
           "write",
           [["Ask for enquiries", "Read enquiries", "Count the day", "Post scorecard"]],
           like="You count yesterday's enquiries and tell the team the numbers.",
           card=["The post starts: \"{would_send.0.text|plain|line:1}\"",
                 "Then: \"{would_send.0.text|plain|line:2}\"",
                 "Its third line: \"{would_send.0.text|plain|line:3}\"",
                 "There, \"dry_run\" means a test reply, and \"sent_to_support\" means the support team has it.",
                 "It went to the team by {out.alerted.channel}."])
    return w


def build_sal1(base):
    form = {"make": lambda w: form_trigger(w, "Enquiry form", "sal1-enquiry", "Send us your enquiry",
                                           "Tell us what you need. We reply within minutes.", form_fields()),
            "title": "TAKE THE FORM",
            "like": "You sit at the front desk and take each form that comes in.",
            "what": ["A visitor fills in the enquiry form on the website and presses send.",
                     "The form asks for a name, an email, a service and a message.",
                     "Each form that is sent starts one run of this workflow."],
            "needs": "Form Trigger, path sal1-enquiry: nothing to set, the form is built into n8n. Put its link on any website.",
            "comes_in": ["A form filled in by {in.Name}, about {in.Service}.",
                         "The message says: \"{in.Message|line:2|clip:70}\""],
            "card": ["The form goes on as it came, from {out.Name}, {out.Email}."],
            "job": "When the web form comes in, we reply fast, save the lead and tell the team.",
            "person": ["Take the form that the visitor filled in.", "Read the house rules, and stop if the owner said stop.",
                       "Pass the message to the enquiry desk, which does the work.",
                       "The desk saves the lead, writes a reply and tells the team."],
            "example": "Aditya asks for an office fit-out through the web form.", "case": "sal1_aditya_form", "creds": []}
    email = {"make": lambda w: gmail_trigger(w, "New Gmail message"),
             "other_door": lambda w: imap(w, "ALT: New email"),
             "title": "TAKE THE EMAIL",
             "like": "You open the shared inbox and pick up each new email.",
             "what": ["This workflow looks into the Gmail inbox of the business once a minute.",
                      "Each new email in that inbox starts one run of this workflow.",
                      "The email comes with its sender, its subject line and its text.",
                      "The second door is for a business that uses Yahoo Mail."],
             "needs": "Gmail credential 'AutoFlow Gmail' (sign in with Google). Any other mailbox: IMAP credential 'AutoFlow Enquiry Inbox', then switch that node on and the Gmail node off.",
             "comes_in": ["An email from {in.from.value.0.name}, {in.from.value.0.address}.",
                          "Its subject line is \"{in.subject}\"."],
             "card": ["The email goes on as it came, with the subject \"{out.subject}\"."],
             "job": "When an email reaches the inbox, we reply fast, save the lead and tell the team.",
             "person": ["Pick up each new email from the enquiry inbox.", "Read the house rules, and stop if the owner said stop.",
                        "Pass the message to the enquiry desk, which does the work.",
                        "The desk saves the lead, writes a reply and tells the team."],
             "example": "Arjun writes an email about full home interiors.", "case": "sal1_arjun_email",
             "creds": ["Gmail OAuth2 'AutoFlow Gmail'", "ALT IMAP 'AutoFlow Enquiry Inbox'"]}
    wa = {"make": lambda w: whatsapp_trigger(w, "New WhatsApp message"),
          "title": "TAKE THE WHATSAPP MESSAGE",
          "like": "You watch the business phone and pick up each new chat message.",
          "what": ["WhatsApp hands each new message to this workflow at once.",
                   "Each message that arrives starts one run of this workflow.",
                   "The message comes with the sender's name, phone number and text."],
          "needs": "WhatsApp credential 'AutoFlow WhatsApp App' (client id and secret of the Meta app). The node signs up with Meta by itself. One such node per Meta app.",
          "comes_in": ["A WhatsApp message from {in.contacts.0.profile.name}.",
                       "It says: \"{in.messages.0.text.body|clip:80}\""],
          "card": ["The message goes on as it came, from {out.contacts.0.profile.name}."],
          "job": "When a WhatsApp message comes in, we reply fast, save the lead and tell the team.",
          "person": ["Pick up each new WhatsApp message that reaches the business number.", "Read the house rules, and stop if the owner said stop.",
                     "Pass the message to the enquiry desk, which does the work.",
                     "The desk saves the lead, writes a reply and tells the team."],
          "example": "Sneha must move in within three weeks and asks for a fast start.", "case": "sal1_sneha_whatsapp", "creds": ["WhatsApp app 'AutoFlow WhatsApp App'"]}
    hook = {"make": lambda w: webhook(w, "Enquiry from another tool", "sal1-enquiry-in", respond="onReceived"),
            "title": "TAKE THE ENQUIRY FROM ANOTHER TOOL",
            "like": "You take the enquiries that other tools pass on to you.",
            "what": ["Another tool, such as a website or an ad form, sends the enquiry here.",
                     "The sender must show a private key, so that strangers cannot post here.",
                     "Each enquiry that arrives starts one run of this workflow."],
            "needs": "Header Auth 'AutoFlow Intake Key' on the path sal1-enquiry-in. Any system that can POST JSON: website forms, CRMs, ad lead forms, Zapier.",
            "comes_in": ["An enquiry passed on by another tool, from {in.body.name}.",
                         "Its subject line is \"{in.body.subject}\"."],
            "card": ["The enquiry goes on as it came, from {out.body.name}, {out.body.email}."],
            "job": "When another tool sends an enquiry, we reply fast, save the lead and tell the team.",
            "person": ["Take each enquiry that another tool sends in.", "Read the house rules, and stop if the owner said stop.",
                       "Pass the message to the enquiry desk, which does the work.",
                       "The desk saves the lead, writes a reply and tells the team."],
            "example": "Vikram, a customer we know, asks about a booking.", "case": "sal1_vikram_webhook",
            "creds": ["Header Auth 'AutoFlow Intake Key'"]}
    ws = [
        intake_main("SAL1_MAIN_01", 1, "Form Enquiry", True,
                    "MAIN intake for the demo. A web form enquiry gets a reply, a lead record and a team alert.", form, "form", base),
        intake_main("SAL1_MAIN_02", 2, "Email Enquiry", False,
                    "ALT intake. New emails in the enquiry inbox go through the same steps. Auto-replies are logged, not answered.",
                    email, "email", base),
        scorecard(base),
        intake_main("SAL1_MAIN_04", 4, "WhatsApp Enquiry", False,
                    "ALT intake. WhatsApp messages from the Cloud API go through the same steps; replies go back on WhatsApp.",
                    wa, "whatsapp", base, "Set send.whatsapp.phone_number_id."),
        intake_main("SAL1_MAIN_05", 5, "Webhook Enquiry", False,
                    "ALT intake. Any system that can POST JSON (website, CRM, ad lead forms) feeds the same steps.",
                    hook, "webhook", base),
        sub10(base),
    ]
    return ws
