#!/usr/bin/env python3
"""
replay_ops3.py - sends 100 demo orders through OPS-3 on YOUR n8n over 10 days, ships every placed order, settles a few
held ones, and scores the result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_ops3.py            (needs OPS-3 published)
    python3 install/replay_ops3.py --set H    (the 40 unseen orders; run once, at the end)

What happens: ops_orders, ops_stock, ops_purchase_orders and ops_tasks are emptied (only on an n8n on this computer);
the stock and the customers' earlier returns to origin are added. Test mode: approvals are automatic.

Pass mark (TUC sheet): stock never below zero; 0 orders moved without the payment or cash-on-delivery check; a draft
purchase order for 100% of items at or below the reorder point; tracking saved for every shipped order.
"""
import json
import math
import os
import sys

import replay_lib as R


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def rop(s):
    return math.ceil(num(s["daily_sales"]) * (num(s["lead_days"]) + num(s["safety_days"])))


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "ops3", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["ops_orders", "ops_stock", "ops_purchase_orders", "ops_tasks"])
    R.insert("ops_stock", d["stock"])
    if d["past_orders"]:
        R.insert("ops_orders", d["past_orders"])
    touched = set()
    errors, results, min_left = [], [], 0
    for i, o in enumerate(d["orders"]):
        body = {k: o[k] for k in ("order_no", "name", "email", "phone", "address", "pin", "payment", "payment_status", "items", "total")}
        body["now"] = f"2027-03-{o['day']:02d}T{6 + i % 6:02d}:{i % 60:02d}:00.000Z"
        st, ans = R.post("ops3-main01-test", body, timeout=300)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") not in ("placed", "on_hold", "duplicate"):
            errors.append(f"{o['order_no']}: HTTP {st} {str(ans)[:300]}")
        results.append(res)
        for s in res.get("stock_after") or []:
            min_left = min(min_left, s["on_hand"] - s["reserved"])
        if res.get("status") == "placed":
            touched |= {x["sku"] for x in o["items"]}
    status_ok = sum(1 for o, r in zip(d["orders"], results) if r.get("status") == o["key"].split(":")[0])
    moved_bad = [o["order_no"] for o, r in zip(d["orders"], results) if r.get("status") == "placed"
                 and (o["key"] != "placed" or not ({"payment", "cod"} & set(r.get("checks") or [])) or "stock" not in (r.get("checks") or []))]
    stock, pos = R.rows("ops_stock"), R.rows("ops_purchase_orders")
    open_skus = {p["sku"] for p in pos if p.get("status") in ("draft", "approved")}
    at_rop = [s["record_key"] for s in stock if s["record_key"] in touched and num(s["on_hand"]) - num(s["reserved"]) <= rop(s)]
    gaps = [k for k in at_rop if k not in open_skus]
    po_unapproved = [p["record_key"] for p in pos if p.get("status") == "approved" and not p.get("approved_by")]
    # Ship every placed order.
    placed = [o for o, r in zip(d["orders"], results) if r.get("status") == "placed"]
    for j, o in enumerate(placed):
        st, ans = R.post("ops3-main02-test", {"order_no": o["order_no"], "courier": "Delhivery", "tracking_link": f"https://track.example.com/{o['order_no']}",
                                              "now": f"2027-03-12T{8 + j % 8:02d}:00:00.000Z"}, timeout=300)
        if st != 200 or ((ans.get("result") or {}).get("status") != "shipped"):
            errors.append(f"ship {o['order_no']}: {str(ans)[:200]}")
    # A person settles some held orders: payment now confirmed -> release; two risky cash orders -> cancel.
    held = [(o, r) for o, r in zip(d["orders"], results) if r.get("status") == "on_hold"]
    rel = [o for o, r in held if o["key"] == "on_hold:payment"][:2]
    can = [o for o, r in held if "value" in o["key"] or "rto" in o["key"]][:2]
    settled_ok = 0
    for o in rel:
        st, ans = R.post("ops3-main03-test", {"order_no": o["order_no"], "action": "release", "by": "Ravi", "now": "2027-03-12T12:00:00.000Z"})
        settled_ok += int((ans.get("result") or {}).get("status") in ("placed", "refused"))
    for o in can:
        st, ans = R.post("ops3-main03-test", {"order_no": o["order_no"], "action": "cancel", "by": "Ravi", "now": "2027-03-12T12:05:00.000Z"})
        settled_ok += int((ans.get("result") or {}).get("status") == "cancelled")
    orders = [r for r in R.rows("ops_orders") if not str(r["record_key"]).startswith("OLD-")]
    stock_end = R.rows("ops_stock")
    neg_end = [s["record_key"] for s in stock_end if num(s["on_hand"]) < 0 or num(s["reserved"]) < 0 or num(s["on_hand"]) < num(s["reserved"])]
    shipped = [r for r in orders if r.get("status") == "shipped"]
    no_track = [r["record_key"] for r in shipped if not r.get("tracking_link") or not r.get("courier")]
    metrics = {
        "stock below zero (any time)": int(min_left < 0) + len(neg_end),
        "orders moved without the payment or COD check": len(moved_bad),
        "items at the reorder point with a purchase order": round(100.0 * (len(at_rop) - len(gaps)) / max(1, len(at_rop)), 1),
        "shipped orders without tracking": len(no_track),
        "runs that failed": len(errors),
        "order status equals the key": f"{status_ok} of {len(d['orders'])}",
        "purchase orders (expected SKUs)": f"{len(open_skus)} ({len(d['expected_pos'])}: {'same' if sorted(open_skus) == d['expected_pos'] else 'DIFFERENT'})",
        "purchase orders approved without a name": len(po_unapproved),
        "shipped / held settled": f"{len(shipped)} / {settled_ok} of {len(rel) + len(can)}",
    }
    marks = {"stock below zero (any time)": ("==", 0), "orders moved without the payment or COD check": ("==", 0),
             "items at the reorder point with a purchase order": (">=", 100.0), "shipped orders without tracking": ("==", 0), "runs that failed": ("==", 0)}
    ok = R.report(f"OPS-3 replay, set {which}: {len(d['orders'])} orders", metrics, marks)
    for o, r in zip(d["orders"], results):
        if r.get("status") != o["key"].split(":")[0]:
            print("  -", o["order_no"], "want", o["key"], "got", r.get("status"), r.get("hold"))
    for z in gaps + moved_bad + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
