#!/usr/bin/env python3
"""
generate.py - SAL-4 demo: a price list for a marketing agency, 30 quote requests, and the expected totals worked out
here in Python with Decimal (independently of the workflow's JavaScript), plus accept tests. Written before any SAL-4
run. Also writes holdout.json: 12 more requests with other mixes, kept unseen until the last run.

The pricing rules (from the TUC card and settings.quotes): price list only; minimum quantity raises the quantity;
a bundle price for every full bundle; a minimum charge per line; the discount % on each work line; rush 20% of the work
after discount; travel Rs 12 per km beyond 10 km; GST per line at the item's rate (fees 18%), CGST/SGST split inside
Maharashtra, IGST outside; the total rounded to the rupee (half up).
"""
import json
import os
import random
from decimal import Decimal, ROUND_HALF_UP

HERE = os.path.dirname(os.path.abspath(__file__))
PRICE_LIST = [
    {"record_key": "logo", "name": "Logo design", "unit": "design", "price": "15000", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "6000"},
    {"record_key": "page", "name": "Website page", "unit": "page", "price": "4500", "tax_rate": "18", "min_qty": "3", "min_charge": "", "bundle_qty": "5", "bundle_price": "20000", "cost": "1800"},
    {"record_key": "copy", "name": "Content writing", "unit": "page", "price": "1250.75", "tax_rate": "18", "min_qty": "", "min_charge": "2500", "bundle_qty": "", "bundle_price": "", "cost": "500"},
    {"record_key": "post", "name": "Social media post", "unit": "post", "price": "1499.50", "tax_rate": "18", "min_qty": "4", "min_charge": "", "bundle_qty": "12", "bundle_price": "15000", "cost": "500"},
    {"record_key": "adsetup", "name": "Ad campaign setup", "unit": "campaign", "price": "8999", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "3000"},
    {"record_key": "admgmt", "name": "Ad management (month)", "unit": "month", "price": "12000", "tax_rate": "18", "min_qty": "3", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "5000"},
    {"record_key": "shoot", "name": "Product photo shoot (half day)", "unit": "shoot", "price": "17500", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "9000"},
    {"record_key": "brochure", "name": "Printed brochures (100)", "unit": "pack", "price": "2333.33", "tax_rate": "12", "min_qty": "", "min_charge": "5000", "bundle_qty": "", "bundle_price": "", "cost": ""},
    {"record_key": "cards", "name": "Visiting cards (100)", "unit": "pack", "price": "449.99", "tax_rate": "12", "min_qty": "2", "min_charge": "", "bundle_qty": "10", "bundle_price": "4000", "cost": "150"},
    {"record_key": "seo", "name": "SEO audit", "unit": "audit", "price": "9999.99", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "3500"},
    {"record_key": "video", "name": "Short video edit", "unit": "video", "price": "3333.33", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "3", "bundle_price": "9000", "cost": "1200"},
    {"record_key": "hosting", "name": "Hosting (year)", "unit": "year", "price": "5899", "tax_rate": "18", "min_qty": "", "min_charge": "", "bundle_qty": "", "bundle_price": "", "cost": "2500"},
]
SERVICES = ["Website build", "Paid ads", "Social media management"]
Q = {"discount_limit_pct": 10, "rush_pct": 20, "free_km": 10, "per_km": 12, "business_state": "Maharashtra"}


def paise(x):
    return int((Decimal(str(x or "0")) * 100).quantize(Decimal("1"), ROUND_HALF_UP))


def pct(p, r):
    return int((Decimal(p) * Decimal(str(r)) / 100).quantize(Decimal("1"), ROUND_HALF_UP))


def reference(req):
    by = {}
    for L in PRICE_LIST:
        by[L["record_key"].lower()] = L
        by[L["name"].lower()] = L
    work, missing = [], []
    for it in req["items"]:
        L = by.get(str(it["item"]).strip().lower())
        if not L:
            missing.append(it["item"])
            continue
        qty = int(it["qty"])
        if L["min_qty"] and qty < int(L["min_qty"]):
            qty = int(L["min_qty"])
        price = paise(L["price"])
        bq, bp = int(L["bundle_qty"] or 0), paise(L["bundle_price"] or 0)
        amount = (qty // bq) * bp + (qty % bq) * price if bq > 1 and bp > 0 and qty >= bq else qty * price
        if L["min_charge"] and amount < paise(L["min_charge"]):
            amount = paise(L["min_charge"])
        work.append({"amount": amount, "rate": int(L["tax_rate"])})
    if missing:
        return {"ok": False, "missing": missing}
    d = req.get("discount_pct", 0)
    for w in work:
        w["discount"] = pct(w["amount"], d)
        w["taxable"] = w["amount"] - w["discount"]
    fees = []
    wt = sum(w["taxable"] for w in work)
    if req.get("rush"):
        fees.append({"amount": pct(wt, Q["rush_pct"]), "rate": 18})
    km = int(round(req.get("travel_km", 0))) - Q["free_km"]
    if km > 0:
        fees.append({"amount": km * paise(Q["per_km"]), "rate": 18})
    for f in fees:
        f["taxable"] = f["amount"]
        f["discount"] = 0
    lines = work + fees
    inter = req.get("customer_state", Q["business_state"]).lower() != Q["business_state"].lower()
    tax = sum(pct(l["taxable"], l["rate"]) for l in lines)
    taxable = sum(l["taxable"] for l in lines)
    grand = taxable + tax
    total = int((Decimal(grand) / 100).quantize(Decimal("1"), ROUND_HALF_UP)) * 100
    return {"ok": True, "taxable": taxable, "tax": tax, "total": total, "discount": sum(w["discount"] for w in work), "inter": inter,
            "owner": d > Q["discount_limit_pct"]}


def requests(seed, n, prefix, extra_states):
    rnd = random.Random(seed)
    out = []
    keys = [L["record_key"] for L in PRICE_LIST]
    for i in range(n):
        items = []
        for k in rnd.sample(keys, rnd.choice([1, 2, 3, 4])):
            L = next(x for x in PRICE_LIST if x["record_key"] == k)
            name = L["name"] if i % 2 else k
            items.append({"item": name, "qty": rnd.choice([1, 1, 2, 3, 5, 6, 12, 14, 25, 30])})
        req = {"id": f"{prefix}{i + 1:02d}", "name": f"Lead {prefix}{i + 1:02d}", "email": f"{prefix.lower()}{i + 1:02d}@example.com",
               "service": SERVICES[i % 3], "items": items, "discount_pct": rnd.choice([0, 0, 0, 5, 10, 12, 15, 20]), "rush": rnd.random() < 0.25,
               "travel_km": rnd.choice([0, 0, 8, 15, 40]), "customer_state": rnd.choice(extra_states)}
        if i % 10 == 7:
            req["items"].append({"item": rnd.choice(["Website hosting premium", "Drone shoot", "Billboard"]), "qty": 1})
        req["expect"] = reference(req)
        out.append(req)
    return out


def main():
    reqs = requests(27031, 30, "S", ["Maharashtra", "Maharashtra", "Maharashtra", "Karnataka", "Gujarat"])
    # Revisions: a second quote for two leads (same service) makes version 2 and supersedes version 1.
    revisions = []
    for src in [reqs[0], reqs[4]]:
        r = dict(src, id=src["id"] + "R", items=src["items"][:1] + [{"item": "seo", "qty": 1}], discount_pct=5)
        r["expect"] = reference(r)
        revisions.append(r)
    ok_ids = [r["id"] for r in reqs if r["expect"]["ok"] and r["id"] not in (reqs[0]["id"], reqs[4]["id"])]
    accept = {"accept": ok_ids[:8] + [reqs[0]["id"] + "R"], "old_version": [reqs[0]["id"], reqs[4]["id"]], "expired": ok_ids[8]}
    json.dump({"price_list": PRICE_LIST, "requests": reqs, "revisions": revisions, "accept": accept}, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    hold = requests(99001, 12, "H", ["Maharashtra", "Tamil Nadu", "Delhi"])
    json.dump({"price_list": PRICE_LIST, "requests": hold}, open(os.path.join(HERE, "holdout.json"), "w"), indent=1)
    print("main", len(reqs), "ok", sum(r["expect"]["ok"] for r in reqs), "owner", sum(r["expect"].get("owner", False) for r in reqs), "| holdout", len(hold))


if __name__ == "__main__":
    main()
