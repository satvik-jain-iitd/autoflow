#!/usr/bin/env python3
"""
generate.py - OPS-1 demo: two datasets (a CRM and the books, the same customers kept in both) with planted differences,
duplicates and missing records, and the answer key from the field map. Written before any OPS-1 run. Also writes
holdout.json: a third dataset with other formats (landline numbers, spaces around emails, lower-case GSTINs), kept unseen
until the last run.

The map (settings.sync.maps[0]): keys email, then phone, then GSTIN; phone and email go CRM -> books; GSTIN and credit
days go books -> CRM; address goes both ways, the side changed last wins; a different name goes to a person; a CRM record
missing in the books is created there; nothing is deleted.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
C = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
FIRST = ["Asha", "Ravi", "Meera", "Kiran", "Sunil", "Nisha", "Arjun", "Pooja", "Vikram", "Divya", "Rahul", "Sneha", "Manoj", "Kavya", "Deepak",
         "Anita", "Rohit", "Lata", "Imran", "Farah", "Gopal", "Hema", "Jatin", "Komal", "Lalit", "Mona", "Naveen", "Ojas", "Prachi", "Qasim",
         "Rekha", "Sameer", "Tanvi", "Umesh", "Vandana", "Waqar", "Yamini", "Zubin", "Bhavna", "Chirag", "Esha", "Farhan", "Girish", "Ishita"]
CITY = ["Pune", "Mumbai", "Nashik", "Nagpur", "Thane", "Aurangabad", "Kolhapur", "Satara"]


def gstin(i):
    g = f"27AAB{'CDEFGHJKLMNPQRSTUVWX'[i % 20]}{'KLMNP'[i % 5]}{1000 + i:04d}{'ABCDEFGHJK'[i % 10]}1Z"
    s = 0
    for k, ch in enumerate(g):
        p = C.index(ch) * (2 if k % 2 else 1)
        s += p // 36 + p % 36
    return g + C[(36 - s % 36) % 36]


def dataset(seed, n, styles):
    rnd = random.Random(seed)
    crm, books, key = [], [], {"changes": [], "creates": [], "conflicts": [], "duplicates": [], "missing": []}
    old, new = "2027-03-01T10:00:00.000Z", "2027-03-08T10:00:00.000Z"
    plan = (["same"] * 18 + ["phone"] * 4 + ["gstin"] * 3 + ["addr_crm_newer"] * 3 + ["addr_books_newer"] * 2 + ["name"] * 2 + ["credit"] * 1
            + ["create"] * 5 + ["phone_key"] * 2 + ["dup_books"] * 1)
    plan = plan[:n]
    for i, kind in enumerate(plan):
        nm = f"{FIRST[i % len(FIRST)]} {rnd.choice(['Rao', 'Shah', 'Patil', 'Iyer', 'Khan', 'Joshi', 'Mehta', 'Kulkarni'])}"
        em = f"{FIRST[i % len(FIRST)].lower()}{i}@example.com"
        ph = f"98{rnd.randint(10**7, 10**8 - 1)}"
        g = gstin(i + seed % 50)
        city = rnd.choice(CITY)
        a = {"record_key": f"CRM-{i + 1:03d}", "name": nm, "email": em, "phone": ph, "gstin": g, "address": f"{rnd.randint(1, 99)} MG Road, {city}",
             "credit_days": "30", "updated_at": old, "synced_at": ""}
        b = {"record_key": f"BK-{i + 1:03d}", "source_key": a["record_key"], "name": nm, "email": em, "phone": ph, "gstin": g, "address": a["address"],
             "credit_days": "30", "updated_at": old, "synced_at": ""}
        st = styles(rnd, i)
        b["email"] = st.get("email", lambda x: x)(b["email"])
        b["phone"] = st.get("phone", lambda x: x)(b["phone"])
        b["gstin"] = st.get("gstin", lambda x: x)(b["gstin"])
        if kind == "phone":
            b["phone"] = f"97{rnd.randint(10**7, 10**8 - 1)}"
            key["changes"].append(["target", b["record_key"], "phone", a["phone"]])
        elif kind == "gstin":
            a["gstin"] = "" if i % 2 else gstin(i + 400)
            key["changes"].append(["source", a["record_key"], "gstin", b["gstin"]])
        elif kind == "addr_crm_newer":
            a["address"] = f"{rnd.randint(100, 199)} FC Road, {city}"
            a["updated_at"] = new
            key["changes"].append(["target", b["record_key"], "address", a["address"]])
        elif kind == "addr_books_newer":
            b["address"] = f"{rnd.randint(200, 299)} JM Road, {city}"
            b["updated_at"] = new
            key["changes"].append(["source", a["record_key"], "address", b["address"]])
        elif kind == "name":
            b["name"] = nm + " (HUF)"
            key["conflicts"].append([a["record_key"], "name"])
        elif kind == "credit":
            b["credit_days"] = "45"
            key["changes"].append(["source", a["record_key"], "credit_days", "45"])
        elif kind == "create":
            b = None
            key["creates"].append("BK-" + a["record_key"])
        elif kind == "phone_key":
            b["email"] = f"accounts{i}@example.com"   # a different email: found by phone; the email goes CRM -> books
            key["changes"].append(["target", b["record_key"], "email", a["email"]])
        elif kind == "dup_books":
            b2 = dict(b, record_key=f"BK-{i + 1:03d}X", name=nm + " Accounts")
            books.append(b2)
            key["duplicates"].append(a["record_key"])
        crm.append(a)
        if b:
            books.append(b)
    # Two CRM records with the same email and no books record: both are duplicates, nothing is created.
    e = "twin@example.com"
    crm += [{"record_key": "CRM-T1", "name": "Twin One", "email": e, "phone": "", "gstin": "", "address": "Pune", "credit_days": "", "updated_at": old, "synced_at": ""},
            {"record_key": "CRM-T2", "name": "Twin One", "email": e.upper(), "phone": "9811111111", "gstin": "", "address": "Pune", "credit_days": "", "updated_at": old, "synced_at": ""}]
    key["duplicates"] += ["CRM-T1", "CRM-T2"]
    # Books records nobody has in the CRM: reported, never deleted.
    for j in range(3):
        books.append({"record_key": f"BK-OLD{j}", "source_key": "", "name": f"Old Customer {j}", "email": f"old{j}@example.com", "phone": f"91{j}0000000{j}",
                      "gstin": "", "address": "Pune", "credit_days": "15", "updated_at": old, "synced_at": ""})
        key["missing"].append(f"BK-OLD{j}")
    return {"crm": crm, "books": books, "key": key}


def plain(rnd, i):
    return {"email": (lambda x: x.upper()) if i % 7 == 3 else (lambda x: x), "phone": (lambda x: "+91 " + x[:5] + " " + x[5:]) if i % 5 == 2 else (lambda x: x)}


def other_formats(rnd, i):
    return {"email": (lambda x: "  " + x.title() + " ") if i % 3 == 0 else (lambda x: x),
            "phone": (lambda x: "0" + x) if i % 4 == 1 else (lambda x: x[:3] + "-" + x[3:6] + "-" + x[6:]) if i % 4 == 2 else (lambda x: x),
            "gstin": (lambda x: x.lower()) if i % 5 == 0 else (lambda x: x)}


def main():
    sets = {"D1": dataset(101, 41, plain), "D2": dataset(202, 35, plain)}
    json.dump(sets, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    json.dump({"D3": dataset(303, 41, other_formats)}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    for k, v in list(sets.items()) + [("D3", json.load(open(os.path.join(HERE, "holdout.json")))["D3"])]:
        print(k, "crm", len(v["crm"]), "books", len(v["books"]), {x: len(y) for x, y in v["key"].items()})


if __name__ == "__main__":
    main()
