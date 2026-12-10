#!/usr/bin/env python3
"""
OPS-2 demo dataset: 25 new customers of a marketing agency, for install/replay_ops2.py.

Each customer has a plan: the day the owner starts the onboarding, the intake forms they send (which answers and files,
on which day) and the owner's ticks (contract signed, advance paid). Planted cases: everything in one form, two forms,
the owner ticks first, a customer who never finishes, only an optional item missing, an owner who never ticks the
advance, a customer started twice, an unknown service. Every address ends in example.com. Seeded.
"""
import json
import os
import random
from collections import Counter

rng = random.Random(2032)
HERE = os.path.dirname(os.path.abspath(__file__))
REQ = {"Website build": ["business_description", "domain_name", "pages_wanted", "logo"],
       "Paid ads": ["monthly_budget", "target_locations", "ad_account_access", "logo"],
       "Social media management": ["brand_voice", "posting_days", "logo"]}
OPT = {"Website build": ["photos"], "Paid ads": [], "Social media management": ["sample_posts"]}
FILES = {"logo", "photos", "sample_posts"}
VALUES = {"business_description": "We make handmade soaps and sell them online.", "domain_name": "soapworks.example.com",
          "pages_wanted": "Home, Shop, About, Contact", "monthly_budget": "40,000 a month", "target_locations": "Pune and Mumbai",
          "ad_account_access": "act_1029384756", "brand_voice": "Friendly and simple", "posting_days": "Monday, Wednesday, Friday"}
NAMES = ["Kavya Shah", "Rohan Iyer", "Meher Kapoor", "Arjun Nair", "Sara Thomas", "Vivek Rao", "Isha Gill", "Nikhil Das", "Tanya Bose",
         "Kabir Mehta", "Diya Patel", "Aman Verma", "Leela Menon", "Omar Khan", "Pia Reddy", "Raj Malhotra", "Sneha Joshi", "Yusuf Ali",
         "Neel Sinha", "Ritu Arora", "Kiran Pillai", "Anya Ghosh", "Dev Chawla", "Mira Saxena", "Zara Bajaj"]
KINDS = [("one_form", 7), ("two_forms", 6), ("owner_first", 3), ("never_completes", 3), ("optional_missing", 2),
         ("advance_never_ticked", 2), ("started_twice", 1), ("unknown_service", 1)]


def form(service, items):
    fields = {k: VALUES[k] for k in items if k not in FILES}
    files = [{"item": k, "name": f"{k}.{'png' if k == 'logo' else 'zip'}"} for k in items if k in FILES]
    return {"fields": fields, "files": files}


def main():
    kinds = [k for k, n in KINDS for _ in range(n)]
    rng.shuffle(kinds)
    customers = []
    for i, (name, kind) in enumerate(zip(NAMES, kinds), 1):
        service = "Logo design" if kind == "unknown_service" else rng.choice(list(REQ))
        c = {"key": f"CU-demo{i:03d}@example.com", "name": name, "email": f"demo{i:03d}@example.com", "service": service, "kind": kind,
             "start_day": rng.choice([1, 1, 2]), "forms": [], "ticks": []}
        req, opt = REQ.get(service, []), OPT.get(service, [])
        both = [{"day": c["start_day"] + 3, "check": "Contract signed"}, {"day": c["start_day"] + 5, "check": "Advance paid"}]
        if kind == "one_form":
            c["forms"] = [{"day": c["start_day"] + 1, **form(service, req + opt)}]
            c["ticks"] = both
        elif kind == "two_forms":
            half = len(req) // 2
            c["forms"] = [{"day": c["start_day"] + 1, **form(service, req[:half])}, {"day": c["start_day"] + 6, **form(service, req[half:])}]
            c["ticks"] = both
        elif kind == "owner_first":
            c["ticks"] = [{"day": c["start_day"] + 1, "check": "Contract signed"}, {"day": c["start_day"] + 1, "check": "Advance paid"}]
            c["forms"] = [{"day": c["start_day"] + 2, **form(service, req[:-1])}, {"day": c["start_day"] + 8, **form(service, req[-1:])}]
        elif kind == "never_completes":
            c["forms"] = [{"day": c["start_day"] + 2, **form(service, req[:1])}]
            c["ticks"] = both
        elif kind == "optional_missing":
            c["forms"] = [{"day": c["start_day"] + 2, **form(service, req)}]
            c["ticks"] = both
        elif kind == "advance_never_ticked":
            c["forms"] = [{"day": c["start_day"] + 1, **form(service, req)}]
            c["ticks"] = both[:1]
        elif kind == "started_twice":
            c["forms"] = [{"day": c["start_day"] + 1, **form(service, req)}]
            c["ticks"] = both
            c["start_again_day"] = c["start_day"] + 2
        customers.append(c)
    data = {"first_day": "2027-09-13", "last_day": "2027-09-30", "start_time_ist": "10:30", "form_time_ist": "15:00",
            "tick_time_ist": "16:00", "reminder_time_ist": "11:15", "reminder_days": [2, 4, 7, 10], "required": REQ,
            "tasks_per_service": {"Website build": 6, "Paid ads": 5, "Social media management": 4}, "customers": customers}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(customers)} customers")
    print(dict(Counter(kinds)))


if __name__ == "__main__":
    main()
