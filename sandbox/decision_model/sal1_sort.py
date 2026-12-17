#!/usr/bin/env python3
"""Decision model for SAL-1 enquiry sorting (CORE SUB 53): a small word classifier instead of an LLM.

Satvik, 17 Dec 2026: "jahan decision models se kaam ho jaye wahan decision models use krna, LLM nahin,
and check cost vs accuracy". A decision model may replace the LLM only if it passes on the locked exam.

- Trained only on messages that are NOT in the exam: the example packs, the 30 tuning messages and the
  45 messages the rules already decide. The exam (205 messages, locked by sha256) is scored once.
- The model is a logistic regression on word pieces. It can run inside an n8n Code node (no server, Rs 0):
  its numbers fit in a small JSON file.
- The not-sure line is chosen on the training messages only (5-fold cross-check), never on the exam.
- Pass mark (the one fixed for the examples pilot on 15 Dec 2026, for any step that skips the LLM):
  right on at least 97% of the messages it is sure about, sure on at least 80%, and 0 worst mistakes.

Run: python3 sal1_sort.py   (needs scikit-learn; calls no model, costs nothing)
"""
import hashlib
import json
import os
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline, make_union

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(os.path.dirname(HERE), "examples_pilot")
LADDER = os.path.join(os.path.dirname(HERE), "api_ladder")
sys.path.insert(0, PILOT)
from examples_check import INTENTS, usable, with_cue, worst  # noqa: E402

PASS = {"right_on_sure": 0.97, "sure_share": 0.80, "worst": 0}   # fixed 15 Dec 2026 (examples pilot)
TUNE_TARGET = 0.985


def load():
    d = os.path.join(PILOT, "data")
    lock = json.load(open(os.path.join(d, "LOCK.json")))
    assert hashlib.sha256(open(os.path.join(d, "exam.json"), "rb").read()).hexdigest() == lock["exam_sha256"], "exam not locked"
    exam = json.load(open(os.path.join(d, "exam.json")))
    dev = json.load(open(os.path.join(d, "dev.json")))
    packs = json.load(open(os.path.join(d, "packs.json")))
    cues = json.load(open(os.path.join(d, "cues.json")))["cues"]
    train = []
    for ind, labels in packs["industries"].items():
        for lab, texts in labels.items():
            train += [(t, lab) for t in texts]
    for lab, texts in packs["shared"].items():
        train += [(t, lab) for t in texts]
    train += [(r["text"], r["gold"]) for r in dev["rows"]]
    train += [(r["text"], r["gold"]) for r in exam["rows"] if r.get("rule") is not None and r["gold"] in INTENTS]
    if os.environ.get("DM_WITH_GEN"):   # upgrade: new demo messages written by a free model (gen/sal1_train.json)
        train += [(x["text"], x["label"]) for x in json.load(open(os.path.join(HERE, "gen", "sal1_train.json")))]
    test = usable(exam["rows"])
    exam_texts = {r["text"].strip().lower() for r in test}
    clash = [t for t, _ in train if t.strip().lower() in exam_texts]
    assert not clash, "a training message is also in the exam: %s" % clash[:2]
    return train, test, cues


def model():
    feats = make_union(TfidfVectorizer(analyzer="word", ngram_range=(1, 2), lowercase=True, sublinear_tf=True),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True, sublinear_tf=True))
    return make_pipeline(feats, LogisticRegression(C=20, max_iter=5000))


def margin(p):
    s = np.sort(p)
    return s[-1] - s[-2]


def pick_line(train):
    X = [t for t, _ in train]
    y = [l for _, l in train]
    pts = []
    for tr, va in StratifiedKFold(n_splits=5, shuffle=True, random_state=7).split(X, [l if y.count(l) >= 5 else "rare" for l in y]):
        m = model().fit([X[i] for i in tr], [y[i] for i in tr])
        P = m.predict_proba([X[i] for i in va])
        for i, p in zip(va, P):
            lab = m.classes_[int(np.argmax(p))]
            pts.append((margin(p), lab == y[i], worst(y[i], lab)))
    for line in sorted({0.0} | {round(p[0], 4) for p in pts}):
        ans = [p for p in pts if p[0] >= line]
        if ans and sum(p[1] for p in ans) / len(ans) >= TUNE_TARGET and not any(p[2] for p in ans):
            return float(line), len(pts), len(ans) / len(pts)
    return 1.01, len(pts), 0.0


def read_answers(path):
    if not os.path.exists(path):
        return {}
    return {json.loads(l)["id"]: json.loads(l) for l in open(path, encoding="utf-8")}


def main():
    train, test, cues = load()
    line, npts, cov = pick_line(train)
    m = model().fit([t for t, _ in train], [l for _, l in train])
    P = m.predict_proba([r["text"] for r in test])
    rows = []
    for r, p in zip(test, P):
        lab = with_cue(m.classes_[int(np.argmax(p))], cues.get(r["id"]))
        rows.append({"id": r["id"], "part": r["part"], "gold": r["gold"], "dm": lab, "sure": bool(margin(p) >= line)})
    sure = [x for x in rows if x["sure"]]
    right_s = sum(x["dm"] == x["gold"] for x in sure)
    worst_s = sum(worst(x["gold"], x["dm"]) for x in sure)
    right_all = sum(x["dm"] == x["gold"] for x in rows)
    worst_all = sum(worst(x["gold"], x["dm"]) for x in rows)
    ok = (sure and right_s / len(sure) >= PASS["right_on_sure"] and len(sure) / len(rows) >= PASS["sure_share"]
          and worst_s <= PASS["worst"])
    box = read_answers(os.path.join(PILOT, "results_box", "2026-12-15_pilot1", "pilot1.chat.jsonl"))
    g20 = read_answers(os.path.join(LADDER, "results", "2026-12-17_sal1_sort", "openai_gpt_oss_20b.jsonl"))

    def llm(src, ids):
        got = {i: with_cue(src[i]["intent"], cues.get(i)) for i in ids}
        return got

    def mix(src, subset):
        """decision model when sure, the LLM when not sure"""
        right = w = calls = 0
        for x in subset:
            if x["sure"]:
                got = x["dm"]
            else:
                got = with_cue(src[x["id"]]["intent"], cues.get(x["id"]))
                calls += 1
            right += got == x["gold"]
            w += worst(x["gold"], got)
        return right, w, calls

    def alone(src, subset):
        got = llm(src, [x["id"] for x in subset])
        return sum(got[x["id"]] == x["gold"] for x in subset), sum(worst(x["gold"], got[x["id"]]) for x in subset)

    out = {"training_messages": len(train), "not_sure_line": line, "cv_points": npts, "cv_sure_share": round(cov, 3),
           "exam": len(rows), "sure": len(sure), "right_on_sure": right_s, "worst_on_sure": worst_s,
           "right_all": right_all, "worst_all": worst_all, "verdict": "PASS" if ok else "NOT PASSED",
           "by_part_sure": {pt: [sum(1 for x in sure if x["part"] == pt), sum(1 for x in sure if x["part"] == pt and x["dm"] == x["gold"])]
                            for pt in sorted({x["part"] for x in rows})}}
    out["box_llm_alone"] = alone(box, rows)
    out["box_mix"] = mix(box, rows)
    sub = [x for x in rows if x["id"] in g20]
    out["g20_subset"] = len(sub)
    out["g20_alone_subset"] = alone(g20, sub)
    out["g20_mix_subset"] = mix(g20, sub)
    out["box_alone_subset"] = alone(box, sub)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump({"summary": out, "rows": rows}, open(os.path.join(HERE, "results", "sal1_sort_2026-12-17" + ("_gen" if os.environ.get("DM_WITH_GEN") else "") + ".json"), "w"), indent=1)
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()
