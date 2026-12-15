#!/usr/bin/env python3
"""
generate.py - SAL-2 demo dataset: 40 booking scenarios with the expected outcome of each (rule-based, no model).

    python3 demo_data/sal2/generate.py        writes demo_data/sal2/scenarios.json

Kinds (each one tests one promise of the TUC sheet):
  normal   offer times, the lead clicks one                        -> booked, confirmation names date, time and place
  pair     two leads get the same times, both click the same one  -> first booked, second "taken" + new times
  race     two clicks on the same time at the same moment         -> exactly one booking
  expired  the lead clicks after the hold time                    -> expired, nothing booked
  reused   the same link clicked twice                            -> second click "already_booked", one booking
  sibling  after booking, another time of the same offer          -> expired
  invalid  a made-up token                                        -> invalid
The clock starts on Monday 1 March 2027, 09:30 India time, and moves 25 minutes per scenario.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SERVICES = ["Teeth cleaning", "Braces or aligners", "Dental implant", "Teeth whitening"]
FIRST = ["Asha", "Rohan", "Meera", "Vikram", "Neha", "Arjun", "Priya", "Kabir", "Sana", "Dev", "Isha", "Kunal", "Tara", "Om",
         "Riya", "Yash", "Anika", "Varun", "Zoya", "Aman", "Pooja", "Nikhil", "Leela", "Rahul", "Diya", "Sahil", "Maya",
         "Farhan", "Ira", "Jai", "Nisha", "Karan", "Alia", "Vivek", "Rhea", "Ishaan", "Tanvi", "Aarav", "Gauri", "Rehan",
         "Mira", "Advait", "Pia", "Shaan", "Kiara", "Dhruv", "Naina", "Reyansh", "Avni", "Ved", "Saanvi", "Arnav"]


def main():
    rnd = random.Random(2027)
    names = iter(FIRST)
    lead = lambda: (lambda n: {"name": f"{n} {rnd.choice(['Rao', 'Shah', 'Iyer', 'Khan', 'Das', 'Mehta', 'Nair', 'Gill'])}",
                               "email": f"{n.lower()}.{rnd.randint(10, 99)}@example.com", "service": rnd.choice(SERVICES)})(next(names))
    kinds = ["normal"] * 20 + ["pair"] * 6 + ["race"] * 2 + ["expired"] * 4 + ["reused"] * 4 + ["sibling"] * 2 + ["invalid"] * 2
    rnd.shuffle(kinds)
    out = []
    for i, k in enumerate(kinds, 1):
        s = {"id": f"S{i:02d}", "kind": k, "lead": lead(), "pick": rnd.randint(0, 2)}
        if k in ("pair", "race"):
            s["lead2"] = lead()
            s["pick"] = 0
        if k == "sibling":
            s["pick"], s["pick2"] = 0, 1
        s["expect"] = {"normal": "booked", "pair": "booked+taken", "race": "one booking", "expired": "expired",
                       "reused": "booked+already_booked", "sibling": "booked+expired", "invalid": "invalid"}[k]
        out.append(s)
    json.dump({"start": "2027-03-01T04:00:00.000Z", "step_minutes": 25, "click_after_minutes": 10, "hold_hours": 48,
               "place": "BrightSmile Dental, FC Road, Pune", "scenarios": out}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(out)} scenarios to demo_data/sal2/scenarios.json")


if __name__ == "__main__":
    main()
