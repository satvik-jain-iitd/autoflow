#!/usr/bin/env python3
"""
FIN-3 demo dataset: 30 clients of an accounting firm with planted uploads, for install/replay_fin3.py.

24 clients send monthly documents for June 2027 (12 GST-registered, 12 business), 6 salaried clients send yearly
documents for FY 2026-27. Each client has an upload plan: which files arrive on which day of July, with the text the
file would give. Planted problems: a statement for the wrong month, a photo with no text, a locked PDF, a file that fits
no item, a file without a date. Each file carries what the check should say. Seeded, so it is the same every time.
"""
import json
import os
import random
from collections import Counter

rng = random.Random(2031)
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["Kumar Traders", "Shah Textiles", "Iyer Foods", "Mehta Prints", "Khan Logistics", "Patil Agro", "Nair Motors", "Joshi Steel",
         "Das Pharma", "Gill Exports", "Rao Builders", "Sinha Electricals", "Bose Fabrics", "Kapoor Tiles", "Verma Plastics",
         "Reddy Spices", "Menon Clinics", "Pillai Cafe", "Ghosh Studios", "Arora Garments", "Chawla Hardware", "Bajaj Bakers",
         "Malhotra Tours", "Saxena Labs", "Asha Rao", "Ben Thomas", "Chitra Iyer", "Dev Mehta", "Esha Nair", "Farhan Khan"]
ITEMS = {"gst": ["bank_statement", "sales_invoices", "purchase_invoices", "gstr_2b"],
         "business": ["bank_statement", "sales_invoices", "expense_bills"],
         "salaried": ["form_16", "bank_statement", "investment_proofs"]}


def text_for(item, period, wrong=False):
    """Text a real file would give. wrong=True puts its dates one period earlier."""
    if period == "2027-06":
        m, y, mon, prev = ("05", "2027", "May", "2027-05") if wrong else ("06", "2027", "June", "2027-06")
        last = "31" if wrong else "30"
        return {
            "bank_statement": f"HDFC Bank Statement of Account. Statement period 01/{m}/{y} to {last}/{m}/{y}. 03/{m}/{y} NEFT receipt 45,000.00. "
                              f"12/{m}/{y} Rent paid 18,000.00. 21/{m}/{y} GST payment 9,450.00. Closing balance 1,02,340.00.",
            "sales_invoices": f"Sales register for {mon} {y}. Tax invoice 101 dated 04/{m}/{y}, Tax invoice 102 dated 18/{m}/{y}. Total 2,36,000.00.",
            "purchase_invoices": f"Purchase register for {mon} {y}. Supplier bill 7781 dated 06/{m}/{y}. Supplier bill 7790 dated 22/{m}/{y}.",
            "gstr_2b": f"GSTR-2B Auto-drafted ITC Statement. Tax period {mon} {y}. Generated on 14/{'06' if wrong else '07'}/{y}.",
            "expense_bills": f"Electricity bill for {mon} {y}. Bill date 10/{m}/{y}. Amount due 6,120.00. Rent receipt dated 01/{m}/{y}.",
        }[item]
    # FY 2026-27 (April 2026 to March 2027); wrong = FY 2025-26
    a, b = ("2025", "2026") if wrong else ("2026", "2027")
    return {
        "form_16": f"FORM NO. 16. Certificate under section 203 of the Income-tax Act. Period with the employer 01-Apr-{a} to 31-Mar-{b}.",
        "bank_statement": f"SBI Statement of Account. From 01/04/{a} to 31/03/{b}. 30/04/{a} Salary credit. 30/09/{a} Salary credit. 31/01/{b} Salary credit.",
        "investment_proofs": f"PPF passbook. Deposit 12/05/{a} 50,000.00. Deposit 03/01/{b} 50,000.00. ELSS statement dated 15/02/{b}.",
    }[item]


def nice(item):
    return {"bank_statement": "bank statement", "sales_invoices": "sales invoices", "purchase_invoices": "purchase invoices",
            "gstr_2b": "GSTR-2B", "expense_bills": "expense bills", "form_16": "Form 16", "investment_proofs": "investment proofs"}[item]


def good(item, period, generic=False):
    name = f"scan_{rng.randint(1000, 9999)}.pdf" if generic else f"{'June' if period == '2027-06' else 'FY26-27'} {nice(item)}.pdf"
    return {"name": name, "text": text_for(item, period), "want_item": item, "want": "received"}


KINDS = [("all_at_once", 8), ("part_then_rest", 6), ("wrong_period", 4), ("unreadable_photo", 3), ("locked_pdf", 2),
         ("never_uploads", 3), ("unknown_file", 2), ("no_date", 2)]


def main():
    kinds = [k for k, n in KINDS for _ in range(n)]
    rng.shuffle(kinds)
    types = ["gst"] * 12 + ["business"] * 12 + ["salaried"] * 6
    clients, plans = [], []
    for i, (name, ctype, kind) in enumerate(zip(NAMES, types, kinds), 1):
        period = "FY 2026-27" if ctype == "salaried" else "2027-06"
        key = f"C-DEMO-{i:03d}"
        clients.append({"record_key": key, "name": name, "email": f"office.{i}@example.com", "phone": "", "client_type": ctype,
                        "period_type": "yearly" if ctype == "salaried" else "monthly", "active": "true"})
        items = ITEMS[ctype]
        up = []  # [{day, files}]
        if kind == "all_at_once":
            up.append({"day": rng.choice([1, 2]), "files": [good(it, period, generic=(j == 1)) for j, it in enumerate(items)]})
        elif kind == "part_then_rest":
            up.append({"day": 2, "files": [good(it, period) for it in items[:2]]})
            up.append({"day": rng.choice([6, 8]), "files": [good(it, period) for it in items[2:]]})
        elif kind == "wrong_period":
            bad = {"name": f"{nice(items[0])}.pdf", "text": text_for(items[0], period, wrong=True), "want_item": items[0], "want": "flagged", "bad": "wrong period"}
            up.append({"day": 2, "files": [bad] + [good(it, period) for it in items[1:]]})
            up.append({"day": 6, "files": [good(items[0], period)]})
        elif kind == "unreadable_photo":
            up.append({"day": 3, "files": [{"name": f"IMG_{rng.randint(1000, 9999)}.jpg", "text": "", "want_item": "", "want": "flagged", "bad": "unreadable"}]
                       + [good(it, period) for it in items[1:]]})
            if i % 2:
                up.append({"day": 7, "files": [good(items[0], period)]})
        elif kind == "locked_pdf":
            up.append({"day": 2, "files": [{"name": f"{nice(items[0])}.pdf", "text": "", "locked": True, "want_item": items[0], "want": "flagged", "bad": "locked"}]
                       + [good(it, period) for it in items[1:]]})
            up.append({"day": 5, "files": [good(items[0], period)]})
        elif kind == "unknown_file":
            up.append({"day": 2, "files": [good(it, period) for it in items]
                       + [{"name": "notes.pdf", "text": "Please find attached the papers we discussed on the phone call last week.", "want_item": "", "want": "review"}]})
        elif kind == "no_date":
            nd = {"name": f"{nice(items[1])}.pdf", "text": "Tax invoice to Bajaj Bakers. Quantity 40 boxes. Total 11,800.00. Thank you for your business."
                  if items[1] != "bank_statement" else "SBI Statement of Account. Salary credits as per records. Balance carried forward.",
                  "want_item": items[1], "want": "review"}
            up.append({"day": 3, "files": [good(items[0], period), nd] + [good(it, period) for it in items[2:]]})
        plans.append({"client": key, "kind": kind, "period": period, "items": items, "uploads": up})
    data = {"request_day": "2027-07-01", "end_day": "2027-07-12", "chase_time_ist": "11:05", "request_time_ist": "10:55",
            "upload_time_ist": "14:00", "reminder_days": [3, 6, 9], "escalate_days_before": 2,
            "deadlines": {"2027-06": "2027-07-07", "FY 2026-27": "2027-07-10"}, "clients": clients, "plans": plans}
    json.dump(data, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    print(f"wrote {len(clients)} clients, {sum(len(u['files']) for p in plans for u in p['uploads'])} files")
    print(dict(Counter(kinds)))


if __name__ == "__main__":
    main()
