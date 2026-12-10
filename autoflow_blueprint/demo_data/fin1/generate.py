#!/usr/bin/env python3
"""
FIN-1 demo dataset: 80 invoices with planted payments, promises and disputes, for install/replay_fin1.py.

Each invoice is a fin_invoices row. Most get at most one planted event, played out by the replay after a given note:
the money arrives (in full or in part), the customer promises a date (and sometimes pays before it), disputes, or says
they have paid. Some start paid, disputed or promised, some have no email, and six are found late (added to the table
when they are already 10 days overdue). Every address ends in example.com. Seeded, so it is the same every time.
"""
import json
import os
import random
from collections import Counter
from datetime import date, timedelta

rng = random.Random(2030)
HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = ["Ravi", "Sunita", "Arjun", "Neha", "Kiran", "Pooja", "Rahul", "Anita", "Vikram", "Deepa", "Manoj", "Shreya"]
FIRMS = ["Traders", "Enterprises", "Foods", "Textiles", "Logistics", "Pharma", "Steel", "Prints", "Motors", "Agro"]
PLAN = [("quiet", 28), ("pays_after", 14), ("part_pays_after", 4), ("promise_after", 8), ("dispute_after", 6), ("paid_claim_after", 4),
        ("paid_at_start", 4), ("disputed_at_start", 2), ("promised_at_start", 2), ("found_late", 6), ("no_email", 2)]
PROMISE_WORDS = ["We will pay on {d}", "Will transfer the amount by {d}", "Payment will be done on {d}, sorry for the delay"]
DISPUTE_WORDS = ["The amount on this invoice is wrong, we agreed a lower rate", "We never received the goods for this invoice",
                 "There is a discrepancy in the quantity billed", "We dispute this invoice, please call us"]
PAID_WORDS = ["We have already paid this, UTR 4471 2290", "Payment done yesterday by NEFT", "Already paid, please check", "Paid on Monday via IMPS"]


def main():
    rows, events, kinds = [], [], []
    kinds_list = [k for k, n in PLAN for _ in range(n)]
    rng.shuffle(kinds_list)
    for i, kind in enumerate(kinds_list, 1):
        due = date(2027, 9, 13) + timedelta(days=rng.randint(0, 18))
        amount = rng.choice([4720, 11800, 23600, 59000, 8850.5, 17700, 35400, 2360, 141600, 7080.25])
        name = f"{rng.choice(FIRST)} {rng.choice(['Kumar', 'Shah', 'Rao', 'Iyer', 'Patel', 'Gupta'])}"
        firm = f"{name.split()[1]} {rng.choice(FIRMS)}"
        row = {"record_key": f"INV-DEMO-{i:03d}", "invoice_no": f"BSD/27-28/{100 + i}", "customer_key": f"C-{i:03d}",
               "customer_name": name, "customer_email": f"accounts.{i}@example.com", "customer_type": "business" if i % 3 else "person",
               "amount": str(amount), "currency": "INR", "issue_date": str(due - timedelta(days=30)), "due_date": str(due),
               "status": "open", "paid_amount": "", "last_stage": "", "last_reminder_at": "", "promise_date": "", "dispute": "",
               "pay_link": f"https://pay.example.com/i/{100 + i}" if i % 4 else "", "pdf_ref": f"https://files.example.com/inv/{100 + i}.pdf" if i % 5 else "",
               "updated_at": ""}
        ev = None
        if kind == "paid_at_start":
            row["paid_amount"] = row["amount"]
        elif kind == "disputed_at_start":
            row["dispute"] = "yes"
        elif kind == "promised_at_start":
            row["promise_date"] = str(due + timedelta(days=12))
        elif kind == "no_email":
            row["customer_email"] = ""
        elif kind == "found_late":
            row["due_date"] = str(date(2027, 9, 20) + timedelta(days=rng.randint(0, 8)))
            ev = {"kind": "appears", "days_after_due": 10}
        elif kind.endswith("_after"):
            after = rng.randint(1, 4)
            if kind == "pays_after":
                ev = {"kind": "payment", "after": after, "part": False}
            elif kind == "part_pays_after":
                ev = {"kind": "payment", "after": after, "part": True}
            elif kind == "promise_after":
                ev = {"kind": "promise", "after": after, "days": 10, "pays_before": i % 2 == 0,
                      "words": PROMISE_WORDS[i % len(PROMISE_WORDS)]}
            elif kind == "dispute_after":
                ev = {"kind": "dispute", "after": after, "words": DISPUTE_WORDS[i % len(DISPUTE_WORDS)]}
            else:
                ev = {"kind": "paid_claim", "after": after, "words": PAID_WORDS[i % len(PAID_WORDS)]}
        rows.append(row)
        events.append(ev)
        kinds.append(kind)
    data = {"start_day": "2027-09-06", "end_day": "2027-11-08", "run_time_ist": "10:50", "late_run": "2027-09-22T20:00",
            "days": [-5, 0, 3, 7, 15, 30], "call_stage": 6, "holidays": ["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"],
            "invoices": [{"kind": k, "row": r, "event": e} for k, r, e in zip(kinds, rows, events)]}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(rows)} invoices")
    print(dict(Counter(kinds)))


if __name__ == "__main__":
    main()
