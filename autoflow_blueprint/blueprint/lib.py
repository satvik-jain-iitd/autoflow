"""
lib.py - helpers that turn a short Python spec into an n8n workflow JSON.

Why: nobody hand-writes workflow JSON. Every workflow in this blueprint is made
by build.py from a spec, so names, settings, safety steps and layout are the
same everywhere, and a change is made once.

Conventions (see docs/naming.md):
  - A workflow key looks like CORE_SUB_52 or SAL1_MAIN_01.
  - A link to another workflow is written as the token @@WF:<key>@@.
  - A Data Table id is written as @@TABLE:<table name>@@.
  install/install.py swaps every token for the real id on your n8n.
  - Credentials are never written into the JSON. Each node that needs one says
    which kind in its notes. You pick the credential once after import.
"""
import hashlib
import json
import os
import subprocess
import tempfile

from tools import logos, names_line, first_box

HERE = os.path.dirname(os.path.abspath(__file__))
LAYOUT = os.path.join(HERE, "layout")

# Node type versions. Kept a little behind the newest so the JSON imports on
# n8n 1.8x and 2.x alike.
V = {
    "code": 2, "set": 3.4, "if": 2.2, "switch": 3.2, "schedule": 1.2,
    "errorTrigger": 1, "imap": 2, "http": 4.2, "extract": 1, "respond": 1.1,
    "wait": 1.1, "webhook": 2, "execWf": 1.2, "execTrigger": 1.1,
    "dataTable": 1, "telegram": 1.2, "email": 2.1, "form": 2.2, "noOp": 1,
    "sheets": 4.5, "slack": 2.3, "gcal": 1.3, "crypto": 2, "respondWh": 1.1,
    "whatsapp": 1.1, "whatsappTrigger": 1, "gmailTrigger": 1.4,
}

NAMES = {}  # workflow key -> full name, filled by register()


def register(key, name):
    NAMES[key] = name


with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reader", "renamed.json")) as _f:
    RENAMED = json.load(_f)["workflows"]


def first_name(key, name):
    """The name a step had when it was first built. Ids are made from it, so a plainer name never changes an id."""
    return RENAMED.get(key, {}).get(name, name)


def uid(*parts):
    h = hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


CONNECT_LINE = "Each tool starts to work once you connect your own account."   # a logo is a promise, so the note says what it needs


# 24 Dec 2026: the owner parked these two systems. Nothing in their own workflows changes until they say so.
PARKED = {"MKT-3", "MKT-5"}


class WF:
    def __init__(self, key, name, kind, system, description, start=None,
                 credentials=None, tables=None, calls=None, folder=None, settings=None,
                 story=None, here=None, example=None, tools=None, also=None):
        """Reader notes (rule B12.1, reader format; see docs/readable/README.md):
        story   (MAIN) = {"job", "person": [...], "example", "people"}: the job in plain words, put first in START HERE.
        here    (SUB)  = {"from", "job", "back", "example", "person": [...]}: the "YOU ARE HERE" box, leftmost.
        example        = {"case": "<case id>", "call": 0}: the demo case, and which call of this workflow in that case,
                         whose data fills the data cards (blueprint/reader/cases.json).
        tools   (SUB)  = [("WhatsApp", "brings each message in")]: the known tools this helper uses, with what each one
                         does. These lines close the first box (blueprint/tools.py has the rules). A MAIN has its lines in
                         blueprint/tools_here.py, for the table BEFORE YOU START.
        also    (SUB)  = ["Slack"]: tools a setting can pick instead. Named in one line."""
        register(key, name)
        self.tools, self.also = list(tools or []), list(also or [])
        self.need = ""  # the table BEFORE YOU START: build.py makes it with tools.need()
        self.extra_settings = settings or {}
        self.key, self.name, self.kind, self.system = key, name, kind, system
        self.description = description
        self.start = dict(start, **story) if (start and story) else start
        self.here, self.example = here, example
        self.nodes, self.by_name, self.connections, self.steps = [], {}, {}, []
        self.credentials = credentials or []
        self.tables = tables or []
        self.folder = folder
        self.calls = set(calls or [])
        self.alone = False      # True when some workflow starts this SUB and does not wait for it (build.py finds out)
        self.callers = None     # the keys of the workflows that may call this SUB (build.py finds out)

    # ---- nodes and links -------------------------------------------------
    def add(self, name, type_, version, params, notes=None, **extra):
        if name in self.by_name:
            raise ValueError(f"{self.key}: two nodes named {name!r}")
        n = {"parameters": params, "id": uid(self.key, first_name(self.key, name)), "name": name,
             "type": type_, "typeVersion": version, "position": [0, 0]}
        if notes:
            n["notes"] = notes
            n["notesInFlow"] = False
        n.update(extra)
        self.nodes.append(n)
        self.by_name[name] = n
        return name

    def link(self, a, b, out=0, inp=0):
        for x in (a, b):
            if x not in self.by_name:
                raise ValueError(f"{self.key}: link names unknown node {x!r}")
        c = self.connections.setdefault(a, {"main": []})
        while len(c["main"]) <= out:
            c["main"].append([])
        c["main"][out].append({"node": b, "type": "main", "index": inp})

    def chain(self, *names):
        for a, b in zip(names, names[1:]):
            self.link(a, b)

    def step(self, title, what, needs, colour, rows, stack=False, grid=False, like=None, cases=None, card=None,
             comes_in=None, card_skipped=None, tools=None):
        """stack=True: every row starts in the first column (a fan-out from a
        Switch in the box before), so no link runs through a sibling.
        grid=True: rows are a grid. Every row starts in column 0 and None is
        an empty cell. Use it when a branch must leave room for a link.

        Reader format: write `what` as a LIST of full sentences and give
        like     = one sentence, what a person would do at this point;
        cases    = [(label, [sentences])] for cases that go another way (optional);
        card     = lines for the data card under the box. A {name} in a line is filled with a fact from the run of
                   the demo case (see blueprint/reader/README.md); it is never typed by hand;
        comes_in = lines for "What comes in" on the first card;
        card_skipped = one sentence for the card when the box does not run in the demo case (why it was skipped).
        tools        = ["Gmail", "WhatsApp"]: the known tools at work in this box. Their logos stand under its title.
        `needs` stays: it is the last line of the box, "For the builder"."""
        st = {"title": title, "what": what, "needs": needs,
              "colour": colour, "rows": rows, "stack": stack, "grid": grid}
        if tools:
            st["tools"] = list(tools)
        if isinstance(what, (list, tuple)):
            if not like:
                raise ValueError(f"{self.key}: step {title!r} is in the reader format and needs like=")
            st.update(what=list(what), like=like, cases=[{"label": c[0], "lines": list(c[1])} for c in (cases or [])],
                      card_spec={"comes_in": list(comes_in or []), "after": list(card or [])}, card_skipped=card_skipped or "")
        self.steps.append(st)

    # ---- output -----------------------------------------------------------
    def clock_zone(self):
        """The time zone of the business (Config), for a workflow that a clock starts. install.py sets it again from the Config on n8n."""
        conf = self.by_name.get("Config")
        if self.system in PARKED or not conf or not any(n["type"].endswith("scheduleTrigger") for n in self.nodes):
            return ""
        return ((json.loads(conf["parameters"]["jsonOutput"]).get("settings") or {}).get("business") or {}).get("timezone") or ""

    def raw(self):
        settings = {"executionOrder": "v1", "saveManualExecutions": True,
                    "saveDataErrorExecution": "all",
                    "callerPolicy": "workflowsFromSameOwner"}
        # Only the workflows of the build that call this SUB may call it (house rule 95.13). The installer fills in the ids.
        if self.callers:
            settings.update(callerPolicy="workflowsFromAList", callerIds=",".join(f"@@WF:{k}@@" for k in self.callers))
        # A MAIN reports failures. A SUB that fails makes its MAIN fail, so one failure gives one alert.
        # A SUB that nobody waits for has nobody above it any more: it reports its own failures (build.py, who_calls).
        # CORE SUB 61 (the alert itself) must never have an error workflow: Error Alert calls it, and a broken
        # alert channel would then call Error Alert again, for ever. Seen on a test n8n, 9 Dec 2026.
        if (self.kind == "MAIN" or self.alone) and self.key not in ("CORE_MAIN_01", "CORE_SUB_61"):
            settings["errorWorkflow"] = "@@WF:CORE_MAIN_01@@"
        # A clock follows the workflow's own time zone, and without one the server's. "Each morning at 10:50" means the morning of the
        # business: on a server that runs on UTC the chasing runs would start after closing time in India and never write to anyone.
        zone = self.clock_zone()
        if zone:
            settings["timezone"] = zone
        settings.update(self.extra_settings)
        return {"name": self.name, "nodes": self.nodes,
                "connections": self.connections, "settings": settings,
                "pinData": {},
                "meta": {"autoflow": {"key": self.key, "kind": self.kind,
                                      "system": self.system,
                                      "description": self.description,
                                      "credentials": self.credentials,
                                      "tables": self.tables,
                                      "calls": sorted(self.calls)}}}

    def reader(self):
        """True when this workflow's notes are in the reader format."""
        return bool(self.steps) and all("like" in st for st in self.steps)

    def plan(self, cards=None):
        """cards = {step index: {"comes_in": [...], "after": [...]}}: the filled data cards (build.py makes them)."""
        steps = []
        for i, st in enumerate(self.steps):
            st = {k: v for k, v in st.items() if k not in ("card_spec", "card_skipped")}
            if cards and i in cards:
                st["card"] = cards[i]
            if st.pop("tools", None):
                st["logos"], st["names"] = logos(self.steps[i]["tools"]), names_line(self.steps[i]["tools"], "This step works with")
            steps.append(st)
        p = {"main": self.kind == "MAIN", "steps": steps, "loops": []}
        if not self.reader():
            p["old_notes"] = True  # not converted yet (blueprint/reader/rounds.json)
        if self.kind == "MAIN":
            p["start"] = dict(self.start, **first_box(self))  # the table says what each tool does, START HERE only names them
            p["need"] = self.need
        elif self.here:
            p["here"] = dict(self.here, **self.tool_lines())
        return p

    def tool_lines(self):
        """The known tools for the first box: their logos, one line each on what the tool does, and the ones a setting can pick."""
        if not self.tools:
            return {}
        out = {"logos": logos([t for t, _ in self.tools]), "tools": [f"**{t}** {does}" for t, does in self.tools]}
        out["connect"] = CONNECT_LINE
        if self.also:
            a = self.also
            out["also"] = "It can also work with " + (a[0] if len(a) == 1 else ", ".join(a[:-1]) + " or " + a[-1]) + "."
        return out

    def placed(self, cards=None):
        """Run the skill's placer (layout_place.js) and return the workflow."""
        with tempfile.TemporaryDirectory() as d:
            pf, wf = os.path.join(d, "plan.json"), os.path.join(d, "wf.json")
            json.dump(self.plan(cards), open(pf, "w"))
            json.dump(self.raw(), open(wf, "w"))
            out = subprocess.run(["node", os.path.join(LAYOUT, "layout_place.js"), pf, wf],
                                 capture_output=True, text=True)
            if out.returncode != 0:
                raise RuntimeError(f"{self.key}: placer failed: {out.stderr.strip()}")
            data = json.loads(out.stdout)
        # Stacked steps: move every row back to the first column of its box.
        stickies = [n for n in data["nodes"] if n["type"] == "n8n-nodes-base.stickyNote"]
        boxes = [n for n in stickies if not n["parameters"]["content"].startswith(("## BEFORE YOU START", "## START HERE", "## YOU ARE HERE"))]
        by = {n["name"]: n for n in data["nodes"]}
        for st, box in zip(self.steps, boxes):
            if not st.get("stack"):
                continue
            x0 = box["position"][0] + 40 + 40
            for row in st["rows"]:
                for ci, nm in enumerate(row):
                    by[nm]["position"][0] = x0 + ci * 180
        # Give sticky notes stable, readable names and ids.
        for i, n in enumerate(data["nodes"]):
            if n["type"] == "n8n-nodes-base.stickyNote":
                title = n["parameters"]["content"].split("\n")[0].lstrip("# ").strip()
                n["name"] = f"Note {i + 1}: {title}"[:60]
                n["id"] = uid(self.key, "sticky", i)
        return data


# ---- node helpers ---------------------------------------------------------

def code(wf, name, js, notes=None):
    return wf.add(name, "n8n-nodes-base.code", V["code"],
                  {"mode": "runOnceForAllItems", "language": "javaScript",
                   "jsCode": js.strip() + "\n"}, notes=notes)


# Every MAIN: the settings and the stop switch sit in its first box (rule B12.1: never a box of their own).
SETTINGS_WHAT = ["We load the settings of this system.", "If the stop switch is on, the run ends right here."]
SETTINGS_NEEDS = " Config node: every tunable of this system. kill_switch = true stops every run here."
SETTINGS_CARD = ["Is the stop switch on? {out.settings.stop_switch_on|yesno}. Is this a test run? {out.settings.test_run_on|yesno}."]
TEST_DOOR = "The test link at the bottom replays demo data."


def first_rows(triggers, switch, stopped, test=None):
    """The grid of a MAIN's first box: the triggers and the test link under each other, then Config, the switch and its end."""
    rows = [[triggers[0], "Config", switch, None]] + [[t, None, None, None] for t in triggers[1:] + ([test] if test else [])]
    if len(rows) < 2:
        rows.append([None] * 4)
    rows[1][3] = stopped
    return rows


def config(wf, name, settings):
    """One Set node holding every setting as JSON. Edit values here only."""
    return wf.add(name, "n8n-nodes-base.set", V["set"],
                  {"mode": "raw", "jsonOutput": json.dumps({"settings": settings}, indent=2),
                   "includeOtherFields": True, "include": "all", "options": {}},
                  notes="All settings for this workflow. Change values here, nowhere else.")


def _cond(wf, name, left, op, right, typ):
    c = {"id": uid(wf.key, name, left, op), "leftValue": left,
         "rightValue": "" if right is None else right,
         "operator": {"type": typ, "operation": op}}
    if op in ("true", "false", "empty", "notEmpty", "exists", "notExists"):
        c["operator"]["singleValue"] = True
    return c


def if_(wf, name, left, op="true", right=None, typ="boolean", notes=None):
    """IF node. Output 0 = true, output 1 = false."""
    p = {"conditions": {"options": {"caseSensitive": True, "leftValue": "",
                                    "typeValidation": "loose", "version": 2},
                        "conditions": [_cond(wf, first_name(wf.key, name), left, op, right, typ)],
                        "combinator": "and"},
         "looseTypeValidation": True, "options": {}}
    return wf.add(name, "n8n-nodes-base.if", V["if"], p, notes=notes)


def switch(wf, name, expr, keys, fallback=True, notes=None, labels=None, other=None):
    """Switch on a text value. Outputs follow the order of keys; 'Other' is last.
    labels = {key: plain words}: what a reader sees on each branch ("A new enquiry"). The value compared stays the key.
    other  = the plain words on the last branch, the one for every other value."""
    vals = []
    for k in keys:
        vals.append({"conditions": {"options": {"caseSensitive": True, "leftValue": "",
                                                "typeValidation": "loose", "version": 2},
                                    "conditions": [_cond(wf, first_name(wf.key, name) + k, expr, "equals", k, "string")],
                                    "combinator": "and"},
                     "renameOutput": True, "outputKey": (labels or {}).get(k, k)})
    opts = {"fallbackOutput": "extra", "renameFallbackOutput": other or "Other"} if fallback else {}
    return wf.add(name, "n8n-nodes-base.switch", V["switch"],
                  {"rules": {"values": vals}, "options": opts}, notes=notes)


def run_sub(wf, name, key, wait=True, notes=None, each=False):
    # wait=False (or an expression that gives false): the other workflow starts and this one goes on at once, with its own data.
    """each=True: the sub-workflow runs once per item. If one run stops to wait for a person, n8n starts the next one all the same.
    Careful (seen on n8n 2.34.6, 24 Dec 2026): when runs wait, the caller goes on after the FIRST one that ends, and gets only that
    one's result. So a sub-workflow that asks for an approval must send and save by itself, and the caller must not count its answers.
    Never call CORE SUB 55 (approval) with several items: it gives one answer back. Give each item its own sub-workflow run."""
    wf.calls.add(key)
    return wf.add(name, "n8n-nodes-base.executeWorkflow", V["execWf"],
                  {"workflowId": {"__rl": True, "value": f"@@WF:{key}@@", "mode": "id",
                                  "cachedResultName": NAMES.get(key, key)},
                   "mode": "each" if each else "once", "options": {"waitForSubWorkflow": wait}},
                  notes=notes or f"Calls {NAMES.get(key, key)}. The installer fills in its id.")


def start(wf, name="Start"):
    return wf.add(name, "n8n-nodes-base.executeWorkflowTrigger", V["execTrigger"],
                  {"inputSource": "passthrough"},
                  notes="Runs when another workflow calls this one. Takes the whole context object.")


def webhook(wf, name, path, method="POST", respond="lastNode", auth=True):
    p = {"httpMethod": method, "path": path, "responseMode": respond, "options": {}}
    if isinstance(method, (list, tuple)):  # one output for each method, in this order
        p["multipleMethods"], p["httpMethod"] = True, list(method)
    if respond == "lastNode":
        p["responseData"] = "firstEntryJson"
    if auth:
        p["authentication"] = "headerAuth"
    return wf.add(name, "n8n-nodes-base.webhook", V["webhook"], p,
                  notes=("Credential: Header Auth named 'AutoFlow Test Key'. " if auth else "") +
                  f"Path: {path}",
                  webhookId=uid(wf.key, first_name(wf.key, name), "webhook"))


def form_trigger(wf, name, path, title, description, fields):
    return wf.add(name, "n8n-nodes-base.formTrigger", V["form"],
                  # From version 2.2 the form path lives under options. Left at the top level n8n ignores it
                  # and the public form ends up at /form/<a long id> (seen on a test n8n, 9 Dec 2026).
                  {"formTitle": title, "formDescription": description,
                   "formFields": {"values": fields}, "responseMode": "onReceived",
                   "options": {"appendAttribution": False, "path": path}},
                  notes=f"Public form. Path: {path}",
                  webhookId=uid(wf.key, first_name(wf.key, name), "form"))


def imap(wf, name):
    return wf.add(name, "n8n-nodes-base.emailReadImap", V["imap"],
                  {"mailbox": "INBOX", "postProcessAction": "read", "format": "resolved",
                   "downloadAttachments": True, "options": {}},
                  notes="Credential: IMAP for the inbox this system watches.")


def gmail_trigger(wf, name):
    """A new mail in a Gmail inbox. With simple off it hands over the same shape as the IMAP step (sender, subject, text, headers).
    Version 1.4 skips mail that the account itself sent; "-from:me" says it once more, so a reply never starts a new run."""
    return wf.add(name, "n8n-nodes-base.gmailTrigger", V["gmailTrigger"],
                  {"pollTimes": {"item": [{"mode": "everyMinute"}]}, "simple": False, "filters": {"q": "-from:me"},
                   "options": {"downloadAttachments": True}},
                  notes="Credential: Gmail (sign in with Google) for the inbox this system watches. Looks once a minute.")


def whatsapp_trigger(wf, name):
    """A new WhatsApp message (Meta Cloud API). The step answers Meta's check by itself and refuses a message that Meta did not
    sign. The empty list means: delivery notices (sent, read) do not start a run. Meta allows one such step per Meta app."""
    return wf.add(name, "n8n-nodes-base.whatsAppTrigger", V["whatsappTrigger"],
                  {"updates": ["messages"], "options": {"messageStatusUpdates": []}},
                  notes="Credential: WhatsApp app (client id and secret of the Meta app). One of these steps per Meta app.",
                  webhookId=uid(wf.key, first_name(wf.key, name), "webhook"))


def whatsapp_send(wf, name, sender, to, text, notes=None):
    return wf.add(name, "n8n-nodes-base.whatsApp", V["whatsapp"],
                  {"resource": "message", "operation": "send", "phoneNumberId": sender, "recipientPhoneNumber": to,
                   "messageType": "text", "textBody": text, "additionalFields": {}},
                  notes=notes or "Credential: WhatsApp (access token and business account id).",
                  retryOnFail=True, maxTries=3, waitBetweenTries=3000)


def schedule(wf, name, cron, notes=None):
    return wf.add(name, "n8n-nodes-base.scheduleTrigger", V["schedule"],
                  {"rule": {"interval": [{"field": "cronExpression", "expression": cron}]}},
                  notes=notes or f"Runs on cron {cron} (instance time zone).")


def noop(wf, name, notes=None):
    return wf.add(name, "n8n-nodes-base.noOp", V["noOp"], {}, notes=notes)


def http(wf, name, method, url, body=None, auth=None, headers=None, notes=None,
         timeout="={{ $json.timeout || 60000 }}", on_error="continueRegularOutput", retry=True):
    p = {"method": method, "url": url, "options": {"timeout": timeout}}
    if auth:
        # A service n8n knows by name has its own credential type; the rest are generic (httpHeaderAuth, oAuth2Api).
        named = auth in ("anthropicApi",)
        p["authentication"] = "predefinedCredentialType" if named else "genericCredentialType"
        p["nodeCredentialType" if named else "genericAuthType"] = auth
    if headers:
        p["sendHeaders"] = True
        p["headerParameters"] = {"parameters": [{"name": k, "value": v} for k, v in headers.items()]}
    if body is not None:
        p["sendBody"] = True
        p["specifyBody"] = "json"
        p["jsonBody"] = body
    extra = {}
    if retry:
        extra.update(retryOnFail=True, maxTries=3, waitBetweenTries=3000)
    if on_error:
        extra["onError"] = on_error
    return wf.add(name, "n8n-nodes-base.httpRequest", V["http"], p, notes=notes, **extra)


def telegram(wf, name, chat, text, notes=None):
    return wf.add(name, "n8n-nodes-base.telegram", V["telegram"],
                  {"resource": "message", "operation": "sendMessage", "chatId": chat, "text": text,
                   "additionalFields": {"parse_mode": "HTML", "disable_web_page_preview": True,
                                        "appendAttribution": False}},
                  notes=notes or "Credential: Telegram bot for this client (never Aurora's bot).",
                  retryOnFail=True, maxTries=3, waitBetweenTries=3000)


def email_send(wf, name, frm, to, subject, text, notes=None, reply_to=None):
    opts = {"appendAttribution": False}
    if reply_to:
        opts["replyTo"] = reply_to
    return wf.add(name, "n8n-nodes-base.emailSend", V["email"],
                  {"fromEmail": frm, "toEmail": to, "subject": subject, "emailFormat": "text",
                   "text": text, "options": opts},
                  notes=notes or "Credential: SMTP for the sending mailbox.",
                  retryOnFail=True, maxTries=3, waitBetweenTries=5000)


def slack(wf, name, channel, text):
    return wf.add(name, "n8n-nodes-base.slack", V["slack"],
                  {"resource": "message", "operation": "post", "select": "channel",
                   "channelId": {"__rl": True, "value": channel, "mode": "id"},
                   "text": text, "otherOptions": {}},
                  notes="Credential: Slack app with chat:write.",
                  retryOnFail=True, maxTries=3, waitBetweenTries=3000)


DT_ID = "={{ $('Read request').first().json._store.table_id }}"


def dt_get(wf, name, filtered=True):
    p = {"resource": "row", "operation": "get",
         "dataTableId": {"__rl": True, "value": DT_ID, "mode": "id"},
         "returnAll": True, "options": {}}
    if filtered:
        p["matchType"] = "allConditions"
        p["filters"] = {"conditions": [{"keyName": "={{ $json.field }}", "condition": "eq",
                                        "keyValue": "={{ $json.value }}"}]}
    return wf.add(name, "n8n-nodes-base.dataTable", V["dataTable"], p,
                  notes="n8n Data Table. Table id comes from settings.store.tables.",
                  alwaysOutputData=True)


def dt_write(wf, name, op):
    p = {"resource": "row", "operation": op,
         "dataTableId": {"__rl": True, "value": DT_ID, "mode": "id"},
         "columns": {"mappingMode": "autoMapInputData", "value": {}, "matchingColumns": [],
                     "schema": [], "attemptToConvertTypes": False, "convertFieldsToString": False},
         "options": {}}
    if op == "update":
        p["matchType"] = "allConditions"
        p["filters"] = {"conditions": [{"keyName": "record_key", "condition": "eq",
                                        "keyValue": "={{ $json.record_key }}"}]}
    return wf.add(name, "n8n-nodes-base.dataTable", V["dataTable"], p,
                  notes="n8n Data Table. Every table has a record_key column.")


def sheets(wf, name, op, filtered=True):
    p = {"operation": op,
         "documentId": {"__rl": True, "value": "={{ $('Read request').first().json._store.sheet_doc }}", "mode": "id"},
         "sheetName": {"__rl": True, "value": "={{ $('Read request').first().json._store.table }}", "mode": "name"},
         "options": {} if op == "read" else {"handlingExtraData": "ignoreIt"}}
    if op == "read" and not filtered:
        pass
    elif op == "read":
        p["filtersUI"] = {"values": [{"lookupColumn": "={{ $json.field }}",
                                      "lookupValue": "={{ $json.value }}"}]}
    else:
        p["columns"] = {"mappingMode": "autoMapInputData", "value": {},
                        "matchingColumns": ["record_key"] if op == "appendOrUpdate" else [],
                        "schema": []}
    return wf.add(name, "n8n-nodes-base.googleSheets", V["sheets"], p,
                  notes="Credential: Google Sheets. Sheet name = table name.",
                  alwaysOutputData=True)


def wait_form(wf, name, title, description, minutes_expr):
    return wf.add(name, "n8n-nodes-base.wait", V["wait"],
                  {"resume": "form", "formTitle": title, "formDescription": description,
                   "formFields": {"values": [
                       {"fieldLabel": "Decision", "fieldType": "dropdown", "requiredField": True,
                        "fieldOptions": {"values": [{"option": "Approve"}, {"option": "Reject"}]}},
                       {"fieldLabel": "Edited text (optional)", "fieldType": "textarea"},
                       {"fieldLabel": "Note (optional)"}]},
                   "limitWaitTime": True, "limitType": "afterTimeInterval",
                   "resumeAmount": minutes_expr, "resumeUnit": "minutes", "options": {}},
                  notes="Stops here until the approver opens the link and decides, or time runs out.",
                  webhookId=uid(wf.key, first_name(wf.key, name), "wait"))


def extract_pdf(wf, name):
    return wf.add(name, "n8n-nodes-base.extractFromFile", V["extract"],
                  {"operation": "pdf", "binaryPropertyName": "={{ $json.document_request.binary_field || 'data' }}",
                   "options": {}}, onError="continueRegularOutput")


def gcal(wf, name, op):
    cal = {"__rl": True, "value": "={{ $json._cal.calendar_id }}", "mode": "id"}
    if op == "getAll":
        p = {"resource": "event", "operation": "getAll", "calendar": cal, "returnAll": True,
             "timeMin": "={{ $json._cal.from }}", "timeMax": "={{ $json._cal.to }}",
             "options": {"singleEvents": True}}
    else:
        p = {"resource": "event", "operation": "create", "calendar": cal, "start": "={{ $json._cal.start }}", "end": "={{ $json._cal.end }}",
             "additionalFields": {"summary": "={{ $json._cal.title }}",
                                  "description": "={{ $json._cal.description }}",
                                  "attendees": ["={{ $json._cal.attendee }}"]}}
    return wf.add(name, "n8n-nodes-base.googleCalendar", V["gcal"], p,
                  notes="Credential: Google Calendar.", alwaysOutputData=True)


def token(wf, name, field="token", notes=None):
    """A random hex token per item (n8n Crypto node, cryptographically random). Used for one-time links."""
    return wf.add(name, "n8n-nodes-base.crypto", V["crypto"],
                  {"action": "generate", "dataPropertyName": field, "encodingType": "hex", "stringLength": 32},
                  notes=notes or "Makes a random token for a one-time link.")


def form_page(wf, name, title, message, notes=None):
    """The last page of a form: what the person sees after pressing submit. Without it n8n only says that the answer was
    recorded, whatever the workflow decided. n8n shows it when the run reaches this step (or a long wait), so nothing slow
    may stand between the form and this step (tried on n8n 2.34.6, 24 Dec 2026)."""
    return wf.add(name, "n8n-nodes-base.form", 1,
                  {"operation": "completion", "respondWith": "text", "completionTitle": title, "completionMessage": message, "options": {}},
                  notes=notes or "The page the person sees after sending the form.", webhookId=uid(wf.key, first_name(wf.key, name), "page"))


def respond_html(wf, name, html_expr, notes=None):
    return wf.add(name, "n8n-nodes-base.respondToWebhook", V["respondWh"],
                  {"respondWith": "text", "responseBody": html_expr,
                   "options": {"responseHeaders": {"entries": [{"name": "Content-Type", "value": "text/html; charset=utf-8"}]}}},
                  notes=notes or "Sends the page the person sees after clicking the link.")
