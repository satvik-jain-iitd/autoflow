#!/usr/bin/env python3
"""Adds data/cues.json: for every exam and tuning row, what the workflow's own answer check would do to the intent
when the model says 'new_enquiry' (CORE SUB 53, node 'Check answer': an advice cue or a price cue in the message
raises the label). It runs that node's own code with node; it changes nothing in the workflow.

It reads the locked exam and never rewrites it. It prints counts only.   Run:  python3 build_cues.py
"""
import hashlib
import json
import os
import subprocess
import tempfile

import build_data as B

HARNESS = r"""
const fs = require('fs');
const inp = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const run = (code, items) => (new Function('$input', code))({ all: () => items });
const out = run(inp.check_code, inp.items.map(j => ({ json: j }))).map(it => ({ id: it.json._id, intent: it.json.classification.intent }));
fs.writeFileSync(process.argv[3], JSON.stringify(out));
"""


def main():
    lock = json.load(open(os.path.join(B.HERE, "data", "LOCK.json")))
    for name, key in (("exam.json", "exam_sha256"), ("dev.json", "dev_sha256")):
        assert hashlib.sha256(open(os.path.join(B.HERE, "data", name), "rb").read()).hexdigest() == lock[key], name + " changed after the lock"
    rows = {r["id"]: r for r in B.collect()}
    wf = json.load(open(B.WF, encoding="utf-8"))
    code = {n["name"]: n["parameters"].get("jsCode", "") for n in wf["nodes"]}["Check answer"]
    usable = [r for name in ("exam.json", "dev.json") for r in json.load(open(os.path.join(B.HERE, "data", name), encoding="utf-8"))["rows"]
              if r["rule"] is None and not r.get("skip")]
    items, cache = [], {}
    for u in usable:
        r = rows[u["id"]]
        cache.setdefault(r["industry"], B.settings_for(r["industry"]))
        items.append({"_id": r["id"], "settings": cache[r["industry"]],
                      "message": {"text": r["text"], "subject": r["subject"], "channel": r["channel"], "service_selected": r["service_selected"]},
                      "person": {}, "llm": {"ok": True, "data": {"intent": "new_enquiry", "urgency": "normal", "service": "", "details": {}, "language": "en", "confidence": 0.5, "reason": ""}}})
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "h.js"), "w").write(HARNESS)
        json.dump({"check_code": code, "items": items}, open(os.path.join(d, "in.json"), "w"))
        subprocess.run(["node", os.path.join(d, "h.js"), os.path.join(d, "in.json"), os.path.join(d, "out.json")], check=True)
        out = json.load(open(os.path.join(d, "out.json")))
    cues = {x["id"]: {"advice_question": "advice", "pricing_question": "price"}.get(x["intent"]) for x in out}
    json.dump({"note": "What the workflow's own answer check does when the model says new_enquiry: 'advice' or 'price' raises the label, null leaves it.",
               "cues": cues}, open(os.path.join(B.HERE, "data", "cues.json"), "w"), indent=0)
    gold = {u["id"]: u["gold"] for u in usable}
    tab = {}
    for i, c in cues.items():
        tab.setdefault(gold[i], {}).setdefault(str(c), 0)
        tab[gold[i]][str(c)] += 1
    print("rows:", len(cues), "| answer key -> cue found by the workflow's own rules:")
    print(json.dumps(tab, indent=1))


if __name__ == "__main__":
    main()
