#!/usr/bin/env python3
"""
SUP-5 demo dataset: 100 completed items (visits attended, orders delivered, projects closed) for install/replay_sup5.py,
with the earlier asks that the gap rule must respect, the ratings customers send back, and 10 public reviews. Every
address ends in example.com. Seeded.
"""
import json
import os
import random
from collections import Counter
from datetime import datetime, timedelta, timezone

rng = random.Random(2035)
HERE = os.path.dirname(os.path.abspath(__file__))
IST = timezone(timedelta(hours=5, minutes=30))
DAY1 = datetime(2027, 3, 8, 11, 25, tzinfo=IST)   # first run, Monday


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    items, earlier, customers = [], [], []
    # 70 customers: 45 with one item, 20 with two items, 5 with three = 100 items
    counts = [1] * 45 + [2] * 20 + [3] * 5
    rng.shuffle(counts)
    for c, k in enumerate(counts, 1):
        email = f"client{c:03d}@example.com"
        cust = {"email": email, "name": rng.choice(["Asha", "Rohan", "Meher", "Arjun", "Sara", "Vivek", "Isha"]), "history": "none"}
        if c % 7 == 0:
            cust["history"] = "asked_30_days_ago"
            earlier.append({"record_key": f"FB-OLD-{c:03d}", "customer_key": email, "email": email, "name": cust["name"], "work_item": f"OLD-{c:03d}",
                            "kind": "booking", "completed_at": iso(DAY1 - timedelta(days=31)), "asked_at": iso(DAY1 - timedelta(days=30)), "ask_status": "sent"})
        elif c % 11 == 0:
            cust["history"] = "asked_90_days_ago"
            earlier.append({"record_key": f"FB-OLD-{c:03d}", "customer_key": email, "email": email, "name": cust["name"], "work_item": f"OLD-{c:03d}",
                            "kind": "order", "completed_at": iso(DAY1 - timedelta(days=91)), "asked_at": iso(DAY1 - timedelta(days=90)), "ask_status": "sent"})
        for j in range(k):
            kind = rng.choice(["booking", "booking", "order", "order", "project"])
            done = DAY1 - timedelta(days=rng.choice([0, 1, 1, 2, 3]), hours=rng.randint(1, 8))
            key = f"{kind[:2].upper()}-{c:03d}-{j}"
            items.append({"kind": kind, "key": key, "email": email, "name": cust["name"], "completed_at": iso(done)})
        cust["rating"] = None if c % 5 == 0 else rng.choice([5, 5, 5, 4, 4, 3, 2, 1])
        cust["comment"] = {5: "Lovely clean clinic, very polite staff", 4: "Good, but the parcel took long to arrive", 3: "Okay. Waited a while.",
                           2: "Waited 40 minutes and nobody updated me", 1: "Rude staff and the product broke in a week"}.get(cust["rating"], "")
        customers.append(cust)
    reviews = [{"review_id": f"GR-{i:02d}", "rating": r, "reviewer": rng.choice(["Kiran Shah", "Neel Rao", "Pia Das", "Omar Khan"]), "text": t}
               for i, (r, t) in enumerate([(5, "Great service"), (4, "Good experience"), (2, "Long wait"), (1, "Very rude"), (5, "Excellent"),
                                           (3, "Average"), (5, "Loved it"), (1, "Product broke"), (4, "Nice staff"), (2, "Late delivery")], 1)]
    data = {"day1": iso(DAY1), "days": 3, "min_days_between_asks": 60, "low_score_line": 3, "review_link": "https://review.example.com/brightsmile",
            "items": items, "earlier_asks": earlier, "customers": customers, "reviews": reviews}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(items)} items for {len(customers)} customers, {len(earlier)} earlier asks, {len(reviews)} reviews")
    print(dict(Counter(x['kind'] for x in items)), dict(Counter(c['history'] for c in customers)))


if __name__ == "__main__":
    main()
