#!/usr/bin/env python3
"""
replay_ops1.py - loads each demo dataset into the two demo tools (ops_contacts_crm and ops_contacts_books) on YOUR n8n,
runs the nightly sync twice, and scores it against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_ops1.py            (datasets D1 and D2; needs OPS-1 published)
    python3 install/replay_ops1.py --set H    (the unseen dataset D3; run once, at the end)

Pass mark (TUC sheet): 0 duplicates created; conflicts settled by the rule in 100%; 0 deletions; a second run makes 0
changes. The answer key (demo_data/ops1) also lists every change, creation and report the map asks for.
"""
import json
import os
import re
import sys

import replay_lib as R


def norm_email(x):
    return str(x or "").strip().lower()


def norm_phone(x):
    d = re.sub(r"\D", "", str(x or ""))
    return d[-10:] if len(d) >= 10 else ""


def run_set(name, d):
    R.clear(["ops_contacts_crm", "ops_contacts_books", "ops_sync_log"])
    R.insert("ops_contacts_crm", d["crm"])
    R.insert("ops_contacts_books", d["books"])
    n_crm, n_books = len(d["crm"]), len(d["books"])
    st, ans = R.post("ops1-main01-test", {"now": "2027-03-10T20:10:00.000Z"}, timeout=600)
    res = (((ans.get("result") or {}).get("maps") or [{}])[0]) if isinstance(ans, dict) else {}
    errors = [] if st == 200 and res.get("status") == "done" else [f"{name} run 1: HTTP {st} {str(ans)[:300]}"]
    k = d["key"]
    got_changes = sorted([c["side"], c["record_key"], c["field"], c["new"]] for c in res.get("changes") or [])
    want_changes = sorted(k["changes"])
    got_creates, want_creates = sorted(res.get("creates") or []), sorted(k["creates"])
    got_conf = sorted([c["source"], c["field"]] for c in res.get("conflicts") or [])
    got_dup = sorted(c["source"] for c in res.get("duplicates") or [])
    got_missing = sorted(res.get("missing_in_source") or [])
    crm, books = R.rows("ops_contacts_crm"), R.rows("ops_contacts_books")
    # Duplicates created: the same email or phone on two books records that were not already planted that way.
    planted = {norm_email(b["email"]) for b in d["books"] if sum(1 for x in d["books"] if norm_email(x["email"]) == norm_email(b["email"])) > 1}
    seen, dup_created = {}, 0
    for b in books:
        e = norm_email(b.get("email"))
        if e and e in seen and e not in planted:
            dup_created += 1
        seen[e] = True
    have = {r["record_key"] for r in crm} | {r["record_key"] for r in books}
    deletions = sum(1 for r in d["crm"] + d["books"] if r["record_key"] not in have)
    # Every 'both' field settled by the rule: the planted conflicts that a rule decides are among the changes, the person ones are reported.
    both_fields = {"address", "name"}
    rule_ok = all(c in got_changes for c in want_changes if c[2] in both_fields) and got_conf == sorted(k["conflicts"])
    st2, ans2 = R.post("ops1-main01-test", {"now": "2027-03-10T21:10:00.000Z"}, timeout=600)
    res2 = (((ans2.get("result") or {}).get("maps") or [{}])[0]) if isinstance(ans2, dict) else {}
    second = len(res2.get("changes") or []) + len(res2.get("creates") or []) if st2 == 200 else 999
    out = {
        "duplicates created": dup_created, "conflicts settled by the rule": 100.0 if rule_ok else 0.0, "deletions": deletions,
        "second run: changes": second, "runs that failed": len(errors),
        "changes equal the key": f"{len(set(map(tuple, got_changes)) & set(map(tuple, want_changes)))} of {len(want_changes)} (extra {len(set(map(tuple, got_changes)) - set(map(tuple, want_changes)))})",
        "creations equal the key": "yes" if got_creates == want_creates else f"NO got {got_creates}",
        "duplicates reported": "yes" if got_dup == sorted(k["duplicates"]) else f"NO got {got_dup}",
        "missing reported, not deleted": "yes" if got_missing == sorted(k["missing"]) else f"NO got {got_missing}",
    }
    detail = [("extra", c) for c in got_changes if c not in want_changes][:8] + [("missed", c) for c in want_changes if c not in got_changes][:8]
    return out, errors, detail


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    sets = json.load(open(os.path.join(R.ROOT, "demo_data", "ops1", "holdout.json" if which == "H" else "scenarios.json")))
    ok_all = True
    for name, d in sets.items():
        out, errors, detail = run_set(name, d)
        marks = {"duplicates created": ("==", 0), "conflicts settled by the rule": (">=", 100.0), "deletions": ("==", 0),
                 "second run: changes": ("==", 0), "runs that failed": ("==", 0)}
        ok_all &= R.report(f"OPS-1 replay, dataset {name}: {len(d['crm'])} CRM and {len(d['books'])} books records", out, marks)
        for z in detail + errors:
            print("  -", z)
    raise SystemExit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
