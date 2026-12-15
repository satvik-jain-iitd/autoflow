#!/usr/bin/env python3
"""
check_io.py - checks, a second way, what /how-it-works/ says comes in and goes out at every step.

It shares no code with build_graph.py, which makes the page's data, so one cannot hide the other's
mistake. It reads the data file and the AutoFlow build, and changes nothing.

  python3 docs/website/check_io.py . /tmp/af_panels.json

The marks (fixed on 15 Dec 2026):
  V4   every node of every journey is found again in the build, under the same name, in the workflow its step names
  V5   every field a moment says it gives is set in that node's own code (for a shared step: in the shared block's code)
  V6   every wire inside one workflow is in the build's own wiring, with the same output number
  V7   each stop on a default path is wired to the next; every journey starts at a real start node;
       the "Starts from" word is the kind of that start node
  V9   every field has a plain name
  V10  example values are shown only on a journey whose own channel has an enquiry in the build's demo data,
       on every such journey, for an enquiry that arrived on that channel, and they say what the demo data says

  V11 the boxes of a form shown at the first moment are exactly the boxes of that form in the build, and
      every field in "This step uses" is named in the build at a place where that step can read it
  V12 a plain second reading of the code: a field the code names, that the record holds at that moment,
      is in "This step uses" (bookkeeping names are left out; they never take a row)

The second argument is a file this script writes: what the panels must show at every moment.
walk_io.mjs reads it and compares it with the page in a real browser.
"""
import collections
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_flow import BOOKKEEPING  # noqa: E402  (only the list of bookkeeping names; none of its logic)

repo = sys.argv[1] if len(sys.argv) > 1 else "."
out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(tempfile.gettempdir(), "af_panels.json")
build = os.path.join(repo, "autoflow_blueprint")
graph = json.load(open(os.path.join(repo, "website/assets/data/graph.json"), encoding="utf-8"))
registry = json.load(open(os.path.join(build, "install/registry.json"), encoding="utf-8"))["workflows"]

workflows = {}
for item in registry:
    workflows[item["key"]] = json.load(open(os.path.join(build, item["file"]), encoding="utf-8"))

fails = collections.defaultdict(list)


# The plain sentences and words of "This step uses". They are typed here a second time on purpose:
# walk_io.mjs compares what the page shows with these. The list is in website/DESIGN.md.
PLAIN = {"loads": "It reads nothing. It loads your settings.", "settings": "It reads only your settings.",
         "notes": "It reads only the workflow's own notes.", "none": "It reads nothing from the record."}
SHORT = {"ask": "asks your records.", "loads": "loads your settings.", "settings": "reads only your settings.",
         "notes": "reads only the workflow's own notes.", "none": "reads nothing from the record."}
SEND_WORDS = {"ai": "the AI model", "person": "the person it is for", "team": "your team", "approver": "the person who approves",
              "pay": "the payment service", "public": "the page it is posted on", "speech": "the speech-to-text service"}
some = lambda labels: ", ".join(labels[:3]) + (" and %d more" % (len(labels) - 3) if len(labels) > 3 else "")


def short_name(item):
    """'MKT1 SUB 10 Find Moments' -> 'find moments'"""
    return " ".join(item["name"].split()[3:]).strip().lower()


def bare(name):
    return re.sub(r"^(MAIN|ALT): ", "", name)


def code_text(node):
    params = node.get("parameters", {})
    return params.get("jsCode") or params.get("functionCode") or json.dumps(params)


def sets_field(code, field):
    """A: the code assigns the field or writes it as a key. B: the word is only there."""
    name = re.escape(field)
    if re.search(r"\.%s\b(?:\.[A-Za-z_]\w*|\[[^\]]+\])*\s*(?:=(?!=)|\|\|=|\?\?=|\+=)" % name, code):
        return "A"
    if re.search(r"(?<![\w.$])[\"']?%s[\"']?\s*:" % name, code):
        return "A"
    if re.search(r"\[\s*[\"']%s[\"']\s*\]\s*=(?!=)" % name, code):
        return "A"
    return "B" if re.search(r"\b%s\b" % name, code) else ""


# the kind of a start node in the build -> the word the data file uses for it
START_WORD = {"formTrigger": "form", "scheduleTrigger": "clock", "webhook": "message", "emailReadImap": "mailbox"}
# the start of an enquiry journey -> the channel word in the demo data
CHANNEL_OF_START = {"form": "form", "mailbox": "email"}
DEMO_FOLDER = os.path.join(build, "demo_data", "sal1", "dental_clinic")
TRIGGER = re.compile(r"trigger|webhook|emailReadImap|\.cron$|\.start$", re.I)
stats = collections.Counter()
expected = {}
shown_keys = set()
start_pairs = collections.Counter()
demo_jobs = []

for job in graph["jobs"]:
    fid, sid = job["fid"], job["sid"]
    main_key = fid.upper().replace("-", "_")
    in_system = [item for item in registry if item["system"].replace("-", "").lower() == sid]
    # V4a: each step (lane) names a workflow of this job
    lane_key = []
    for lane_number, lane in enumerate(job["lanes"]):
        hits = [item["key"] for item in in_system if short_name(item) == lane["f"].strip().lower()]
        if not hits:
            hits = [item["key"] for item in registry if short_name(item) == lane["f"].strip().lower()]
        if len(hits) > 1:
            # A main workflow and its helper can share a name. The build decides: the right one holds
            # every node of this step by name, and a step box with this step's title.
            stats["steps whose workflow name is shared by two workflows"] += 1
            names = [node["n"] for node in job["nodes"] if node["l"] == lane_number]
            def fit(key):
                build_names = {bare(n["name"]) for n in workflows[key]["nodes"] if not n["type"].endswith("stickyNote")}
                notes = " ".join(n.get("parameters", {}).get("content", "") for n in workflows[key]["nodes"] if n["type"].endswith("stickyNote")).lower()
                return (sum(1 for name in names if name in build_names), 1 if lane["t"].lower() in notes else 0)
            best = max(fit(key) for key in hits)
            hits = [key for key in hits if fit(key) == best]
        if len(hits) != 1:
            fails["V4 step names no single workflow"].append("%s: %r / %r -> %s" % (fid, lane["f"], lane["t"], hits))
            lane_key.append(None)
        else:
            lane_key.append(hits[0])
            shown_keys.add(hits[0])
    if lane_key and lane_key[0] != main_key:
        fails["V4 first step is not the job's own main workflow"].append("%s starts in %s" % (fid, lane_key[0]))

    # V4b: every node is found again in that workflow, under the same name
    found = []
    for number, node in enumerate(job["nodes"]):
        stats["nodes"] += 1
        key = lane_key[node["l"]]
        hits = [n for n in workflows[key]["nodes"] if bare(n["name"]) == node["n"] and not n["type"].endswith("stickyNote")] if key else []
        if not hits:
            fails["V4 node not found in the build"].append("%s: %r in %s" % (fid, node["n"], key))
            found.append([])
            continue
        stats["nodes found"] += 1
        if len(hits) > 1:
            stats["nodes with two build nodes of that name"] += 1
        found.append(hits)

        # V5: every field it says it gives is set in its code (or in the shared block it calls)
        if node.get("adds"):
            texts = []
            for hit in hits:
                params = json.dumps(hit.get("parameters", {}))
                called = re.findall(r"@@WF:([A-Z0-9_]+)@@", params)
                if node.get("sub"):
                    if not [c for c in called if c.startswith("CORE")]:
                        fails["V5 says shared step, but the node calls none"].append("%s: %r" % (fid, node["n"]))
                    for target in called:
                        texts.append("\n".join(code_text(n) for n in workflows[target]["nodes"] if n["type"].endswith(".code")))
                else:
                    texts.append(code_text(hit))
            for field in node["adds"]:
                if field.startswith("in:"):
                    # V11a: a box of the form that starts the job. It must be a box of that form in the build.
                    stats["boxes of forms given by a first node"] += 1
                    boxes = [(box.get("fieldLabel") or "").strip() for hit in hits for box in (hit.get("parameters", {}).get("formFields", {}) or {}).get("values", [])
                             if box.get("fieldType") != "hiddenField"]
                    if graph["fields"].get(field) not in boxes or number != job["path"][0]:
                        fails["V11 a form box on the page is not a box of the form in the build"].append("%s: %s" % (fid, field))
                    continue
                stats["fields given (node by node)"] += 1
                grade = max((sets_field(text, field) for text in texts), default="")
                if grade == "A":
                    stats["fields found set in the code"] += 1
                elif grade == "B":
                    fails["V5 field is named in the code but no plain assignment was found"].append("%s: %r gives %s" % (fid, node["n"], field))
                else:
                    fails["V5 field is not in the code at all"].append("%s: %r gives %s" % (fid, node["n"], field))
                if field not in graph["fields"]:
                    fails["V9 field has no plain name"].append("%s: %s" % (fid, field))
        if node.get("sub"):
            stats["nodes that use a shared step"] += 1
        if node.get("helper"):
            stats["nodes that hand over to a helper workflow"] += 1

    # V6: wires
    edge_set = set()
    for edge in job["edges"]:
        a, b, port = edge[0], edge[1], edge[2]
        edge_set.add((a, b))
        ka, kb = lane_key[job["nodes"][a]["l"]], lane_key[job["nodes"][b]["l"]]
        if len(edge) == 4:
            stats["hand-over wires"] += 1
            if not ka or not kb:
                continue
            if ka == kb:
                fails["V6 hand-over wire inside one workflow"].append("%s: %s -> %s" % (fid, job["nodes"][a]["n"], job["nodes"][b]["n"]))
            elif "@@WF:%s@@" % kb not in json.dumps(workflows[ka]) and "@@WF:%s@@" % ka not in json.dumps(workflows[kb]):
                # a hand-over is real when one of the two workflows calls the other
                stats["hand-over wires where neither workflow calls the other directly"] += 1
            continue
        stats["wires inside a workflow"] += 1
        ok = False
        if ka == kb and ka:
            links = workflows[ka].get("connections", {})
            for source in found[a]:
                outputs = links.get(source["name"], {}).get("main", [])
                if port < len(outputs) and any(bare(t["node"]) == job["nodes"][b]["n"] for t in outputs[port] or []):
                    ok = True
        if ok:
            stats["wires found in the build"] += 1
        else:
            fails["V6 wire not in the build"].append("%s: %s -[%s]-> %s" % (fid, job["nodes"][a]["n"], port, job["nodes"][b]["n"]))

    # V7: the default path holds together and starts at a real start node
    path = job["path"]
    for here, then in zip(path, path[1:]):
        stats["steps on the default paths"] += 1
        if (here, then) not in edge_set:
            fails["V7 two stops on a path are not wired"].append("%s: %s -> %s" % (fid, job["nodes"][here]["n"], job["nodes"][then]["n"]))
    first = found[path[0]]
    kind = first[0]["type"].split(".")[-1] if first else "?"
    start_pairs[(job["start"], kind)] += 1
    if not first or not TRIGGER.search(first[0]["type"]):
        fails["V7 journey does not start at a start node"].append("%s: %r is %s" % (fid, job["nodes"][path[0]]["n"], kind))
    elif START_WORD.get(kind) != job["start"]:
        fails["V7 the 'Starts from' word is not the start of the walk"].append(
            "%s: the page says %r, the walk starts at %r (%s)" % (fid, job["start"], job["nodes"][path[0]]["n"], kind))

    # V11a: every box a visitor fills in on the form is given at the first moment
    first = job["nodes"][job["path"][0]]
    form_boxes = list(dict.fromkeys((box.get("fieldLabel") or "").strip() for hit in found[job["path"][0]] for box in (hit.get("parameters", {}).get("formFields", {}) or {}).get("values", [])
                                    if box.get("fieldType") != "hiddenField" and (box.get("fieldLabel") or "").strip()))
    given_boxes = [graph["fields"].get(f) for f in first.get("adds", []) if f.startswith("in:")]
    if sorted(form_boxes) != sorted(given_boxes):
        fails["V11 the first moment does not give exactly the boxes of the form"].append("%s: build %s, page %s" % (fid, form_boxes, given_boxes))

    # V11b: every field in "uses" is named in the build at a place the step can read: its own code or settings,
    # the code of the shared step it calls, or the code of a step of this job that prepares a request it hands over
    job_code = [code_text(n) for key in sorted(set(k for k in lane_key if k)) for n in workflows[key]["nodes"] if n["type"].endswith(".code")]
    for number, node in enumerate(job["nodes"]):
        if node["a"] == "pass" or not node.get("uses"):
            continue
        texts = []
        for hit in found[number]:
            texts.append(code_text(hit))
            for target in re.findall(r"@@WF:(CORE[A-Z0-9_]+)@@", json.dumps(hit.get("parameters", {}))):
                texts += [code_text(n) for n in workflows[target]["nodes"] if n["type"].endswith(".code")]
        for _round in range(3):          # a request can be prepared from another prepared request
            names = set(re.findall(r"\b(\w+_req(?:uest)?)\b", "\n".join(texts)))
            more = [text for text in job_code if text not in texts and any(re.search(r"\b%s\b\s*[:=](?!=)" % re.escape(name), text) for name in names)]
            if not more:
                break
            texts += more
        own = "\n".join(texts)
        for field in node["uses"]:
            stats["fields in 'uses' (node by node)"] += 1
            words = [graph["fields"].get(field, "\0"), field[3:]] if field.startswith("in:") else [field]
            if any(re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(word), own) for word in words):
                stats["fields in 'uses' found named in the build"] += 1
            else:
                fails["V11 a field in 'uses' is not named where the step could read it"].append("%s: %r uses %s" % (fid, node["n"], field))

    # what the page must show at every moment (worked out here, not by the page's code)
    rows, record, origin = [], [], {}
    for at, number in enumerate(path):
        node = job["nodes"][number]
        gives = node.get("adds", [])
        if node["a"] != "pass":
            stats["moments"] += 1
            kind_of = "gives something" if gives else "asks the records" if node.get("ask") else "chooses or passes on"
            stats["moments: " + kind_of] += 1
            rows.append({"n": node["n"], "in": [graph["fields"].get(f, f) for f in record],
                         "out": [[graph["fields"].get(f, f), "changed" if f in record else "new"] for f in gives],
                         "rest": len([f for f in record if f not in gives])})
            # "This step uses": the fields it reads that the record holds, oldest first, each with where it came from
            uses = [f for f in record if f in node.get("uses", [])]
            say = "ask" if node.get("ask") else node.get("say", "none")
            rows[-1].update({"uses": [[graph["fields"].get(f, f), origin[f]] for f in uses], "short": SHORT[say],
                             "plain": "" if uses else "It asks your records: the %s table." % node["ask"][0].replace("_", " ") if node.get("ask") else PLAIN[say]})
            sent = node.get("sends")
            if sent:
                what = [graph["fields"].get(f, f) for f in record if f in sent[1]]
                rows[-1]["sends"] = ("Can send: " if sent[0].endswith("?") else "Sends: ") + (some(what) + ", to " if what else "to ") + SEND_WORDS[sent[0].rstrip("?")] + "."
                stats["moments that hand information outside"] += 1
                stats["moments that hand information outside and name what is sent"] += bool(what)
            stats["moments that name a field they read" if uses else "moments with one plain sentence in 'This step uses'"] += 1 if len(rows) > 1 else 0
            stats["rows in 'This step uses', all moments"] += len(uses)
            # V12: a plain second reading. A field the code names as ctx.<field>, that the record holds now, must be in "uses".
            code = "".join(hit.get("parameters", {}).get("jsCode", "") for hit in found[number])
            if code and not node.get("sub"):
                for field in sorted(set(re.findall(r"\b(?:ctx|j)\.([A-Za-z_]\w*)\b(?!\s*=(?!=))", re.sub(r"(^|\s)//[^\n]*|\bdelete\s+(?:ctx|j)\.\w+", " ", code)))):          # "delete ctx.x" removes a field, it does not read it
                    if field in record and field not in BOOKKEEPING:
                        stats["fields the code reads by name (second reading)"] += 1
                        if field in node.get("uses", []):
                            stats["fields the code reads by name, found in 'uses'"] += 1
                        else:
                            fails["V12 the code reads a field of the record that 'uses' does not list"].append("%s: %r reads %s" % (fid, node["n"], field))
        elif gives:
            fails["V8 a hidden pass-through node changes the record"].append("%s: %r" % (fid, node["n"]))
        for field in gives:
            origin[field] = "from the form" if field.startswith("in:") else "from step %d: %s" % (node["l"] + 1, node["n"])
            if field not in record:
                record.append(field)
    for here, then in zip(rows, rows[1:]):       # the line that says what the next step will use
        here["next"] = "Next step uses: " + some([label for label, _from in then["uses"]]) if then["uses"] else "Next step: " + then["short"]
        stats["moments that name what the next step uses" if then["uses"] else "moments that say the next step in one plain sentence"] += 1
    stats["journeys"] += 1
    if not record:
        fails["V8 journey ends with an empty record"].append(fid)
    stats["fields in the record at the end, all journeys"] += len(record)
    expected[fid] = {"sid": sid, "flow": job["flow"], "moments": rows, "end": len(record), "demo": sorted(job.get("demo", {}).get("fields", {}))}
    if job.get("demo"):
        demo_jobs.append(job)

# V9
# (the name of a form box is the form's own word, checked against the build in V11; it may be short, like "CV")
bad_labels = [k for k, v in graph["fields"].items() if "_" in v or not v[0].isupper() or (len(v) < 3 and not k.startswith("in:"))]
if bad_labels:
    fails["V9 a plain name looks raw"].append(str(bad_labels[:5]))

# V10: the example values of the demo journey say what the build's demo data says (read here from the raw files)
for job in demo_jobs:
    folder = DEMO_FOLDER
    label = job["demo"]["label"]
    number = re.search(r"E-\d+", label).group(0)
    pick = lambda name: next(row for row in json.load(open(os.path.join(folder, name), encoding="utf-8")) if row["enquiry_id"] == number)
    enquiry, wanted = pick("enquiries.json"), pick("expected.json")
    say = lambda value: str(value).replace("_", " ").lower()
    if enquiry["channel"] != CHANNEL_OF_START.get(job["start"]):
        fails["V10 the example enquiry did not arrive on this journey's channel"].append(
            "%s shows %s, which arrived by %s" % (job["fid"], number, enquiry["channel"]))
    atoms = {
        "message": [enquiry["name"], " ".join(enquiry["message"].split())],
        "sender": [enquiry["name"]],
        "classification": [say(wanted["intent"]), str(wanted["service"]).lower(), str(wanted["urgency"]).lower()] + [say(f) for f in wanted["missing_fields"]],
        "needs_approval": ["yes" if wanted["needs_approval"] else "no"],
        "result": [say(wanted["action"])],
    }
    for field, value in job["demo"]["fields"].items():
        stats["example values"] += 1
        missing = [atom for atom in atoms.get(field, ["<no rule for this field>"]) if atom.lower() not in str(value).lower()]
        if field == "needs_approval" and str(value).lower() != atoms[field][0]:
            missing = atoms[field]
        if missing:
            fails["V10 example value does not say what the demo data says"].append("%s = %r, missing %s" % (field, value[:60], missing))
        else:
            stats["example values that match the demo data"] += 1

# V10: example values are on exactly the journeys whose own channel has an enquiry in the demo data
channels = {row["channel"] for row in json.load(open(os.path.join(DEMO_FOLDER, "enquiries.json"), encoding="utf-8"))}
for job in graph["jobs"]:
    should = job["sid"] == "sal1" and CHANNEL_OF_START.get(job["start"]) in channels
    if bool(job.get("demo")) != should:
        fails["V10 example values are on the wrong journeys"].append(
            "%s: %s" % (job["fid"], "has none, but the demo data holds an enquiry for its channel" if should else "has some, but the demo data holds no enquiry for its channel"))

json.dump(expected, open(out_path, "w", encoding="utf-8"), ensure_ascii=False)

print("COUNTS")
for key in sorted(stats):
    print("  %-62s %d" % (key, stats[key]))
print("  %-62s %d of %d" % ("workflows of the build that a journey opens", len(shown_keys), len(registry)))
not_shown = collections.Counter(item["system"] + " " + item["kind"] for item in registry if item["key"] not in shown_keys)
print("  not opened, by system and kind:", dict(not_shown))
print("  journeys with example values:", [job["fid"] for job in demo_jobs], "of", len(graph["jobs"]))
print("  start in the data / start node in the build:", dict(start_pairs))
print("FAILS" if fails else "wrote " + out_path)
for key, rows in fails.items():
    print("  %s: %d" % (key, len(rows)))
    for row in rows[:8]:
        print("      ", row)
if fails:
    sys.exit("%d kind(s) of check FAILED" % len(fails))
print("all checks passed")
