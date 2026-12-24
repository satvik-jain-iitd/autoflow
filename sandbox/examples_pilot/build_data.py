#!/usr/bin/env python3
"""Builds the exam and the tuning set for the examples pilot.

It prints counts only. It never prints a message, so the exam stays unseen by whoever writes the examples.

What it reads:
- the SAL-1 demo sets with their answer keys (5 industries; `interior_design` is never opened),
- the hand-written hard rows and tuning rows in src/.

What it does with every row: it runs the workflow's OWN code from CORE SUB 53 Classify Message with node:
'Check the fixed rules' (rows the rules decide never reach the model, so they are not in this exam) and
'Write the AI question' (the exact prompt the workflow would send to the model, saved next to the row).

Run from anywhere:  python3 build_data.py      (needs node; only needed in the repo, not on the box)
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DEMO = os.path.join(REPO, "autoflow_blueprint", "demo_data", "sal1")
WF = os.path.join(REPO, "autoflow_blueprint", "workflows", "core", "CORE_SUB_53.json")
INDUSTRIES = ["accounting_firm", "d2c_store", "dental_clinic", "law_immigration", "marketing_agency"]   # never interior_design
INTENTS = ["new_enquiry", "pricing_question", "advice_question", "existing_customer", "spam", "other"]

HARNESS = r"""
const fs = require('fs');
const inp = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const run = (code, items) => (new Function('$input', code))({ all: () => items });
const out = run(inp.rule_code, inp.items.map(j => ({ json: j }))).map(it => {
  const c = it.json;
  if (c.classification && c.classification.decided) return { id: c._id, rule: c.classification.intent, llm: null };
  const r = run(inp.prompt_code, [{ json: c }]);
  return { id: c._id, rule: null, llm: r[0].json.llm_request };
});
fs.writeFileSync(process.argv[3], JSON.stringify(out));
"""


def settings_for(industry):
    s = json.load(open(os.path.join(DEMO, industry, "settings.json"), encoding="utf-8"))
    out = {"business": {"name": s.get("business_name", ""), "industry": s.get("industry", "")},
           "services": s.get("services", []), "field_labels": s.get("field_labels", {})}
    if s.get("classify"):
        out["classify"] = s["classify"]
    return out


def embed_text(subject, text):
    return (subject.strip() + "\n" + text.strip()) if subject and subject.strip() else text.strip()


def collect():
    rows = []
    for ind in INDUSTRIES:
        enq = json.load(open(os.path.join(DEMO, ind, "enquiries.json"), encoding="utf-8"))
        exp = {r["enquiry_id"]: r for r in json.load(open(os.path.join(DEMO, ind, "expected.json"), encoding="utf-8"))}
        for r in enq:
            e = exp[r["enquiry_id"]]
            rows.append({"id": "%s:%s" % (ind, r["enquiry_id"]), "part": "demo", "industry": ind, "gold": e["intent"],
                         "subject": r.get("subject") or "", "text": r.get("message") or "", "channel": r.get("channel") or "form",
                         "service_selected": r.get("service_selected") or "",
                         "is_customer": bool(e.get("is_existing_customer")), "is_follow_up": bool(e.get("duplicate_of"))})
    for name, part in (("hard_rows.json", "hard"), ("dev_rows.json", "dev")):
        for r in json.load(open(os.path.join(HERE, "src", name), encoding="utf-8"))["rows"]:
            rows.append({"id": r["id"], "part": part, "industry": r["industry"], "gold": r["gold"], "subject": r.get("subject", ""),
                         "text": r["text"], "channel": r.get("channel", "form"), "service_selected": "", "is_customer": False, "is_follow_up": False})
    return rows


def run_workflow_code(rows):
    wf = json.load(open(WF, encoding="utf-8"))
    code = {n["name"]: n["parameters"].get("jsCode", "") for n in wf["nodes"]}
    cache = {}
    items = []
    for r in rows:
        if r["industry"] not in cache:
            cache[r["industry"]] = settings_for(r["industry"])
        items.append({"_id": r["id"], "settings": cache[r["industry"]],
                      "message": {"text": r["text"], "subject": r["subject"], "channel": r["channel"],
                                  "service_selected": r["service_selected"], "is_auto_reply": False},
                      "person": {"is_customer": r["is_customer"], "is_follow_up": r["is_follow_up"]}})
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "h.js"), "w").write(HARNESS)
        json.dump({"rule_code": code["Check the fixed rules"], "prompt_code": code["Write the AI question"], "items": items}, open(os.path.join(d, "in.json"), "w"))
        subprocess.run(["node", os.path.join(d, "h.js"), os.path.join(d, "in.json"), os.path.join(d, "out.json")], check=True)
        return {x["id"]: x for x in json.load(open(os.path.join(d, "out.json")))}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    rows = collect()
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "an id is used twice"
    done = run_workflow_code(rows)
    exam, dev, stats = [], [], {}
    for r in rows:
        d = done[r["id"]]
        row = {"id": r["id"], "part": r["part"], "industry": r["industry"], "gold": r["gold"],
               "text": embed_text(r["subject"], r["text"]), "rule": d["rule"], "llm": d["llm"]}
        if d["rule"] is None and r["gold"] not in INTENTS:
            row["skip"] = "the answer key says '%s', which this step cannot give" % r["gold"]
        (dev if r["part"] == "dev" else exam).append(row)
        k = stats.setdefault(r["part"], {"rows": 0, "by_rules": 0, "rules_agree_with_key": 0, "reach_the_step": 0, "skipped": 0, "labels": {}})
        k["rows"] += 1
        if d["rule"] is not None:
            k["by_rules"] += 1
            k["rules_agree_with_key"] += int(d["rule"] == r["gold"])
        elif row.get("skip"):
            k["skipped"] += 1
        else:
            k["reach_the_step"] += 1
            k["labels"][r["gold"]] = k["labels"].get(r["gold"], 0) + 1
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    today = datetime.date.today().isoformat()
    for name, data in (("exam.json", exam), ("dev.json", dev)):
        json.dump({"version": 1, "built_on": today, "intents": INTENTS, "rows": data},
                  open(os.path.join(HERE, "data", name), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lock = {"locked_on": today, "note": "The exam and the tuning set were built and locked before the example registers were written.",
            "exam_sha256": sha(os.path.join(HERE, "data", "exam.json")), "dev_sha256": sha(os.path.join(HERE, "data", "dev.json")),
            "workflow_file_sha256": sha(WF)}
    json.dump(lock, open(os.path.join(HERE, "data", "LOCK.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))
    print("exam sha256", lock["exam_sha256"][:16], "| dev sha256", lock["dev_sha256"][:16])


if __name__ == "__main__":
    sys.exit(main())
