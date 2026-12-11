#!/usr/bin/env python3
"""
replay_sal4.py - sends 30 quote requests (and 2 revisions) through SAL-4 on YOUR n8n, then accepts some, tries an old
version and an expired one, and scores everything against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sal4.py            (needs SAL-4 and OPS-2 published)
    python3 install/replay_sal4.py --set H    (the 12 unseen requests, totals only; run once, at the end)

What happens: sal_price_list, sal_quotes, sal_leads, fin_invoices and ops_onboarding are emptied (only on an n8n on this
computer); the price list and one lead row per request are added. Test mode: nothing is sent, approvals are automatic.

Pass mark (TUC sheet): totals exact to the paisa in 100%; 0 lines priced from outside the list; every discount over the
limit waits for the owner's approval; accept starts onboarding in 100%.
"""
import json
import os
import sys

import replay_lib as R


def rs(p):
    return f"{p / 100:.2f}"


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "sal4", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["sal_price_list", "sal_quotes", "sal_leads", "fin_invoices", "ops_onboarding"])
    R.insert("sal_price_list", d["price_list"])
    R.insert("sal_leads", [{"record_key": "L-" + q["id"], "name": q["name"], "email": q["email"], "status": "new"} for q in d["requests"]])
    errors, got = [], {}
    allreq = d["requests"] + d.get("revisions", [])
    for i, q in enumerate(allreq):
        body = {k: q[k] for k in ("name", "email", "service", "items", "discount_pct", "rush", "travel_km", "customer_state")}
        body["now"] = f"2027-03-{10 + (i // 10):02d}T0{5 + i % 4}:00:00.000Z"
        st, ans = R.post("sal4-main01-test", body, timeout=300)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") not in ("done", "stopped"):
            errors.append(f"{q['id']}: HTTP {st} {str(ans)[:300]}")
        got[q["id"]] = res
    exact, n_ok, outside, owner_ok, n_owner, wrong = 0, 0, 0, 0, 0, []
    for q in allreq:
        e, r = q["expect"], got.get(q["id"], {})
        if not e["ok"]:
            outside += int(r.get("status") != "stopped" or sorted(r.get("missing") or []) != sorted(e["missing"]))
            continue
        n_ok += 1
        t = r.get("totals") or {}
        same = t.get("total") == rs(e["total"]) and t.get("taxable") == rs(e["taxable"]) and t.get("tax") == rs(e["tax"]) and t.get("discount") == rs(e["discount"])
        exact += same
        if not same:
            wrong.append((q["id"], t.get("taxable"), t.get("tax"), t.get("total"), "want", rs(e["taxable"]), rs(e["tax"]), rs(e["total"])))
        if e["owner"]:
            n_owner += 1
            owner_ok += int(str(r.get("approval_reason", "")).startswith("owner") and bool(r.get("approved_by")))
    quotes = {r["record_key"]: r for r in R.rows("sal_quotes")}
    acc = d.get("accept")
    onboard_ok, n_acc, refused_ok, notes = 0, 0, 0, []
    if acc:
        for qid in acc["accept"]:
            n_acc += 1
            tok = got[qid].get("token")
            st, ans = R.post("sal4-main02-test", {"token": tok, "now": "2027-03-14T06:00:00.000Z"}, timeout=300)
            res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
            onboard_ok += int(st == 200 and res.get("status") == "accepted")
        ob = {r.get("email") for r in R.rows("ops_onboarding")}
        inv = {r["record_key"] for r in R.rows("fin_invoices")}
        leads = {r["email"]: r.get("status") for r in R.rows("sal_leads")}
        emails = {q["id"]: q["email"] for q in allreq}
        for qid in acc["accept"]:
            e = emails[qid]
            if e not in ob or ("INV-" + got[qid].get("quote", "")) not in inv or leads.get(e) != "customer":
                onboard_ok -= 1
                notes.append(f"{qid}: onboarding {e in ob}, invoice {('INV-' + got[qid].get('quote', '')) in inv}, lead {leads.get(e)}")
        for qid in acc["old_version"]:
            st, ans = R.post("sal4-main02-test", {"token": got[qid].get("token"), "now": "2027-03-14T07:00:00.000Z"}, timeout=300)
            refused_ok += int(((ans.get("result") or {}).get("status") == "refused") and "newer version" in str((ans.get("result") or {}).get("why")))
        st, ans = R.post("sal4-main02-test", {"token": got[acc["expired"]].get("token"), "now": "2027-04-30T07:00:00.000Z"}, timeout=300)
        refused_ok += int("expired" in str((ans.get("result") or {}).get("why")))
    metrics = {
        "totals exact to the paisa": round(100.0 * exact / max(1, n_ok), 1),
        "lines priced from outside the list": outside,
        "discounts over the limit waiting for the owner": round(100.0 * owner_ok / max(1, n_owner), 1) if n_owner else 100.0,
        "accept starts onboarding": round(100.0 * onboard_ok / max(1, n_acc), 1) if acc else 100.0,
        "requests that failed": len(errors),
        "quotes / stopped for missing items": f"{n_ok} / {sum(1 for q in allreq if not q['expect']['ok'])}",
        "old version or expired link refused": f"{refused_ok} of {len(acc['old_version']) + 1}" if acc else "-",
        "versions: v2 made and v1 superseded": "yes" if acc and all(quotes.get(got[q['id'] + 'R'].get('quote', ''), {}).get('version') == '2' for q in d['requests'][:1]) else "-",
    }
    marks = {"totals exact to the paisa": (">=", 100.0), "lines priced from outside the list": ("==", 0),
             "discounts over the limit waiting for the owner": (">=", 100.0), "accept starts onboarding": (">=", 100.0), "requests that failed": ("==", 0)}
    ok = R.report(f"SAL-4 replay, set {which}: {len(allreq)} quote requests", metrics, marks)
    for z in wrong[:8] + notes[:8] + errors[:5]:
        print("  -", z)
    sample = next((got[q["id"]] for q in allreq if got.get(q["id"], {}).get("text")), None)
    if sample:
        print("\n  sample message:\n" + "\n".join("    " + x for x in sample["text"].split("\n")))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
