#!/usr/bin/env python3
"""
SAL-3 demo dataset: 60 lead histories for the follow-up replay (install/replay_sal3.py).

Each history is a lead row as SAL-1 leaves it (sal_leads), sometimes an enquiry row (sal1_enquiries) that holds the
service, and at most one event that happens during the replay: the lead replies, books, or opts out after a given
follow-up, or writes again before the first follow-up. The replay works out the expected touches from the rule in the
TUC sheet and compares them with what SAL-3 really did. Every address ends in example.com. Seeded, so it is the same
every time.
"""
import json
import os
import random
from collections import Counter
from datetime import datetime, timedelta, timezone

rng = random.Random(2028)
IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
SERVICES = ["Teeth cleaning", "Braces or aligners", "Dental implant", "Teeth whitening"]
FIRST = ["Asha", "Ben", "Chitra", "Dev", "Esha", "Farhan", "Gita", "Harsh", "Isha", "Jai", "Kavya", "Lalit", "Meera", "Nikhil",
         "Ojas", "Priya", "Qadir", "Riya", "Sahil", "Tara", "Uday", "Vani", "Wasim", "Yash", "Zoya"]
LAST = ["Rao", "Shah", "Iyer", "Mehta", "Khan", "Patil", "Nair", "Joshi", "Das", "Gill"]

# (kind, how many). after = the follow-up after which the event happens (event time: that touch's day, 3 pm India time).
PLAN = [("quiet", 24), ("quiet_enquiry_service", 6), ("quiet_no_service", 3), ("reply_after_1", 6), ("reply_after_2", 4),
        ("reply_before_1", 3), ("booked_after_1", 3), ("booked_after_2", 2), ("opt_out_after_1", 2), ("opt_out_after_3", 2),
        ("customer", 2), ("no_email", 1), ("mid_sequence", 2)]
# Working days 13 to 24 Sep 2027 (Mon to Sat). 22 Sep is used often: its day-10 touch falls on 2 Oct, a holiday.
DAYS = [datetime(2027, 9, d, tzinfo=IST) for d in (13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24)]


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    leads, enquiries, events, kinds = [], [], [], []
    n = 0
    for kind, count in PLAN:
        for _ in range(count):
            n += 1
            first = rng.choice(FIRST)
            name = f"{first} {rng.choice(LAST)}"
            key = f"P-DEMO-{n:03d}"
            day = DAYS[7] if n % 5 == 0 else rng.choice(DAYS)  # every 5th lead starts on 22 Sep
            t = day.replace(hour=rng.randint(9, 18), minute=rng.choice([0, 10, 20, 30, 40, 50]))
            svc = rng.choice(SERVICES)
            row = {"record_key": key, "name": name, "email": f"{first.lower()}.{n}@example.com", "phone": "",
                   "status": "new", "owner": "", "service_interest": svc, "first_contact_at": iso(t), "last_contact_at": iso(t),
                   "last_inbound_at": iso(t), "last_outbound_at": "", "message_count": "1", "follow_up_attempts": "0",
                   "source_channel": rng.choice(["form", "email", "whatsapp"]), "followup_step": "", "followup_started_at": "",
                   "next_followup_at": "", "stop_reason": "", "opted_out": ""}
            ev = None
            if kind == "quiet_enquiry_service":
                row["service_interest"] = ""
                enquiries.append({"record_key": f"E-DEMO-{n:03d}", "person_key": key, "channel": "email", "received_at": iso(t),
                                  "sender_email": row["email"], "subject": "Enquiry", "message": f"Hello, I would like to know about {svc.lower()}.",
                                  "status": "replied", "intent": "new_enquiry", "service": svc})
            elif kind == "quiet_no_service":
                row["service_interest"] = ""
            elif kind == "customer":
                row["status"] = "customer"
            elif kind == "no_email":
                row["email"] = ""
            elif kind == "mid_sequence":
                start = datetime(2027, 9, 1, 10, 30, tzinfo=IST)
                row.update({"first_contact_at": iso(start), "last_contact_at": iso(start), "last_inbound_at": iso(start),
                            "status": "following_up", "followup_step": "2", "followup_started_at": iso(start),
                            "last_outbound_at": iso(datetime(2027, 9, 6, 10, 40, tzinfo=IST)), "next_followup_at": "2027-09-11"})
            elif kind.startswith(("reply_after", "booked_after", "opt_out_after")):
                what, after = kind.rsplit("_after_", 1)
                ev = {"kind": {"reply": "reply", "booked": "book", "opt_out": "opt_out"}[what], "after": int(after)}
            elif kind == "reply_before_1":
                ev = {"kind": "reply", "after": 0, "at": iso(t + timedelta(days=1, hours=2))}
            leads.append(row)
            kinds.append(kind)
            events.append(ev)
    data = {"start_day": "2027-09-13", "end_day": "2027-10-26", "run_time_ist": "10:40", "late_run_ist": "20:00",
            "late_run_day": "2027-09-22", "days": [2, 5, 10, 21], "max_touches": 4,
            "holidays": ["2027-01-26", "2027-08-15", "2027-10-02", "2027-12-25"],
            "histories": [{"kind": k, "lead": l, "event": e} for k, l, e in zip(kinds, leads, events)],
            "enquiries": enquiries}
    out = os.path.join(HERE, "scenarios.json")
    json.dump(data, open(out, "w"), indent=1)
    print(f"wrote {len(leads)} lead histories to {out}")
    print(dict(Counter(kinds)))


if __name__ == "__main__":
    main()
