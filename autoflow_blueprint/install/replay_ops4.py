#!/usr/bin/env python3
"""
replay_ops4.py - plans 3 demo days of 40 jobs each through OPS-4 on YOUR n8n and checks the saved plan here, in Python,
against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_ops4.py            (needs OPS-4 published)
    python3 install/replay_ops4.py --set H    (the unseen 4th day; run once, at the end)

What happens: ops_jobs and ops_staff are emptied (only on an n8n on this computer); the 8 technicians and each day's jobs
are added; the evening plan runs; the dispatcher's approval is automatic in test mode.

Pass mark (TUC sheet): 0 skill mismatches, 0 overlaps, 0 jobs given to someone on leave; at least 90% of jobs inside
their window; every unassigned job listed with a reason.
"""
import json
import os
import sys

import replay_lib as R

T = {"same_pin": 10, "same_area": 20, "same_city": 35, "other": 60}


def hm(s):
    h, m = str(s).strip()[-5:].split(":")
    return int(h) * 60 + int(m)


def travel(a, b):
    return T["same_pin"] if a == b else T["same_area"] if a[:4] == b[:4] else T["same_city"] if a[:3] == b[:3] else T["other"]


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "ops4", "holdout.json" if which == "H" else "scenarios.json")))
    staff = {s["record_key"]: s for s in d["staff"]}
    tot = {"skill": 0, "overlap": 0, "leave": 0, "inside": 0, "placed": 0, "unlisted": 0, "errors": 0, "travel_short": 0, "planted_ok": 0, "planted": 0, "jobs": 0}
    notes = []
    for date, jobs in d["days"].items():
        R.clear(["ops_jobs", "ops_staff"])
        R.insert("ops_staff", d["staff"])
        R.insert("ops_jobs", [{k: v for k, v in j.items() if k != "planted"} for j in jobs])
        prev = date[:8] + f"{int(date[8:]) - 1:02d}"
        st, ans = R.post("ops4-main01-test", {"date": date, "now": f"{prev}T12:40:00.000Z"}, timeout=600)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "planned":
            tot["errors"] += 1
            notes.append(f"{date}: HTTP {st} {str(ans)[:300]}")
            continue
        rows = {r["record_key"]: r for r in R.rows("ops_jobs")}
        listed = {u["job"]: u["reason"] for u in res.get("unassigned") or []}
        per = {}
        for j in jobs:
            tot["jobs"] += 1
            r = rows[j["record_key"]]
            if r.get("status") == "scheduled":
                tot["placed"] += 1
                s = staff[r["assigned_to"]]
                if j["skill"] not in s["skills"].split(","):
                    tot["skill"] += 1
                if date in s["leave"].split(","):
                    tot["leave"] += 1
                a, b = hm(r["start_at"]), hm(r["end_at"])
                tot["inside"] += int(a >= hm(j["window_start"]) and b <= hm(j["window_end"]))
                per.setdefault(r["assigned_to"], []).append((a, b, j["pin"], j["record_key"]))
                if j.get("planted"):
                    notes.append(f"{date} {j['record_key']} planted '{j['planted']}' but placed")
            else:
                if not (r.get("status") == "not_placed" and r.get("reason") and j["record_key"] in listed):
                    tot["unlisted"] += 1
                if j.get("planted"):
                    tot["planted"] += 1
                    tot["planted_ok"] += int(j["planted"].split()[0] in (r.get("reason") or "") or j["planted"] in (r.get("reason") or ""))
        for k, xs in per.items():
            xs.sort()
            for (a1, b1, p1, k1), (a2, b2, p2, k2) in zip(xs, xs[1:]):
                if a2 < b1:
                    tot["overlap"] += 1
                if a2 < b1 + travel(p1, p2) + 10:
                    tot["travel_short"] += 1
    metrics = {
        "skill mismatches": tot["skill"], "overlaps": tot["overlap"], "jobs given to someone on leave": tot["leave"],
        "placed jobs inside their window": round(100.0 * tot["inside"] / max(1, tot["placed"]), 1),
        "unassigned jobs not listed with a reason": tot["unlisted"], "runs that failed": tot["errors"],
        "jobs placed / all jobs": f"{tot['placed']} / {tot['jobs']}",
        "planted jobs not placed for the right reason": f"{tot['planted_ok']} of {tot['planted']}",
        "back-to-back jobs without travel and buffer time": tot["travel_short"],
    }
    marks = {"skill mismatches": ("==", 0), "overlaps": ("==", 0), "jobs given to someone on leave": ("==", 0),
             "placed jobs inside their window": (">=", 90.0), "unassigned jobs not listed with a reason": ("==", 0), "runs that failed": ("==", 0)}
    ok = R.report(f"OPS-4 replay, set {which}: {len(d['days'])} day(s)", metrics, marks)
    for z in notes[:10]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
