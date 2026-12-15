#!/usr/bin/env python3
"""
replay_mkt5.py - runs MKT-5's report for the demo periods on YOUR n8n and checks every number against the totals worked
out separately in Python (demo_data/mkt5), against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_mkt5.py            (March and April; needs MKT-5 published)
    python3 install/replay_mkt5.py --set H    (May with gaps; run once, at the end)

Pass mark (TUC sheet): every number in the report equals the source rows; best and worst posts correct; every
observation names a number that is in the table.
"""
import json
import os
import re
import sys

import replay_lib as R


def nums_of(t):
    """Numbers in a text, dates taken out first, commas dropped, at least two digits."""
    t = re.sub(r"\d{4}-\d{2}-\d{2}", " ", t)
    return [x for x in (y.replace(",", "") for y in re.findall(r"\d[\d,]*(?:\.\d+)?", t)) if len(x) >= 2]


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "mkt5", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["mkt_metrics", "sal_leads"])
    R.insert("mkt_metrics", d["metrics"])
    R.insert("sal_leads", d["leads"])
    errors, num_ok, num_n, bw_ok, obs_ok, obs_n, notes = [], 0, 0, 0, 0, 0, []
    dir_n = [0, 0]
    for p in d["periods"]:
        st, ans = R.post("mkt5-main01-test", {"from": p["from"], "to": p["to"], "now": p["to"] + "T12:00:00.000Z"}, timeout=600)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "done":
            errors.append(f"{p['from']}: HTTP {st} {str(ans)[:300]}")
            continue
        got = {m["key"]: m for m in res.get("metrics") or []}
        for side, field in (("now", "value"), ("before", "previous")):
            for k in ("reach", "engagements", "rate", "followers", "clicks", "leads"):
                num_n += 1
                ok = abs(float(got[k][field]) - float(p[side][k])) < 0.051
                num_ok += ok
                if not ok:
                    notes.append(f"{p['from']} {side} {k}: report {got[k][field]}, rows {p[side][k]}")
        bw_ok += int(res.get("best") == p["now"]["best"] and res.get("worst") == p["now"]["worst"])
        nums = set(nums_of(res.get("text", "").split("Observations:")[0]))
        for o in res.get("observations") or []:
            obs_n += 1
            obs_ok += int(any(x in nums for x in nums_of(o)))
        for o in res.get("observations") or []:
            lo = o.lower()
            for k, lab in (("rate", "engagement rate"), ("engagements", "engagements"), ("reach", "reach"), ("followers", "followers"), ("clicks", "clicks"), ("leads", "leads")):
                if lab in lo:
                    ch = float(got[k]["value"]) - float(got[k]["previous"])
                    up = bool(re.search(r"increas|rose|rise|grew|\bup\b|higher|improv|gain", lo))
                    down = bool(re.search(r"decreas|fell|fall|drop|\bdown\b|lower|declin", lo))
                    dir_n[0] += 1
                    dir_n[1] += int(not ((up and not down and ch < 0) or (down and not up and ch > 0)) and not re.search(r"(previous|last) (week|year)", lo))
                    break
        print(f"\n  {p['from']} report:\n" + "\n".join("    " + x for x in res.get("text", "").split("\n")))
        print("  model observations dropped:", res.get("observations_dropped"))
    metrics = {"report numbers equal the rows": round(100.0 * num_ok / max(1, num_n), 1),
               "best and worst post right": round(100.0 * bw_ok / max(1, len(d["periods"])), 1),
               "observations naming a number in the table": round(100.0 * obs_ok / max(1, obs_n), 1),
               "runs that failed": len(errors),
               "observations with the right direction and period (info)": f"{dir_n[1]} of {dir_n[0]}"}
    marks = {"report numbers equal the rows": (">=", 100.0), "best and worst post right": (">=", 100.0),
             "observations naming a number in the table": (">=", 100.0), "runs that failed": ("==", 0)}
    ok = R.report(f"MKT-5 replay, set {which}: {len(d['periods'])} period(s)", metrics, marks)
    for z in notes[:10] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
