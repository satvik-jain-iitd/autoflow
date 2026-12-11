#!/usr/bin/env python3
"""
generate.py - OPS-3 demo: 15 SKUs of a home store and 100 orders over 10 days, with the answer key worked out here in
Python from the written rules (independently of the workflow's JavaScript). Written before any OPS-3 run. Also writes
holdout.json: 40 more orders on fresh stock with other address and phone styles, kept unseen until the last run.

Planted: 6 prepaid orders without a confirmed payment, 4 cash orders above Rs 5,000, 4 cash orders from customers with an
earlier return to origin, 5 cash orders with an incomplete address, 3 with a bad mobile number, 2 repeated order
numbers, and enough demand that several SKUs run out and many reach their reorder point.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SKUS = [("BED-D", "Cotton bedsheet double", 1450, 40, 2.0, 7, 3, 700), ("BED-K", "Cotton bedsheet king", 1850, 25, 1.5, 7, 3, 900),
        ("TWL-B", "Bath towel set", 899, 60, 3.0, 5, 2, 400), ("CUR-B", "Blackout curtain pair", 2199, 20, 1.0, 10, 4, 1100),
        ("CUS-V", "Velvet cushion cover", 499, 80, 4.0, 5, 2, 180), ("MAT-C", "Coir door mat", 399, 30, 2.0, 6, 2, 150),
        ("QLT-K", "Winter quilt king", 6499, 8, 0.4, 14, 5, 3200), ("RUG-J", "Handwoven jute rug", 7800, 6, 0.3, 14, 5, 4100),
        ("LMP-C", "Ceramic table lamp", 1899, 15, 0.8, 10, 4, 900), ("RUN-T", "Table runner", 349, 50, 2.5, 5, 2, 120),
        ("PIL-P", "Pillow cover pair", 599, 45, 2.0, 5, 2, 220), ("KTW-S", "Kitchen towel set", 299, 70, 3.5, 5, 2, 100),
        ("DUV-S", "Duvet cover single", 1299, 18, 1.0, 7, 3, 600), ("BLK-F", "Fleece blanket", 999, 22, 1.2, 7, 3, 450),
        ("NTE-S", "Cotton nightwear set", 1199, 12, 0.6, 7, 3, 550)]
GOOD_ADDR = ["Flat 12, Shanti Apartments, Kothrud, Pune 411038", "House 45, Lane 3, Baner, Pune 411045", "B-204, Green Park, Wakad, Pune 411057",
             "Plot 7, Sector 21, Nerul, Navi Mumbai 400706", "22/4, MG Road, Camp, Pune 411001"]
BAD_ADDR = ["Near temple, Pune", "Kothrud Pune", "Behind bus stand, Satara", "Opp. school, Nashik", "Baner"]


def stock_rows(scale=1.0):
    return [{"record_key": k, "name": n, "on_hand": str(int(q * scale)), "reserved": "0", "daily_sales": str(ds), "lead_days": str(ld), "safety_days": str(sd),
             "cover_days": "30", "min_order": "5", "supplier": "Supplier " + k[:3], "supplier_email": f"orders.{k[:3].lower()}@example.com", "unit_cost": str(c), "updated_at": ""}
            for k, n, p, q, ds, ld, sd, c in SKUS]


def rop(s):
    return math.ceil(float(s["daily_sales"]) * (float(s["lead_days"]) + float(s["safety_days"])))


def simulate(stock, orders):
    """The rules, written again here: checks, all-or-nothing reservation, one open purchase order per SKU at its reorder point."""
    S = {s["record_key"]: dict(s) for s in stock}
    av = lambda s: int(s["on_hand"]) - int(s["reserved"])
    seen, rto_by, pos, out = set(), {}, set(), []
    for o in orders:
        hold = []
        if o["order_no"] in seen:
            out.append("duplicate")
            continue
        seen.add(o["order_no"])
        if o["payment"] == "prepaid":
            if o["payment_status"] != "paid":
                hold.append("payment")
        else:
            if o["total"] > 5000:
                hold.append("value")
            if o.get("past_rto"):
                hold.append("rto")
            if o["address"] in BAD_ADDR:
                hold.append("address")
            d = "".join(ch for ch in o["phone"] if ch.isdigit())
            if len(d) == 12 and d.startswith("91"):
                d = d[2:]
            elif len(d) == 11 and d.startswith("0"):
                d = d[1:]
            if not (len(d) == 10 and d[0] in "6789"):
                hold.append("phone")
        if any(av(S[i["sku"]]) < i["qty"] for i in o["items"]):
            hold.append("stock")
        if hold:
            out.append("on_hold:" + ",".join(hold))
            continue
        for i in o["items"]:
            S[i["sku"]]["reserved"] = str(int(S[i["sku"]]["reserved"]) + i["qty"])
        for i in o["items"]:
            s = S[i["sku"]]
            if av(s) <= rop(s) and i["sku"] not in pos:
                pos.add(i["sku"])
        out.append("placed")
    return out, S, pos


def orders_for(seed, n, prefix, phone_style, addr_pool):
    rnd = random.Random(seed)
    prices = {k: p for k, n_, p, q, ds, ld, sd, c in SKUS}
    orders, plant = [], (["payment"] * 6 + ["value"] * 4 + ["rto"] * 4 + ["address"] * 5 + ["phone"] * 3 + ["dup"] * 2) if n >= 100 else (["payment"] * 3 + ["value"] * 2 + ["address"] * 3 + ["phone"] * 2 + ["dup"] * 1)
    plant += ["ok"] * (n - len(plant))
    rnd.shuffle(plant)
    for i, kind in enumerate(plant):
        if kind == "dup" and orders:
            orders.append(dict(rnd.choice(orders), key="duplicate"))
            continue
        items = []
        for sku in rnd.sample([k for k, *_ in SKUS if k not in ("QLT-K", "RUG-J")], rnd.choice([1, 1, 2, 3])):
            items.append({"sku": sku, "qty": rnd.choice([1, 1, 2, 3, 4]), "price": prices[sku]})
        if kind == "value":
            items.append({"sku": rnd.choice(["QLT-K", "RUG-J"]), "qty": 1, "price": prices["QLT-K"]})
        cod = kind in ("value", "rto", "address", "phone") or (kind == "ok" and rnd.random() < 0.3)
        ph = phone_style(rnd)
        if kind == "phone":
            ph = rnd.choice(["12345 67890", "98200", "5550001111"])
        o = {"order_no": f"{prefix}{1000 + i}", "name": f"Customer {i}", "email": f"{prefix.lower()}c{i}@example.com", "phone": ph,
             "address": rnd.choice(BAD_ADDR) if kind == "address" else rnd.choice(addr_pool), "pin": "", "payment": "cod" if cod else "prepaid",
             "payment_status": "pending" if kind == "payment" else ("paid" if not cod else ""), "items": items,
             "total": sum(x["qty"] * x["price"] for x in items), "past_rto": kind == "rto", "day": 1 + i * 10 // n}
        orders.append(o)
    return orders


def main():
    mob = lambda rnd: rnd.choice(["98", "97", "88", "70", "63"]) + str(rnd.randint(10**7, 10**8 - 1))
    orders = orders_for(311, 100, "KH", mob, GOOD_ADDR)
    stock = stock_rows()
    key, S, pos = simulate(stock, orders)
    for o, k in zip(orders, key):
        o["key"] = k
    past = [{"record_key": f"OLD-{i}", "customer_email": o["email"], "customer_phone": o["phone"], "status": "returned_to_origin", "items": "[]", "total": "0"}
            for i, o in enumerate(orders) if o.get("past_rto")]
    json.dump({"stock": stock, "orders": orders, "past_orders": past, "expected_pos": sorted(pos)}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    mob2 = lambda rnd: rnd.choice(["+91 98", "098", "+9197", "88"]) + str(rnd.randint(10**7, 10**8 - 1))
    addr2 = ["Flat No. 3B, Sai Residency, Hinjewadi Phase 1, Pune, Maharashtra 411057", "12, 2nd Cross, Indiranagar, Bengaluru 560038",
             "H.No 7-1-24, Ameerpet, Hyderabad, 500016", "A/9, Shivaji Nagar, Nagpur 440010"]
    h = orders_for(522, 40, "HX", mob2, addr2)
    hs = stock_rows(0.5)
    hk, HS, hpos = simulate(hs, h)
    for o, k in zip(h, hk):
        o["key"] = k
    json.dump({"stock": hs, "orders": h, "past_orders": [], "expected_pos": sorted(hpos)}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    from collections import Counter
    print("main", Counter(k.split(":")[0] for k in key), "POs", len(pos), "| holdout", Counter(k.split(":")[0] for k in hk), "POs", len(hpos))


if __name__ == "__main__":
    main()
