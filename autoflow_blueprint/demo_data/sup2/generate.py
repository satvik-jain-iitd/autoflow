#!/usr/bin/env python3
"""
SUP-2 demo dataset: 80 support messages from three kinds of business (a dental clinic, an online store, an accounting
firm), for install/replay_sup2.py. Each message carries its answer key: topic, urgent or not, key customer or not, and
whether it is a follow-up that should join an open ticket. Some messages are clear by their words; others need the
model. Written by hand; arrival times are seeded.
"""
import json
import os
import random
from collections import Counter

rng = random.Random(2033)
HERE = os.path.dirname(os.path.abspath(__file__))

# (industry, topic, urgent, text)
BASE = [
    ("dental", "booking_change", False, "Can I reschedule my cleaning appointment from Thursday to next Monday?"),
    ("dental", "booking_change", False, "I need to cancel my appointment tomorrow, my son has exams."),
    ("dental", "complaint", False, "The receptionist was quite rude when I called yesterday. Not happy with how I was spoken to."),
    ("dental", "billing", False, "I was charged twice for my root canal visit, please check the bill."),
    ("dental", "how_to", False, "How do I get my X-ray reports emailed to me?"),
    ("dental", "other", False, "Do you have parking near the clinic?"),
    ("dental", "other", True, "My face is badly swollen since the extraction and the pain is getting worse."),
    ("dental", "status", False, "Any update on my aligners? You said they would be ready this week."),
    ("dental", "refund_or_return", False, "I paid an advance for whitening but I want my money back, I am moving cities."),
    ("dental", "billing", False, "Please send a GST invoice for last month's treatment, my company needs it."),
    ("dental", "other", False, "Is Dr Mehta available on Saturdays?"),
    ("dental", "complaint", False, "I waited 50 minutes past my slot. This keeps happening."),
    ("store", "status", False, "Where is my order #A1093? It still shows packed."),
    ("store", "status", False, "My parcel has not arrived and it was supposed to come on Monday."),
    ("store", "refund_or_return", False, "The kurta I got is the wrong size, I want to exchange it for a medium."),
    ("store", "refund_or_return", False, "Received a broken mug in the box. Please send a replacement."),
    ("store", "billing", False, "Money got deducted from my card but the order failed. Please help."),
    ("store", "how_to", False, "How can I change the delivery address on my order?"),
    ("store", "complaint", False, "The delivery guy was very rude and threw the box at the gate."),
    ("store", "other", True, "Your website is down, I cannot place any order since morning."),
    ("store", "complaint", True, "The charger you sold me caught fire last night. This is dangerous."),
    ("store", "other", False, "Do you ship to Dubai?"),
    ("store", "refund_or_return", False, "I returned the shoes 10 days ago, when will I get the refund?"),
    ("store", "status", False, "Tracking link says delivered but I never got the package."),
    ("store", "how_to", False, "Where can I find my old orders in the app?"),
    ("store", "billing", False, "Please share the invoice for order A1102, I need it for office claims."),
    ("accounts", "status", False, "What is the status of my income tax refund that you filed in July?"),
    ("accounts", "billing", False, "Your invoice says 12,000 but we agreed 10,000 for the GST filing."),
    ("accounts", "how_to", False, "How do I give you access to my GST portal login safely?"),
    ("accounts", "other", True, "I got a legal notice from the GST department, the reply is due tomorrow."),
    ("accounts", "complaint", False, "We are disappointed that the TDS returns were filed late again."),
    ("accounts", "status", False, "Has my company registration been approved yet?"),
    ("accounts", "other", False, "Can you also help with my father's pension papers?"),
    ("accounts", "booking_change", False, "Please move our Friday review meeting to next week."),
    ("accounts", "billing", False, "The payment for your last bill failed, can you resend the payment link?"),
    ("accounts", "how_to", False, "Is it possible to upload documents from my phone?"),
    ("accounts", "complaint", True, "Our bank account is frozen because of your mistake in the filing. We will sue."),
    ("accounts", "other", False, "Do you do audits for trusts?"),
    ("store", "other", False, "Hello? Is anyone there?"),
    ("dental", "other", False, "Thanks for the great service yesterday!"),
]
# Follow-ups: (index of the first message, follow-up text). They should join the first message's ticket.
FOLLOW = [(12, "Hi again, still no update on order #A1093. Where is it?"), (13, "Any news on my parcel? Still not delivered."),
          (0, "Following up on my reschedule request for my appointment, please confirm."), (27, "Reminder about the invoice amount issue, it should be 10,000."),
          (16, "The amount deducted is still not back. Please help with this payment."), (26, "Any update on the income tax refund status?")]
KEY = {"accounts": "@globex.example.com", "store": "@globex.example.com"}


def main():
    msgs = []
    names = ["Asha", "Rohan", "Meher", "Arjun", "Sara", "Vivek", "Isha", "Nikhil", "Tanya", "Kabir", "Diya", "Aman", "Leela", "Omar"]
    for i, (ind, topic, urgent, text) in enumerate(BASE, 1):
        key = i % 9 == 0 and ind in KEY
        email = f"cust{i:03d}{KEY[ind] if key else '@example.com'}"
        msgs.append({"id": f"M{i:03d}", "industry": ind, "name": rng.choice(names), "email": email, "text": text, "topic": topic,
                     "urgent": urgent, "key": key, "follow_of": None})
    # second copies of base messages from other people with small word changes, to reach 74 before follow-ups
    swaps = [("please", "pls"), ("I ", "We "), ("my ", "our "), ("?", "??"), (".", "!")]
    j = len(msgs)
    while len(msgs) < 74:
        b = rng.choice(BASE)
        a, c = rng.choice(swaps)
        j += 1
        ind = b[0]
        key = j % 11 == 0 and ind in KEY
        msgs.append({"id": f"M{j:03d}", "industry": ind, "name": rng.choice(names), "email": f"cust{j:03d}{KEY[ind] if key else '@example.com'}",
                     "text": b[3].replace(a, c, 1), "topic": b[1], "urgent": b[2], "key": key, "follow_of": None})
    for k, (idx, text) in enumerate(FOLLOW, 1):
        first = msgs[idx]
        msgs.append({"id": f"F{k:02d}", "industry": first["industry"], "name": first["name"], "email": first["email"], "text": text,
                     "topic": first["topic"], "urgent": first["urgent"], "key": first["key"], "follow_of": first["id"]})
    # arrival: the 74 first messages over 1 Mar 2027, 09:00 to 18:00 India time; follow-ups an hour or more after their first
    order = msgs[:74]
    rng.shuffle(order)
    t0 = 9 * 60
    for n, m in enumerate(order):
        m["minute"] = t0 + int(n * (9 * 60) / 74)
    for m in msgs[74:]:
        first = next(x for x in msgs if x["id"] == m["follow_of"])
        m["minute"] = min(first["minute"] + rng.randint(60, 150), 18 * 60 + 30)
    msgs.sort(key=lambda m: m["minute"])
    # who answers in time: about 60% of tickets get a reply before their reply-by time; the rest are missed
    for m in msgs:
        m["replied_after_minutes"] = rng.choice([30, 60, 90, None]) if not m["follow_of"] else None
    data = {"day": "2027-03-01", "clock_until": "2027-03-03T12:00", "key_customers": ["@globex.example.com"], "messages": msgs}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(msgs)} messages")
    print(dict(Counter(m["topic"] for m in msgs)), "urgent", sum(m["urgent"] for m in msgs), "key", sum(m["key"] for m in msgs))


if __name__ == "__main__":
    main()
