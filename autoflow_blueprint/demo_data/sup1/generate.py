#!/usr/bin/env python3
"""
SUP-1 demo dataset: 60 status questions to an online store (and a few about a booking or a project), for
install/replay_sup1.py. Each question comes with the records it needs (ops_orders, sal_bookings, ops_projects,
ops_tasks) and its answer key: which item is meant, and whether the reply should answer, ask which one, or go to the
owner. Every address ends in example.com. Seeded.
"""
import json
import os
import random
from collections import Counter
from datetime import datetime, timedelta, timezone

rng = random.Random(2034)
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = datetime(2027, 3, 10, 11, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
PLAN = [("number_given", 20), ("not_theirs", 3), ("ambiguous", 12), ("single_open", 8), ("booking", 4), ("project", 3),
        ("no_record", 4), ("stale", 3), ("late_no_date", 3)]
ASK_NUM = ["Where is my order {n}?", "Any update on order #{n}?", "Hi, can you tell me the status of {n} please", "My order {n} - when will it come?"]
ASK_ANY = ["Where is my order?", "Hi, any update on my delivery?", "When will my parcel arrive?", "Can you check my order status?"]


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def order(no, email, status, late=None):
    placed = NOW - timedelta(days=rng.randint(2, 8))
    o = {"record_key": no, "customer_email": email, "customer_name": "", "status": status, "placed_at": iso(placed),
         "shipped_at": iso(placed + timedelta(days=1)) if status in ("shipped", "out_for_delivery", "delivered") else "",
         "expected_at": (NOW + timedelta(days=rng.randint(1, 4))).date().isoformat(), "new_expected_at": "",
         "delivered_at": iso(NOW - timedelta(days=1)) if status == "delivered" else "", "courier": rng.choice(["Delhivery", "Blue Dart", "Ekart"]) if status in ("shipped", "out_for_delivery") else "",
         "tracking_link": f"https://track.example.com/{no}" if status in ("shipped", "out_for_delivery", "delivered") else "",
         "delay_reason": "", "items": "1 item", "total": "999", "updated_at": iso(NOW - timedelta(hours=rng.randint(2, 30)))}
    if late == "with_date":
        o.update({"expected_at": (NOW - timedelta(days=2)).date().isoformat(), "new_expected_at": (NOW + timedelta(days=2)).date().isoformat(), "delay_reason": "a courier strike in Pune"})
    if late == "no_date":
        o.update({"expected_at": (NOW - timedelta(days=2)).date().isoformat()})
    return o


def main():
    kinds = [k for k, n in PLAN for _ in range(n)]
    rng.shuffle(kinds)
    orders, bookings, projects, tasks, qs = [], [], [], [], []
    n = 1000
    for i, kind in enumerate(kinds, 1):
        email = f"buyer{i:03d}@example.com"
        q = {"id": f"Q{i:03d}", "kind": kind, "email": email, "name": rng.choice(["Asha", "Rohan", "Meher", "Arjun", "Sara", "Vivek"])}
        def new(status, late=None):
            nonlocal n
            n += rng.randint(1, 40)
            o = order(f"K{n}", email, status, late)
            orders.append(o)
            return o
        if kind == "number_given":
            st = rng.choice(["placed", "packed", "shipped", "shipped", "out_for_delivery", "delivered"])
            o = new(st, "with_date" if i % 7 == 0 and st != "delivered" else None)
            new("delivered")
            q.update(text=rng.choice(ASK_NUM).format(n=o["record_key"]), want_item=o["record_key"], want="answer")
        elif kind == "not_theirs":
            other = order(f"K{n + 500}", "someone.else@example.com", "shipped")
            orders.append(other)
            new("shipped")
            q.update(text=rng.choice(ASK_NUM).format(n=other["record_key"]), want_item="", want="owner")
        elif kind == "ambiguous":
            a, b = new("shipped"), new(rng.choice(["packed", "placed"]))
            q.update(text=rng.choice(ASK_ANY), want_item="", want="ask", options=[a["record_key"], b["record_key"]])
        elif kind == "single_open":
            o = new(rng.choice(["packed", "shipped", "out_for_delivery"]))
            new("delivered")
            q.update(text=rng.choice(ASK_ANY), want_item=o["record_key"], want="answer")
        elif kind == "booking":
            start = NOW + timedelta(days=rng.randint(1, 5), hours=rng.choice([0, 2, 4]))
            bookings.append({"record_key": f"BK-{i:03d}", "person_key": f"P-{i:03d}", "email": email, "name": q["name"], "service": "Home decor consultation",
                             "start": iso(start), "end": iso(start + timedelta(minutes=45)), "status": "booked", "booked_at": iso(NOW - timedelta(days=3))})
            q.update(text="When is my consultation booked for?", want_item=f"BK-{i:03d}", want="answer")
        elif kind == "project":
            pk = f"PR-CU-{email}"
            projects.append({"record_key": pk, "onboarding_key": "", "customer_key": f"CU-{email}", "name": f"{q['name']}: Website build", "service": "Website build", "owner": "Riya Sen", "status": "open", "created_at": iso(NOW - timedelta(days=10))})
            for j, (t, d) in enumerate([("Site map", 2), ("Design draft", 9)], 1):
                tasks.append({"record_key": f"{pk}-T{j}", "project_key": pk, "title": t, "role": "Designer", "owner": "Kabir Das", "due_date": (NOW + timedelta(days=d)).date().isoformat(), "status": "todo", "order": str(j)})
            q.update(text="How is my website project going?", want_item=pk, want="answer")
        elif kind == "no_record":
            q.update(text=rng.choice(ASK_ANY), want_item="", want="owner")
        elif kind == "stale":
            o = new("shipped")
            o["updated_at"] = iso(NOW - timedelta(days=5))
            q.update(text=rng.choice(ASK_NUM).format(n=o["record_key"]), want_item=o["record_key"], want="owner")
        elif kind == "late_no_date":
            o = new("shipped", "no_date")
            q.update(text=rng.choice(ASK_NUM).format(n=o["record_key"]), want_item=o["record_key"], want="owner")
        qs.append(q)
    data = {"now": iso(NOW), "orders": orders, "bookings": bookings, "projects": projects, "tasks": tasks, "questions": qs,
            "order_words": {"placed": "has been received and is being prepared", "packed": "is packed and will leave our warehouse soon",
                            "shipped": "is on its way", "out_for_delivery": "is out for delivery today", "delivered": "was delivered"}}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(qs)} questions, {len(orders)} orders")
    print(dict(Counter(kinds)))


if __name__ == "__main__":
    main()
