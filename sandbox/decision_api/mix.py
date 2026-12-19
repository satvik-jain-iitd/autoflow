#!/usr/bin/env python3
"""mix.py - the decision model answers when it is sure; below the threshold the text model's answer is used instead.

  python3 mix.py <dm_answers.jsonl> <threshold> <out.jsonl> <llm_answers.jsonl> [<more llm_answers.jsonl> ...]

Writes one answers file in the shape `steps.js score` reads, and prints how many went to each model.
A message below the threshold with no text-model answer is an error (the mix is not scored until every one is there).
"""
import json, sys


def main():
    dm_path, thr, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    llm = {}
    for p in sys.argv[4:]:
        for l in open(p):
            if l.strip():
                r = json.loads(l)
                llm[r["id"]] = r
    rows, to_llm, missing = [], [], []
    for l in open(dm_path):
        if not l.strip():
            continue
        r = json.loads(l)
        conf = (r["dm"].get("intent") or {}).get("confidence")
        if conf is None or conf < thr:
            if r["id"] not in llm:
                missing.append(r["id"])
                continue
            rows.append({"id": r["id"], "gold": r.get("gold"), "by": "text model", "dm_confidence": conf, "resp": llm[r["id"]]["resp"]})
            to_llm.append(r["id"])
        else:
            rows.append({"id": r["id"], "gold": r.get("gold"), "by": "decision model", "dm_confidence": conf, "resp": r["resp"]})
    if missing:
        sys.exit("no text-model answer for: " + ", ".join(missing))
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(json.dumps({"answers": len(rows), "decision_model": len(rows) - len(to_llm), "text_model": len(to_llm), "threshold": thr}))


if __name__ == "__main__":
    main()
