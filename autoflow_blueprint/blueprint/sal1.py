"""
sal1.py - SAL-1 Enquiry Desk.

MAIN path (demo): SAL1 MAIN 01 Form Enquiry.
ALT intake paths: SAL1 MAIN 02 Email Enquiry, SAL1 MAIN 04 WhatsApp Enquiry, SAL1 MAIN 05 Any Webhook Enquiry.
Every intake MAIN hands the same context to SAL1 SUB 10 Process Enquiry.
"""
import copy
from lib import WF, code, config, if_, switch, run_sub, start, noop, webhook, form_trigger, imap, schedule

SYSTEM = "SAL-1"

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
  let fromTest = false; try { fromTest = $('Test webhook').isExecuted; } catch (e) { fromTest = false; }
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
    webhook(w, "Test webhook", f"sal1-main{num:02d}-test")
    config(w, "Config", settings_for(base_settings))
    if_(w, "Kill switch on?", "={{ $json.settings.kill_switch }}")
    noop(w, "Stopped by kill switch")
    code(w, "Build context", HAND_OVER_JS.replace("__CHANNEL__", channel))
    run_sub(w, "Run SAL1 SUB 10", "SAL1_SUB_10")
    w.link(trig, "Config")
    w.link("Test webhook", "Config")
    w.chain("Config", "Kill switch on?")
    w.link("Kill switch on?", "Stopped by kill switch", 0)
    w.link("Kill switch on?", "Build context", 1)
    w.chain("Build context", "Run SAL1 SUB 10")
    w.step(f"{'MAIN' if demo else 'ALT'} INTAKE: {title.upper()}", trig_builder["what"],
           trig_builder["needs"], "input", [[trig], ["Test webhook"]])
    w.step("SETTINGS AND SAFETY", "Loads every setting. Stops here if the kill switch is on.",
           "Config node", "logic", [["Config", "Kill switch on?"], ["Stopped by kill switch"]])
    w.step("HAND OVER", "Builds the context and runs SAL1 SUB 10. The test webhook gets the result back.",
           "SAL1 SUB 10 id (install.py fills it)", "logic", [["Build context", "Run SAL1 SUB 10"]])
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
           tables=["sal_leads", "sal1_enquiries", "core_run_log", "core_decision_log"])
    start(w)
    code(w, "Prepare context", r"""
return $input.all().map((item) => { const ctx = item.json; ctx.started_at = ctx.started_at || Date.now();
  ctx.match_request = { people_table: 'leads', messages_table: 'enquiries', follow_up_days: (ctx.settings.rules || {}).follow_up_days || 14 };
  return { json: ctx }; });
""")
    run_sub(w, "Normalize message", "CORE_SUB_51")
    run_sub(w, "Match and save lead", "CORE_SUB_52")
    run_sub(w, "Classify message", "CORE_SUB_53")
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
  ctx.draft_request = { purpose: c.intent === 'follow_up' ? 'follow_up_reply' : 'enquiry_reply', to_name: m.sender.name,
    ask_for: (c.missing_fields || []).map(f => f === 'service' ? 'which service you are interested in' : (labels[f] || f).toLowerCase()),
    context: `Service: ${c.service || 'not clear'}. Intent: ${c.intent}. Urgency: ${c.urgency}.` +
      (c.intent === 'pricing_question' ? ' They asked about price: say a team member will share the details; do not state any price.' : '') +
      (c.intent === 'advice_question' ? ' They asked for advice: say the right person will reply; give no advice.' : '') +
      (c.urgency === 'high' ? ' It is urgent: say the team has been told and will contact them as soon as possible.' : ''),
    force_approval: (c.intent === 'pricing_question' && r.price_needs_approval !== false) || (c.intent === 'advice_question' && r.advice_needs_approval !== false),
    // A price or advice question is answered by a fixed template (settings.templates.price_reply, advice_reply). The model is not called.
    risk: c.intent === 'pricing_question' ? 'price' : c.intent === 'advice_question' ? 'advice' : '',
    template_only: ['pricing_question', 'advice_question'].includes(c.intent) && r.risky_reply_by_template !== false };
  return { json: ctx };
});
""")
    switch(w, "Which path?", "={{ $json.path }}", ["log_only", "support_handoff", "fallback", "sales_reply"], fallback=False)
    run_sub(w, "Draft reply", "CORE_SUB_54")
    code(w, "Prepare outbound", r"""
const REPLY = { form: 'email', email: 'email', whatsapp: 'whatsapp', telegram: 'telegram', webhook: 'email' };
return $input.all().map((item) => {
  const ctx = item.json; const m = ctx.message; const s = ctx.settings; const d = ctx.draft || {};
  const ch = REPLY[m.channel] || 'email';
  ctx.outbound = { channel: ch, to: ch === 'email' ? m.sender.email : (ch === 'whatsapp' ? m.sender.phone_digits || m.sender.handle : m.sender.handle),
    subject: d.subject || '', text: d.text || '' };
  ctx.needs_approval = !!d.needs_approval || !(s.rules || {}).auto_send_simple_ack;
  return { json: ctx };
});
""")
    if_(w, "Needs approval?", "={{ $json.needs_approval }}")
    code(w, "Fixed acknowledgement", r"""
// The model failed. A safe fixed message goes out and the team gets the raw message.
return $input.all().map((item) => { const ctx = item.json; const s = ctx.settings; const b = s.business || {}; const m = ctx.message;
  const text = `Hi ${(m.sender.name || '').split(' ')[0] || 'there'},\n\nThank you for contacting ${b.name || 'us'}. We have your message and a member of our team will reply shortly.\n\n${b.signature || 'Team ' + (b.name || '')}`;
  ctx.draft = { subject: `We have your message`, text, risk_flags: [], needs_approval: false, used_fallback: true, source: 'template_fallback', purpose: 'fallback' };
  ctx.outbound = { channel: m.channel === 'whatsapp' ? 'whatsapp' : 'email', to: m.channel === 'whatsapp' ? m.sender.phone_digits : m.sender.email, subject: ctx.draft.subject, text };
  ctx.needs_approval = false; return { json: ctx }; });
""")
    run_sub(w, "Ask approver", "CORE_SUB_55")
    code(w, "Apply decision", r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision === 'approved') ctx.outbound.text = a.final_text || ctx.outbound.text;
  else { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'approval ' + (a.decision || 'missing'); }
  return { json: ctx }; });
""")
    run_sub(w, "Send reply", "CORE_SUB_56")
    code(w, "Prepare support alert", r"""
return $input.all().map((item) => { const ctx = item.json; const r = (ctx.classification || {}).risk;
  // 17 Dec 2026: a price cue in an existing customer's message is named, so the right person answers it.
  ctx.support_note = 'Existing customer. No sales reply sent. Support should pick this up.' +
    (r === 'price' ? ' They ask about a price or fee: the right person should answer.' : '');
  return { json: ctx }; });
""")
    noop(w, "Log only", notes="Spam, auto-replies, job applications and sales pitches. No reply, no alert.")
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
    w.chain("Start", "Prepare context", "Normalize message", "Match and save lead", "Classify message", "Choose path", "Which path?")
    w.link("Which path?", "Log only", 0)
    w.link("Which path?", "Prepare support alert", 1)
    w.link("Which path?", "Fixed acknowledgement", 2)
    w.link("Which path?", "Draft reply", 3)
    w.chain("Draft reply", "Prepare outbound", "Needs approval?")
    w.link("Needs approval?", "Ask approver", 0)
    w.link("Needs approval?", "Send reply", 1)
    w.chain("Ask approver", "Apply decision", "Send reply")
    w.link("Fixed acknowledgement", "Send reply")
    for n in ("Send reply", "Prepare support alert", "Log only"):
        w.link(n, "Finish record")
    w.chain("Finish record", "Update enquiry", "Build team alert", "Alert team", "Write run log", "Return result")
    w.step("START", "Takes the context from an intake MAIN.", "ctx from SAL1 MAIN 01, 02, 04 or 05", "logic",
           [["Start", "Prepare context"]])
    w.step("READ AND RECORD", "Puts the message in one shape. Finds or adds the lead. Saves the enquiry.",
           "CORE SUB 51, CORE SUB 52, tables sal_leads and sal1_enquiries", "write",
           [["Normalize message", "Match and save lead"]])
    w.step("UNDERSTAND AND ROUTE", "Labels the message, then picks one of four paths.",
           "CORE SUB 53, settings.rules", "model", [["Classify message", "Choose path", "Which path?"]])
    w.step("WRITE, APPROVE, SEND", "Rows from the top: spam is only logged. A customer goes to Support. AI down: fixed message. "
           "Sales: draft, approve if needed, send.", "CORE SUB 54, 55, 56", "write",
           [["Log only", None, None, None, None, None],
            ["Prepare support alert", None, None, None, None, None],
            ["Fixed acknowledgement", None, None, None, None, "Send reply"],
            ["Draft reply", "Prepare outbound", "Needs approval?", None, None, None],
            [None, None, None, "Ask approver", "Apply decision", None]], grid=True)
    w.step("FINISH", "Updates the enquiry, alerts the team, writes the run log, returns ctx.result.",
           "CORE SUB 63, 61, 62", "write",
           [["Finish record", "Update enquiry", "Build team alert", "Alert team", "Write run log", "Return result"]])
    return w


def scorecard(base):
    w = WF("SAL1_MAIN_03", "SAL1 MAIN 03 Daily Scorecard", "MAIN", SYSTEM,
           "Once a day: counts enquiries by status and intent, the ones not finished yet (waiting for approval, or stopped) "
           "and the average time to first reply, and posts the numbers to the team.",
           start=start_box("Posts yesterday's SAL-1 numbers to the team at 9:00.", "Run it by hand once from the editor.", ""),
           folder="Blueprint / SAL-1 Enquiry Desk / MAIN intake")
    schedule(w, "Every day at 9:00", "0 9 * * *")
    config(w, "Config", settings_for(base))
    if_(w, "Kill switch on?", "={{ $json.settings.kill_switch }}")
    noop(w, "Stopped by kill switch")
    code(w, "Ask for enquiries", r"""
const j = $input.first().json; return [{ json: { system: 'SAL-1', settings: j.settings, store_request: { action: 'list', table: 'enquiries', limit: 5000 } } }];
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
    w.chain("Every day at 9:00", "Config", "Kill switch on?")
    w.link("Kill switch on?", "Stopped by kill switch", 0)
    w.link("Kill switch on?", "Ask for enquiries", 1)
    w.chain("Ask for enquiries", "Read enquiries", "Count the day", "Post scorecard")
    w.step("EVERY MORNING", "Runs at 9:00 instance time.", "Instance time zone", "input", [["Every day at 9:00"]])
    w.step("SETTINGS AND SAFETY", "Loads settings. Stops if the kill switch is on.", "Config node", "logic",
           [["Config", "Kill switch on?"], ["Stopped by kill switch"]])
    w.step("COUNT AND POST", "Reads enquiries, counts the last 24 hours, posts to the team.",
           "CORE SUB 63, CORE SUB 61", "write", [["Ask for enquiries", "Read enquiries", "Count the day", "Post scorecard"]])
    return w


def build_sal1(base):
    form = {"make": lambda w: form_trigger(w, "Enquiry form", "sal1-enquiry", "Send us your enquiry",
                                           "Tell us what you need. We reply within minutes.", form_fields()),
            "what": "MAIN. The n8n web form a client can try in the demo. Put the link on any website.",
            "needs": "Nothing. The form is built into n8n.", "creds": []}
    email = {"make": lambda w: imap(w, "New email"),
             "what": "ALT. Reads new emails in the enquiry inbox.", "needs": "IMAP credential for the inbox",
             "creds": ["IMAP 'AutoFlow Enquiry Inbox'"]}
    wa = {"make": lambda w: webhook(w, "WhatsApp webhook", "sal1-whatsapp", respond="onReceived", auth=False),
          "what": "ALT. Receives WhatsApp Cloud API messages. Meta must be pointed at this URL.",
          "needs": "Meta app, WhatsApp number, webhook verify step (see SETUP)", "creds": []}
    hook = {"make": lambda w: webhook(w, "Enquiry webhook", "sal1-enquiry-in", respond="onReceived"),
            "what": "ALT. Any system that can POST JSON: website forms, CRMs, ad lead forms, Zapier.",
            "needs": "Header Auth 'AutoFlow Intake Key'", "creds": ["Header Auth 'AutoFlow Intake Key'"]}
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
