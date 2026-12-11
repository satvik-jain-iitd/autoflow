#!/usr/bin/env python3
"""
replay_handoff.py - checks the hand-over from SUP-2 to SUP-1 (status questions) and SUP-4 (returns and refunds) on YOUR
n8n: 10 messages through the SUP-2 support form, with the hand-over switched on for the test (raw.handoff).

    python3 install/replay_handoff.py   (needs SUP-1, SUP-2 and SUP-4 published)

Pass mark (written before the first run): 10 of 10 tickets are acknowledged by SUP-2 and reach the right system, which
returns its own result (SUP-1: answer, ask or owner; SUP-4: a case key); 0 failures; 0 refunds paid.
"""
import json
from datetime import datetime, timedelta, timezone

import replay_lib as R

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2027, 3, 20, 11, 0, tzinfo=IST)


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def order(no, email, status, days, item):
    d = NOW - timedelta(days=days)
    return {"record_key": no, "customer_email": email, "customer_name": "Kiran", "status": status, "placed_at": iso(d - timedelta(days=3)),
            "shipped_at": iso(d - timedelta(days=1)) if status in ("shipped", "delivered") else "", "expected_at": iso(NOW + timedelta(days=2)),
            "delivered_at": iso(d) if status == "delivered" else "", "courier": "BlueDart" if status == "shipped" else "",
            "items": json.dumps([{"name": item, "category": "bedding", "price": 1450, "qty": 1}]), "total": "1450", "updated_at": iso(NOW - timedelta(hours=5))}


MSGS = [  # (email, text, want system)
    ("h1@example.com", "Where is my order KH5001? It has not arrived yet.", "SUP-1"),
    ("h2@example.com", "Hi, can you track order KH5002 for me please?", "SUP-1"),
    ("h3@example.com", "When will my order KH5003 arrive?", "SUP-1"),
    ("h4@example.com", "Any update on my order? Still waiting.", "SUP-1"),
    ("h5@example.com", "Where is my order KH5005?", "SUP-1"),
    ("h6@example.com", "I want a refund for KH5006, I changed my mind about the bedsheet.", "SUP-4"),
    ("h7@example.com", "The bedsheet in KH5007 arrived damaged, I want a replacement.", "SUP-4"),
    ("h8@example.com", "Please send it back and refund me, order KH5008.", "SUP-4"),
    ("h9@example.com", "Wrong size bedsheet in KH5009, exchange please.", "SUP-4"),
    ("h10@example.com", "I need my money back for order KH5010.", "SUP-4"),
]


def main():
    R.clear(["ops_orders", "sup_returns", "fin_refund_requests", "sup_tickets", "sal_leads"])
    R.insert("ops_orders", [order("KH5001", "h1@example.com", "shipped", 1, "Cotton bedsheet double"), order("KH5002", "h2@example.com", "packed", 0, "Bath towel set"),
                            order("KH5003", "h3@example.com", "shipped", 1, "Blackout curtain pair"), order("KH5004", "h4@example.com", "shipped", 1, "Velvet cushion cover"),
                            order("KH5005", "h5@example.com", "delivered", 2, "Coir door mat")]
             + [order(f"KH50{i:02d}", f"h{i}@example.com", "delivered", 3, "Cotton bedsheet double") for i in range(6, 11)])
    rows, fails = [], []
    for i, (email, text, want) in enumerate(MSGS):
        st, ans = R.post("sup2-main01-test", {"channel": "form", "Name": "Kiran", "Email": email, "Message": text,
                                               "handoff": {"status": True, "refund_or_return": True}, "now": iso(NOW + timedelta(minutes=5 * i))}, timeout=400)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        h = res.get("handoff") or {}
        hr = h.get("result") or {}
        ok_sys = h.get("to") == want and ((want == "SUP-1" and hr.get("action") in ("answer", "ask", "owner")) or (want == "SUP-4" and bool(hr.get("return_key"))))
        acked = bool(res.get("ticket_key")) and res.get("ack_status") not in (None, "", "failed")
        rows.append((email, res.get("topic"), h.get("to"), hr.get("action") or hr.get("next"), hr.get("recommendation") or hr.get("item") or "", ok_sys and acked))
        if st != 200:
            fails.append(f"{email}: HTTP {st} {str(ans)[:200]}")
    refunds = R.rows("fin_refund_requests")
    paid = [r for r in refunds if r.get("status") != "requested" or r.get("paid_at")]
    metrics = {"tickets acknowledged and handed to the right system": f"{sum(r[-1] for r in rows)} of {len(rows)}",
               "right hand-overs (count)": sum(r[-1] for r in rows), "messages that failed": len(fails), "refunds paid by the workflow": len(paid)}
    marks = {"right hand-overs (count)": ("==", len(MSGS)), "messages that failed": ("==", 0), "refunds paid by the workflow": ("==", 0)}
    ok = R.report("SUP-2 hand-over to SUP-1 and SUP-4: 10 messages", metrics, marks)
    for r in rows:
        print("  ", r)
    for f in fails:
        print("  -", f)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
