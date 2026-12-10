#!/usr/bin/env python3
"""
SUP-3 demo dataset: 50 booked visits with planted answers, for install/replay_sup3.py.

Each visit is a sal_bookings row as SAL-2 leaves it. Most get a planted answer that the replay plays out after the
24-hour reminder: a click on confirm, change or cancel, or a reply in words (English and Hinglish, some from the phone
number). Two visits are cancelled before any reminder and two are booked late (inside 24 hours). Every address ends in
example.com. Seeded, so it is the same every time.
"""
import json
import os
import random
from collections import Counter
from datetime import datetime, timedelta, timezone

rng = random.Random(2029)
IST = timezone(timedelta(hours=5, minutes=30))
HERE = os.path.dirname(os.path.abspath(__file__))
DUR = {"Teeth cleaning": 30, "Braces or aligners": 45, "Dental implant": 45, "Teeth whitening": 30}
FIRST = ["Asha", "Ben", "Chitra", "Dev", "Esha", "Farhan", "Gita", "Harsh", "Isha", "Jai", "Kavya", "Lalit", "Meera", "Nikhil",
         "Ojas", "Priya", "Riya", "Sahil", "Tara", "Uday", "Vani", "Wasim", "Yash", "Zoya"]
LAST = ["Rao", "Shah", "Iyer", "Mehta", "Khan", "Patil", "Nair", "Joshi", "Das", "Gill"]
DAYS = [datetime(2027, 3, d, tzinfo=IST) for d in (8, 9, 10, 11, 12, 13, 15, 16)]  # Mon 8 to Tue 16 Mar, no Sunday
TIMES = [(9, 0), (10, 0), (11, 0), (12, 0), (14, 0), (15, 0), (16, 30), (18, 0)]

WORDS = {
    "confirm": ["Yes, I'll be there.", "Confirmed, thank you", "ok will come", "Haan ji, aa jaunga", "Sure, see you then",
                "Yes coming. Is there parking nearby?", "theek hai, done"],
    "cancel": ["Please cancel, I am travelling.", "Sorry, I can't come tomorrow", "Nahi aa paungi kal, cancel kar dijiye",
               "I won't be able to come, please cancel it"],
    "change": ["Can we reschedule to another day?", "Is it possible to change the time? Mornings are hard for me",
               "I can't make it tomorrow, can we move it to later in the week?", "kisi aur din ka time mil sakta hai?"],
    "unclear": ["Who will be the doctor?", "Do I need to bring anything?", "What is the address again?", "Call me please"],
}
# (kind, how many)
PLAN = [("none", 14), ("link_confirm", 6), ("link_cancel", 4), ("link_change", 4), ("words_confirm", 7), ("words_cancel", 4),
        ("words_change", 4), ("words_unclear", 3), ("cancelled_before", 2), ("late_booking", 2)]


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    slots = [(d, t) for d in DAYS for t in TIMES]
    rng.shuffle(slots)
    slots = sorted(slots[:50])
    kinds = [k for k, n in PLAN for _ in range(n)]
    rng.shuffle(kinds)
    # The 9:00 visits test the quiet hours (their 2-hour reminder may only go at 8:00); keep at least three of them plain.
    visits, word_pick = [], {k: 0 for k in WORDS}
    for i, ((day, (h, m)), kind) in enumerate(zip(slots, kinds), 1):
        first = rng.choice(FIRST)
        svc = rng.choice(list(DUR))
        start = day.replace(hour=h, minute=m)
        booked = datetime(2027, 3, 1, 11, 0, tzinfo=IST) + timedelta(minutes=7 * i)
        if kind == "late_booking":
            booked = start - timedelta(hours=10)
        row = {"record_key": f"B-DEMO-{i:03d}", "offer_key": f"O-DEMO-{i:03d}", "person_key": f"P-DEMO-{i:03d}",
               "name": f"{first} {rng.choice(LAST)}", "email": f"{first.lower()}.{i}@example.com",
               "phone": f"+91 98{rng.randint(10000000, 99999999)}", "service": svc, "title": svc + " meeting",
               "start": iso(start), "end": iso(start + timedelta(minutes=DUR[svc])),
               "status": "cancelled" if kind == "cancelled_before" else "booked", "token": f"demo{i:03d}",
               "booked_at": iso(booked), "expires_at": "", "replaces_booking": "", "reminder_24_sent_at": "",
               "reminder_2_sent_at": "", "confirmed_at": "", "reschedule_count": "", "outcome": "cancelled" if kind == "cancelled_before" else "",
               "outcome_at": "", "updated_at": iso(booked), "answer_token": ""}
        answer = None
        if kind.startswith("link_"):
            answer = {"by": "link", "action": kind[5:], "expect": kind[5:]}
        elif kind.startswith("words_"):
            want = kind[6:]
            text = WORDS[want][word_pick[want] % len(WORDS[want])]
            word_pick[want] += 1
            answer = {"by": "words", "text": text, "from": "phone" if i % 3 == 0 else "email", "expect": want}
        if answer:
            answer["delay_minutes"] = rng.choice([20, 45, 90, 150])
        visits.append({"kind": kind, "visit": row, "answer": answer})
    data = {"run_from": "2027-03-07T00:00", "run_to": "2027-03-16T19:00", "step_minutes": 15,
            "stages": {"r24": [24, 3], "r2": [2, 0.5]}, "quiet": [21, 8], "visits": visits}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(visits)} visits")
    print(dict(Counter(kinds)))
    print("9:00 visits:", sum(1 for v in visits if v["visit"]["start"].endswith("03:30:00.000Z")))


if __name__ == "__main__":
    main()
