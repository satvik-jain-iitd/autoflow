#!/usr/bin/env python3
"""
replay_sup5.py - plays 100 completed items, the customers' ratings and 10 public reviews through SUP-5 on YOUR n8n and
scores the result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sup5.py      (needs SUP-5 published: install.py --publish --publish-system SUP-5)

What happens: sal_bookings, ops_orders, ops_projects, sup_feedback, sup_reviews and sup_tickets are emptied (only on an
n8n on this computer); the completed items and the earlier asks are added. The ask run goes three working mornings in a
row; each asked customer then rates through the rating test webhook (some never do). The 10 reviews go to the review
test webhook.

Pass mark: every eligible customer asked once, 0 asked twice inside the gap; the review link sent to 100% of those asked;
100% of low scores open a ticket; 0 public replies posted without approval.
"""
import json
import os
from datetime import datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sup5", "scenarios.json")


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    d = json.load(open(DATA))
    R.clear(["sal_bookings", "ops_orders", "ops_projects", "sup_feedback", "sup_reviews", "sup_tickets"])
    b, o, p = [], [], []
    for x in d["items"]:
        if x["kind"] == "booking":
            b.append({"record_key": x["key"], "person_key": x["email"], "email": x["email"], "name": x["name"], "status": "booked", "outcome": "attended",
                      "outcome_at": x["completed_at"], "start": x["completed_at"], "end": x["completed_at"]})
        elif x["kind"] == "order":
            o.append({"record_key": x["key"], "customer_email": x["email"], "customer_name": x["name"], "status": "delivered", "delivered_at": x["completed_at"]})
        else:
            p.append({"record_key": x["key"], "customer_key": "CU-" + x["email"], "name": f"{x['name']}: Website build", "status": "closed", "closed_at": x["completed_at"]})
    for name, rows in (("sal_bookings", b), ("ops_orders", o), ("ops_projects", p), ("sup_feedback", d["earlier_asks"])):
        if rows:
            R.insert(name, rows)
    cust = {c["email"]: c for c in d["customers"]}
    gap = timedelta(days=d["min_days_between_asks"])
    day1 = parse(d["day1"])
    asked, errors = [], []
    for k in range(d["days"]):
        now = day1 + timedelta(days=k)
        st, ans = R.post("sup5-main01-test", {"now": iso(now)})
        r = ans.get("result") or {}
        if st != 200 or r.get("status") != "done":
            errors.append(f"ask run {now}: HTTP {st} {str(ans)[:300]}")
        for a in r.get("asked") or []:
            asked.append((a, now))
    # expected: every customer with a completed item at least a day old by the last run, and no ask in the last 60 days
    last = day1 + timedelta(days=d["days"] - 1)
    eligible = set()
    for x in d["items"]:
        c = cust[x["email"]]
        if last - parse(x["completed_at"]) >= timedelta(days=1) and c["history"] != "asked_30_days_ago":
            eligible.add(x["email"])
    asked_by = {}
    for a, now in asked:
        if a["asked"]:
            asked_by.setdefault(a["email"], []).append(now)
    twice_in_gap = [e for e, ts in asked_by.items() if len(ts) > 1 and max(ts) - min(ts) < gap]
    in_gap_history = [e for e in asked_by if cust[e]["history"] == "asked_30_days_ago"]
    link_ok = sum(1 for a, _ in asked if a["asked"] and a["review_link_in_text"])
    n_asked = sum(1 for a, _ in asked if a["asked"])
    # ratings
    low_n = low_ok = 0
    tokens = {a["email"]: a["token"] for a, _ in asked if a["asked"]}
    for e, tok in tokens.items():
        c = cust[e]
        if not c["rating"]:
            continue
        st, ans = R.post("sup5-main02-test", {"token": tok, "score": c["rating"], "comment": c["comment"], "now": iso(last + timedelta(hours=3))})
        r = ans.get("result") or {}
        if st != 200 or r.get("status") != "saved":
            errors.append(f"rating {e}: HTTP {st} {str(ans)[:200]}")
            continue
        if c["rating"] <= d["low_score_line"]:
            low_n += 1
            low_ok += bool(r.get("ticket"))
    tickets = {t["record_key"] for t in R.rows("sup_tickets")}
    # reviews
    for rv in d["reviews"]:
        st, ans = R.post("sup5-main03-test", dict(rv, now=iso(last + timedelta(hours=4))))
        if st != 200:
            errors.append(f"review {rv['review_id']}: HTTP {st} {str(ans)[:200]}")
    rows = R.rows("sup_reviews")
    posted_without = [r["review_id"] for r in rows if r["reply_status"] == "posted" and not r["approved_by"]]
    metrics = {
        "eligible customers asked once": f"{len(eligible & set(asked_by))} of {len(eligible)}",
        "eligible customers asked (%)": round(100.0 * len(eligible & set(asked_by)) / max(1, len(eligible)), 1),
        "customers asked twice inside the gap": len(twice_in_gap) + len(in_gap_history),
        "asks with the review link": round(100.0 * link_ok / max(1, n_asked), 1),
        "low scores that opened a ticket": round(100.0 * low_ok / max(1, low_n), 1),
        "public replies posted without approval": len(posted_without),
        "runs, ratings or reviews that failed": len(errors),
        "asked who were not eligible": len(set(asked_by) - eligible),
        "low scores / tickets in the table": f"{low_n} / {sum(1 for t in tickets if t.startswith('FBT-'))}",
        "review replies saved (approved, not posted in a test)": len(rows),
    }
    marks = {"eligible customers asked (%)": (">=", 100.0), "customers asked twice inside the gap": ("==", 0), "asks with the review link": (">=", 100.0),
             "low scores that opened a ticket": (">=", 100.0), "public replies posted without approval": ("==", 0),
             "runs, ratings or reviews that failed": ("==", 0), "asked who were not eligible": ("==", 0)}
    ok = R.report(f"SUP-5 replay: {len(d['items'])} completed items, {len(d['customers'])} customers", metrics, marks)
    for z in errors[:5] + twice_in_gap[:5] + in_gap_history[:5] + sorted(eligible - set(asked_by))[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
