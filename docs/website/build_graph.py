#!/usr/bin/env python3
"""
build_graph.py - makes website/assets/data/graph.json, the data behind /how-it-works/.

It reads the AutoFlow build (the workflow files and the demo data) and the file that
build_story.py makes, and writes one file the page can load. It changes nothing in the build.

For every job workflow it writes one journey:
  steps   the step boxes the work passes through, left to right
  nodes   every node in those boxes: its name, its action, its place, what it adds to the record
  wires   the connections between those nodes, as the build wired them: [from, to, output].
          A hand-over wire joins one workflow of the journey to the next: [from, to, output, 1].
  path    the default way through, taking the longest way at every choice

Nothing here is drawn or typed by hand. A new workflow in the build becomes a new journey.

usage: build_graph.py <build folder> <story.json> <output file>
"""
import datetime
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_names import job_names   # noqa: E402
import build_flow                    # noqa: E402  (what each step reads; added to the data at the end of build())

# ---------- settings ----------

# Show workflow codes such as "SAL1 SUB 10" on the public page? Satvik decides. False hides them.
SHOW_CODES = False

# The build places nodes on the n8n canvas. These turn canvas pixels into stage pixels.
SCALE_X = 0.86        # one canvas column (180) becomes 155 on the stage
SCALE_Y = 0.68        # one canvas row (184) becomes 125 on the stage
TOP_ROW_Y = 208       # the canvas y of the first row of nodes in every workflow
GAP = 250             # room between two workflows of one journey
DEFAULT_BOX_WIDTH = 400
NO_SINGLE_OUTPUT = 9  # the output number written when a wire has no single output to name

# The demo values shown on the enquiry journeys. They are read from the build's demo data, never typed.
# A journey shows an enquiry only if that enquiry arrived on the journey's own channel. The demo data
# holds enquiries that came by web form and by email, so two journeys carry example values.
DEMO_FOLDER = "sal1/dental_clinic"
DEMOS = {"sal1-main-01": "E-0004",     # arrived by the web form
         "sal1-main-02": "E-0015"}     # arrived by email
DEMO_CHANNEL = {"form": "form", "mailbox": "email"}   # how a journey starts -> the channel word in the demo data

# The kind of start a node is, in the words build_story.py uses for "starts".
START_KIND = {"formTrigger": "form", "scheduleTrigger": "clock", "webhook": "message", "emailReadImap": "mailbox"}

# ---------- 1. which action is a node? ----------

# The 20 shared steps, by their number.
SHARED_STEP_ACTION = {
    "50": "understand", "51": "arrive", "52": "memory", "53": "understand", "54": "write",
    "55": "person", "56": "send", "57": "time", "58": "time", "59": "understand",
    "60": "memory", "61": "team", "62": "log", "63": "memory", "64": "write",
    "65": "files", "66": "files", "67": "write", "68": "understand", "69": "send", "70": "memory",
}

# For a code node the name decides. The first rule that fits wins. Names are in lower case.
NAME_RULES = [
    ("safety", r"^config$|kill switch"),
    ("test", r"\btest\b"),
    ("pass", r"^(stop: |not now: |not approved: |owner: |person: |no slot: |not usable: )?(return|build result|build context)\b"
             r"|^return|^prepare( context)?$|^start$|hand.?over|^to the |^apply decision"),
    ("many", r"one item|one alert|^each |collect rows|per (file|customer|client|request)"),
    ("person", r"approv|ask a person|ask approver|wait|decision|^person|owner checks|^owner"),
    ("memory", r"^ask for |^save|^find|^mark|^list|rows?\b|record|table|store|^match|lead|insert|update|supabase|sheets"),
    ("time", r"\bday\b|due|slot|working time|busy|book|calendar|month|period|when|remind|deadline|today|now\b"),
    ("understand", r"^read|classif|extract|model|prompt|rules|label|score|segments|transcri|clean|understand|take the|observ|answer|check"),
    ("write", r"^write|^build|message|draft|note|format|fill|describe|offer|confirm|welcome|receipt|quote|report|document|pdf|html|csv|make"),
    ("send", r"send|email|telegram|whatsapp|sms|post|publish|reply|slack|tell"),
    ("files", r"file|upload|token|link|drive|download"),
    ("decide", r"\?$|^which|^what|^where|^route|^plan|choose|pick|skip|^no |^not |nobody|anyone|only|refused|valid|usable|recommend|cancel|change|^stop"),
]

# The kinds a node can have: 13 actions, "other" (shown as "Work it out") and "pass" (plumbing).
KINDS = ["arrive", "send", "safety", "understand", "decide", "write", "time", "many", "files",
         "memory", "log", "person", "team", "other", "pass"]


def node_type(node):
    return node["type"].split(".")[-1]


def called_workflow(node):
    """The workflow a node hands the work to, as the build names it (for example CORE_SUB_55)."""
    found = re.search(r"@@WF:([A-Z0-9_]+)@@", json.dumps(node["parameters"].get("workflowId", "")))
    return found.group(1) if found else None


def action_by_type_and_name(node):
    kind = node_type(node)
    low = re.sub(r"^(main|alt): ", "", node.get("first_name", node["name"]).lower())
    if kind == "executeWorkflow":
        target = called_workflow(node) or ""
        parts = target.split("_")
        if parts[0] == "CORE":
            return SHARED_STEP_ACTION.get(parts[-1], "other")
        return "pass"
    if kind in ("formTrigger", "scheduleTrigger", "emailReadImap", "errorTrigger"):
        return "arrive"
    if kind == "webhook":
        return "test" if "test" in low else "arrive"
    if kind == "executeWorkflowTrigger":
        return "pass"
    if kind == "set":
        return "safety"
    if kind in ("dataTable", "googleSheets"):
        return "memory"
    if kind in ("emailSend", "telegram", "slack"):
        return "send"
    if kind == "googleCalendar":
        return "time"
    if kind == "extractFromFile":
        return "understand"
    if kind in ("readWriteFile", "googleDrive", "crypto", "respondToWebhook"):
        return "files"
    if kind == "wait":
        return "person"
    for action, pattern in NAME_RULES:
        if re.search(pattern, low):
            return action
    if kind in ("if", "switch", "noOp"):
        return "decide"
    if kind == "httpRequest":
        return "send"
    return "other"


def action_of(node, changes_record):
    """The action of a node. Two rules come before the name:
    a choice is always "decide", and a node that changes the record is never hidden as plumbing."""
    action = action_by_type_and_name(node)
    if action == "test":
        return "test"
    if node_type(node) in ("if", "switch") and action != "safety":
        return "decide"
    if action == "pass" and changes_record and node_type(node) != "executeWorkflow":
        return "other"
    return action


# ---------- 2. what does a node add to the record? ----------

# In the build's code the record is called ctx (in one node: j). Only a field set on the record counts.
# A field set on a helper object is not a record field.
RECORD_NAMES = ("ctx", "j")
IS_THE_RECORD = r"\b(?:const|let|var)\s+%s\s*=\s*[^;\n]*\bjson\b"
SETS_A_FIELD = r"\b%s\.([a-z_][a-z0-9_]*)(?:\.[a-z_][a-z0-9_]*)*\s*=(?!=)"
ASSIGNS_FIELDS = re.compile(r"Object\.assign\(\s*(?:\{\}\s*,\s*)?(?:ctx|item\.json)\s*,\s*(?=\{)")
FIELD_NAME = re.compile(r"[a-z_][a-z0-9_]*")
# Fields that only steer the run. A visitor does not need them.
INTERNAL_FIELD = re.compile(r"(_request|_req)$|^_|^(settings|started_at|test_mode|dry_run|kill_switch|ctx|json)$")


def top_level_keys(code, start):
    """The keys of the object that opens at code[start]. Keys of objects inside it are left out:
    in { llm: { text, error } } only llm is a field of the record."""
    keys, depth, quote, reading_key, word = [], 0, None, False, ""
    place = start
    while place < len(code):
        char = code[place]
        if quote:
            if char == "\\":
                place += 1
            elif char == quote:
                quote = None
        elif char in "'\"`":
            quote = char
        elif char in "{[(":
            depth += 1
            if depth == 1:
                reading_key, word = True, ""
        elif char in "}])":
            if depth == 1 and reading_key and FIELD_NAME.fullmatch(word.strip()):
                keys.append(word.strip())          # the last key written short, as in { a, b }
            depth -= 1
            if depth == 0:
                break
        elif depth == 1 and char == ",":
            if reading_key and FIELD_NAME.fullmatch(word.strip()):
                keys.append(word.strip())          # a key written short
            reading_key, word = True, ""
        elif depth == 1 and char == ":" and reading_key:
            if FIELD_NAME.fullmatch(word.strip()):
                keys.append(word.strip())
            reading_key, word = False, ""
        elif depth == 1 and reading_key:
            word += char
        place += 1
    return keys


def fields_set(code):
    """The record fields a code node sets, in the order they appear."""
    found = []
    for record in RECORD_NAMES:
        if record != "ctx" and not re.search(IS_THE_RECORD % record, code):
            continue
        for name in re.findall(SETS_A_FIELD % record, code):
            if name not in found:
                found.append(name)
    for match in ASSIGNS_FIELDS.finditer(code):
        for name in top_level_keys(code, match.end()):
            if name not in found:
                found.append(name)
    return [name for name in found if not INTERNAL_FIELD.search(name)]


def table_asked(code):
    """The table a code node asks the record store for, and what it asks: list, find, insert, update."""
    table = re.search(r"\btable:\s*['\"]([\w]+)['\"]", code)
    action = re.search(r"\b(?:action|op|mode):\s*['\"]([\w]+)['\"]", code)
    return (table.group(1) if table else None, action.group(1) if action else None)


def code_of(node):
    return node["parameters"].get("jsCode", "") if node_type(node) == "code" else ""


# Plain names for the record fields. A field that is not listed here gets its own name with
# spaces: "due_invoices" is shown as "Due invoices".
FIELD_LABELS = {
    # what the shared steps give back
    "message": "The message", "record_id": "Record number", "person": "The person's record",
    "classification": "What it is about", "draft": "The draft", "approval": "The person's decision",
    "outbound": "Message to send", "sent": "Send result", "alert": "Team alert", "alerted": "Team was told",
    "due": "Who is due", "booking": "The booking", "slots": "Free times", "slot_check": "Time still free?",
    "document": "The document", "document_text": "Text of the document", "checklist": "Checklist status",
    "store_result": "Rows from your records", "payment": "Payment link", "intake": "Uploaded files",
    "report": "The report", "transcript": "The transcript", "published": "Publish result",
    "matches": "Matches", "match_summary": "Match summary", "llm": "AI answer",
    # used by many jobs
    "result": "Result", "path": "Chosen path", "owner": "Owner to tell", "needs_approval": "Needs approval?",
    "support_note": "Note for support", "stop": "Stop reason", "ask_person": "Question for a person",
    "today_local": "Today's date", "summary": "Summary", "page_html": "Page shown to the person",
    "reply_status": "Reply status", "answer_status": "Answer status", "plan": "The plan", "period": "Period",
    "quote": "The quote", "ticket": "The ticket", "decision": "Decision", "raw": "Raw answer",
    "onboarding": "Onboarding record", "request": "The request", "next": "What is next",
    "sent_list": "What was sent", "return_row": "Return row", "numbers": "The numbers", "role": "Role",
    "not_now": "Why not now", "invalid": "Why it is not valid", "state": "Status",
    # short names in the code, said in full (each was checked against the node that sets it)
    "q": "The quote found", "req": "The request details", "rec": "The recording", "nl": "Newsletter draft",
    "fb": "Feedback row", "scr": "CV screening", "cand": "Candidate record", "app": "The application",
    "obs_dropped": "Observations dropped", "ack_started": "Acknowledge start time",
    "ack_seconds": "Seconds to acknowledge", "ack_status": "Acknowledge status", "tick": "Item ticked",
    "low": "Low score?", "bad": "Problem found", "map": "The map picked", "only_keys": "Only these records",
    "wrote": "Changes written?", "done_keys": "Items already done", "lost_race": "Lost the race",
    "need_model": "AI needed?", "want_model": "AI wanted?", "items_after": "Checklist after the update",
    "find_reason": "Why it was found or not", "to_ask": "People to ask", "ask": "The ask",
    "todo": "Clients to ask", "ship": "Shipping details", "decide": "The choice made",
    "done": "Job done details", "picked": "Shortlist picked", "touch": "Contact log entry",
    "pick": "The item picked", "page": "Page shown", "rows": "Cleaned rows", "import": "Import summary",
    "day": "Today's list", "lines": "Cleaned lines", "check": "Bill check", "case": "The case",
    "window": "Date range", "export": "Export file", "complete": "Checklist complete?",
    "late": "Late tickets", "taken": "Slot taken?", "skipped": "Skipped leads", "answer": "The answer",
    "question": "The question", "offer_raw": "Offer details", "only_client": "Only this client",
    # yes or no fields
    "is_call": "A call?", "is_follow_up": "A follow-up?", "has_message": "Has a message?", "has_cv_file": "Has a CV file?",
}


def label_of(field):
    return FIELD_LABELS.get(field) or (field[0].upper() + field[1:]).replace("_", " ")


# ---------- 3. reading the build ----------

def load_workflows(build_dir):
    """Every workflow file of the build, by its file name. The files are nested, so the search is recursive."""
    found = {}
    for path in glob.glob(os.path.join(build_dir, "workflows", "**", "*.json"), recursive=True):
        with open(path, encoding="utf-8") as handle:
            found[os.path.basename(path)[:-5]] = json.load(handle)
    # Steps with a plain name (reader rounds) keep their first name for the action rules above, which were written for it.
    renamed = os.path.join(build_dir, "blueprint", "reader", "renamed.json")
    if os.path.exists(renamed):
        with open(renamed, encoding="utf-8") as handle:
            for key, names in json.load(handle)["workflows"].items():
                for node in found.get(key, {}).get("nodes", []):
                    node["first_name"] = names.get(node["name"], node["name"])
    return found


def step_boxes(workflow):
    """The step boxes of a workflow, left to right. The overview box and the data cards are not steps (same rule as build_story.py)."""
    boxes = [node for node in workflow["nodes"]
             if node_type(node) == "stickyNote"
             and not re.match(r"##\s*(START HERE|YOU ARE HERE|DATA AFTER STEP \d+)", node["parameters"].get("content", ""))]
    return sorted(boxes, key=lambda box: box["position"][0])


def plain(text):
    """Text from the build may name another workflow as [[id|name]]. Keep the name."""
    return re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", text)


def display_name(name):
    """A node name without the build's own path label in front ("MAIN: " or "ALT: ")."""
    return re.sub(r"^(MAIN|ALT): ", "", name)


# ---------- 4. one journey ----------

def build_journey(fid, story, workflows, shared_step_gives):
    flows = story["flows"]
    flow_id_of = {flow_id.upper().replace("-", "_"): flow_id for flow_id in flows}
    main = flows[fid]
    nodes, wires, steps = [], [], []
    starts_at = {}             # the number of a start node -> the kind of start it is
    offset = 0
    leaving_last = []

    for flow_id, step_numbers in main["path"]:
        workflow = workflows[flow_id.upper().replace("-", "_")]
        boxes = step_boxes(workflow)
        if len(boxes) != len(flows[flow_id]["steps"]):
            raise SystemExit("step boxes and steps differ in " + flow_id)
        chosen = [boxes[number] for number in step_numbers]
        left = min(box["position"][0] for box in chosen)
        index_of = {}          # node name -> its number in this journey

        for node in workflow["nodes"]:
            if node_type(node) == "stickyNote":
                continue
            code = code_of(node)
            adds, (table, table_action) = fields_set(code), table_asked(code)
            target = called_workflow(node)
            action = action_of(node, bool(adds or table))
            if action == "test":
                continue
            x, y = node["position"]
            for place, box in enumerate(chosen):
                box_x, box_y = box["position"]
                wide, high = box["parameters"].get("width", 0), box["parameters"].get("height", 0)
                if not (box_x <= x <= box_x + wide and box_y <= y <= box_y + high):
                    continue
                entry = {"n": display_name(node["name"]), "a": action, "l": len(steps) + place,
                         "x": round(offset + (x - left) * SCALE_X), "y": round((y - TOP_ROW_Y) * SCALE_Y)}
                if target and target.startswith("CORE"):
                    adds = shared_step_gives.get(target, [])
                    entry["sub"] = flows[flow_id_of[target]]["name"]
                elif target and target in flow_id_of:
                    entry["helper"] = flows[flow_id_of[target]]["name"]
                if node_type(node) in ("if", "switch"):
                    entry["q"] = node_type(node)
                if adds:
                    entry["adds"] = adds
                if table:
                    entry["ask"] = [table, table_action or ""]
                index_of[node["name"]] = len(nodes)
                if node_type(node) in START_KIND:
                    starts_at[len(nodes)] = START_KIND[node_type(node)]
                nodes.append(entry)
                break

        for number, box in zip(step_numbers, chosen):
            step = flows[flow_id]["steps"][number]
            entry = {"t": step["t"], "w": plain(step["w"]), "f": flows[flow_id]["name"],
                     "x0": round(offset + (box["position"][0] - left) * SCALE_X),
                     "x1": round(offset + (box["position"][0] + box["parameters"].get("width", DEFAULT_BOX_WIDTH) - left) * SCALE_X)}
            if SHOW_CODES:
                entry["c"] = flows[flow_id]["code"]
            steps.append(entry)

        # The wires inside this workflow. A wire to a node outside the chosen boxes marks a way out.
        by_name = {node["name"]: node for node in workflow["nodes"]}
        leaving, has_wire_in = {}, set()   # leaving: node -> the output it leaves this workflow through
        for source, outputs in workflow.get("connections", {}).items():
            for port, targets in enumerate(outputs.get("main", [])):
                for wire in targets or []:
                    if source not in index_of:
                        continue
                    if wire["node"] in index_of:
                        wires.append([index_of[source], index_of[wire["node"]], port])
                        has_wire_in.add(index_of[wire["node"]])
                    elif action_by_type_and_name(by_name[wire["node"]]) != "test":
                        node_number = index_of[source]
                        # A node that leaves through two outputs gets 9: no single output to name.
                        leaving[node_number] = port if leaving.get(node_number, port) == port else NO_SINGLE_OUTPUT

        # Join this workflow to the one before it with one hand-over wire. It keeps the output the
        # work left through, so a yes or no choice can still name its way.
        here = sorted(index_of.values())
        entries = [number for number in here if number not in has_wire_in]
        for source, port in leaving_last:
            for entry_node in entries[:1]:
                wires.append([source, entry_node, port, 1])
        if here:
            sources = {wire[0] for wire in wires}
            ends = [number for number in here if number not in sources]
            leaving_last = sorted(leaving.items()) or [(max(ends, key=lambda number: nodes[number]["x"]), NO_SINGLE_OUTPUT)]
        else:
            leaving_last = []
        offset = max(step["x1"] for step in steps) + GAP

    return {"nodes": nodes, "edges": wires, "lanes": steps, "path": default_path(nodes, wires), "starts_at": starts_at}


def default_path(nodes, wires):
    """The way through that passes the most nodes: at every choice, the longest way on."""
    ways_on = {}
    for wire in wires:
        ways_on.setdefault(wire[0], []).append(wire[1])
    known = {}

    def longest(number, seen=()):
        if number in known:
            return known[number]
        best = [number]
        for target in ways_on.get(number, []):
            if target in seen:
                continue
            candidate = [number] + longest(target, seen + (number,))
            if len(candidate) > len(best):
                best = candidate
        known[number] = best
        return best

    has_wire_in = {wire[1] for wire in wires}
    starts = [number for number in range(len(nodes)) if number not in has_wire_in] or [0]
    return max((longest(start) for start in starts), key=len)


# ---------- 5. demo values ----------

def words(value):
    """pricing_question -> Pricing question"""
    text = str(value).replace("_", " ").strip()
    return text[0].upper() + text[1:] if text else text


def demo_values(build_dir, enquiry_id):
    """Example values for one enquiry, read from the build's demo data. All senders there are made up."""
    folder = os.path.join(build_dir, "demo_data", DEMO_FOLDER)

    def row(name):
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            return next(item for item in json.load(handle) if item["enquiry_id"] == enquiry_id)

    enquiry, expected = row("enquiries.json"), row("expected.json")
    with open(os.path.join(folder, "settings.json"), encoding="utf-8") as handle:
        business = json.load(handle)["business_name"]
    missing = ", ".join(words(field).lower() for field in expected["missing_fields"]) or "nothing"
    return {
        "label": "Demo enquiry " + enquiry_id + ", " + business,
        "channel": enquiry["channel"],
        "fields": {
            "message": enquiry["name"] + ': "' + " ".join(enquiry["message"].split()) + '"',
            "sender": enquiry["name"],
            "classification": words(expected["intent"]) + ". Service: " + expected["service"]
                              + ". Missing: " + missing + ". Urgency: " + expected["urgency"] + ".",
            "needs_approval": "Yes" if expected["needs_approval"] else "No",
            "result": words(expected["action"]),
        },
    }


# ---------- 6. the whole file ----------

def build(build_dir, story_path, website_dir=None):
    with open(story_path, encoding="utf-8") as handle:
        story = json.load(handle)
    workflows = load_workflows(build_dir)
    # A job has one name on the whole site: the one on its pillar page (site_names.py).
    site_names = job_names(website_dir) if website_dir else {}

    # What each shared step gives back: every record field its own code nodes set.
    shared_step_gives = {}
    for key, workflow in workflows.items():
        if key.startswith("CORE"):
            gives = []
            for node in workflow["nodes"]:
                for field in fields_set(code_of(node)):
                    if field not in gives:
                        gives.append(field)
            shared_step_gives[key] = gives

    jobs, used_fields = [], []
    for group in story["groups"]:
        if group["id"] == "core":          # the shared steps are not jobs
            continue
        for sid in group["systems"]:
            system = story["systems"][sid]
            for fid in system["mains"]:
                flow = story["flows"][fid]
                job = {"fid": fid, "sid": sid, "flow": fid[len(sid) + 1:], "gid": group["id"], "g": group["name"],
                       "job": site_names.get(sid, system["name"]), "name": flow["name"], "does": plain(flow["does"]),
                       "start": (flow.get("starts") or [""])[0]}
                if SHOW_CODES:
                    job["code"] = flow["code"]
                journey = build_journey(fid, story, workflows, shared_step_gives)
                starts_at = journey.pop("starts_at")
                job.update(journey)
                # "Starts from" names the start the walk begins at. A workflow can have a second real start.
                job["start"] = starts_at.get(job["path"][0], job["start"])
                if fid in DEMOS:
                    demo = demo_values(build_dir, DEMOS[fid])
                    if DEMO_CHANNEL.get(job["start"]) != demo["channel"]:
                        raise SystemExit("the demo enquiry of %s did not arrive on that journey's channel" % fid)
                    in_journey = {field for node in job["nodes"] for field in node.get("adds", [])}
                    job["demo"] = {"label": demo["label"],
                                   "fields": {field: text for field, text in demo["fields"].items() if field in in_journey}}
                for node in job["nodes"]:
                    for field in node.get("adds", []):
                        if field not in used_fields:
                            used_fields.append(field)
                jobs.append(job)

    on_path = lambda job: [job["nodes"][number] for number in job["path"]]
    meta = {
        "source": story["meta"]["source"], "commit": story["meta"]["commit"],
        "made": datetime.date.today().isoformat(), "codes": SHOW_CODES,
        "counts": {
            "journeys": len(jobs),
            "steps": sum(len(job["lanes"]) for job in jobs),
            "nodes": sum(len(job["nodes"]) for job in jobs),
            "wires": sum(len(job["edges"]) for job in jobs),
            "moments": sum(1 for job in jobs for node in on_path(job) if node["a"] != "pass"),
        },
    }
    graph = {"meta": meta, "fields": {field: label_of(field) for field in sorted(used_fields)}, "jobs": jobs}
    build_flow.add(graph, build_dir)          # what each step reads, the boxes of the forms, what leaves the business
    return graph


def write(data, out_path):
    """One journey per line, so a change in the build shows up as a small change in this file."""
    compact = lambda value: json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    lines = ['{"meta":' + compact(data["meta"]) + ",", '"fields":' + compact(data["fields"]) + ",", '"jobs":[']
    lines.append(",\n".join(compact(job) for job in data["jobs"]))
    lines.append("]}")
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: build_graph.py <build folder> <story.json> <output file>")
    # The output file sits in <website>/assets/data/, so the pillar pages are three folders up.
    website = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[3]))))
    graph = build(sys.argv[1], sys.argv[2], website if os.path.isfile(os.path.join(website, "index.html")) else None)
    write(graph, sys.argv[3])
    print("wrote", sys.argv[3], "-", ", ".join(str(count) + " " + name for name, count in graph["meta"]["counts"].items()))
