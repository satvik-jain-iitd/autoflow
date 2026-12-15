#!/usr/bin/env python3
"""
generate.py - OPS-4 demo: 8 technicians of a home-services firm in Pune and 3 days of 40 jobs each, with planted jobs
that cannot be placed (a skill nobody has, a window before every shift, a skill whose people are all on leave).
Written before any OPS-4 run. Also writes holdout.json: a 4th day of 45 jobs with tighter windows and two people on
leave, kept unseen until the last run.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
STAFF = [("T1", "Amit", "ac_service,electrical", "09:00", "18:00", "411038", "6"), ("T2", "Bilal", "plumbing", "09:00", "18:00", "411001", "6"),
         ("T3", "Chitra", "electrical,appliance", "10:00", "19:00", "411045", "6"), ("T4", "Dev", "ac_service", "08:00", "17:00", "411057", "6"),
         ("T5", "Esha", "plumbing,carpentry", "09:00", "18:00", "411014", "5"), ("T6", "Farid", "carpentry", "10:00", "19:00", "411038", "6"),
         ("T7", "Gauri", "appliance,ac_service", "09:00", "18:00", "411001", "6"), ("T8", "Hari", "electrical,plumbing", "11:00", "20:00", "411027", "6")]
PINS = ["411038", "411001", "411045", "411057", "411014", "411027", "411004", "411052", "411021", "411048"]
SKILLS = ["ac_service", "plumbing", "electrical", "carpentry", "appliance"]
MIN = {"ac_service": [45, 60, 90], "plumbing": [30, 45, 60], "electrical": [30, 60], "carpentry": [60, 90, 120], "appliance": [45, 60]}


def staff_rows(leave):
    return [{"record_key": k, "name": n, "email": f"{n.lower()}@example.com", "phone": "", "skills": sk, "shift_start": a, "shift_end": b,
             "leave": ",".join(leave.get(k, [])), "home_pin": pin, "max_jobs": mx} for k, n, sk, a, b, pin, mx in STAFF]


def day(rnd, date, n, prefix, tight=False):
    jobs = []
    for i in range(n):
        skill = rnd.choice(SKILLS)
        start = rnd.choice([9, 10, 11, 12, 13, 14, 15, 16])
        width = rnd.choice([2, 3] if tight else [2, 3, 4])
        jobs.append({"record_key": f"{prefix}{i + 1:02d}", "date": date, "customer_name": f"Customer {prefix}{i + 1}", "customer_email": f"{prefix.lower()}{i + 1}@example.com",
                     "customer_phone": "", "address": f"{rnd.randint(1, 99)}, Lane {rnd.randint(1, 9)}, Pune", "pin": rnd.choice(PINS), "skill": skill,
                     "minutes": str(rnd.choice(MIN[skill])), "window_start": f"{start:02d}:00", "window_end": f"{min(start + width, 20):02d}:00",
                     "priority": str(rnd.choice([1, 2, 2, 3])), "assigned_to": "", "start_at": "", "end_at": "", "status": "open", "reason": "", "planned_by": "", "done_at": ""})
    return jobs


def main():
    rnd = random.Random(4404)
    days = {}
    leave = {"T2": ["2027-03-16"], "T5": ["2027-03-16"], "T8": ["2027-03-16"], "T4": ["2027-03-17"]}
    for k, date in enumerate(["2027-03-15", "2027-03-16", "2027-03-17"]):
        jobs = day(rnd, date, 37, f"D{k + 1}J")
        # Planted: a skill nobody has, a window before every shift, and (on the 16th) plumbing when every plumber is on leave.
        extra = [("gas_pipeline", "10:00", "12:00", "nobody has the skill"), ("electrical", "06:00", "07:30", "no free time inside the window"),
                 ("plumbing" if date == "2027-03-16" else "carpentry", "12:00", "15:00", "on leave" if date == "2027-03-16" else "")]
        for j, (sk, a, b, why) in enumerate(extra):
            jobs.append(dict(jobs[0], record_key=f"D{k + 1}X{j + 1}", skill=sk, minutes="60", window_start=a, window_end=b, priority="2",
                             customer_name=f"Customer X{k}{j}", customer_email=f"x{k}{j}@example.com", planted=why))
        days[date] = jobs
    json.dump({"staff": staff_rows(leave), "days": days}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    rnd = random.Random(8808)
    hleave = {"T1": ["2027-03-18"], "T7": ["2027-03-18"]}
    hd = day(rnd, "2027-03-18", 45, "D4J", tight=True)
    json.dump({"staff": staff_rows(hleave), "days": {"2027-03-18": hd}}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print("main", {d: len(j) for d, j in days.items()}, "| holdout", len(hd))


if __name__ == "__main__":
    main()
