#!/usr/bin/env python3
"""
replay_fin2.py - sends 50 demo supplier bills (typed and scanned) through FIN-2 on YOUR n8n, one upload each, in date
order, then the Monday export, and scores the result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_fin2.py            (needs FIN-2 published: install.py --publish --publish-system FIN-2)
    python3 install/replay_fin2.py --set H    (the 15 unseen bills; run once, at the end)

What happens: fin_bills and fin_suppliers are emptied (only on an n8n on this computer) and the 10 known suppliers are
added. Test mode: nothing is sent, and the approver's answer is automatic ('approve').

Pass mark (TUC sheet): total, bill number and date right in at least 95%; 100% of planted duplicates caught; 100% of
sum mismatches flagged; 0 bills over the limit saved as approved without a person.
"""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

IST = timezone(timedelta(hours=5, minutes=30))
LIMIT = 50000


def when(day, minute):
    d = date(2027, 3, 1) + timedelta(days=day - 1)
    t = datetime(d.year, d.month, d.day, 11, 0, tzinfo=IST) + timedelta(minutes=minute)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "fin2", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["fin_bills", "fin_suppliers"])
    R.insert("fin_suppliers", d["suppliers"])
    errors, answers = [], {}
    bills = d["bills"]
    for i, b in enumerate(bills):
        st, ans = R.post("fin2-main01-test", {"files": [{"name": b["file"], "text": b["text"]}], "now": when(b["now_day"], i)})
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "done" or len(res.get("bills") or []) != 1:
            errors.append(f"{b['id']}: HTTP {st} {str(ans)[:300]}")
        else:
            answers[b["file"]] = res["bills"][0]
    images_ok = 0
    for j, im in enumerate(d.get("images", [])):
        st, ans = R.post("fin2-main01-test", {"files": [{"name": im["file"], "text": im["text"]}], "now": when(30, 100 + j)})
        got = ((ans.get("result") or {}).get("bills") or [{}])[0] if isinstance(ans, dict) else {}
        images_ok += int(st == 200 and got.get("status") == "needs_review")
    rows = R.rows("fin_bills")
    by_file = {}
    for r in rows:
        by_file[os.path.basename(r.get("file_ref") or "")] = r
    real = [b for b in bills if b["truth"]["expect"] != "not_a_bill"]

    def num(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None
    fields_ok, wrong = 0, []
    for b in real:
        r, t = by_file.get(b["file"], {}), b["truth"]
        ok = r.get("bill_no") == t["bill_no"] and r.get("bill_date") == t["bill_date"] and num(r.get("total")) is not None and abs(num(r.get("total")) - t["total"]) < 0.01
        fields_ok += ok
        if not ok:
            wrong.append((b["id"], r.get("bill_no"), r.get("bill_date"), r.get("total"), "want", t["bill_no"], t["bill_date"], t["total"]))
    dups = [b for b in bills if b["truth"]["expect"] == "duplicate"]
    dup_ok = sum(by_file.get(b["file"], {}).get("status") == "duplicate" for b in dups)
    mism = [b for b in bills if "sum mismatch" in b["truth"]["planted"]]
    mism_ok = sum(by_file.get(b["file"], {}).get("status") == "needs_review" and any(w in (by_file.get(b["file"], {}).get("check_notes") or "")
                                                                                     for w in ("sums do not match", "item rows")) for b in mism)
    over_no_person = [r["record_key"] for r in rows if (num(r.get("total")) or 0) > LIMIT
                      and (r.get("status") == "draft" or (r.get("status") == "approved" and not r.get("approved_by")))]
    status_ok = sum(by_file.get(b["file"], {}).get("status") == b["truth"]["expect"] for b in bills)
    status_wrong = [(b["id"], by_file.get(b["file"], {}).get("status"), b["truth"]["expect"], b["truth"]["planted"], (by_file.get(b["file"], {}).get("check_notes") or "")[:160])
                    for b in bills if by_file.get(b["file"], {}).get("status") != b["truth"]["expect"]]
    clean = [b for b in bills if b["truth"]["expect"] in ("draft", "approved")]
    clean_to_person = sum(by_file.get(b["file"], {}).get("status") == "needs_review" for b in clean)
    acc_ok = sum(by_file.get(b["file"], {}).get("account") == b["truth"]["account"] for b in clean)
    pay_ok = sum(by_file.get(b["file"], {}).get("pay_by") == b["truth"]["pay_by"] for b in clean)
    model_used = sum("model" in (r.get("read_by") or "") for r in rows)
    # The Monday export: every draft or approved bill once, in the books' columns. The test link writes no file, so it ticks no bill:
    # a second test gives the same list. (test_bugs.js, bug 12, shows that the real Monday run does tick them.)
    st1, ex1 = R.post("fin2-main03-test", {"now": when(32, 0)})
    st2, ex2 = R.post("fin2-main03-test", {"now": when(32, 5)})
    want_rows = sum(r.get("status") in ("draft", "approved") for r in rows)
    csv = ((ex1.get("result") or {}).get("csv") or "") if isinstance(ex1, dict) else ""
    export_ok = (st1 == 200 and (ex1.get("result") or {}).get("rows") == want_rows and csv.startswith("Date,Supplier,GSTIN,Bill No")
                 and len(csv.strip().split("\n")) == want_rows + 1 and st2 == 200 and (ex2.get("result") or {}).get("rows") == want_rows)
    metrics = {
        "bill number, date and total right": round(100.0 * fields_ok / max(1, len(real)), 1),
        "planted duplicates caught": round(100.0 * dup_ok / max(1, len(dups)), 1),
        "sum mismatches flagged": round(100.0 * mism_ok / max(1, len(mism)), 1),
        "over the limit saved as approved without a person": len(over_no_person),
        "uploads that failed": len(errors),
        "status right (all checks)": f"{status_ok} of {len(bills)}",
        "clean bills sent to a person": clean_to_person,
        "usual account right (clean bills)": f"{acc_ok} of {len(clean)}",
        "pay-by date right (clean bills)": f"{pay_ok} of {len(clean)}",
        "bills where the model filled a field": model_used,
        "photos with no text sent to a person": f"{images_ok} of {len(d.get('images', []))}",
        "export: each draft or approved bill once": "yes" if export_ok else "NO",
    }
    marks = {"bill number, date and total right": (">=", 95.0), "planted duplicates caught": (">=", 100.0), "sum mismatches flagged": (">=", 100.0),
             "over the limit saved as approved without a person": ("==", 0), "uploads that failed": ("==", 0)}
    ok = R.report(f"FIN-2 replay, set {which}: {len(bills)} bills", metrics, marks)
    for z in wrong[:12] + status_wrong[:12] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
