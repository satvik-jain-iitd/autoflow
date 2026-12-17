#!/usr/bin/env python3
"""Decision model for SUP-2 topic (SUP2 SUB 10): a small word classifier for the messages the rules cannot sort.

Trained only on the 80 scenario messages (demo_data/sup2/scenarios.json). Scored once on the 37 held-back
messages (sets B and C) that the rules leave to the model (see api_ladder/results/2026-12-17_sup2).
When the rules found two topics, the classifier may only pick one of those two, like the model.
Pass mark (fixed 15 Dec 2026 for any step that skips the LLM): right on at least 97% of the messages it is
sure about, and sure on at least 80% of them. Calls no model, costs nothing.
"""
import json
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline, make_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEMO = os.path.join(ROOT, "autoflow_blueprint", "demo_data", "sup2")
PREP = os.path.join(ROOT, "sandbox", "api_ladder", "results", "2026-12-17_sup2")
PASS = {"right_on_sure": 0.97, "sure_share": 0.80}
TUNE_TARGET = 0.985


def model():
    feats = make_union(TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True))
    return make_pipeline(feats, LogisticRegression(C=20, max_iter=5000))


def margin(p):
    s = np.sort(p)
    return float(s[-1] - s[-2]) if len(s) > 1 else 1.0


def main():
    train = [(m["text"], m["topic"]) for m in json.load(open(os.path.join(DEMO, "scenarios.json")))["messages"]]
    if os.environ.get("DM_WITH_GEN"):   # upgrade: new demo messages written by a free model (gen/sup2_train.json)
        train += [(x["text"], x["label"]) for x in json.load(open(os.path.join(HERE, "gen", "sup2_train.json")))]
    reqs = [json.loads(l) for l in open(os.path.join(PREP, "requests.jsonl")) if l.strip()]
    texts = {m["text"].strip().lower() for f in ("holdout.json", "holdout_c.json") for m in json.load(open(os.path.join(DEMO, f)))["messages"]}
    assert not [t for t, _ in train if t.strip().lower() in texts], "training message found in the held-back sets"
    X, y = [t for t, _ in train], [l for _, l in train]
    pts = []
    for tr, va in StratifiedKFold(n_splits=5, shuffle=True, random_state=7).split(X, y):
        m = model().fit([X[i] for i in tr], [y[i] for i in tr])
        for i, p in zip(va, m.predict_proba([X[i] for i in va])):
            pts.append((margin(p), m.classes_[int(np.argmax(p))] == y[i]))
    line = 1.01
    for c in sorted({0.0} | {round(p[0], 4) for p in pts}):
        ans = [p for p in pts if p[0] >= c]
        if ans and sum(p[1] for p in ans) / len(ans) >= TUNE_TARGET:
            line = c
            break
    m = model().fit(X, y)
    cls = list(m.classes_)
    rows = []
    for r in reqs:
        p = m.predict_proba([r["state"]["message"]["text"]])[0]
        hits = r["state"]["triage"].get("rule_hits") or []
        if len(hits) > 1:                                  # like the model: only one of the two rule topics
            p = np.array([p[cls.index(h)] if h in cls else 0 for h in hits])
            p = p / p.sum() if p.sum() else p
            lab = hits[int(np.argmax(p))]
        else:
            lab = cls[int(np.argmax(p))]
        rows.append({"id": r["id"], "gold": r["gold"], "dm": lab, "sure": margin(p) >= line})
    sure = [x for x in rows if x["sure"]]
    rs = sum(x["dm"] == x["gold"] for x in sure)
    ok = bool(sure) and rs / len(sure) >= PASS["right_on_sure"] and len(sure) / len(rows) >= PASS["sure_share"]
    out = {"training_messages": len(train), "not_sure_line": line, "model_cases": len(rows), "sure": len(sure),
           "right_on_sure": rs, "right_all": sum(x["dm"] == x["gold"] for x in rows), "verdict": "PASS" if ok else "NOT PASSED"}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump({"summary": out, "rows": rows}, open(os.path.join(HERE, "results", "sup2_topic_2026-12-17" + ("_gen" if os.environ.get("DM_WITH_GEN") else "") + ".json"), "w"), indent=1)
    print(out)


if __name__ == "__main__":
    main()
