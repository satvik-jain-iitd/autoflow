#!/usr/bin/env python3
"""test_flow.py - checks what build_flow.py added to the explorer's data file.

    python3 docs/website/test_flow.py [website/assets/data/graph.json]

Run it after build_graph.py. It must end with "all checks passed".
The marks below were measured on the build of 15 Dec 2026 before the page was changed.
When the build grows they change. Change a mark only after Satvik has agreed to the new count.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_flow import BOOKKEEPING  # noqa: E402  (the list of names, not the logic)

FORM_JOBS = 28         # jobs that start from a form and show its boxes at the first moment
FORM_BOXES = 86        # boxes of those forms (hidden boxes are left out)
LATER_MOMENTS = 1005   # moments after the first one, on the default paths
SENDS = {"team": 35, "approver": 31, "person": 27, "ai": 4, "ai?": 29, "pay": 2, "public": 1, "speech": 1}   # 101 + 29 inside shared steps
SAY = ("loads", "settings", "notes")

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "website", "assets", "data", "graph.json")
graph = json.load(open(path, encoding="utf-8"))
fails = []


def check(ok, text, got=None):
    print(("PASS " if ok else "FAIL ") + text + ("" if ok or got is None else "  -> " + str(got)[:300]))
    if not ok:
        fails.append(text)


fields, jobs = graph["fields"], graph["jobs"]
nodes = [(job, number, node) for job in jobs for number, node in enumerate(job["nodes"])]
with_uses = [(job["fid"], node["n"]) for job, _n, node in nodes if node.get("uses")]
check(len(with_uses) > 0, "the data says what steps read (\"uses\")", len(with_uses))
check(not [(f, n) for job, _x, n in nodes for f in n.get("uses", []) + (n.get("sends") or ["", []])[1] if f not in fields],
      "every field a step reads or sends has a plain name")
bad = [(job["fid"], node["n"], f) for job, _n, node in nodes for f in node.get("uses", []) if f in BOOKKEEPING]
check(not bad, "no bookkeeping name is a row in \"uses\"", bad[:5])
bad = [(job["fid"], node["n"]) for job, _n, node in nodes if node["a"] == "pass" and (node.get("uses") or node.get("say") or node.get("sends"))]
check(not bad, "a hidden pass-through node says nothing about reading or sending", bad[:5])
bad = [(job["fid"], node["n"], node.get("say")) for job, _n, node in nodes if "say" in node and (node["say"] not in SAY or node.get("uses"))]
check(not bad, "a plain sentence is one of the known ones, and only where no field is read", bad[:5])

# the boxes of the forms
form_jobs = boxes = 0
bad = []
for job in jobs:
    start = job["nodes"][job["path"][0]]
    here = [f for f in start.get("adds", []) if f.startswith("in:")]
    elsewhere = [n["n"] for number, n in enumerate(job["nodes"]) if number != job["path"][0] and any(f.startswith("in:") for f in n.get("adds", []))]
    if here and job["start"] != "form" or elsewhere or any("_" in fields.get(f, "_") for f in here):
        bad.append(job["fid"])
    form_jobs += bool(here)
    boxes += len(here)
check(not bad, "the boxes of a form are given only by the first node of a job that starts from a form, each with a plain name", bad[:5])
check(form_jobs == FORM_JOBS, "jobs that show the boxes of their form: %d (pass mark %d)" % (form_jobs, FORM_JOBS))
check(boxes == FORM_BOXES, "boxes of forms shown: %d (pass mark %d)" % (boxes, FORM_BOXES))

# the default paths, moment by moment
sends, kinds, later, rows, most = collections.Counter(), collections.Counter(), 0, 0, 0
bad_sends = []
for job in jobs:
    record, k = [], 0
    for number in job["path"]:
        node = job["nodes"][number]
        if node["a"] != "pass":
            k += 1
            if node.get("sends"):
                sends[node["sends"][0]] += 1
                if not node.get("sub"):
                    bad_sends.append((job["fid"], node["n"]))
            if k > 1:
                later += 1
                uses = [f for f in record if f in node.get("uses", [])]
                rows += len(uses)
                most = max(most, len(uses))
                kinds["names a field" if uses else "asks the records" if node.get("ask") else node.get("say", "reads nothing")] += 1
        for field in node.get("adds", []):
            if field not in record:
                record.append(field)
check(dict(sends) == SENDS, "moments that hand information outside, by who gets it (pass mark %s)" % SENDS, dict(sends))
check(not bad_sends, "every moment that hands information outside does it through a shared step", bad_sends[:5])
check(later == LATER_MOMENTS and sum(kinds.values()) == later, "moments after the first: %d (pass mark %d), each with rows or one plain sentence" % (later, LATER_MOMENTS))
print("     what \"This step uses\" shows at those moments: %s | rows in all: %d | most rows at one moment: %d" % (dict(kinds.most_common()), rows, most))
print("%d check(s) FAILED" % len(fails) if fails else "all checks passed")
sys.exit(1 if fails else 0)
