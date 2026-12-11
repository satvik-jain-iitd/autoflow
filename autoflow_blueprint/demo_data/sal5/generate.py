#!/usr/bin/env python3
"""
generate.py - SAL-5 demo: a CSV-style list of 200 companies for an agency that sells enquiry desks to clinics in Pune,
with their home pages. Planted: companies outside the filters (city, trade, staff, staff unknown), rows with no email,
the same company twice (www, upper case), companies that are already leads (same email, or a colleague at the same
domain), a lead on gmail that must not block other gmail clinics, earlier opt-outs, pages with no specific sentence,
sites that do not answer, and boilerplate on every page (menus, cookie lines, slogans, a script with fake numbers).
Plan: 10 working days of outreach, opt-outs during the run (a contacted person, a colleague at the same domain, and a
company not yet written to), and a second upload of the same list on day 3. Written before any SAL-5 run.
holdout.json: 120 other companies with other column names and other page wording, kept unseen until the last run.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
TRADES = ["dental clinic", "physiotherapy clinic", "eye clinic", "skin clinic"]
OUT_TRADES = ["restaurant", "law firm", "gym", "school"]
AREAS = ["Baner", "Aundh", "Kothrud", "Wakad", "Hadapsar", "Viman Nagar", "Kharadi", "Shivajinagar", "Pimple Saudagar", "Bavdhan"]
NAMES = ["Asha", "Rohan", "Meera", "Vikram", "Neha", "Arjun", "Pooja", "Sameer", "Kavita", "Nikhil", "Sneha", "Rahul", "Anjali", "Kunal", "Priya"]
WORDS = ["Smile", "Bright", "Care", "Lotus", "Sai", "Om", "Sun", "Green", "Vision", "Pearl", "Prime", "City", "Gentle", "Pure", "Hope", "Nova", "Ankur", "Tara", "Shree", "Neel"]
FACTS = ["We opened our second clinic in {area} in {year} and now see {n} patients a week.",
         "Our team of {n} has been caring for families in {area} since {year}.",
         "In {year} we added a digital X-ray room so most check-ups finish in {m} minutes.",
         "We have treated more than {n}00 patients since we started in {year}.",
         "Dr. {name} trained at Bharati Vidyapeeth and has {m} years of practice in {area}.",
         "Since {year} we run a free check-up camp in {area} every second Sunday.",
         "We now offer evening appointments till 9 pm on all {m} weekdays.",
         "Our {area} clinic won the city wellness award in {year}."]
H_FACTS = ["Founded in {year}, the practice now has {n} chairs across two floors.",
           "Every new patient gets a {m}-minute first visit with a written plan to take home.",
           "Last year our {area} branch handled {n}00 appointments with a team of {m}.",
           "The clinic moved to a larger space on {area} Road in {year} with step-free access.",
           "Dr. {name} leads a team of {m} therapists and has worked in {area} since {year}."]
BOILER = ["<nav>Home | About | Services | Contact | Login</nav>", "<p>We use cookies to improve your visit. Read our privacy policy.</p>",
          "<h1>Your smile, our passion!</h1>", "<p>Book now on WhatsApp!</p>", "<script>var stats = 'We have 999 branches since 1901 in 45 cities';</script>",
          "<footer>Copyright 2026 All rights reserved. Terms.</footer>"]
VAGUE = ["<p>Caring for you and your family.</p>", "<p>Quality care at the best price.</p>", "<p>Visit us today!</p>", "<p>Your health matters to us.</p>"]


def page(rnd, fact_tpl, area, name, fact=True):
    body = [BOILER[0], BOILER[2], BOILER[1]] + rnd.sample(VAGUE, 2)
    f = ""
    if fact:
        f = fact_tpl.format(area=area, year=rnd.randint(2008, 2025), n=rnd.randint(12, 90), m=rnd.randint(5, 20), name=name)
        body.insert(rnd.randint(3, len(body)), f"<p>{f}</p>")
    body += [BOILER[3], BOILER[4], BOILER[5]]
    return f"<html><head><title>Clinic</title></head><body>{''.join(body)}</body></html>", f


def build(seed, n, facts, cols, tag):
    rnd = random.Random(seed)
    rows, pages, leads, optouts, key = [], {}, [], [], {"outside": [], "no_email": [], "twice": [], "lead": [], "opted_before": [], "no_fact": [], "down": [], "fit": []}
    used = set()
    for i in range(n):
        while True:
            comp = f"{rnd.choice(WORDS)} {rnd.choice(WORDS)} {rnd.choice(['Dental', 'Physio', 'Eye Care', 'Skin', 'Clinic'])}"
            dom = comp.lower().replace(" ", "") + f"{tag}.example.com"
            if dom not in used:
                used.add(dom)
                break
        area, person = rnd.choice(AREAS), rnd.choice(NAMES)
        r = {"company": comp, "website": "https://" + dom, "email": f"{person.lower()}@{dom}", "first_name": person, "city": rnd.choice(["Pune", "pune", "Pimpri-Chinchwad"]),
             "industry": rnd.choice(TRADES), "employees": str(rnd.randint(3, 50))}
        kind = "fit"
        if i % 10 == 1:
            kind = "outside"
            j = (i // 10) % 4
            if j == 0:
                r["city"] = rnd.choice(["Mumbai", "Nashik", "Satara"])
            elif j == 1:
                r["industry"] = rnd.choice(OUT_TRADES)
            elif j == 2:
                r["employees"] = rnd.choice(["2", "80", "400"])
            else:
                r["employees"] = ""
        elif i % 40 == 3:
            kind = "no_email"
            r["email"] = ""
        elif i % 20 == 5:
            kind = "lead"
            leads.append({"record_key": f"L{tag}{i}", "name": person, "email": r["email"] if i % 40 == 5 else f"frontdesk@{dom}", "status": "customer", "source_channel": "website"})
        elif i % 33 == 7:
            kind = "opted_before"
            optouts.append({"record_key": dom, "email": "", "domain": dom, "reason": "asked last year", "at": "2026-06-01T00:00:00.000Z"})
        elif i % 25 == 9:
            r["email"] = f"{comp.lower().replace(' ', '')}{tag}@gmail.com"
            r["website"] = ""
            dom = r["email"]
        row_key = dom
        if kind == "fit" and i % 15 == 11:
            kind = "no_fact"
            pages[row_key] = page(rnd, "", area, person, fact=False)[0]
        elif kind == "fit" and i % 29 == 13:
            kind = "down"
        elif kind in ("fit", "lead", "opted_before", "outside"):
            pages[row_key], f = page(rnd, rnd.choice(facts), area, person)
        key[kind].append(row_key if kind != "no_email" else comp)
        rows.append({cols[k]: v for k, v in r.items()})
        if i % 25 == 2 and kind == "fit":
            dup = dict(r)
            dup["website"] = r["website"].replace("https://", "https://www.").upper() if r["website"] else ""
            dup["company"] = r["company"] + " (copy)"
            rows.append({cols[k]: v for k, v in dup.items()})
            key["twice"].append(row_key)
    # A lead on gmail: it must not block any other gmail clinic.
    leads.append({"record_key": f"L{tag}g", "name": "Somebody", "email": f"somebody{tag}@gmail.com", "status": "lead", "source_channel": "instagram"})
    return rows, pages, leads, optouts, key


def main():
    cols = {k: k for k in ["company", "website", "email", "first_name", "city", "industry", "employees"]}
    rows, pages, leads, optouts, key = build(5, 192, FACTS, cols, "a")
    fit = key["fit"]
    plan = {"days": ["2027-03-01", "2027-03-02", "2027-03-03", "2027-03-04", "2027-03-05", "2027-03-08", "2027-03-09", "2027-03-10", "2027-03-11", "2027-03-12"],
            "reupload_on": "2027-03-03",
            # After day 2: two people who got a note say stop, one colleague says stop for their company, and one company not yet written to.
            "optouts": [{"after_day": "2027-03-02", "who": "first_contacted", "n": 2}, {"after_day": "2027-03-02", "who": "colleague_of_contacted", "n": 1},
                        {"after_day": "2027-03-02", "who": "not_yet_contacted", "n": 1}, {"after_day": "2027-03-06", "who": "first_contacted", "n": 2}]}
    json.dump({"rows": rows, "pages": pages, "leads": leads, "optouts": optouts, "key": key, "plan": plan, "cap": 15}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    hcols = {"company": "Business Name", "website": "Web", "email": "Contact Email", "first_name": "Contact Name", "city": "Town", "industry": "Category", "employees": "Headcount"}
    hrows, hpages, hleads, hopt, hkey = build(9, 116, H_FACTS, hcols, "h")
    hplan = dict(plan, days=plan["days"][:8])
    json.dump({"rows": hrows, "pages": hpages, "leads": hleads, "optouts": hopt, "key": hkey, "plan": hplan, "cap": 15}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print("A rows", len(rows), {k: len(v) for k, v in key.items()}, "| H rows", len(hrows), {k: len(v) for k, v in hkey.items()})


if __name__ == "__main__":
    main()
