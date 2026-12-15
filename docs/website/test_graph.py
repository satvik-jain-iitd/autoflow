#!/usr/bin/env python3
"""
test_graph.py - checks website/assets/data/graph.json, the data behind /how-it-works/.

Run it after build_graph.py. It must end with "all checks passed".

The pass marks below were fixed on 15 Dec 2026, on build commit ef21d59, before the page was built.
When the build grows, the counts change. Change a mark only after Satvik has agreed to the new count.

usage: test_graph.py <path to graph.json>
"""
import json
import re
import sys

# ---------- pass marks ----------
JOURNEYS = 61          # one per job workflow
JOBS = 25
PILLARS = 5
STEPS = 338            # step boxes passed through, over all journeys
NODES = 1486
WIRES = 1486
MOMENTS = 1066         # nodes on the default paths that are not plumbing
DEMO_JOURNEYS = 2      # the enquiry journeys whose own channel has an enquiry in the demo data: form and email
MAX_UNSORTED = 5       # nodes with no action that add nothing we can see

KINDS = {"arrive", "send", "safety", "understand", "decide", "write", "time", "many", "files",
         "memory", "log", "person", "team", "other", "pass"}

# Text that must never be in a file the site ships.
FORBIDDEN = {
    "web address": r"https?://|www\.",
    "email address": r"[\w.+-]+@[\w-]+\.[a-z]{2,}",
    "IP address": r"\b\d{1,3}(?:\.\d{1,3}){3}\b",
    "webhook path": r"/webhook|/form/|/rest/",
    "build token": r"@@",
    "secret word": r"api[_-]?key|password|passwd|secret|bearer|authorization|credential",
    "n8n id or key": r"\b(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{16,}\b",
    "file name of the build": r"\b[A-Z]{3,4}\d?_(?:MAIN|SUB)_\d+\b",
}
WORKFLOW_CODE = r"\b[A-Z]{3,4}\d? (?:MAIN|SUB) \d+\b"

failed = 0


def check(ok, what):
    global failed
    if not ok:
        failed += 1
    print(("ok    " if ok else "FAIL  ") + what)


def main(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    data = json.loads(text)
    jobs, meta, fields = data["jobs"], data["meta"], data["fields"]

    # ---- the counts ----
    all_nodes = [node for job in jobs for node in job["nodes"]]
    moments = sum(1 for job in jobs for number in job["path"] if job["nodes"][number]["a"] != "pass")
    counts = {"journeys": len(jobs), "steps": sum(len(job["lanes"]) for job in jobs), "nodes": len(all_nodes),
              "wires": sum(len(job["edges"]) for job in jobs), "moments": moments}
    check(counts["journeys"] == JOURNEYS, "journeys: %d (pass mark %d)" % (counts["journeys"], JOURNEYS))
    check(counts["steps"] == STEPS, "steps: %d (pass mark %d)" % (counts["steps"], STEPS))
    check(counts["nodes"] == NODES, "nodes: %d (pass mark %d)" % (counts["nodes"], NODES))
    check(counts["wires"] == WIRES, "wires: %d (pass mark %d)" % (counts["wires"], WIRES))
    check(counts["moments"] == MOMENTS, "moments on the default paths: %d (pass mark %d)" % (counts["moments"], MOMENTS))
    check(meta["counts"] == counts, "the counts written in the file match what is in the file")
    check(len({job["sid"] for job in jobs}) == JOBS, "jobs: %d (pass mark %d)" % (len({job["sid"] for job in jobs}), JOBS))
    check(len({job["gid"] for job in jobs}) == PILLARS, "pillars: %d (pass mark %d)" % (len({job["gid"] for job in jobs}), PILLARS))

    # ---- every node is something a visitor can understand ----
    check(all(node["a"] in KINDS for node in all_nodes), "every node has one of the 15 kinds")
    check(not any(re.search(r"\btest\b", node["n"], re.I) for node in all_nodes), "no test door is in the file")
    unsorted = [node["n"] for node in all_nodes if node["a"] == "other" and not node.get("adds") and not node.get("ask")]
    check(len(unsorted) <= MAX_UNSORTED, "nodes with no action that add nothing: %d (at most %d) %s" % (len(unsorted), MAX_UNSORTED, unsorted))
    choices = [node for node in all_nodes if node.get("q")]
    check(all(node["a"] in ("decide", "safety") for node in choices), "every choice node is shown as Decide (or as the safety check)")
    hidden = [node["n"] for node in all_nodes if node["a"] == "pass" and (node.get("adds") or node.get("ask")) and not node.get("helper")]
    check(not hidden, "no node that changes the record is hidden as plumbing %s" % hidden[:3])
    check(all(node["n"] and not re.match(r"(MAIN|ALT): ", node["n"]) for node in all_nodes), "every node has a name, without the build's path label")

    # ---- every journey holds together ----
    bad = []
    ids = set()
    for job in jobs:
        name = job["fid"]
        total = len(job["nodes"])
        if name in ids or job["fid"] != job["sid"] + "-" + job["flow"]:
            bad.append(name + ": id")
        ids.add(name)
        if not (job["job"] and job["name"] and job["does"] and job["g"]):
            bad.append(name + ": a name or the one-line description is missing")
        if any(not (0 <= wire[0] < total and 0 <= wire[1] < total) for wire in job["edges"]):
            bad.append(name + ": a wire ends nowhere")
        wired = {(wire[0], wire[1]) for wire in job["edges"]}
        if any((job["path"][i], job["path"][i + 1]) not in wired for i in range(len(job["path"]) - 1)):
            bad.append(name + ": the default path leaves the wires")
        if len(set(job["path"])) != len(job["path"]):
            bad.append(name + ": the default path visits a node twice")
        touched = {wire[0] for wire in job["edges"]} | {wire[1] for wire in job["edges"]}
        if any(len(wire) not in (3, 4) or (len(wire) == 4 and wire[3] != 1) for wire in job["edges"]):
            bad.append(name + ": a wire is not [from, to, output] or [from, to, output, 1]")
        if any(number not in touched for number in range(total)):
            bad.append(name + ": a node has no wire")
        for lane in job["lanes"]:
            if not (lane["t"] and lane["w"] and lane["f"] and lane["x0"] < lane["x1"]):
                bad.append(name + ": a step has no title, no text or no width")
        for a, b in zip(job["lanes"], job["lanes"][1:]):
            if b["x0"] < a["x1"]:
                bad.append(name + ": two steps overlap")
        for node in job["nodes"]:
            if not 0 <= node["l"] < len(job["lanes"]):
                bad.append(name + ": a node is in no step")
                continue
            lane = job["lanes"][node["l"]]
            if not (lane["x0"] <= node["x"] <= lane["x1"] and node["y"] >= 0):
                bad.append(name + ": the node '%s' sits outside its step" % node["n"])
        if not any(job["nodes"][number]["a"] != "pass" for number in job["path"]):
            bad.append(name + ": the default path has no moment")
        places = [(node["x"], node["y"]) for node in job["nodes"]]
        if len(set(places)) != len(places):
            bad.append(name + ": two nodes sit on the same spot")
    check(not bad, "every journey holds together (ids, names, wires, default path, steps, places) %s" % bad[:4])

    # ---- the words for the record ----
    used = {field for node in all_nodes for field in node.get("adds", [])}
    check(used == set(fields), "every record field has a plain name, and no name is unused (%d fields)" % len(fields))
    # A box of a form ("in:...") keeps the form's own word, which can be short ("CV"); check_io.py V11 checks it against the build.
    check(all((len(label) >= 3 or field.startswith("in:")) and "_" not in label and label[0].isupper() for field, label in fields.items()),
          "every plain name reads as words %s" % [label for field, label in fields.items() if len(label) < 3 and not field.startswith("in:")][:5])
    demos = [job for job in jobs if job.get("demo")]
    check(len(demos) == DEMO_JOURNEYS and all(job["demo"]["label"].startswith("Demo ") and len(job["demo"]["fields"]) >= 3 for job in demos),
          "journeys that carry demo values: %d (pass mark %d), and each is marked as demo" % (len(demos), DEMO_JOURNEYS))
    in_demo_job = {field for job in demos for node in job["nodes"] for field in node.get("adds", [])}
    check(all(field in in_demo_job for job in demos for field in job["demo"]["fields"]), "every demo value belongs to a field of that journey")

    # ---- nothing that must stay inside ----
    for what, pattern in FORBIDDEN.items():
        found = re.findall(pattern, text, re.I if what == "secret word" else 0)
        check(not found, "no %s %s" % (what, found[:3] if found else ""))
    codes = re.findall(WORKFLOW_CODE, text)
    if meta["codes"]:
        check(bool(codes), "workflow codes are shown (the switch says show)")
    else:
        check(not codes and not any("c" in lane for job in jobs for lane in job["lanes"]) and not any("code" in job for job in jobs),
              "no workflow code is in the file (the switch says hide) %s" % codes[:3])
    lines = text.splitlines()
    check(sum(1 for line in lines if line.startswith('{"fid"')) == len(jobs), "one journey per line")

    print()
    if failed:
        sys.exit("%d check(s) FAILED" % failed)
    print("all checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: test_graph.py <path to graph.json>")
    main(sys.argv[1])
