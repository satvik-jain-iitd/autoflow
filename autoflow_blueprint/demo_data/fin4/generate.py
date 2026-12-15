#!/usr/bin/env python3
"""
generate.py - FIN-4 demo: open invoices for 30 customers and a 120-line bank statement (HDFC-style columns) with planted
cases, plus the answer key. Written before any FIN-4 run. Also writes holdout.json: 40 lines in another bank's layout
(ICICI-style columns, debit lines mixed in, other narration styles), kept unseen until the last run.

Planted in the 120: 45 exact with the invoice number, 15 exact with the payer's name only, 10 TDS-short with the number,
5 TDS-short with the name only, 12 gateway lines net of the 2% + GST fee, 6 transfers for two invoices with both numbers,
4 transfers for two invoices with the name only, 6 where two invoices of the customer have the same amount, 4 part
payments with the number, 13 lines that are not customer payments (interest, refunds, cash, unknown payers).
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["Acme Trading", "Bharat Steel", "Chetan Foods", "Deepak Motors", "Esha Dental Clinic", "Ganga Textiles", "Harsh Logistics",
         "Indus Pharma", "Jyoti Electricals", "Kamal Builders", "Lotus Hotels", "Mehra Exports", "Nirmal Agro", "Orbit Software",
         "Pooja Jewellers", "Quality Packaging", "Ravi Hardware", "Sagar Seafoods", "Tara Fashions", "Uday Ceramics", "Vasant Dairy",
         "Wadia Plastics", "Yash Paints", "Zenith Tours", "Arora Garments", "Bansal Rice Mills", "Coastal Fisheries", "Divya Opticals",
         "Everest Cement", "Falcon Security"]
IFSC = ["HDFC0000123", "ICIC0001020", "SBIN0004567", "UTIB0000999", "KKBK0000654"]


def money(x):
    return round(x + 1e-9, 2)


def build_invoices(rnd, prefix, start):
    inv, n = [], start
    for ci, name in enumerate(NAMES):
        for j in range(rnd.choice([4, 5, 5, 6, 6])):
            taxable = rnd.choice([5000, 8000, 10000, 12500, 15000, 20000, 25000, 40000, 50000, 75000, 2500, 3500]) + rnd.choice([0, 0, 500, 1250])
            amount = money(taxable * 1.18)
            n += 1
            no = f"{prefix}-{n}" if n % 3 else f"MC/27-28/{n:04d}"
            inv.append({"record_key": f"I{n}", "invoice_no": no, "customer_key": f"C{ci:02d}", "customer_name": name, "customer_email": f"c{ci:02d}@example.com",
                        "customer_type": "business", "amount": f"{amount:.2f}", "currency": "INR", "issue_date": "2027-02-0%d" % (1 + j % 9), "due_date": "2027-03-0%d" % (1 + j % 9),
                        "status": "open", "paid_amount": "0", "taxable": f"{taxable:.2f}", "last_stage": "0"})
    return inv


def narr_ref(rnd, name, no, style):
    up = name.upper()
    digits = no.split("-")[-1].split("/")[-1]
    return [f"NEFT CR-{rnd.choice(IFSC)}-{up}-{no}",
            f"UPI/{rnd.randint(10**11, 10**12 - 1)}/{up}/PAYMENT FOR {no}",
            f"IMPS-{rnd.randint(10**11, 10**12 - 1)}-{up}-INV {digits}",
            f"RTGS {up} BILL NO {no}"][style % 4]


def narr_name(rnd, name, style):
    up = name.upper()
    return [f"NEFT CR-{rnd.choice(IFSC)}-{up}", f"UPI/{rnd.randint(10**11, 10**12 - 1)}/{up}/NA", f"IMPS-{rnd.randint(10**11, 10**12 - 1)}-{up}", f"RTGS-{up}"][style % 4]


def tds_for(rnd, inv):
    rate = rnd.choice([10, 2])
    return rate, money(float(inv["taxable"]) * rate / 100)


def main_set():
    rnd = random.Random(4402)
    inv = build_invoices(rnd, "INV", 2700)
    by_cust = {}
    for I in inv:
        by_cust.setdefault(I["customer_name"], []).append(I)
    used = set()

    def take(pred=lambda I: True):
        cands = [I for I in inv if I["record_key"] not in used and pred(I)]
        I = rnd.choice(cands)
        used.add(I["record_key"])
        return I

    def unique_amount(I):  # this customer has no other open invoice with the same amount
        return sum(1 for J in by_cust[I["customer_name"]] if J["amount"] == I["amount"]) == 1

    lines = []

    def add(cat, narration, amount, keys, sure):
        lines.append({"cat": cat, "narration": narration, "amount": money(amount), "keys": keys, "sure": sure})
    for i in range(45):
        I = take()
        add("exact_ref", narr_ref(rnd, I["customer_name"], I["invoice_no"], i), float(I["amount"]), [I["record_key"]], True)
    for i in range(15):
        I = take(unique_amount)
        add("exact_name", narr_name(rnd, I["customer_name"], i), float(I["amount"]), [I["record_key"]], True)
    for i in range(10):
        I = take()
        rate, t = tds_for(rnd, I)
        add("tds_ref", narr_ref(rnd, I["customer_name"], I["invoice_no"], i), float(I["amount"]) - t, [I["record_key"]], True)
    for i in range(5):
        I = take(unique_amount)
        rate, t = tds_for(rnd, I)
        add("tds_name", narr_name(rnd, I["customer_name"], i), float(I["amount"]) - t, [I["record_key"]], True)
    for i in range(12):
        I = take()
        net = money(float(I["amount"]) * (1 - 0.02 * 1.18))
        nar = f"RAZORPAY SETTLEMENT setl_{rnd.randint(10**9, 10**10)} {I['invoice_no']}" if i < 8 else f"RZP PAYOUT {I['customer_name'].upper()} pay_{rnd.randint(10**9, 10**10)}"
        add("fee", nar, net, [I["record_key"]], True)
    for i in range(6):
        I = take()
        J = take(lambda J: J["customer_name"] == I["customer_name"]) if any(J["customer_name"] == I["customer_name"] and J["record_key"] not in used for J in inv) else take()
        add("multi_ref", f"NEFT CR-{rnd.choice(IFSC)}-{I['customer_name'].upper()}-{I['invoice_no']} {J['invoice_no']}", float(I["amount"]) + float(J["amount"]), [I["record_key"], J["record_key"]], True)
    for i in range(4):
        cust = rnd.choice([c for c in by_cust if sum(1 for J in by_cust[c] if J["record_key"] not in used) >= 2])
        free = [J for J in by_cust[cust] if J["record_key"] not in used][:2]
        for J in free:
            used.add(J["record_key"])
        add("multi_name", narr_name(rnd, cust, i), float(free[0]["amount"]) + float(free[1]["amount"]), [J["record_key"] for J in free], False)
    # Two invoices of one customer with the same amount: a payment with the name only cannot say which.
    for i in range(6):
        cust = NAMES[i * 4 % len(NAMES)]
        k = len(inv) + 1
        taxable = 9000.0 + i * 100
        pair = []
        for z in range(2):
            n = 2900 + i * 2 + z
            I = {"record_key": f"I{n}", "invoice_no": f"INV-{n}", "customer_key": "CX", "customer_name": cust, "customer_email": "x@example.com", "customer_type": "business",
                 "amount": f"{money(taxable * 1.18):.2f}", "currency": "INR", "issue_date": "2027-02-10", "due_date": "2027-03-10", "status": "open", "paid_amount": "0",
                 "taxable": f"{taxable:.2f}", "last_stage": "0"}
            inv.append(I)
            by_cust.setdefault(cust, []).append(I)
            used.add(I["record_key"])
            pair.append(I)
        add("ambiguous", narr_name(rnd, cust, i), float(pair[0]["amount"]), [p["record_key"] for p in pair], False)
    for i in range(4):
        I = take()
        add("partial_ref", narr_ref(rnd, I["customer_name"], I["invoice_no"], i), money(float(I["amount"]) * rnd.choice([0.5, 0.4, 0.6, 0.3])), [I["record_key"]], False)
    others = ["INT.PD:01-02-2027 TO 28-02-2027", "CASH DEPOSIT BY SELF", "NEFT CR-SBIN0001-OFFICE DEPOT-REFUND", "UPI/556677/RAHUL K/NA",
              "IMPS-889900-UNKNOWN SENDER", "REV-CHG-SMS ALERT", "NEFT CR-HDFC0000123-SHARMA FAMILY TRUST", "CHQ DEP 001245 CLEARING",
              "UPI/112233/PRIYA M/RENT SHARE", "NEFT-GST REFUND CBIC", "RTGS SUNSHINE INDUSTRIES ADV", "IMPS-77001-MAHESH TRADERS", "UPI/998877/ZOMATO REFUND"]
    for i, o in enumerate(others):
        add("not_customer", o, rnd.choice([123.45, 5000, 2400, 760, 15000, 11, 25000, 8000, 1500, 3270, 50000, 4321, 239]), [], False)
    rnd.shuffle(lines)
    rows = []
    for k, l in enumerate(lines):
        d = 1 + k // 5
        rows.append({"Date": f"{d:02d}/03/27", "Narration": l["narration"], "Chq./Ref.No.": f"{rnd.randint(10**11, 10**12 - 1)}", "Value Dt": f"{d:02d}/03/27",
                     "Withdrawal Amt.": "", "Deposit Amt.": f"{l['amount']:,.2f}", "Closing Balance": "",
                     "_key": {"cat": l["cat"], "invoices": l["keys"], "sure": l["sure"]}})
    return inv, rows


def holdout_set():
    rnd = random.Random(9911)
    inv = build_invoices(rnd, "BL", 5100)
    used = set()

    def take():
        I = rnd.choice([I for I in inv if I["record_key"] not in used])
        used.add(I["record_key"])
        return I
    rows = []

    def add(cat, desc, credit, keys, sure, debit=""):
        rows.append({"Transaction Date": f"{rnd.randint(1, 28):02d}-Mar-2027", "Value Date": "", "Description": desc, "Ref No./Cheque No.": str(rnd.randint(10**6, 10**7)),
                     "Debit": debit, "Credit": f"{credit:.2f}" if credit else "", "Balance": "", "_key": {"cat": cat, "invoices": keys, "sure": sure}})
    for i in range(14):
        I = take()
        no = I["invoice_no"]
        style = i % 3
        desc = [f"BY TRANSFER-NEFT*{rnd.choice(IFSC)}*N{rnd.randint(10**5, 10**6)}*{I['customer_name'].upper()}*{no.replace('-', '/')}",
                f"UPI-{I['customer_name'].upper().replace(' ', '')}-{I['customer_name'].split()[0].lower()}@okhdfc-{no}",
                f"MMT/IMPS/{rnd.randint(10**11, 10**12)}/{no}/{I['customer_name'].upper()}"][style]
        add("exact_ref", desc, float(I["amount"]), [I["record_key"]], True)
    for i in range(6):
        I = take()
        desc = [f"BY TRANSFER-NEFT*{rnd.choice(IFSC)}*{I['customer_name'].upper()} PVT LTD", f"NEFT-{I['customer_name'].upper()}-PAYMENT",
                f"UPI-{I['customer_name'].upper().replace(' ', '')}-pay"][i % 3]
        add("exact_name", desc, float(I["amount"]), [I["record_key"]], True)
    for i in range(6):
        I = take()
        rate, t = tds_for(rnd, I)
        add("tds_ref", f"BY TRANSFER-RTGS*{I['customer_name'].upper()}*{I['invoice_no']} LESS TDS", float(I["amount"]) - t, [I["record_key"]], True)
    for i in range(4):
        I = take()
        add("fee", f"RAZORPAY SOFTWARE PVT LTD SETTLEMENT {I['invoice_no']}", money(float(I["amount"]) * (1 - 0.02 * 1.18)), [I["record_key"]], True)
    for i in range(5):
        add("not_customer", ["INTEREST CREDIT", "BY CASH", "NEFT-INCOME TAX REFUND", "UPI-AMAZON-REFUND", "BY TRANSFER-SALARY ADVANCE RETURN"][i], rnd.choice([310.0, 20000.0, 4500.0, 799.0, 10000.0]), [], False)
    for i in range(5):
        add("debit", ["TO TRANSFER-RENT", "ATM WDL", "NEFT-VENDOR PAYMENT", "GST PAYMENT", "SALARY"][i], 0, [], False, debit=f"{rnd.randint(1000, 90000)}.00")
    rnd.shuffle(rows)
    return inv, rows


def main():
    inv, rows = main_set()
    json.dump({"invoices": inv, "lines": rows}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    hinv, hrows = holdout_set()
    json.dump({"invoices": hinv, "lines": hrows}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    from collections import Counter
    print("main", len(inv), "invoices", len(rows), "lines", Counter(r["_key"]["cat"] for r in rows))
    print("holdout", len(hinv), "invoices", len(hrows), "lines", Counter(r["_key"]["cat"] for r in hrows))


if __name__ == "__main__":
    main()
