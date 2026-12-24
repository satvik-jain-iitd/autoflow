"""
sysbase.py - shared parts for the pillar systems built after SAL-1 (SAL-2, SAL-3, SUP-3, FIN-1, ...).

Every system follows the same skeleton as SAL-1:
  MAIN = its triggers + a Test webhook -> Config -> Kill switch on? -> Build context -> Run the system's SUB.
  SUB  = one job. It talks to tables only through CORE SUB 63, writes messages through CORE SUB 54 (system
         templates: facts from the record), asks a person through CORE SUB 55 and sends through CORE SUB 56.
The context (ctx) always carries: system, channel, raw (what the trigger received), settings, test_mode, now.
In test mode raw.now sets the clock, so a replay can play out days in seconds.
"""
import copy
import json

from lib import WF, NAMES, code, config, if_, noop, run_sub, webhook

CORE_TABLES = {"run_log": "@@TABLE:core_run_log@@", "decision_log": "@@TABLE:core_decision_log@@"}

TARGET = ("Render + Supabase first (n8n on Render, its database on Supabase). Laptop Docker or Oracle as fallback.")


def settings_for(base, system, tables, templates, **extra):
    """tables: {key used in store_request: Data Table name}. templates: the owner's message templates."""
    s = copy.deepcopy(base)
    s["system"] = system
    s["store"]["tables"] = dict(CORE_TABLES, **{k: f"@@TABLE:{v}@@" for k, v in tables.items()})
    s["templates"] = templates
    for k, v in extra.items():
        s[k] = v
    return s


def start_box(does, test, config_note=""):
    return {"does": does, "target": TARGET,
            "config": "Config node: business, store, templates, approval, send, switches. " + config_note,
            "test": test, "stop": "Set kill_switch = true in Config, or deactivate the workflow.", "owner": "Satvik"}


HAND_OVER = r"""
// Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
const TRIGGERS = __TRIGGERS__;
let fromTest = false, channel = 'unknown';
try { fromTest = $('Test webhook').isExecuted; } catch (e) { fromTest = false; }
if (!fromTest) for (const t of TRIGGERS) { try { if ($(t.node).isExecuted) { channel = t.channel; break; } } catch (e) { /* not in this run */ } }
const out = [];
for (const item of $input.all()) {
  const j = Object.assign({}, item.json); const settings = j.settings; delete j.settings;
  let raw;
  if (fromTest) raw = j.body || j;
  else if (j.headers && (j.body || j.query)) raw = Object.assign({}, j.query || {}, (j.body && typeof j.body === 'object') ? j.body : {});
  else raw = j;
  const test_mode = fromTest && settings.test_mode_on_test_webhook !== false;
  const now = test_mode && raw.now ? new Date(raw.now).toISOString() : new Date().toISOString();
  out.push({ json: { system: settings.system, channel: fromTest ? (raw.channel || 'test') : channel, raw, settings, test_mode, now, started_at: Date.now() },
    binary: item.binary });
}
return out;
"""


# The page after a form, when the SUB puts its words in ctx.page = {title, text}.
FORM_PAGE = ("={{ ($json.page || {}).title }}", "={{ ($json.page || {}).text }}")


# A short page for a person who clicked a link: the name of the business and a few plain words. body = a JavaScript expression that gives HTML.
def link_page(body):
    return ("={{ '<!doctype html><html><head><meta name=\"viewport\" content=\"width=device-width\"></head><body style=\"font-family:sans-serif;max-width:520px;margin:48px auto;padding:0 16px\"><h2>'"
            " + String((($json.settings || {}).business || {}).name || '').replace(/[<>&]/g, '') + '</h2>' + (" + body + ") + '</body></html>' }}")


CLOSED = link_page("'<p>Sorry, we cannot do this online right now. Please call us or write to us.</p>'")


def ask_page(words):
    """words = {"key": ("What it does", "The button")}: the page with one button. The key is raw.a of the link; "" stands for any other."""
    return link_page("((w) => '<p>' + w[0] + '</p><form method=\"post\"><input type=\"hidden\" name=\"go\" value=\"yes\"><button style=\"font-size:18px;padding:12px 20px\">' + w[1] + '</button></form>')"
                     "((" + json.dumps(words) + ")[String(($json.raw || {}).a || '').toLowerCase()] || " + json.dumps(words.get("", ["Press the button to go on.", "Go on"])) + ")")


def main(key, name, system, desc, folder, settings, sub_key, triggers, test_path, test_note,
         link_reply=None, wf_settings=None, reader=None, form_reply=None, link_ask=None):
    """reader: the plain notes (blueprint/reader/README.md) = {"story", "case", "call", "title", "like", "what", "needs", "comes_in",
    "card", "desk" (the plain name of the step that runs the SUB), "hand" {"title", "like", "what", "card"}}.
    triggers: [{"make": fn(w) -> node name, "channel": text, "what": text, "needs": text}].
    link_reply: an expression for the HTML page, when a trigger is a link a person clicks (channel 'link').
    link_ask: the words of a page with one button (ask_page), for a link that books, changes or cancels something. Mail programs open the
    links in a mail by themselves to check them, so opening the link must do nothing: only the button does. Its trigger takes GET and POST.
    form_reply: (title, message), two expressions for the page a person sees after sending the form (channel 'form'). The SUB must
    not wait for an approval before it returns, or the page comes late (reader format only)."""
    w = WF(key, name, "MAIN", system, desc,
           start=start_box(desc, f"POST a JSON body to the test webhook {test_path}. {test_note} "
                                 "Test mode: nothing is sent, approvals are automatic.".strip()),
           folder=folder, credentials=["Header Auth 'AutoFlow Test Key' on the test webhook"], settings=wf_settings,
           story=(reader or {}).get("story"), example={"case": reader["case"], "call": reader.get("call", 0)} if reader else None)
    # The step names: plain ones in the reader format, the first ones elsewhere (reader/renamed.json keeps the ids).
    test, switch, stopped, note = (("Test link", "Stop switch on?", "Stop: switch is on", "Start the note") if reader else
                                   ("Test webhook", "Kill switch on?", "Stopped by kill switch", "Build context"))
    names = [t["make"](w) for t in triggers]
    # n8n refuses a workflow that has a Respond to Webhook node while a webhook answers with its last node,
    # so when a link gets a page, the test webhook also answers through a Respond node (seen on n8n 2.34.6, 11 Dec 2026).
    webhook(w, test, test_path, respond="responseNode" if link_reply else "lastNode")
    config(w, "Config", settings)
    if_(w, switch, "={{ $json.settings.kill_switch }}")
    if link_reply:
        # Someone is waiting in front of a browser. Without an answer they would see an error of n8n.
        from lib import respond_html
        respond_html(w, stopped, CLOSED, notes="The stop switch is on: nothing is done, and the person sees a page that says so.")
    else:
        noop(w, stopped)
    tmap = [{"node": n, "channel": t["channel"]} for n, t in zip(names, triggers)]
    code(w, note, HAND_OVER.replace("__TRIGGERS__", json.dumps(tmap)).replace("$('Test webhook')", f"$('{test}')"))
    sub_title = NAMES.get(sub_key, sub_key)  # the SUB is built first, so its full name is known
    desk = reader["desk"] if reader else f"Run {sub_title}"
    # The mailbox step hands over all new mails at once (seen on n8n 2.34.6, 24 Dec 2026), so the SUB runs once for each mail.
    mailbox = any(n["name"] in names and n["type"].endswith("emailReadImap") for n in w.nodes)
    run_sub(w, desk, sub_key, each=mailbox)
    for n in names:
        w.link(n, "Config")
        if w.by_name[n]["parameters"].get("multipleMethods"):
            w.link(n, "Config", 1)
    w.link(test, "Config")
    w.chain("Config", switch)
    w.link(switch, stopped, 0)
    w.link(switch, note, 1)
    if link_ask:
        from lib import respond_html
        if_(w, "Did they press it?", "={{ $json.channel !== 'link' || ($json.raw || {}).go === 'yes' }}",
            notes="False when a person (or a mail program) only opened the link: they see a page with one button, and nothing is changed.")
        respond_html(w, "Show the button", ask_page(link_ask), notes="The page behind the link: one line and one button. The button sends the same link back with go = yes.")
        w.chain(note, "Did they press it?", desk)
        w.link("Did they press it?", "Show the button", 1)
    else:
        w.chain(note, desk)
    if reader:
        return _reader_steps(w, reader, names, test, switch, stopped, note, desk, link_reply, form_reply)
    w.step("TRIGGERS", "; ".join(t["what"] for t in triggers) + ". The test webhook replays a dataset row.",
           "; ".join(t["needs"] for t in triggers if t.get("needs")) or "Nothing", "input",
           [[n] for n in names] + [["Test webhook"]])
    w.step("SETTINGS AND SAFETY", "Loads every setting. Stops here if the kill switch is on.",
           "Config node", "logic", [["Config", "Kill switch on?"], ["Stopped by kill switch"]])
    if link_reply:
        from lib import respond_html
        if_(w, "Answer a link?", "={{ $json.channel === 'link' }}",
            notes="True when a person clicked the link: they get a page. The test webhook gets the JSON result.")
        respond_html(w, "Show page", link_reply)
        w.add("Return result", "n8n-nodes-base.respondToWebhook", 1.1, {"respondWith": "firstIncomingItem", "options": {}},
              notes="Ending for the test webhook: answers with the result as JSON.")
        w.chain(f"Run {sub_title}", "Answer a link?")
        w.link("Answer a link?", "Show page", 0)
        w.link("Answer a link?", "Return result", 1)
        w.step("HAND OVER", f"Builds the context and runs {sub_title}.", f"{sub_title} id (install.py fills it)", "logic",
               [["Build context", f"Run {sub_title}"]])
        w.step("REPLY", "A person who clicked the link sees a short page. The test webhook gets the result.", "Nothing",
               "logic", [["Answer a link?", "Show page"], [None, "Return result"]], grid=True)
    else:
        w.step("HAND OVER", f"Builds the context and runs {sub_title}. The test webhook gets the result back.",
               f"{sub_title} id (install.py fills it)", "logic", [["Build context", f"Run {sub_title}"]])
    return w


def _reader_steps(w, r, names, test, switch, stopped, note, desk, link_reply, form_reply=None):
    """The two boxes every MAIN has: take it (with the settings and the stop switch), and hand it over (and answer a link or a form)."""
    from lib import SETTINGS_WHAT, SETTINGS_NEEDS, SETTINGS_CARD, TEST_DOOR, first_rows
    closed = ["While the stop switch is on, the person sees a page that says so."] if link_reply else []
    w.step(r["title"], r["what"] + SETTINGS_WHAT + closed + [TEST_DOOR],
           r.get("needs", "Nothing to set.") + " Test webhook: Header Auth 'AutoFlow Test Key'." + SETTINGS_NEEDS, "input",
           first_rows(names, switch, stopped, test), grid=True,
           like=r["like"], comes_in=r["comes_in"], card=r["card"] + SETTINGS_CARD, card_skipped=r.get("card_skipped"))
    h = r["hand"]
    rows, needs = [[note, desk]], "Builds ctx {system, channel, raw, settings, test_mode, now} and runs the SUB (install.py fills its id)."
    if link_reply:
        from lib import respond_html
        if_(w, "Answer a link?", "={{ $json.channel === 'link' }}",
            notes="True when a person clicked the link: they get a page. The test webhook gets the JSON result.")
        respond_html(w, "Show the page", link_reply)
        w.add("Return result", "n8n-nodes-base.respondToWebhook", 1.1, {"respondWith": "firstIncomingItem", "options": {}},
              notes="Ending for the test webhook: answers with the result as JSON.")
        w.chain(desk, "Answer a link?")
        w.link("Answer a link?", "Show the page", 0)
        w.link("Answer a link?", "Return result", 1)
        rows = [[note, desk, "Answer a link?", "Show the page"], [None, None, None, "Return result"]]
        if "Did they press it?" in w.by_name:
            rows = [[note, "Did they press it?", desk, "Answer a link?", "Show the page"], [None, None, "Show the button", None, "Return result"]]
            needs += " Opening the link (GET) only shows a page with a button; the button (POST, go = yes) runs the SUB."
        needs += " The person who clicked gets a page; the test webhook gets the JSON result."
    if form_reply:
        from lib import form_page
        if_(w, "Answer a person?", "={{ $json.channel === 'form' }}",
            notes="True when a person sent the form: they get a page. The test webhook gets the result.")
        form_page(w, "Show the page", *form_reply)
        noop(w, "Return result", notes="Ending for the test webhook: it answers with the result.")
        w.chain(desk, "Answer a person?")
        w.link("Answer a person?", "Show the page", 0)
        w.link("Answer a person?", "Return result", 1)
        rows = [[note, desk, "Answer a person?", "Show the page"], [None, None, None, "Return result"]]
        needs += " The person who sent the form gets a page; the test webhook gets the result."
    w.step(h["title"], h["what"], needs, "logic", rows, grid=bool(link_reply or form_reply), like=h["like"], card=h["card"])
    return w


# ---- small Code snippets used by several systems --------------------------------------------------------------

# Formats an ISO time in the business's time zone: "Mon 1 Mar, 11:30 am".
FMT_TIME_JS = r"""
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const fmtTime = (iso, tz) => { if (!iso) return ''; const d = new Date(iso);
  const p = new Intl.DateTimeFormat('en-GB', { timeZone: tz || 'UTC', weekday: 'short', day: 'numeric', month: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true }).formatToParts(d);
  const g = (t) => (p.find(x => x.type === t) || {}).value || '';
  return `${g('weekday')} ${Number(g('day'))} ${MONTHS[Number(g('month')) - 1]}, ${g('hour')}:${g('minute')} ${g('dayPeriod').toLowerCase()}`; };
// Month names are fixed here: some Node versions write "Sept", others "Sep".
const fmtDate = (iso, tz) => { if (!iso) return ''; const p = new Intl.DateTimeFormat('en-GB', { timeZone: tz || 'UTC', day: 'numeric', month: 'numeric', year: 'numeric' }).formatToParts(new Date(iso));
  const g = (t) => (p.find(x => x.type === t) || {}).value || ''; return `${Number(g('day'))} ${MONTHS[Number(g('month')) - 1]} ${g('year')}`; };
const fmtMoney = (v, cur) => { const n = Number(String(v ?? '').replace(/[^0-9.-]/g, '')); if (!isFinite(n)) return '';
  const sym = { INR: '₹', USD: '$', EUR: '€', GBP: '£', AED: 'AED ' }[cur || 'INR'] ?? (cur + ' ');
  return sym + n.toLocaleString(cur === 'INR' || !cur ? 'en-IN' : 'en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
"""

# Local calendar helpers in the business time zone (same method as CORE SUB 58).
TZ_JS = r"""
const tzOffsetMin = (ms, tz) => { const p = new Intl.DateTimeFormat('en-US', { timeZone: tz || 'UTC', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(ms));
  const g = (t) => Number(p.find(x => x.type === t).value); return Math.round((Date.UTC(g('year'), g('month') - 1, g('day'), g('hour'), g('minute')) - Math.floor(ms / 60000) * 60000) / 60000); };
const localOf = (ms, tz) => { const d = new Date(ms + tzOffsetMin(ms, tz) * 60000); return { y: d.getUTCFullYear(), m: d.getUTCMonth(), d: d.getUTCDate(), wd: (d.getUTCDay() + 6) % 7, hr: d.getUTCHours() + d.getUTCMinutes() / 60, ymd: d.toISOString().slice(0, 10) }; };
const inBusinessHours = (ms, biz) => { const h = (biz || {}).hours || { open: 9, close: 18, days: [0, 1, 2, 3, 4] }; const l = localOf(ms, (biz || {}).timezone);
  return h.days.includes(l.wd) && l.hr >= h.open && l.hr < h.close && !((biz || {}).holidays || []).includes(l.ymd); };
const daysBetween = (aMs, bMs, tz) => { const a = localOf(aMs, tz), b = localOf(bMs, tz); return Math.round((Date.UTC(b.y, b.m, b.d) - Date.UTC(a.y, a.m, a.d)) / 864e5); };
"""


# A yes can come hours after the card went out. In between the customer may have paid, answered or cancelled, and then the message is wrong.
# So the row is read once more after the yes. why_js: JavaScript that gives the reason not to send any more, or ''. It can use
# ctx, row (as it is in the list now, or null), rows and nowMs (the real clock; in test mode the clock of the test).
def look_again(w, why_js, before="", steps=("Read it once more", "Check it still fits")):
    run_sub(w, steps[0], "CORE_SUB_63")
    code(w, steps[1], before + r"""
return $input.all().map((item) => { const ctx = item.json; const rows = (ctx.store_result || {}).rows || []; const row = rows[0] || null;
  const nowMs = ctx.test_mode === true ? Date.parse(ctx.now) : Date.now();
  const why = !ctx.outbound.cancelled ? (""" + why_js + r""") : '';
  if (why) { ctx.not_needed = why; ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not needed any more: ' + why; }
  delete ctx.store_request; delete ctx.store_result; return { json: ctx }; });
""", notes="After a yes: looks at the list again, and stops the message when something changed in the meantime.")
    w.chain(*steps)
    return steps


# The answer of the approver, and the question for the list in the same step. ask_js = the store_request.
def apply_answer_js(ask_js):
    return r"""
return $input.all().map((item) => { const ctx = item.json; const a = ctx.approval || {};
  if (a.decision !== 'approved') { ctx.outbound.cancelled = true; ctx.outbound.cancel_reason = 'not approved: ' + (a.decision || 'no answer'); }
  else ctx.outbound.text = a.final_text || ctx.outbound.text;
  ctx.store_request = """ + ask_js + r""";
  return { json: ctx }; });
"""


def spread(name_from, items_expr_js):
    """JS for a Code node that turns one ctx into one item per entry of a list (for an each-item sub-workflow call)."""
    return r"""
const ctx = $input.first().json;
const list = """ + items_expr_js + r""";
return list.map((x, i) => ({ json: Object.assign({}, ctx, { _each: x, _i: i }) }));
"""
