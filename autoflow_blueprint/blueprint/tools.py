"""
tools.py - the tools a person already knows (WhatsApp, Gmail, Telegram, ...), shown on the canvas.

Why: a client trusts a workflow faster when they see the tools they use every day, and they must know before the start what
to get ready. Every MAIN gets a table BEFORE YOU START (need()), left of START HERE. The line per tool is in tools_here.py.

A name or a logo is a promise, so these rules hold, and the build stops when one is broken:
  1. A tool is named only when this workflow, or a helper it runs, uses it (uses()). And a tool it uses is never left out.
  2. When a setting picks the tool (Telegram or Slack for the team, ...), only the tool that is picked gets a row.
     The others stand in the column "Or use this", and only when their step is built (WAY_OF).
  3. A tool that AutoFlow cannot use yet is never named on a canvas (Calendly, Cal.com, Facebook Lead Ads, ...).
  4. A picture is shown only for a brand whose rules allow it (LOGO_FILE). Google and Slack ask for a written yes first, so
     they stand as names in text.

The logo files live on AutoFlow's own website (website/assets/tools). n8n shows a picture in a note only from an https
address, and it has no way to set a size, so each file is a small one: 40 px high with free space on its right.
Each logo is the brand's own mark, not changed, not joined with another, and no line may say "partner".
"""
import json

from tools_here import ROWS, NOT_USED

LOGO_URL = "https://autoflow.satvik-jain.com/assets/tools/"
LOGO_FILE = {"WhatsApp": "whatsapp.svg", "Telegram": "telegram.svg", "Supabase": "supabase.svg"}

# name on the canvas -> how a step that talks to it looks (type of the step, its settings)
TOOLS = {
    "WhatsApp": lambda t, p: t in ("whatsApp", "whatsAppTrigger"),
    # The mail steps use SMTP and IMAP. They work with Gmail and Yahoo (app password), not with Outlook.com or Microsoft 365.
    "Gmail": lambda t, p: t in ("gmail", "gmailTrigger", "emailSend", "emailReadImap"),
    "Telegram": lambda t, p: t == "telegram",
    "Slack": lambda t, p: t == "slack",
    "Google Sheets": lambda t, p: t == "googleSheets",
    "Google Calendar": lambda t, p: t == "googleCalendar",
    "Google Drive": lambda t, p: t == "googleDrive",
    "Supabase": lambda t, p: t == "code" and "/rest/v1/" in json.dumps(p),
    "Razorpay": lambda t, p: t == "httpRequest" and "api.razorpay.com" in json.dumps(p),
}
PICKED_BY = {  # a tool that a setting picks -> the setting, and the value that picks it
    "Telegram": ("alert.channel", "telegram"), "Slack": ("alert.channel", "slack"),
    "Google Sheets": ("store.type", "google_sheets"), "Supabase": ("store.type", "supabase"),
    "Google Calendar": ("calendar.type", "google"),
}


SERVER_OFF = {"LinkedIn page", "Facebook page"}  # tools that a step calls by hand, which the Oracle copy leaves out (build.py --target oracle)


# The table "BEFORE YOU START": what a client gets ready, where the account is made, the n8n pages for it, and what else can
# be used. need() makes it from the steps of the workflow and its helpers and from the lines in tools_here.py.
#   must     "Must have", or "Pick one ..." when a setting can pick another tool
#   account  the tool's own pages, n8n: pages on docs.n8n.io. Each link: (words, address, only), or a plain text.
#            only = shown when the workflow itself has a step of this type, or when it runs this helper (None = always)
#   other    (name, page or None, only). Only a tool that has a finished way in the helpers. It must be in WAY_OF.
#   know     short lines under the table. builder: a line for the person who sets it up.
# Every address here was opened on 24 Dec 2026. Open a new one before you add it.
DOCS = "https://docs.n8n.io/"
CRED = DOCS + "integrations/builtin/credentials/"
NODE = DOCS + "integrations/builtin/core-nodes/n8n-nodes-base."
META = "https://developers.facebook.com/documentation/business-messaging/whatsapp/"
WEB_LINK = [("Get a web link", NODE + "webhook", None), ("Add a secret key", CRED + "webhook", None)]
NEED = {
    "n8n": {"must": "Must have", "does": "runs this workflow for you.",
            "account": [("Start on n8n Cloud", "https://n8n.io/cloud/", None)],
            "n8n": [("Ways to use n8n", DOCS + "choose-how-to-use-n8n", None)],
            "other": [("Your own server", DOCS + "deploy/host-n8n", None)]},
    "Groq AI": {"must": "Pick one AI",
                "account": [("Make a Groq key", "https://console.groq.com/keys", None)],
                "n8n": [("Add a key in n8n", CRED + "httprequest", None)],
                "other": [("OpenAI", "https://developers.openai.com/api/docs/guides/api-keys", None),
                          ("Claude", "https://platform.claude.com/docs/en/get-api-key", None),
                          ("OpenRouter", "https://openrouter.ai/docs/api_reference/authentication", None)]},
    "WhatsApp": {"must": "Must have",
                 "account": [("Make a business account", "https://www.facebook.com/business/help/1710077379203657?id=180505742745347", None),
                             ("Set up WhatsApp", META + "get-started", None),
                             ("Pick a phone number", META + "business-phone-numbers/phone-numbers", None)],
                 "n8n": [("Add your account", CRED + "whatsapp", None),
                         ("Read new messages", DOCS + "integrations/builtin/trigger-nodes/n8n-nodes-base.whatsapptrigger", "whatsAppTrigger"),
                         ("Send a message", DOCS + "integrations/builtin/app-nodes/n8n-nodes-base.whatsapp", None)],
                 "other": [],
                 "know": ["Use a phone number that is not on WhatsApp now.", "Meta may check your business before you can go live."],
                 "builder": "WhatsApp: the key on Meta's API Setup page ends after 24 hours, so make a system user token. A reply goes to the 10-digit number: add the country code first."},
    "Gmail": {"must": "Pick one mail app",
              "account": [("Make a Gmail account", "https://support.google.com/mail/answer/56256?hl=en", None),
                          ("Make an app password", "https://support.google.com/accounts/answer/185833?hl=en", None)],
              "n8n": [("Sign in with Google", CRED + "google/oauth-single-service", "gmailTrigger"),
                      ("Read new mail", DOCS + "integrations/builtin/trigger-nodes/n8n-nodes-base.gmailtrigger", "gmailTrigger"),
                      ("Read from Gmail", CRED + "imap/gmail", "emailReadImap"),
                      ("Send from Gmail", CRED + "send-email/gmail", "CORE_SUB_56")],
              "other": [("Yahoo Mail", CRED + "send-email/yahoo", "CORE_SUB_56"), ("Yahoo Mail", CRED + "imap/yahoo", "emailReadImap")],
              "know": ["Turn on 2-step sign-in first, and then make the app password.", "Outlook does not work here yet, and it needs a new step."],
              "builder": "Gmail: a work account may block app passwords. Outlook and Microsoft 365 refuse SMTP and IMAP, so they need n8n's own Outlook nodes (not built)."},
    "Telegram": {"must": "Pick one team app",
                 "account": [("Get the app", "https://telegram.org/apps", None),
                             ("Make a bot", "https://core.telegram.org/bots/features#creating-a-new-bot", None)],
                 "n8n": [("Add your bot", CRED + "telegram", None)],
                 "other": [("Slack", CRED + "slack", None), ("email", None, None)]},
    "n8n tables": {"must": "Ready in n8n",
                   "account": "Nothing to make", "n8n": [("Data tables", DOCS + "build/work-with-data/data-tables", None)],
                   "other": [("Google Sheets", CRED + "google/oauth-single-service", None), ("Supabase", CRED + "supabase", None)]},
    "Bookings list": {"must": "Ready in n8n",
                      "account": "Nothing to make", "n8n": [("Data tables", DOCS + "build/work-with-data/data-tables", None)],
                      "other": [("Google Calendar", CRED + "google/oauth-single-service", None)]},
    "UPI": {"must": "Pick one way to pay",
            "account": [("See what a UPI ID is", "https://www.bhimupi.org.in/faq-s.html", None)],
            "n8n": "Nothing to add",
            "other": [("Razorpay", "https://razorpay.com/docs/payments/dashboard/account-settings/api-keys", None)],
            "know": ["Put your own UPI address in the settings. If not, no link to pay is added."],
            "builder": "Razorpay: test keys work at once, live keys need your website checked by Razorpay first."},
    "Razorpay": {"must": "Must have",
                 "account": [("Set up its messages", "https://razorpay.com/docs/webhooks", None)], "n8n": WEB_LINK, "other": [],
                 "know": ["This way in is not tested yet. Its key check may need a change."],
                 "builder": "Razorpay signs its calls (X-Razorpay-Signature), and its docs name no header of your own. The step here asks for Header Auth, so a direct call may be refused."},
    "Folder for files": {"must": "Must have",
                         "account": [("Put n8n on your server", DOCS + "deploy/host-n8n", None)], "n8n": [("Read and write files", NODE + "readwritefile", None)],
                         "other": [("Google Drive", CRED + "google/oauth-single-service", None)],
                         "know": ["n8n Cloud may lose saved files. Use your own server here."],
                         "builder": "Files: settings.intake.files_root, inside N8N_RESTRICT_FILE_ACCESS_TO."},
    "Gotenberg": {"must": "If you want a PDF",
                  "account": [("Put it on your server", "https://gotenberg.dev/docs/getting-started/installation", None)],
                  "n8n": [("Call a web tool", NODE + "httprequest", None)], "other": [("A simple web page", None, None)],
                  "builder": "Gotenberg: settings.documents.pdf_url. It is empty now, so the paper stays a web page."},
    "Whisper": {"must": "Pick one",
                "account": [("Put it on your server", "https://github.com/ggml-org/whisper.cpp", None)],
                "n8n": [("Add a key in n8n", CRED + "httprequest", None)], "other": [("Groq", "https://console.groq.com/docs/speech-to-text", None)],
                "know": ["Groq takes sound files up to 25 MB on its free plan."],
                "builder": "Whisper: settings.transcribe.url is empty now, and without one of the two ways the run stops. OpenAI's whisper-1 ends on 26 Feb 2027, so it is not offered."},
    "LinkedIn page": {"must": "Pick one place",
                      "account": [("Make a page", "https://business.linkedin.com/advertise/linkedin-pages", None)], "n8n": [("Add LinkedIn", CRED + "linkedin", None)], "other": [("One of the other two", None, None)],
                      "know": ["Posting to all three places is built, but it is switched off now.", "LinkedIn checks your app before it can post for a company.", "Instagram is not ready yet, because we only prepare the post there."], "builder": "The three posting steps are switched off in CORE SUB 69. Instagram is only prepared, never posted, so it is not in the table."},
    "Facebook page": {"must": "Pick one place",
                      "account": [("Make a page", "https://www.facebook.com/business/tools/facebook-pages", None)], "n8n": [("Add Facebook", CRED + "facebookgraph", None)], "other": [("One of the other two", None, None)]},
    "Google Business Profile": {"must": "Must have",
                                "account": [("Make a profile", "https://support.google.com/business/answer/2911778?hl=en", None), ("Ask Google for access", "https://developers.google.com/my-business/content/prereqs", None)],
                                "n8n": [("Sign in with Google", CRED + "google/oauth-single-service", "CORE_SUB_69"), ("Sign in with Google", CRED + "google/oauth-generic", "CORE_SUB_54")], "other": [],
                                "know": ["Your profile must be 60 days old before Google gives you access."]},
    "own tool": {"must": "Must have", "account": "Use the one you have", "n8n": WEB_LINK, "other": [],
                 "know": ["Give it the web link and the secret key of this workflow."]},
    "own file": {"must": "Must have", "account": "Save it as a CSV file", "n8n": [("Read a CSV file", NODE + "extractfromfile", None)], "other": []},
}
WAY_OF = {  # another tool that a setting can pick -> the steps that show this way is built (None: it needs no step)
    "Your own server": None, "OpenAI": ["ALT: Ask AI with key"], "OpenRouter": ["ALT: Ask AI with key"], "Claude": ["ALT: Call Anthropic"],
    "Yahoo Mail": ["MAIN: Send by email", "ALT: Get mailed bills"], "Slack": ["ALT: Post to Slack"], "email": ["ALT: Send by email"],
    "Google Sheets": ["ALT: Add to Sheets"], "Supabase": ["ALT: Call Supabase"], "Google Calendar": ["ALT: Read Google busy times"],
    "Google Drive": ["ALT: Save to Drive"], "Razorpay": ["ALT: Ask Razorpay"], "A simple web page": ["Skip: keep the page"], "Groq": ["ALT: Use tool with key"],
    "One of the other two": None, "Our support inbox": None, "Our run each night": None, "Our order form": ["Order form"],
}
# Run for real so far: n8n, its tables, files on the server and the AI. Every other tool is built but has not met a real
# account yet (STATUS.md, "Not tested"). Take a name out once it has.
NOT_LIVE = ["WhatsApp", "Gmail", "Yahoo Mail", "Telegram", "Slack", "email", "Google Sheets", "Supabase", "Google Calendar", "Google Drive",
            "UPI", "Razorpay", "Gotenberg", "Whisper", "LinkedIn page", "Facebook page", "Google Business Profile"]
NEED_TITLE = "BEFORE YOU START"
NEED_HEAD = ["Tool", "Must have?", "What it does here", "Make the account here", "n8n guide", "Or use this"]


def reach(w, by, seen=None):
    """The workflow and every helper it runs."""
    seen = {} if seen is None else seen
    if w.key not in seen:
        seen[w.key] = w
        for c in w.calls:
            if c in by:
                reach(by[c], by, seen)
    return seen


def words_of(w):
    return json.dumps([n["parameters"] for n in w.nodes])


def uses(w, by):
    """What the workflow and its helpers use, read from their steps: (must be in the table, may be in the table)."""
    all_ = reach(w, by)
    own = [n for n in w.nodes]
    kinds = {n["type"].split(".")[-1] for n in own}
    parts = [x for x in all_.values() if not x.key.startswith("CORE_SUB_")]
    must, may = {"n8n"}, set()
    if "CORE_SUB_56" in all_ or kinds & {"gmailTrigger", "emailReadImap"}:
        must.add("Gmail")
    if "whatsAppTrigger" in kinds or ("CORE_SUB_56" in all_ and any("'whatsapp'" in words_of(x) for x in parts)):
        must.add("WhatsApp")
    if {"CORE_SUB_55", "CORE_SUB_61"} & set(all_):
        must.add("Telegram")
    # CORE SUB 54 asks the AI only when its caller gives no ready text (template_key).
    writes = any("CORE_SUB_54" in x.calls and "template_key" not in words_of(x) for x in all_.values())
    if any("CORE_SUB_50" in x.calls and (x.key != "CORE_SUB_54" or writes) for x in all_.values()):
        must.add("Groq AI")
    for helper, tool in {"CORE_SUB_63": "n8n tables", "CORE_SUB_58": "Bookings list", "CORE_SUB_65": "UPI", "CORE_SUB_68": "Whisper"}.items():
        if helper in all_:
            must.add(tool)
    if "CORE_SUB_69" in all_:
        must |= {"LinkedIn page", "Facebook page", "Google Business Profile"}
    paper = [x for x in parts if "CORE_SUB_64" in x.calls and "inline: true" not in words_of(x)]
    if paper:
        must.add("Gotenberg")
    if paper or any("readWriteFile" in n["type"] for x in parts for n in x.nodes) or any("CORE_SUB_66" in x.calls and "action: 'save'" in words_of(x) for x in parts):
        must.add("Folder for files")
    if any("mybusiness.googleapis.com" in words_of(x) for x in parts):
        must.add("Google Business Profile")
    forms = [n for n in own if n["type"].endswith("formTrigger")]
    doors = [n for n in own if n["type"].endswith(".webhook") and n["name"] != "Test link"]
    locked = [n for n in doors if n["parameters"].get("authentication") == "headerAuth"]  # only another tool, with the key, can call it
    if locked:
        (may if forms or len(doors) > len(locked) else must).add("own tool")
    if any(".csv" in json.dumps(n["parameters"]) for n in forms):
        must.add("own file")
    return must - {t for k, t in NOT_USED if k == w.key}, may


def rows_of(w):
    """[(name, line, spec)] of a MAIN, n8n first. spec = the entry in NEED with this workflow's own changes."""
    if w.kind != "MAIN":
        return []
    out = [("n8n", NEED["n8n"]["does"], NEED["n8n"], "n8n")]
    for name, does, *more in ROWS.get(w.key, []):
        change = dict(more[0]) if more else {}
        kind = name if name in NEED else change.get("kind", name)
        if kind not in NEED:
            raise SystemExit(f"{w.key}: {name!r} is not a tool AutoFlow can use (blueprint/tools.py, NEED)")
        out.append((name, does, dict(NEED[kind], **change), change.get("kind", name)))
    return out


def need(w, wfs, server=False):
    """The note with the table, or "" for a helper. n8n draws a Markdown table in a note with no lines and no space of its
    own: an empty column and an empty row keep the words apart."""
    rows = rows_of(w)
    if not rows:
        return ""
    all_ = reach(w, {x.key: x for x in wfs})
    names = {n["name"] for x in all_.values() for n in x.nodes}
    own = {n["type"].split(".")[-1] for n in w.nodes} | set(all_)
    if "gmailTrigger" in own:
        own.discard("emailReadImap")  # its own IMAP step is only the second way there
    pick = lambda ls: ls if isinstance(ls, str) else ", ".join(f"[{a}]({u})" if u else a for a, u, *only in ls if not only or only[0] is None or only[0] in own)
    gap = " | &emsp;&emsp; | "
    one = lambda t: t.replace(" ", "&nbsp;")  # a short cell stays on one line, and the first head cell keeps the logos at full size
    wide = 2 * len(NEED_HEAD)
    out = [f"## {NEED_TITLE}", "**What you need:** Get these tools ready first, and then this workflow can run.", "",
           "| " + "&nbsp;" * 11 + " | " + gap.join(one(h) for h in NEED_HEAD) + " |", "|" + " :--- |" * wide]
    know, builder, fresh, choice = [], [], [], False
    for name, does, d, kind in rows:
        others = [o for o in d["other"] if len(o) < 3 or o[2] is None or o[2] in own]
        for o in others:
            if o[0] not in WAY_OF or (WAY_OF[o[0]] and not set(WAY_OF[o[0]]) & names):
                raise SystemExit(f"{w.key}: the table offers {o[0]} in place of {name}, but no step for it is built (blueprint/tools.py)")
        choice = choice or any(o[0] in NOT_LIVE for o in others)
        fresh += [x for x in [name] + [o[0] for o in others] if x in NOT_LIVE]
        off = server and name in SERVER_OFF
        does = "runs on the client's own n8n, and not on this one." if off else does
        cells = [f"**{one(name)}**", one(d["must"]), "It " + does, "Nothing to make" if off else pick(d["account"]), pick(d["n8n"]), pick(others) or "No other way yet"]
        out += ["|" + " &nbsp; |" * wide, "| " + (logos([name]) or "&nbsp;") + " | " + gap.join(cells) + " |"]
        know += [x if x.startswith(("Posting to all", "Instagram")) else f"**{name}:** {x}" for x in d.get("know", [])]
        builder += [d["builder"]] if d.get("builder") else []
    # A plain line under a table becomes one more row of it in n8n. A list does not, so there is always one.
    out += ["|" + " &nbsp; |" * wide, ""] + [f"- {x}" for x in know or ["You need no other account for this workflow."]] + [""]
    first = ["The choices in the last column are settings in Config."] if choice else []
    if fresh:
        first.append("Not run with a real account yet: " + ", ".join("email alerts" if x == "email" else x for x in dict.fromkeys(fresh)) + ".")
    out.append("**For the builder:** " + " ".join(first + builder or ["n8n makes these tables when the installer runs."]))
    return "\n".join(out)


def logos(names):
    """One line of Markdown: the logos side by side, for the brands that allow it. The name shows when a picture cannot load."""
    return " ".join(f"![{n}]({LOGO_URL}{LOGO_FILE[n]})" for n in names if n in LOGO_FILE)


def names_line(names, start="This workflow works with"):
    """"This workflow works with Gmail and Telegram." A name stands where a logo may not."""
    a = list(names)
    return f"{start} {a[0] if len(a) == 1 else ', '.join(a[:-1]) + ' and ' + a[-1]}." if a else ""


def first_box(w):
    """START HERE of a MAIN: the logos that are allowed, and all tools by name. A tool that is still switched off is not named."""
    say = {"n8n tables": "n8n's own tables"}
    skip = {"n8n", "Bookings list", "Folder for files", "Gotenberg", "LinkedIn page", "Facebook page"} | ({"Google Business Profile"} if "MKT2" in w.key else set())
    names = [n for n, _, _, _ in rows_of(w) if n not in skip]
    return {"logos": logos(names), "names": names_line(say.get(n, n[0].lower() + n[1:] if n.startswith("Your ") else n) for n in names)}


def _setting(settings, path):
    cur = settings
    for k in path.split("."):
        cur = (cur or {}).get(k)
    return cur


def check(wfs, settings):
    """Every tool named on a canvas must be real (rules 1 and 2), and every tool in use must be named. Returns the mistakes."""
    by = {w.key: w for w in wfs}
    bad = [f"tools_here.py: there is no workflow {k}" for k in ROWS if k not in by and len(by) > 100]
    for w in wfs:
        steps = [(n["type"].split(".")[-1], n["parameters"]) for x in reach(w, by).values() for n in x.nodes]
        named = [t for t, _ in w.tools] + [t for st in w.steps for t in st.get("tools") or []]
        for name in dict.fromkeys(named + w.also):  # the first box of a helper, and the step boxes
            if name not in TOOLS:
                bad.append(f"{w.key}: {name!r} is not a tool AutoFlow can use (blueprint/tools.py)")
            elif not any(TOOLS[name](t, p) for t, p in steps):
                bad.append(f"{w.key}: names {name}, but no step here or in a helper talks to it")
        if w.kind == "MAIN":
            rows = rows_of(w)
            must, may = uses(w, by)
            kinds = [k for _, _, _, k in rows]
            named += [n for n, _, _, _ in rows]
            if len(rows) < 2:
                bad.append(f"{w.key}: no lines for the table {NEED_TITLE} (blueprint/tools_here.py)")
            bad += [f"{w.key}: uses {t}, but the table does not name it (blueprint/tools_here.py)" for t in sorted(must - set(kinds))]
            bad += [f"{w.key}: names {k}, but no step here or in a helper talks to it" for k in kinds if k not in must | may]
        for name in dict.fromkeys(named):
            if name in PICKED_BY and _setting(settings, PICKED_BY[name][0]) != PICKED_BY[name][1]:
                bad.append(f"{w.key}: shows {name}, but the settings pick another tool ({PICKED_BY[name][0]})")
        told = [t for t, _ in w.tools] + [n for n, _, _, _ in rows_of(w)]
        for st in w.steps:
            missing = [t for t in st.get("tools") or [] if t not in told]
            if missing:
                bad.append(f"{w.key}: the box {st['title']!r} shows {', '.join(missing)}, which the first box does not name")
    return bad
