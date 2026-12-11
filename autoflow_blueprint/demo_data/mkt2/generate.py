#!/usr/bin/env python3
"""
generate.py - MKT-2 demo: a 2-week queue of 40 posts on 4 channels with planted cases: 4 drafts and 2 'approved' posts
with nobody named (none may go out), 2 near copies of earlier posts (held), 3 failures (2 refused by the platform, an
Instagram post without an image). Written before any MKT-2 run. holdout.json: another 20-post queue with other planted
cases, kept unseen until the last run.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
TOPICS = ["cotton bedsheets from Solapur mills", "how to wash a quilt at home", "our towel weights explained", "curtains that keep a room cool",
          "choosing a door mat for the monsoon", "table runners for festive dinners", "fleece blankets for Pune winters", "cushion covers that last",
          "pillow covers in pure cotton", "a visit to our weaving partner", "kitchen towels that dry fast", "duvet covers for small rooms",
          "the story of our jute rugs", "ceramic lamps made in Khurja", "how we pack your order", "what GSM means for towels",
          "caring for linen in humid weather", "colours that suit north-facing rooms", "gifting ideas under Rs 1,000", "our return policy in plain words",
          "meet Ravi who runs our warehouse", "bath mats that stop slips", "bedroom makeover for a rented flat", "why we stopped using plastic bags",
          "sofa covers for homes with pets", "storing winter wear without moths", "a five minute bed making trick", "matching towels to bathroom tiles",
          "festive lights that save power", "the difference between percale and sateen", "how to measure a window for curtains", "baby blankets in soft muslin",
          "floor cushions for reading corners", "kitchen aprons in handloom cotton", "our store hours during Diwali", "recycled cotton tote bags",
          "how to choose a mattress protector", "guest room essentials", "hand embroidered cushion covers from Lucknow", "thank you to our 10,000 customers"]


def queue(seed, n, prefix, start_day):
    rnd = random.Random(seed)
    chans = ["instagram", "linkedin", "facebook", "gbp"]
    posts = []
    for i in range(n):
        ch = chans[i % 4]
        topic = TOPICS[(i + seed) % len(TOPICS)]
        text = f"{topic[0].upper() + topic[1:]}. " + rnd.choice(["Visit us on FC Road this week.", "Ask us anything in the comments.", "Come and feel the fabric in store.", "Message us for sizes."])
        posts.append({"record_key": f"{prefix}{i + 1:02d}", "recording_key": "", "idea": topic, "channel": ch, "text": text,
                      "media_url": f"https://img.example.com/{prefix}{i + 1}.jpg" if ch == "instagram" else "", "quote": "", "timestamp": "",
                      "status": "approved", "approved_by": "Satvik", "plan_date": f"2027-04-{start_day + i * 13 // n:02d}", "test_fail": "", "created_at": "2027-03-30T10:00:00.000Z",
                      "key": "post"})
    late = list(range(n // 2, n))
    near = rnd.sample(late, 2)
    picks = rnd.sample([i for i in range(n) if i not in near], 9)
    picks = picks[:6] + near + picks[6:]
    for j, i in enumerate(picks):
        p = posts[i]
        if j < 4:
            p.update(status="draft", approved_by="", key="never: draft")
        elif j < 6:
            p.update(approved_by="", key="never: no approver")
        elif j < 8:
            src = next(q for q in posts if q["channel"] == p["channel"] and q["plan_date"] < p["plan_date"] and q["key"] == "post" and q is not p)
            p.update(text=src["text"].replace("this week", "this weekend"), key="held: near copy of " + src["record_key"])
        elif j < 10:
            p.update(test_fail="yes", key="fail: refused")
        else:
            p.update(channel="instagram", media_url="", key="fail: no image")
    return posts


def main():
    json.dump({"posts": queue(41, 40, "P", 1)}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    json.dump({"posts": queue(77, 20, "Q", 1)}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    from collections import Counter
    print(Counter(p["key"].split(":")[0] for p in json.load(open(os.path.join(HERE, "scenarios.json")))["posts"]))


if __name__ == "__main__":
    main()
