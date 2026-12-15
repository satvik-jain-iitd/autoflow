#!/usr/bin/env python3
"""
desk_fin2.py - runs FIN-2's reading and checking code (the same JavaScript the workflow runs) over a bill set with node,
without n8n and without the model, in the replay's order (so duplicates see the bills before them).

    python3 install/desk_fin2.py          (the 50 bills)
    python3 install/desk_fin2.py --set H  (the 15 unseen bills: only for the last run)

It prints the same measures as the replay. The n8n replay is still the proof; this is for quick checks.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "blueprint"))
import fin2  # noqa: E402

HARNESS = r"""
const D = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const B = Object.assign({}, D.bills_settings);
const saved = []; const out = [];
for (const bill of D.bills) {
  const b = readBill(bill.text, B.own_gstins);
  const s = D.suppliers.find(r => b.gstin && r.gstin.toUpperCase() === String(b.gstin).toUpperCase()) || D.suppliers.find(r => normName(r.name) === normName(b.supplier_name)) || null;
  b.supplier_key = s ? s.record_key : (b.gstin ? String(b.gstin).toUpperCase() : 'name:' + normName(b.supplier_name));
  if (s) b.supplier_name = s.name;
  const today = `2027-${bill.now_day > 31 ? '04' : '03'}-${String(bill.now_day > 31 ? bill.now_day - 31 : bill.now_day).padStart(2, '0')}`;
  const c = checkBill(b, s, saved.filter(r => r.supplier_key === b.supplier_key), B, today);
  let status = c.status === 'awaiting_approval' ? 'approved' : c.status;
  saved.push({ record_key: bill.id, supplier_key: b.supplier_key, bill_no: b.bill_no, bill_date: b.bill_date, status });
  out.push({ id: bill.id, got: { bill_no: b.bill_no, bill_date: b.bill_date, total: b.total, status, flags: c.flags, account: c.account, pay_by: c.pay_by,
    over: c.over_limit }, truth: bill.truth });
}
console.log(JSON.stringify(out));
"""


def score(out, label):
    real = [o for o in out if o["truth"]["expect"] != "not_a_bill"]
    fields_ok = [o for o in real if o["got"]["bill_no"] == o["truth"]["bill_no"] and o["got"]["bill_date"] == o["truth"]["bill_date"]
                 and o["got"]["total"] is not None and abs(o["got"]["total"] - o["truth"]["total"]) < 0.01]
    dups = [o for o in out if o["truth"]["expect"] == "duplicate"]
    mism = [o for o in out if "sum mismatch" in o["truth"]["planted"]]
    over = [o for o in out if o["truth"].get("over_limit")]
    print(f"{label}: fields right {len(fields_ok)}/{len(real)} = {100.0 * len(fields_ok) / max(1, len(real)):.1f}%; "
          f"duplicates caught {sum(o['got']['status'] == 'duplicate' for o in dups)}/{len(dups)}; "
          f"sum mismatches flagged {sum(o['got']['status'] == 'needs_review' and any('sums' in f or 'item rows' in f for f in o['got']['flags']) for o in mism)}/{len(mism)}; "
          f"over-limit saved as draft {sum(o['got']['status'] == 'draft' for o in over)}; "
          f"status right {sum(o['got']['status'] == o['truth']['expect'] for o in out)}/{len(out)}")
    for o in out:
        g, t = o["got"], o["truth"]
        bad = []
        if t["expect"] != "not_a_bill":
            for k in ("bill_no", "bill_date"):
                if g[k] != t[k]:
                    bad.append(f"{k} {g[k]!r} want {t[k]!r}")
            if g["total"] is None or abs(g["total"] - t["total"]) >= 0.01:
                bad.append(f"total {g['total']} want {t['total']}")
        if g["status"] != t["expect"]:
            bad.append(f"status {g['status']} want {t['expect']} ({t['planted'] or 'clean'}) flags={g['flags']}")
        if bad:
            print("  -", o["id"], "L" + str(t.get("layout")), "scan" if t.get("scanned") else "", "; ".join(bad))


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(ROOT, "demo_data", "fin2", "holdout.json" if which == "H" else "scenarios.json")))
    data = {"bills_settings": fin2.BILLS, "suppliers": d["suppliers"], "bills": d["bills"]}
    with tempfile.TemporaryDirectory() as tmp:
        js, dj = os.path.join(tmp, "desk.js"), os.path.join(tmp, "data.json")
        open(js, "w").write(fin2.PARSE_JS + fin2.CHECK_JS + HARNESS)
        json.dump(data, open(dj, "w"))
        res = subprocess.run(["node", js, dj], capture_output=True, text=True)
        if res.returncode:
            raise SystemExit(res.stderr[-2000:])
        score(json.loads(res.stdout), "set " + which)


if __name__ == "__main__":
    main()
