#!/usr/bin/env python3
"""
replay_ops5.py - sends 40 demo applications through OPS-5 on YOUR n8n, asks for each role's ranked list, and scores it
against the pass mark in the TUC sheet (written before any run). Then the manager decides one role (every applicant
hears back) and the retention check runs.

    python3 install/replay_ops5.py            (needs OPS-5 published and the local model running)
    python3 install/replay_ops5.py --set H    (the 12 unseen CVs; run once, at the end)

Pass mark (TUC sheet): must-have checks right in 100%; at least 4 of the expert's top 5 in the shortlist; 100% of scored
points carry a quote found in the CV.
"""
import json
import os
import re
import sys

import replay_lib as R

MAP = {"location": "location", "notice": "notice", "years": "years", "cert": None}


def norm(x):
    return re.sub(r"[^a-z0-9%]+", " ", str(x or "").lower()).strip()


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "ops5", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["ops_candidates"])
    errors, got = [], {}
    for i, c in enumerate(d["cvs"]):
        st, ans = R.post("ops5-main01-test", {"name": c["name"], "email": c["email"], "phone": "", "role": c["role"], "consent": "yes", "cv_text": c["cv_text"],
                                              "now": f"2027-03-15T{5 + i // 10:02d}:{i % 60:02d}:00.000Z"}, timeout=400)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") not in ("ranked", "to_check", "not_a_fit"):
            errors.append(f"{c['id']}: HTTP {st} {str(ans)[:300]}")
        got[c["id"]] = res
    must_ok = must_n = 0
    bad_must, quotes_n, quotes_ok, identity = [], 0, 0, 0
    for c in d["cvs"]:
        r = got.get(c["id"], {})
        ms = {m["key"]: m["status"] for m in r.get("must") or []}
        keys = list(ms)
        for k, want in c["key"]["must"].items():
            mk = keys[3] if k == "cert" and len(keys) > 3 else k
            must_n += 1
            if ms.get(mk) == want:
                must_ok += 1
            else:
                bad_must.append((c["id"], k, ms.get(mk), want))
        for p in r.get("evidence") or []:
            quotes_n += 1
            quotes_ok += int(len(norm(p["quote"])) >= 12 and norm(p["quote"]) in norm(c["cv_text"]))
        if any(w in json.dumps(r.get("evidence") or []) for w in ("Gender", "Date of Birth", "University", "College")):
            identity += 1
    hits, lists = 0, {}
    for role, top5 in d["expert_top5"].items():
        st, ans = R.post("ops5-main02-test", {"role": role, "now": "2027-03-16T05:00:00.000Z"}, timeout=300)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        short = res.get("shortlist") or []
        ids = {got[c["id"]].get("candidate"): c["id"] for c in d["cvs"] if got.get(c["id"])}
        picked = [ids.get(k) for k in short]
        lists[role] = picked
        # 4 of the expert's top 5; when fewer than 5 candidates meet every must-have, all of them.
        hits += int(len(set(picked) & set(top5)) >= min(4, len(top5)))
    # The manager picks the first three of one role: everyone in that role hears back (invite or regret), each approved.
    role = list(d["expert_top5"])[0]
    st, ans = R.post("ops5-main03-test", {"role": role, "shortlist": [got[c].get("candidate") for c in lists[role][:3] if c], "now": "2027-03-17T05:00:00.000Z"}, timeout=600)
    dec = (ans.get("result") or {}) if isinstance(ans, dict) else {}
    n_role = sum(1 for c in d["cvs"] if c["role"] == role)
    st2, ans2 = R.post("ops5-main04-test", {"now": "2027-12-31T05:00:00.000Z"}, timeout=300)
    ret = (ans2.get("result") or {}) if isinstance(ans2, dict) else {}
    left = [r for r in R.rows("ops_candidates") if r.get("status") == "erased" and (r.get("email") or r.get("cv_text"))]
    metrics = {
        "must-have checks right": round(100.0 * must_ok / max(1, must_n), 1),
        "roles with 4+ of the expert's top 5 listed": f"{hits} of {len(d['expert_top5'])}",
        "roles with 4+ of the expert's top 5 (count)": hits,
        "scored points with a quote found in the CV": round(100.0 * quotes_ok / max(1, quotes_n), 1),
        "applications that failed": len(errors),
        "evidence using identity lines": identity,
        "points found / model quotes dropped": f"{quotes_n} / {sum(int(got[c['id']].get('model_dropped') or 0) for c in d['cvs'] if got.get(c['id']))}",
        "every applicant of one role heard back": f"{len(dec.get('invited') or []) + (dec.get('regrets') or 0)} of {n_role}",
        "retention: erased after a yes, nothing left": f"{ret.get('count')} erased, {len(left)} with data left",
    }
    marks = {"must-have checks right": (">=", 100.0), "roles with 4+ of the expert's top 5 (count)": ("==", len(d["expert_top5"])),
             "scored points with a quote found in the CV": (">=", 100.0), "applications that failed": ("==", 0)}
    ok = R.report(f"OPS-5 replay, set {which}: {len(d['cvs'])} CVs", metrics, marks)
    for role in lists:
        print(f"  {role}: listed {lists[role]} | expert {d['expert_top5'][role]}")
    for z in bad_must[:10] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
