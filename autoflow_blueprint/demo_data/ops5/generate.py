#!/usr/bin/env python3
"""
generate.py - OPS-5 demo: 40 CVs as text (20 accountants, 20 digital marketing executives) with identity lines (gender,
date of birth, college) that must not count, planted must-have failures and gaps, and the answer key: each must-have's
status and the expert's top 5 per role (by the points each CV truly shows, whatever words it uses). Written before any
OPS-5 run. Also writes holdout.json: 12 CVs in other words, kept unseen until the last run.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = ["Aditi", "Bhavesh", "Charu", "Dinesh", "Ekta", "Faisal", "Gauri", "Hemant", "Isha", "Jayant", "Kirti", "Lokesh", "Mansi", "Nikhil",
         "Omkar", "Pallavi", "Rakesh", "Sonal", "Tushar", "Urmila", "Varun", "Yogita", "Zaid", "Anjali"]
LAST = ["Kulkarni", "Deshpande", "Shaikh", "Jadhav", "Pawar", "Gokhale", "Bhosale", "Rane"]
CITY_OK = ["Kothrud, Pune", "Wakad, Pune", "Pimpri, Pune", "Hadapsar, Pune", "Baner, Pune"]
CITY_NO = ["Andheri, Mumbai", "Nagpur", "Indore", "Bengaluru"]
ROLES = {
    "Accountant": {"min_years": 2, "notice": 30, "cert": ["Tally Prime certified (2021).", "Completed a Tally ERP 9 course."],
                   "points": {"gst": (3, ["Filed monthly GSTR-1 and GSTR-3B for 40 clients.", "Prepared and filed GST returns every month."],
                                      ["Handled the monthly indirect tax filings for the company."]),
                              "tds": (2, ["Computed TDS on vendor payments and filed quarterly returns."], ["Deducted tax at source on contractor bills and filed the quarterly statements."]),
                              "recon": (2, ["Did bank reconciliation for 6 accounts every month."], ["Matched the bank statements with the ledger every month."]),
                              "excel": (1, ["Built reports with VLOOKUP and pivot tables."], ["Made monthly MIS sheets with lookups and summaries."]),
                              "audit": (2, ["Supported the statutory audit for two years."], ["Prepared the schedules for the auditors at year end."]),
                              "payroll": (1, ["Ran payroll for 120 staff including PF and ESI."], ["Processed salaries every month for the factory staff."])},
                   "summary": "Accountant with {y} years of experience in a CA firm and in industry."},
    "Digital marketing executive": {"min_years": 1, "notice": 60, "cert": ["Google Ads certified (Search and Display).", "Holds the Google Ads certification."],
                   "points": {"meta": (3, ["Ran Meta ads for 12 local brands."], ["Ran paid campaigns on Facebook and Instagram for clinics."]),
                              "seo": (2, ["Grew organic traffic 3x through SEO."], ["Took the website to page one on Google for 20 search terms."]),
                              "ga4": (2, ["Set up GA4 dashboards and conversion events."], ["Tracked website conversions with analytics tags."]),
                              "content": (1, ["Planned the monthly content calendar."], ["Planned what to post each week for four brands."]),
                              "budget": (2, ["Managed a monthly budget of Rs 8 lakh."], ["Looked after Rs 8 lakh of paid media every month."]),
                              "roas": (2, ["Cut cost per lead by 35%."], ["Brought the price of each enquiry down by a third."])},
                   "summary": "Digital marketer with {y} years of experience in an agency."},
}


def cv(rnd, i, role, R, plan, paraphrase):
    name = f"{FIRST[i % len(FIRST)]} {rnd.choice(LAST)}"
    city = rnd.choice(CITY_NO) if plan.get("location") == "fail" else rnd.choice(CITY_OK)
    years = plan.get("years_val", rnd.choice([3, 4, 5, 6]))
    lines = [name, f"{name.split()[0].lower()}{i}@example.com | +91 98{rnd.randint(10**7, 10**8 - 1)}",
             f"Gender: {rnd.choice(['Female', 'Male'])}", f"Date of Birth: {rnd.randint(1, 28):02d}/{rnd.randint(1, 12):02d}/{rnd.choice([1990, 1994, 1997, 1999])}",
             f"Location: {city}", "", "SUMMARY", R["summary"].format(y=years), "", "EXPERIENCE"]
    for k in plan["points"]:
        w, words, para = R["points"][k]
        lines.append("- " + (rnd.choice(para) if (paraphrase or k in plan.get("para", [])) else rnd.choice(words)))
    lines += ["", "EDUCATION", f"B.Com, {rnd.choice(['Pune University', 'Symbiosis College', 'Fergusson College'])}", "", "CERTIFICATIONS"]
    if plan.get("cert", "pass") == "pass":
        lines.append(rnd.choice(R["cert"]))
    else:
        lines.append("MS Office.")
    if plan.get("notice") is not None:
        lines.append(f"Notice period: {plan['notice']}")
    return name, "\n".join(lines)


def build(seed, n_per_role, prefix, paraphrase_share):
    rnd = random.Random(seed)
    out, top = [], {}
    for role, R in ROLES.items():
        keys = list(R["points"])
        scored = []
        for j in range(n_per_role):
            i = len(out)
            plan = {"points": rnd.sample(keys, rnd.choice([1, 2, 3, 3, 4, 5]))}
            kind = j % 10
            must = {"location": "pass", "notice": "pass", "years": "pass", "cert": "pass"}
            plan["notice"] = rnd.choice(["15 days", "immediate", "30 days", "one month"]) if role == "Accountant" else rnd.choice(["30 days", "45 days", "2 months", "immediate"])
            if kind == 1:
                plan["location"] = "fail"; must["location"] = "fail"
            elif kind == 3:
                plan["notice"] = "90 days" if role == "Accountant" else "3 months"; must["notice"] = "fail"
            elif kind == 5:
                plan["years_val"] = 1 if role == "Accountant" else 0; must["years"] = "fail" if role == "Accountant" else "fail"
            elif kind == 7:
                plan["cert"] = "fail"; must["cert"] = "fail"
            elif kind == 9:
                plan["notice"] = None; must["notice"] = "unknown"
            if role == "Accountant" and plan.get("notice") == "one month":
                must["notice"] = "pass"
            plan["para"] = [k for k in plan["points"] if rnd.random() < paraphrase_share]
            name, text = cv(rnd, i, role, R, plan, False)
            true_score = sum(R["points"][k][0] for k in plan["points"])
            cid = f"{prefix}{i + 1:02d}"
            out.append({"id": cid, "name": name, "email": f"{prefix.lower()}{i + 1:02d}@example.com", "role": role, "cv_text": text,
                        "key": {"must": must, "points": sorted(plan["points"]), "true_score": true_score}})
            if all(v == "pass" for v in must.values()):
                scored.append((true_score, -i, cid))
        scored.sort(reverse=True)
        top[role] = [c for _, _, c in scored[:5]]
    return out, top


def main():
    cvs, top = build(5505, 20, "C", 0.25)
    json.dump({"cvs": cvs, "expert_top5": top}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    h, htop = build(7707, 6, "H", 0.6)
    json.dump({"cvs": h, "expert_top5": htop}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print("main", len(cvs), top, "| holdout", len(h))


if __name__ == "__main__":
    main()
