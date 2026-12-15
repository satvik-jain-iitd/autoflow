#!/usr/bin/env python3
"""
generate.py - MKT-5 demo: daily numbers for 4 channels from February to April 2027 (reach, engagements, clicks, followers,
with post-level engagements), leads with their source, and the expected report numbers for March and April worked out
here in Python. 'Before' is the calendar month before, as an analyst compares. Written before any MKT-5 run. holdout.json: May with gaps (missing days, a channel with no reach), kept
unseen until the last run.
"""
import json
import os
import random
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
CH = ["instagram", "facebook", "linkedin", "gbp"]
SRC = ["instagram", "website", "google", "referral", "whatsapp"]


def build(seed, start, end, gaps=False):
    rnd = random.Random(seed)
    rows, leads, fol = [], [], {c: rnd.randint(800, 4000) for c in CH}
    d, n = start, 0
    while d <= end:
        for c in CH:
            if gaps and (d.day % 9 == 0 or (c == "gbp" and d.day > 15)):
                continue
            reach = 0 if (gaps and c == "linkedin") else rnd.randint(150, 1800)
            fol[c] += rnd.randint(-3, 12)
            for m, v in (("reach", reach), ("engagements", rnd.randint(5, 140) if reach else 0), ("clicks", rnd.randint(0, 40)), ("followers", fol[c])):
                n += 1
                rows.append({"record_key": f"M{seed}-{n}", "date": d.isoformat(), "channel": c, "metric": m, "value": str(v), "post_key": ""})
        if d.weekday() in (0, 3):
            c = rnd.choice(CH)
            n += 1
            rows.append({"record_key": f"M{seed}-{n}", "date": d.isoformat(), "channel": c, "metric": "engagements", "value": str(rnd.randint(20, 400)), "post_key": f"POST-{d.isoformat()}-{c}"})
        for _ in range(rnd.choice([0, 0, 1, 1, 2])):
            n += 1
            leads.append({"record_key": f"LD{seed}-{n}", "name": "Lead", "email": f"l{seed}{n}@example.com", "status": "new", "source_channel": rnd.choice(SRC),
                          "first_contact_at": d.isoformat() + "T06:00:00.000Z"})
        d += timedelta(days=1)
    return rows, leads


def expect(rows, leads, f, t):
    R = [r for r in rows if f <= r["date"] <= t]
    s = lambda m: sum(int(r["value"]) for r in R if r["metric"] == m)
    last = {}
    for r in sorted((r for r in R if r["metric"] == "followers"), key=lambda r: r["date"]):
        last[r["channel"]] = int(r["value"])
    reach, eng = s("reach"), s("engagements")
    posts = {}
    for r in R:
        if r["metric"] == "engagements" and r["post_key"]:
            posts[r["post_key"]] = posts.get(r["post_key"], 0) + int(r["value"])
    best = max(posts.items(), key=lambda x: x[1])[0] if posts else ""
    worst = min(posts.items(), key=lambda x: x[1])[0] if len(posts) > 1 else ""
    return {"reach": reach, "engagements": eng, "rate": round(eng / reach * 100, 1) if reach else 0, "followers": sum(last.values()), "clicks": s("clicks"),
            "leads": sum(1 for l in leads if f <= l["first_contact_at"][:10] <= t), "best": best, "worst": worst}


def main():
    rows, leads = build(5, date(2027, 2, 1), date(2027, 4, 30))
    periods = [("2027-03-01", "2027-03-31", "2027-02-01", "2027-02-28"), ("2027-04-01", "2027-04-30", "2027-03-01", "2027-03-31")]
    exp = [{"from": f, "to": t, "now": expect(rows, leads, f, t), "before": expect(rows, leads, pf, pt)} for f, t, pf, pt in periods]
    json.dump({"metrics": rows, "leads": leads, "periods": exp}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    hrows, hleads = build(9, date(2027, 4, 1), date(2027, 5, 31), gaps=True)
    hexp = [{"from": "2027-05-01", "to": "2027-05-31", "now": expect(hrows, hleads, "2027-05-01", "2027-05-31"), "before": expect(hrows, hleads, "2027-04-01", "2027-04-30")}]
    json.dump({"metrics": hrows, "leads": hleads, "periods": hexp}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print(len(rows), "rows", len(leads), "leads |", exp[0]["now"])


if __name__ == "__main__":
    main()
