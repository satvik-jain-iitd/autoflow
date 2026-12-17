#!/usr/bin/env python3
"""Reads the free model's answers (gen/openai_gpt_oss_120b.jsonl) into training files. Drops repeats, and any
message that equals or nearly equals (word overlap 0.8 or more) an exam or held-back message."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
def words(t): return set(re.findall(r"[a-z0-9]+", t.lower()))
def near(a, b): A, B = words(a), words(b); return bool(A and B) and len(A & B) / len(A | B) >= 0.8
exam = [r["text"] for r in json.load(open(os.path.join(ROOT, "sandbox/examples_pilot/data/exam.json")))["rows"]]
held = [m["text"] for f in ("holdout.json", "holdout_c.json") for m in json.load(open(os.path.join(ROOT, "autoflow_blueprint/demo_data/sup2", f)))["messages"]]
reqs = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(HERE, "gen/requests.jsonl"))}
out = {"sal1": [], "sup2": []}; seen = set(); dropped = {"bad_json": 0, "repeat": 0, "near_test": 0}
for l in open(os.path.join(HERE, "gen/openai_gpt_oss_120b.jsonl")):
    x = json.loads(l); r = reqs[x["id"]]
    try: msgs = json.loads(x["resp"]["choices"][0]["message"]["content"])["messages"]
    except Exception: dropped["bad_json"] += 1; continue
    test = exam if r["state"]["job"] == "sal1" else held
    for m in msgs:
        m = str(m).strip(); k = m.lower()
        if not m or k in seen: dropped["repeat"] += 1; continue
        if any(near(m, t) for t in test): dropped["near_test"] += 1; continue
        seen.add(k); out[r["state"]["job"]].append({"text": m, "label": r["gold"], "industry": r["state"]["industry"]})
for job, rows in out.items():
    json.dump(rows, open(os.path.join(HERE, "gen", job + "_train.json"), "w"), indent=0, ensure_ascii=False)
import collections
print({j: len(v) for j, v in out.items()}, dropped)
print(collections.Counter(x["label"] for x in out["sal1"])); print(collections.Counter(x["label"] for x in out["sup2"]))
