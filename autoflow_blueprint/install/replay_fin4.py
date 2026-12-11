#!/usr/bin/env python3
"""
replay_fin4.py - uploads the 120-line demo statement through FIN-4 on YOUR n8n and scores the matches against the pass
mark in the TUC sheet (written before any run). Then uploads the same statement again (nothing may change).

    python3 install/replay_fin4.py            (needs FIN-4 published: install.py --publish --publish-system FIN-4)
    python3 install/replay_fin4.py --set H    (the 40-line unseen statement; run once, at the end)

What happens: fin_payments and fin_invoices are emptied (only on an n8n on this computer) and the demo invoices are added.

Pass mark (TUC sheet): 100% of exact cases matched; at least 90% of TDS-short and fee-net cases matched; 0 wrong matches
marked sure; every leftover listed for a person.
"""
import json
import os
import sys

import replay_lib as R

EXACT = {"exact_ref", "exact_name", "multi_ref"}
NET = {"tds_ref", "tds_name", "fee"}


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "fin4", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["fin_payments", "fin_invoices"])
    R.insert("fin_invoices", d["invoices"])
    rows = [{k: v for k, v in r.items() if k != "_key"} for r in d["lines"]]
    st, ans = R.post("fin4-main01-test", {"lines": rows, "now": "2027-03-31T06:00:00.000Z"}, timeout=900)
    res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
    errors = [] if st == 200 and res.get("status") == "done" else [f"HTTP {st} {str(ans)[:400]}"]
    credits = [r for r in d["lines"] if r["_key"]["cat"] != "debit"]
    m = res.get("matches") or []
    if len(m) != len(credits):
        errors.append(f"{len(m)} matches for {len(credits)} money-in lines")
    exact_ok = net_ok = 0
    wrong_sure, misses = [], []
    for row, mm in zip(credits, m):
        k = row["_key"]
        right = sorted(mm.get("invoices") or []) == sorted(k["invoices"])
        sure = mm.get("status") == "sure"
        if k["cat"] in EXACT:
            exact_ok += sure and right
        if k["cat"] in NET:
            net_ok += sure and right
        if sure and (not k["sure"] or not right):
            wrong_sure.append((k["cat"], mm.get("invoices"), k["invoices"], mm.get("reason"), (row.get("Narration") or row.get("Description"))[:70]))
        if k["sure"] and not (sure and right):
            misses.append((k["cat"], mm.get("status"), mm.get("invoices"), k["invoices"], (mm.get("reason") or "")[:90], (row.get("Narration") or row.get("Description"))[:70]))
    listed = set((res.get("person_list") or {}).get("maybe", []) + (res.get("person_list") or {}).get("unmatched", []))
    left = [mm for mm in m if mm.get("status") != "sure"]
    unlisted = [mm["line"] for mm in left if mm["line"] not in listed]
    n_exact = sum(1 for r in credits if r["_key"]["cat"] in EXACT)
    n_net = sum(1 for r in credits if r["_key"]["cat"] in NET)
    inv = {r["record_key"]: r for r in R.rows("fin_invoices")}
    paid_ok = all(inv.get(k, {}).get("status") in ("paid", "part_paid") for row, mm in zip(credits, m) if mm.get("status") == "sure" for k in mm.get("invoices") or [])
    st2, ans2 = R.post("fin4-main01-test", {"lines": rows, "now": "2027-03-31T07:00:00.000Z"}, timeout=900)
    again = ((ans2.get("result") or {}) if isinstance(ans2, dict) else {})
    metrics = {
        "exact cases matched (sure, right invoices)": round(100.0 * exact_ok / max(1, n_exact), 1),
        "TDS-short and fee-net cases matched": round(100.0 * net_ok / max(1, n_net), 1),
        "wrong matches marked sure": len(wrong_sure),
        "leftovers not listed for a person": len(unlisted),
        "uploads that failed": len(errors),
        "lines: sure / maybe / not matched": f"{sum(1 for x in m if x.get('status') == 'sure')} / {sum(1 for x in m if x.get('status') == 'maybe')} / {sum(1 for x in m if x.get('status') == 'unmatched')}",
        "invoices of sure matches marked paid or part paid": "yes" if paid_ok else "NO",
        "same statement again: new lines": (again.get("lines") if st2 == 200 else f"HTTP {st2}"),
    }
    marks = {"exact cases matched (sure, right invoices)": (">=", 100.0), "TDS-short and fee-net cases matched": (">=", 90.0),
             "wrong matches marked sure": ("==", 0), "leftovers not listed for a person": ("==", 0), "uploads that failed": ("==", 0)}
    ok = R.report(f"FIN-4 replay, set {which}: {len(credits)} money-in lines", metrics, marks)
    for z in wrong_sure[:10] + misses[:14] + errors[:3]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
