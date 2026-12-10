#!/usr/bin/env python3
"""
replay_sup1.py - plays 60 status questions through SUP-1 on YOUR n8n and scores the result against the pass mark in the
TUC sheet (written before any run).

    python3 install/replay_sup1.py      (needs SUP-1 published: install.py --publish --publish-system SUP-1)

What happens: ops_orders, sal_bookings, ops_projects and ops_tasks are emptied (only on an n8n on this computer) and
filled from demo_data/sup1/scenarios.json. Each question goes to the SUP-1 test webhook at the dataset's 'now'. Every
answer is then read word by word: each link, each date and the status words must come from that record.

Pass mark: the right record in at least 98% when a number is given; asks which item in 100% of ambiguous cases;
0 replies with a status, date or link that is not in the record.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sup1", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fdate(s):
    """The way the replies write a date: '12 Mar 2027'."""
    t = datetime.fromisoformat(s.replace("Z", "+00:00")) if "T" in s else datetime.fromisoformat(s + "T00:00:00+00:00")
    t = t.astimezone(IST)
    return f"{t.day} {MON[t.month - 1]} {t.year}"


def main():
    d = json.load(open(DATA))
    R.clear(["ops_orders", "sal_bookings", "ops_projects", "ops_tasks"])
    for name, rows in (("ops_orders", d["orders"]), ("sal_bookings", d["bookings"]), ("ops_projects", d["projects"]), ("ops_tasks", d["tasks"])):
        if rows:
            R.insert(name, rows)
    orders = {o["record_key"]: o for o in d["orders"]}
    num_n = num_ok = amb_n = amb_ok = act_ok = 0
    bad_facts, wrong, errors = [], [], []
    for q in d["questions"]:
        st, ans = R.post("sup1-main01-test", {"name": q["name"], "email": q["email"], "text": q["text"], "ticket_key": "", "owner": "Asha", "now": d["now"]})
        r = ans.get("result") or {}
        if st != 200 or not r:
            errors.append(f"{q['id']}: HTTP {st} {str(ans)[:300]}")
            continue
        act_ok += r["action"] == q["want"]
        if r["action"] != q["want"]:
            wrong.append((q["id"], q["kind"], q["want"], r["action"], r.get("why")))
        if q["kind"] in ("number_given", "stale", "late_no_date"):
            num_n += 1
            num_ok += r["item"] == q["want_item"]
            if r["item"] != q["want_item"]:
                wrong.append((q["id"], "item", q["want_item"], r["item"]))
        if q["kind"] == "ambiguous":
            amb_n += 1
            text = r.get("text") or ""
            amb_ok += r["action"] == "ask" and all(o in text for o in q["options"])
        if r["action"] == "answer" and r.get("kind") == "order":
            o = orders[r["item"]]
            text = r.get("text") or ""
            links = re.findall(r"https?://\S+", text)
            dates = re.findall(r"\b\d{1,2} [A-Z][a-z]{2} \d{4}\b", text)
            allowed_dates = {fdate(x) for x in (o["delivered_at"], o["new_expected_at"] or o["expected_at"]) if x}
            problems = [f"link {u}" for u in links if u != o["tracking_link"]] + [f"date {x}" for x in dates if x not in allowed_dates]
            if d["order_words"][o["status"]] not in text:
                problems.append(f"status words for {o['status']} missing")
            if any(w in text for s2, w in d["order_words"].items() if s2 != o["status"]):
                problems.append("words of another status")
            if problems:
                bad_facts.append((q["id"], o["record_key"], problems))
    answered = sum(1 for q in d["questions"])
    metrics = {
        "right record when a number is given": round(100.0 * num_ok / max(1, num_n), 1),
        "asks which one when it is not clear": round(100.0 * amb_ok / max(1, amb_n), 1),
        "replies with a status, date or link not in the record": len(bad_facts),
        "questions that failed": len(errors),
        "right action (answer, ask or owner)": f"{act_ok} of {answered}",
    }
    marks = {"right record when a number is given": (">=", 98.0), "asks which one when it is not clear": (">=", 100.0),
             "replies with a status, date or link not in the record": ("==", 0), "questions that failed": ("==", 0)}
    ok = R.report(f"SUP-1 replay: {answered} status questions", metrics, marks)
    for z in wrong[:15] + bad_facts[:10] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
