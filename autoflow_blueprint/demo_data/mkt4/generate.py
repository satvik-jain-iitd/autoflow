#!/usr/bin/env python3
"""
generate.py - MKT-4 demo: three months (March to May 2027) of a home-furnishing shop's material for the newsletter:
updates (launch, win, event, case study), posts (posted and not posted), support questions, and a link status map
with broken links planted. Rows from February and posts never posted are planted too: they must not reach a draft.
The expected material, main story, question and broken links per month are worked out here, before any MKT-4 run.
Main story rule (the TUC sheet): the newest launch, win or case study, else the newest item of the month.
holdout.json: two more months (June: no launch, win or case study, so the main story is the newest item, an event, and
one post link is broken; July: no material at all, so no newsletter), kept unseen until the last run.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
UPDATES = [("launch", "New linen range", "Pure linen sheets in six soft colours."), ("win", "500 orders in a month", "Thank you, Pune. March was our best month yet."),
           ("event", "Holi cushion weekend", "Cushion covers at 10% off from Friday to Sunday."), ("case study", "A cafe in Baner", "How we dressed 18 tables in block-print linen."),
           ("launch", "Bamboo bath towels", "Soft, quick to dry, and gentle on skin."), ("event", "Monsoon care workshop", "Learn to keep cotton fresh in damp weeks."),
           ("win", "Featured in a city guide", "Pune Weekender listed us among five home stores to visit."), ("case study", "A homestay in Lonavala", "Twelve rooms, one calm palette."),
           ("event", "Summer clearance", "Last season's quilts at clearance prices this weekend.")]
IDEAS = ["how to wash cotton", "choosing thread count", "styling a reading corner", "picking curtains for light", "folding a fitted sheet", "caring for linen",
         "colours for a small bedroom", "layering a bed", "storing quilts", "a guest room in an hour", "towels that last", "choosing cushion sizes",
         "bedding for hot nights", "mixing prints", "a calm work corner", "curtain lengths", "kids' room bedding", "table linen for festivals"]
QUESTIONS = ["Do you deliver to Nashik?", "Can I exchange a size?", "Do you stitch custom curtains?", "How do I wash linen?", "Is there a store on FC Road?"]


def month(rnd, y, m, k, n_up, n_posts, broken, tag):
    ym = f"{y}-{m:02d}"
    ups, posts, tickets, status = [], [], [], {}
    for i in range(n_up):
        kind, title, text = UPDATES[(k * 3 + i) % len(UPDATES)]
        link = f"https://kaveri.example.com/{tag}{k}u{i}"
        ups.append({"record_key": f"{tag}U{k}{i}", "date": f"{ym}-{5 + i * 7:02d}", "kind": kind, "title": title, "text": text, "link": link if i != 1 else ""})
        if i != 1:
            status[link] = 404 if (i, k) in broken else 200
    for i in range(n_posts):
        idea = IDEAS[(k * 5 + i) % len(IDEAS)]
        url = f"https://instagram.example.com/p/{tag}{k}{i}"
        posts.append({"record_key": f"{tag}P{k}{i}", "channel": "instagram", "status": "posted", "idea": idea, "text": f"Tip: {idea}. Small changes make a calm home.",
                      "url": url, "posted_at": f"{ym}-{3 + i * 5:02d}T07:00:00.000Z"})
        status[url] = 404 if (i + 10, k) in broken else 200
    posts.append({"record_key": f"{tag}P{k}x", "channel": "facebook", "status": "approved", "idea": f"never posted {tag}{k}", "text": "Not posted yet.", "url": "", "posted_at": ""})
    for i in range(rnd.randint(6, 10)):
        q = QUESTIONS[(k + i % 3) % len(QUESTIONS)] if i < 6 else rnd.choice(QUESTIONS)
        tickets.append({"record_key": f"{tag}T{k}{i}", "topic": "how_to", "subject": q, "received_at": f"{ym}-{2 + i * 2:02d}T05:00:00.000Z"})
    tickets.append({"record_key": f"{tag}T{k}b", "topic": "billing", "subject": "Refund for order 4412", "received_at": f"{ym}-09T05:00:00.000Z"})
    return ups, posts, tickets, status


def expect(ups, posts, tickets, ym):
    u = sorted([x for x in ups if x["date"].startswith(ym)], key=lambda x: x["date"], reverse=True)
    p = sorted([x for x in posts if x["status"] == "posted" and x["posted_at"].startswith(ym)], key=lambda x: x["posted_at"], reverse=True)
    material = [x["record_key"] for x in u] + [x["record_key"] for x in p]
    main = next((x["record_key"] for x in u if x["kind"] in ("launch", "win", "case study")), material[0] if material else "")
    q = {}
    for t in tickets:
        if t["received_at"].startswith(ym) and t["topic"] in ("how_to", "other"):
            q[t["subject"]] = q.get(t["subject"], 0) + 1
    faq = sorted(q.items(), key=lambda x: -x[1])[0][0] if q else ""
    return {"material": material, "main": main, "faq": faq}


def build(seed, months, tag, broken):
    rnd = random.Random(seed)
    U, P, T, S = [], [], [], {}
    # Planted: last month's rows, which must not reach this month's draft.
    u0, p0, t0, s0 = month(rnd, 2027, months[0][1] - 1, 9, 2, 2, set(), tag + "old")
    U += u0; P += p0; T += t0; S.update(s0)
    out = []
    for k, (y, m, n_up, n_posts) in enumerate(months):
        u, p, t, s = month(rnd, y, m, k, n_up, n_posts, broken, tag)
        U += u; P += p; T += t; S.update(s)
        ym = f"{y}-{m:02d}"
        last = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
        e = expect(U, P, T, ym)
        e.update({"from": f"{ym}-01", "to": f"{ym}-{last}", "broken": sorted(x for x in S if S[x] == 404 and any(x in (r.get("link", "") + r.get("url", "")) for r in u + p))})
        out.append(e)
    return {"updates": U, "posts": P, "tickets": T, "link_status": S, "months": out}


def main():
    a = build(4, [(2027, 3, 3, 5), (2027, 4, 2, 6), (2027, 5, 3, 4)], "A", {(0, 1), (11, 2)})
    json.dump(a, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    h = build(8, [(2027, 6, 0, 0), (2027, 7, 0, 0)], "H", set())
    # June: one event (not a main-story kind) and three posts, one with a broken link; July stays empty.
    h["updates"].append({"record_key": "HU06e", "date": "2027-06-12", "kind": "event", "title": "Monsoon care workshop", "text": "Learn to keep cotton fresh in damp weeks.", "link": "https://kaveri.example.com/Hjune-event"})
    h["link_status"]["https://kaveri.example.com/Hjune-event"] = 200
    for i, idea in enumerate(["towels that last", "curtain lengths", "bedding for hot nights"]):
        url = f"https://instagram.example.com/p/Hjune{i}"
        h["posts"].append({"record_key": f"HP06{i}", "channel": "instagram", "status": "posted", "idea": idea, "text": f"Tip: {idea}. Small changes make a calm home.", "url": url, "posted_at": f"2027-06-{4 + i * 9:02d}T07:00:00.000Z"})
        h["link_status"][url] = 404 if i == 1 else 200
    h["tickets"] += [{"record_key": f"HT06{i}", "topic": "how_to", "subject": s, "received_at": f"2027-06-{3 + i:02d}T05:00:00.000Z"} for i, s in enumerate(["Do you stitch custom curtains?"] * 3 + ["Can I exchange a size?"])]
    e = expect(h["updates"], h["posts"], h["tickets"], "2027-06")
    e.update({"from": "2027-06-01", "to": "2027-06-30", "broken": ["https://instagram.example.com/p/Hjune1"]})
    e7 = expect(h["updates"], h["posts"], h["tickets"], "2027-07")
    e7.update({"from": "2027-07-01", "to": "2027-07-31", "broken": []})
    h["months"] = [e, e7]
    json.dump(h, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    for x in a["months"] + h["months"]:
        print(x["from"], "main", x["main"], "| material", len(x["material"]), "| broken", len(x["broken"]), "| faq", x["faq"])


if __name__ == "__main__":
    main()
