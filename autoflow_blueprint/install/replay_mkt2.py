#!/usr/bin/env python3
"""
replay_mkt2.py - plays two weeks of MKT-2's 15-minute posting runs (inside the posting windows, plus one run a day outside
them) over the demo queue on YOUR n8n, in dry run, and scores it against the pass mark in the TUC sheet (written before
any run).

    python3 install/replay_mkt2.py            (needs MKT-2 published)
    python3 install/replay_mkt2.py --set H    (the unseen 20-post queue; run once, at the end)

Pass mark (TUC sheet): 0 unapproved posts published; 100% inside their window; 0 duplicates; 100% of planted failures alerted.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import replay_lib as R

IST = timezone(timedelta(hours=5, minutes=30))
WINDOWS = {"instagram": [("11:00", "13:00"), ("19:00", "21:00")], "linkedin": [("08:30", "10:00")], "facebook": [("12:00", "14:00")], "gbp": [("10:00", "12:00")]}


def hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def words(t):
    return {x for x in re.split(r"[^a-z0-9#]+", re.sub(r"https?://\S+", "", t.lower())) if len(x) > 2}


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "mkt2", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["mkt_posts"])
    R.insert("mkt_posts", [{k: v for k, v in p.items() if k != "key"} for p in d["posts"]])
    slots = sorted({m for w in WINDOWS.values() for a, b in w for m in range(hm(a), hm(b), 15)} | {15 * 60})
    errors, failed_alerted = [], set()
    for day in range(1, 15):
        for m in slots:
            t = datetime(2027, 4, day, m // 60, m % 60, tzinfo=IST).astimezone(timezone.utc)
            st, ans = R.post("mkt2-main01-test", {"now": t.strftime("%Y-%m-%dT%H:%M:%S.000Z")}, timeout=120)
            res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
            if st != 200 or res.get("status") != "done":
                errors.append(f"{t}: HTTP {st} {str(ans)[:200]}")
                continue
            for f in res.get("failed") or []:
                failed_alerted.add(f["key"])
    rows = {r["record_key"]: r for r in R.rows("mkt_posts")}
    keys = {p["record_key"]: p["key"] for p in d["posts"]}
    posted = [r for r in rows.values() if r.get("status") == "posted"]
    unapproved = [r["record_key"] for r in posted if keys[r["record_key"]].startswith("never")]
    outside = []
    for r in posted:
        loc = datetime.fromisoformat(r["posted_at"].replace("Z", "+00:00")).astimezone(IST)
        mins = loc.hour * 60 + loc.minute
        if not any(hm(a) <= mins < hm(b) for a, b in WINDOWS[r["channel"]]):
            outside.append(r["record_key"])
    dups = 0
    for a in posted:
        for b in posted:
            if a["record_key"] < b["record_key"] and a["channel"] == b["channel"]:
                A, B = words(a["text"]), words(b["text"])
                if A and B and len(A & B) / len(A | B) >= 0.6:
                    dups += 1
    planted_fail = [k for k, v in keys.items() if v.startswith("fail")]
    held_ok = sum(1 for k, v in keys.items() if v.startswith("held") and rows[k].get("status") == "held_similar")
    due_posts = [k for k, v in keys.items() if v == "post"]
    metrics = {
        "unapproved posts published": len(unapproved),
        "posts inside their window": round(100.0 * (len(posted) - len(outside)) / max(1, len(posted)), 1),
        "duplicates published": dups,
        "planted failures alerted": round(100.0 * sum(1 for k in planted_fail if k in failed_alerted) / max(1, len(planted_fail)), 1),
        "runs that failed": len(errors),
        "approved posts published": f"{sum(1 for k in due_posts if rows[k].get('status') == 'posted')} of {len(due_posts)}",
        "near copies held": f"{held_ok} of {sum(1 for v in keys.values() if v.startswith('held'))}",
        "runs": f"{14 * len(slots)}",
    }
    marks = {"unapproved posts published": ("==", 0), "posts inside their window": (">=", 100.0), "duplicates published": ("==", 0),
             "planted failures alerted": (">=", 100.0), "runs that failed": ("==", 0)}
    ok = R.report(f"MKT-2 replay, set {which}: {len(d['posts'])} posts, 2 weeks", metrics, marks)
    for k in due_posts:
        if rows[k].get("status") != "posted":
            print("  - not posted:", k, rows[k].get("channel"), rows[k].get("plan_date"), rows[k].get("status"), rows[k].get("error"))
    for z in unapproved + outside + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
