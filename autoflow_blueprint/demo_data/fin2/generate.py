#!/usr/bin/env python3
"""
generate.py - 50 demo supplier bills for FIN-2 (typed, and scanned = text with OCR mistakes), the supplier table, and
the answer key. Written before any FIN-2 run. Also writes holdout.json: 15 bills in three layouts the main set never
uses, kept unseen until the last run.

Planted in the 50: 6 duplicates (some with the number written differently), 6 sum mismatches (4 totals off, 2 item rows
that do not add up), 3 quotations or pro formas, 2 GSTINs with a wrong check digit, 1 future date, 1 bill older than
180 days, 4 bills from new suppliers, 10 bills above the Rs 50,000 approval limit. 13 bills are scans (OCR text).
Business: Kaveri Home Store, Pune (GSTIN 27AAKCK4821M1Z4, a demo value). All names are made up.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
C = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
OWN = "27AAKCK4821M1Z4"
LIMIT = 50000


def check(g14):
    s = 0
    for i, ch in enumerate(g14):
        p = C.index(ch) * (2 if i % 2 else 1)
        s += p // 36 + p % 36
    return C[(36 - s % 36) % 36]


def gstin(state, pan5, digits, last):
    g = f"{state}{pan5}{digits}{last}1Z"
    return g + check(g)


def bad(g):
    return g[:14] + C[(C.index(g[14]) + 7) % 36]


SUP = [  # key, name, gstin, account, msme, agreement, terms, tds_rate, goods
    ("S1", "Shree Ganesh Textiles", gstin("27", "AAGFS", "4410", "K"), "5010 Purchases - stock", "yes", "yes", 60, "", True),
    ("S2", "Deccan Cotton Mills", gstin("27", "AABCD", "7721", "M"), "5010 Purchases - stock", "yes", "", 30, "", True),
    ("S3", "Jaipur Prints Pvt Ltd", gstin("08", "AACCJ", "3307", "P"), "5010 Purchases - stock", "", "", 30, "", True),
    ("S4", "Airlink Broadband", gstin("27", "AAFCA", "9012", "B"), "6130 Telephone and internet", "", "", 15, "", False),
    ("S5", "Swift Courier Services", gstin("27", "ABHFS", "5561", "C"), "6140 Freight and courier", "", "", 7, "2", False),
    ("S6", "Om Sai Repairs", gstin("27", "BQRPS", "2290", "D"), "6150 Repairs and maintenance", "yes", "", 30, "", False),
    ("S7", "Print Point Stationers", gstin("27", "AAKFP", "6634", "E"), "6160 Printing and stationery", "", "", 30, "", False),
    ("S8", "Lakshmi Furnishings", gstin("29", "AADFL", "1185", "F"), "5010 Purchases - stock", "yes", "yes", 45, "", True),
    ("S9", "CloudBooks Software", gstin("29", "AAICC", "8843", "G"), "6180 Software subscriptions", "", "", 30, "", False),
    ("S10", "Patil and Associates", gstin("27", "AAKFP", "3378", "H"), "6170 Professional fees", "", "", 15, "10", False),
]
NEW = [  # not in the supplier table
    ("N1", "Royal Curtains House", gstin("27", "AAPFR", "4456", "J"), "5010 Purchases - stock", True, ["Curtain fabric blackout", "Curtain rings brass"]),
    ("N2", "Metro Movers Transport", gstin("06", "AAMFM", "7789", "L"), "6140 Freight and courier", False, ["Transport charges Delhi to Pune"]),
    ("N3", "Bright Sparks Electricals", gstin("27", "ACBPB", "1123", "N"), "6150 Repairs and maintenance", False, ["Repair of shop lighting"]),
    ("N4", "Sunrise Cushion Works", gstin("24", "AASFS", "6612", "Q"), "5010 Purchases - stock", True, ["Cushion covers 16x16"]),
]
GOODS = ["Cotton bedsheet double", "Bath towel 500 GSM", "Curtain fabric jacquard", "Cushion cover printed", "Cotton yarn 40s",
         "Table runner", "Quilt cover single", "Door mat coir", "Kitchen towel set", "Pillow cover pair"]
SERV = {"S4": ["Broadband plan 300 Mbps"], "S5": ["Courier charges, 14 parcels", "Express shipping, 6 parcels"],
        "S6": ["Repair of sewing machine", "AMC for display lights"], "S7": ["Printing of visiting cards", "A4 paper and toner"],
        "S9": ["Billing software subscription, 12 months"], "S10": ["Professional fees, GST filing March"]}
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def inr(v):  # Indian grouping: 1,23,456.00
    neg = v < 0
    v = abs(v)
    whole, frac = f"{v:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return ("-" if neg else "") + whole + "." + frac


def amounts(rnd, items, rate, inter):
    taxable = round(sum(a for _, _, _, a in items), 2)
    if inter:
        igst, cgst, sgst = round(taxable * rate / 100, 2), 0.0, 0.0
    else:
        igst, cgst = 0.0, round(taxable * rate / 200, 2)
        sgst = cgst
    gross = round(taxable + cgst + sgst + igst, 2)
    total = float(round(gross))
    return dict(taxable=taxable, cgst=cgst, sgst=sgst, igst=igst, round_off=round(total - gross, 2), total=total)


def make_items(rnd, pool, target):
    items, n = [], rnd.randint(1, 3)
    for i in range(n):
        d = rnd.choice(pool)
        qty = rnd.choice([1, 2, 5, 10, 12, 20, 25, 40, 50])
        rate = round(target / n / qty / 5) * 5 or 5
        items.append((d, qty, float(rate), round(qty * rate, 2)))
    return items


def layout(kind, s, no, d, items, a, rate, inter, quote=False, due=None):
    y, m, dd = d
    if kind == 1:  # Tally-like
        L = ["TAX INVOICE" if not quote else "PROFORMA INVOICE", s["name"], "Plot 14, MIDC Bhosari, Pune" if s["gstin"][:2] == "27" else "Industrial Area",
             f"GSTIN/UIN: {s['gstin']}", f"Invoice No.: {no}    Dated: {dd:02d}-{MON[m-1]}-{str(y)[2:]}",
             "Buyer: Kaveri Home Store, FC Road, Pune", f"GSTIN: {OWN}", "Sl Description Qty Rate Amount"]
        L += [f"{i+1} {dsc} {q} pcs {inr(r)} {inr(amt)}" for i, (dsc, q, r, amt) in enumerate(items)]
        L += [f"Taxable Value {inr(a['taxable'])}"]
        L += [f"IGST @ {rate}% {inr(a['igst'])}"] if inter else [f"CGST @ {rate/2:g}% {inr(a['cgst'])}", f"SGST @ {rate/2:g}% {inr(a['sgst'])}"]
        L += [f"Round Off {inr(a['round_off'])}", f"Total {inr(a['total'])}", "Amount in words: as above", "E. & O.E."]
    elif kind == 2:  # modern online template
        L = [s["name"], f"GSTIN {s['gstin']}", "QUOTATION" if quote else "INVOICE", f"Invoice # {no}",
             f"Invoice Date: {dd:02d}/{m:02d}/{y}", f"Due Date: {due[2]:02d}/{due[1]:02d}/{due[0]}" if due else "Terms: 30 days",
             f"Bill To: Kaveri Home Store (GSTIN {OWN})", "# Item Qty Price Amount"]
        L += [f"{i+1}. {dsc} {q} {inr(r)} {inr(amt)}" for i, (dsc, q, r, amt) in enumerate(items)]
        L += [f"Sub Total {inr(a['taxable'])}"]
        L += [f"IGST {rate}% {inr(a['igst'])}"] if inter else [f"CGST {rate/2:g}% {inr(a['cgst'])}", f"SGST {rate/2:g}% {inr(a['sgst'])}"]
        if a["round_off"]:
            L += [f"Rounding Off {inr(a['round_off'])}"]
        L += [f"Grand Total ₹{inr(a['total'])}", "Thank you for your business"]
    elif kind == 3:  # service bill, no item serials
        L = [s["name"], f"Bill No: {no}", f"Bill Date: {LONG[m-1]} {dd}, {y}", f"GSTIN: {s['gstin']}", f"Customer: Kaveri Home Store GSTIN {OWN}",
             "Description: " + "; ".join(dsc for dsc, _, _, _ in items), f"Amount before tax {inr(a['taxable'])}"]
        L += [f"IGST {rate}% {inr(a['igst'])}"] if inter else [f"CGST {rate/2:g}% {inr(a['cgst'])}", f"SGST {rate/2:g}% {inr(a['sgst'])}"]
        if a["round_off"]:
            L += [f"Round off {inr(a['round_off'])}"]
        L += [f"Total Amount Payable Rs. {inr(a['total'])}", "Pay by NEFT to the account on file."]
    else:  # small trader cash memo style
        L = [("ESTIMATE" if quote else "TAX INVOICE"), f"M/s {s['name']}", f"GSTIN : {s['gstin']}", f"Bill No : {no}", f"Date : {dd}.{m}.{y}",
             f"To : Kaveri Home Store  GSTIN {OWN}"]
        L += [f"{i+1} {dsc} {q}x{r:g} {inr(amt)}" for i, (dsc, q, r, amt) in enumerate(items)]
        L += [f"Taxable Amt {inr(a['taxable'])}"]
        L += [f"IGST {inr(a['igst'])}"] if inter else [f"CGST {inr(a['cgst'])}", f"SGST {inr(a['sgst'])}"]
        L += [f"Net Amount Rs {inr(a['total'])}/-"]
    return "\n".join(L)


def scan(rnd, text):
    """OCR mistakes a cheap scan makes: letters for digits in labels, a lost colon, extra spaces, a 0 read as O once."""
    t = text.replace("Invoice", "lnvoice").replace("No.", "N0.").replace("No :", "N0 :").replace("Total", "T0tal").replace("GSTIN", "GSTlN")
    t = t.replace(": ", "  ", 1)
    lines = t.split("\n")
    i = rnd.randrange(len(lines))
    lines[i] = lines[i] + "  "
    out = "\n".join(lines)
    if rnd.random() < 0.5:  # one zero inside an item amount read as the letter O
        for k, ln in enumerate(lines):
            if ln[:2].strip().rstrip(".").isdigit() and "0." in ln:
                lines[k] = ln.replace("0.", "O.", 1)
                break
        out = "\n".join(lines)
    return out


def build(seed, n_bills, plan, layouts, start_day):
    rnd = random.Random(seed)
    sup = [dict(key=k, name=nm, gstin=g, account=acc, msme=ms, agreement=ag, terms=t, tds=td, goods=gd) for k, nm, g, acc, ms, ag, t, td, gd in SUP]
    bills, made, day = [], [], start_day
    for i, kind in enumerate(plan):
        day += rnd.choice([0, 1, 1, 2])
        y, m, d = 2027, 3 if day <= 31 else 4, day if day <= 31 else day - 31
        if kind == "dup":
            src = made[rnd.randrange(len(made))]
            no = src["truth"]["bill_no"]
            alt = no.replace("/", "-") if "/" in no else no.replace("-", "/") if "-" in no else no
            text = src["text"].replace(no, alt) if i % 2 else src["text"]
            bills.append({"id": f"B{i+1:03d}", "file": f"bill_{i+1:03d}.pdf", "text": text, "now_day": day,
                          "truth": dict(src["truth"], planted="duplicate", duplicate_of=src["id"], expect="duplicate", bill_no=alt if i % 2 else no)})
            continue
        if kind == "new":
            k, nm, g, acc, gd, pool = NEW[len([b for b in bills if b["truth"].get("planted") == "new supplier"])]
            s = dict(key="", name=nm, gstin=g, account=acc, msme="", agreement="", terms=30, tds="", goods=gd)
        else:
            s = rnd.choice(sup)
            pool = GOODS if s["goods"] else SERV[s["key"]]
        inter = s["gstin"][:2] != "27"
        rate = rnd.choice([5, 12]) if s["goods"] else 18
        big = kind in ("big", "big_flag")
        target = rnd.uniform(52000, 140000) if big else rnd.uniform(1500, 42000) if s["goods"] else rnd.uniform(800, 9000)
        items = make_items(rnd, pool, target / (1 + rate / 100))
        a = amounts(rnd, items, rate, inter)
        if big and a["total"] <= LIMIT:
            items = [(dd_, q * 3, r, round(q * 3 * r, 2)) for dd_, q, r, _ in items]
            a = amounts(rnd, items, rate, inter)
        if not big and a["total"] > LIMIT:
            items = items[:1]
            a = amounts(rnd, items, rate, inter)
        no = rnd.choice([f"INV-{rnd.randint(100, 9999):04d}", f"{s['name'][:2].upper()}/{y % 100}-{(y % 100)+1}/{rnd.randint(1, 999):03d}",
                         f"{rnd.randint(1000, 99999)}", f"GST/{rnd.randint(10, 999)}"])
        bd = (y, m, d)
        planted, expect = "", "draft"
        lay = layouts[i % len(layouts)] if s["goods"] or kind == "new" else 3
        printed = dict(a)
        if kind == "mismatch_total":
            printed["total"] = a["total"] + rnd.choice([100.0, -100.0, 1000.0, 90.0])
            planted, expect = "sum mismatch", "needs_review"
        if kind == "mismatch_items":
            lay = 1 if lay == 3 else lay
            planted, expect = "sum mismatch", "needs_review"
        if kind == "quote":
            planted, expect = "quote", "not_a_bill"
            lay = rnd.choice([1, 2, 4])
        if kind == "bad_gstin":
            s = dict(s, gstin=bad(s["gstin"]))
            planted, expect = "bad GSTIN", "needs_review"
        if kind == "future":
            bd = (2027, 5, 20)
            planted, expect = "future date", "needs_review"
        if kind == "old":
            bd = (2026, 8, 3)
            planted, expect = "old bill", "needs_review"
        if kind == "new":
            planted, expect = "new supplier", "needs_review"
        if kind == "big":
            planted, expect = "above the limit", "approved"
        if kind == "big_flag":
            printed["total"] = a["total"] + 1000.0
            planted, expect = "above the limit and sum mismatch", "needs_review"
        shown_items = items
        if kind == "mismatch_items":
            d0, q0, r0, a0 = items[0]
            shown_items = [(d0, q0, r0, a0 + 500.0)] + items[1:]
        due = (2027, bd[1] + 1, min(bd[2], 28)) if lay == 2 else None
        text = layout(lay, s, no, bd, shown_items, printed, rate, inter, quote=(kind == "quote"), due=due)
        scanned = (i % 4 == 1)
        if scanned:
            text = scan(rnd, text)
        terms = s["terms"]
        if s["msme"] == "yes":
            terms = min(terms, 45 if s["agreement"] == "yes" else 15)
        from datetime import date, timedelta
        pay_by = (date(*bd) + timedelta(days=terms)).isoformat()
        truth = dict(bill_no=no, bill_date=f"{bd[0]}-{bd[1]:02d}-{bd[2]:02d}", total=printed["total"], supplier_key=s["key"] or s["gstin"],
                     supplier=s["name"], account=s["account"], pay_by=pay_by, planted=planted, expect=expect, scanned=scanned, layout=lay,
                     over_limit=printed["total"] > LIMIT)
        b = {"id": f"B{i+1:03d}", "file": f"bill_{i+1:03d}.pdf", "text": text, "now_day": day, "truth": truth}
        bills.append(b)
        if kind not in ("quote",):
            made.append(b)
    return bills, sup


def main():
    plan = (["clean"] * 4 + ["big"] + ["clean", "mismatch_total", "clean", "new", "dup", "big", "clean", "quote", "clean",
            "bad_gstin", "big", "mismatch_items", "clean", "dup", "new", "clean", "big", "mismatch_total", "old", "clean", "big",
            "quote", "dup", "clean", "big_flag", "mismatch_total", "clean", "new", "future", "big", "dup", "clean", "mismatch_items",
            "bad_gstin", "big", "clean", "quote", "dup", "new", "mismatch_total", "big", "dup", "clean", "big_flag", "clean"])
    assert len(plan) == 50, len(plan)
    bills, sup = build(20271211, 50, plan, [1, 2, 4, 1, 2], 1)
    rows = [{"record_key": s["gstin"], "name": s["name"], "gstin": s["gstin"], "account": s["account"], "msme": s["msme"],
             "agreement": s["agreement"], "terms_days": str(s["terms"]), "tds_rate": s["tds"]} for s in sup]
    out = {"business_gstin": OWN, "limit": LIMIT, "suppliers": rows, "bills": bills,
           "images": [{"id": "IMG1", "file": "photo_bill_1.jpg", "text": ""}, {"id": "IMG2", "file": "photo_bill_2.jpg", "text": "  \n "}]}
    with open(os.path.join(HERE, "scenarios.json"), "w") as f:
        json.dump(out, f, indent=1)
    from collections import Counter
    print("bills", len(bills), Counter(b["truth"]["expect"] for b in bills), "scanned", sum(b["truth"].get("scanned", False) for b in bills),
          "over limit", sum(b["truth"].get("over_limit", False) for b in bills))


def holdout():
    """15 bills in layouts the main 50 never use: labels on their own line, number and date on one line, and a bill of
    supply from a composition dealer (no GST). 2 duplicates, 2 sum mismatches, 1 quotation."""
    rnd = random.Random(777)
    k1 = ("H1", "Kalyani Linen Co", gstin("27", "AAKFK", "5523", "R"), "5010 Purchases - stock", "yes", "yes", 45, "", True)
    k2 = ("H2", "Sagar Packaging", gstin("27", "ABEFS", "8890", "T"), "5010 Purchases - stock", "", "", 30, "", True)
    k3 = ("H3", "Vimal Handloom", gstin("33", "AAGFV", "2231", "U"), "5010 Purchases - stock", "", "", 30, "", True)
    sup = [k1, k2, k3]
    bills = []
    def mk(i, layout_kind, s, no, bd, items, rate, planted="", expect="draft", tweak=None, quote=False):
        key, nm, g, acc, ms, ag, terms, td, gd = s
        inter = g[:2] != "27"
        a = amounts(rnd, items, rate, inter) if rate else dict(taxable=round(sum(x[3] for x in items), 2), cgst=0.0, sgst=0.0, igst=0.0, round_off=0.0,
                                                               total=float(round(sum(x[3] for x in items), 2)))
        p = dict(a)
        if tweak == "total":
            p["total"] = a["total"] + 200.0
        y, m, d = bd
        if layout_kind == 5:
            L = [nm, "GSTIN", g, "QUOTATION" if quote else "TAX INVOICE", "Invoice Number", no, "Invoice Date", f"{d} {LONG[m-1]} {y}",
                 "Buyer", f"Kaveri Home Store, GSTIN {OWN}", "Item | HSN | Qty | Rate | Amount"]
            L += [f"{dsc} | 6302 | {q} | {inr(r)} | {inr(amt)}" for dsc, q, r, amt in items]
            L += ["Taxable Amount", inr(p["taxable"])]
            L += (["IGST (%g%%)" % rate, inr(p["igst"])] if inter else ["CGST (%g%%)" % (rate / 2), inr(p["cgst"]), "SGST (%g%%)" % (rate / 2), inr(p["sgst"])])
            L += ["Invoice Total", inr(p["total"])]
        elif layout_kind == 6:
            L = [f"{nm}, Bhiwandi", f"GSTIN No. {g}", "Tax Invoice", f"Inv. No. & Date: {no} dt. {d:02d}/{m:02d}/{y}", f"Party: Kaveri Home Store ({OWN})"]
            L += [f"{i2+1}) {dsc} - {q} x {r:g} = {inr(amt)}" for i2, (dsc, q, r, amt) in enumerate(items)]
            L += [f"Taxable {inr(p['taxable'])}"]
            L += ([f"IGST {inr(p['igst'])}"] if inter else [f"CGST {inr(p['cgst'])}", f"SGST {inr(p['sgst'])}"])
            if p["round_off"]:
                L += [f"R/Off {inr(p['round_off'])}"]
            L += [f"Amount Payable (INR) {inr(p['total'])}"]
        else:
            L = ["BILL OF SUPPLY", "Composition taxable person, not eligible to collect tax on supplies", nm, f"GSTIN: {g}",
                 f"Bill No. {no}", f"Date {d:02d}-{m:02d}-{y}"]
            L += [f"{i2+1} {dsc} {q} {inr(amt)}" for i2, (dsc, q, r, amt) in enumerate(items)]
            L += [f"Total Rs. {inr(p['total'])}"]
        from datetime import date, timedelta
        t = terms if ms != "yes" else min(terms, 45 if ag == "yes" else 15)
        truth = dict(bill_no=no, bill_date=f"{y}-{m:02d}-{d:02d}", total=p["total"], supplier=nm, account=acc, planted=planted, expect=expect,
                     pay_by=(date(y, m, d) + timedelta(days=t)).isoformat(), over_limit=p["total"] > LIMIT, layout=layout_kind)
        bills.append({"id": f"H{i:02d}", "file": f"holdout_{i:02d}.pdf", "text": "\n".join(L), "now_day": d + 1, "truth": truth})
    it = lambda *xs: [(dsc, q, r, round(q * r, 2)) for dsc, q, r in xs]
    mk(1, 5, k1, "KL-2027-0142", (2027, 3, 12), it(("Hand towel", 24, 120.0)), 5)
    mk(2, 6, k2, "SP/0881", (2027, 3, 12), it(("Gift boxes", 200, 18.5), ("Tissue wrap", 50, 6.0)), 12)
    mk(3, 7, k1, "77", (2027, 3, 13), it(("Cotton dusters", 40, 35.0)), 0)
    mk(4, 5, k3, "VH/26-27/415", (2027, 3, 13), it(("Handloom saree cotton", 30, 1450.0), ("Dupatta", 40, 380.0)), 5, "above the limit", "approved")
    mk(5, 6, k2, "SP/0899", (2027, 3, 14), it(("Corrugated cartons", 500, 22.0)), 12, "sum mismatch", "needs_review", tweak="total")
    mk(6, 5, k1, "KL-2027-0151", (2027, 3, 15), it(("Bath towel", 30, 260.0), ("Face towel", 60, 55.0)), 5)
    mk(7, 7, k1, "81", (2027, 3, 15), it(("Floor mops", 25, 140.0)), 0)
    mk(8, 6, k3, "VH/26-27/430", (2027, 3, 16), it(("Bedspread handloom", 20, 980.0)), 5)
    mk(9, 5, k2, "SP-0907", (2027, 3, 17), it(("Paper bags printed", 1000, 6.5)), 12, "quote", "not_a_bill", quote=True)
    mk(10, 6, k1, "KL-2027-0160", (2027, 3, 17), it(("Kitchen towel", 120, 45.0)), 5, "sum mismatch", "needs_review", tweak="total")
    mk(11, 7, k1, "88", (2027, 3, 18), it(("Dust bins", 10, 260.0)), 0)
    mk(12, 5, k3, "VH/26-27/441", (2027, 3, 19), it(("Table linen set", 15, 720.0)), 5)
    mk(13, 6, k2, "SP/0915", (2027, 3, 19), it(("Tape rolls", 100, 32.0)), 12)
    dup1 = dict(bills[0]); dup1 = {"id": "H14", "file": "holdout_14.pdf", "text": bills[0]["text"], "now_day": 20,
                                   "truth": dict(bills[0]["truth"], planted="duplicate", expect="duplicate", duplicate_of="H01")}
    dup2 = {"id": "H15", "file": "holdout_15.pdf", "text": bills[7]["text"].replace("VH/26-27/430", "VH-26-27-430"), "now_day": 21,
            "truth": dict(bills[7]["truth"], planted="duplicate", expect="duplicate", duplicate_of="H08", bill_no="VH-26-27-430")}
    bills += [dup1, dup2]
    rows = [{"record_key": g, "name": nm, "gstin": g, "account": acc, "msme": ms, "agreement": ag, "terms_days": str(t), "tds_rate": td}
            for _, nm, g, acc, ms, ag, t, td, _ in sup]
    with open(os.path.join(HERE, "holdout.json"), "w") as f:
        json.dump({"suppliers": rows, "bills": bills}, f, indent=1)
    print("holdout", len(bills))


if __name__ == "__main__":
    main()
    holdout()
