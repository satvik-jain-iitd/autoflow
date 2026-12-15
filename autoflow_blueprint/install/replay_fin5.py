#!/usr/bin/env python3
"""
replay_fin5.py - plays one year for 5 test entities through FIN-5 on YOUR n8n and scores the result against the pass mark
in the TUC sheet (written before any run).

    python3 install/replay_fin5.py      (needs FIN-5 published: install.py --publish --publish-system FIN-5)

What happens: fin_deadlines is emptied (only on an n8n on this computer). On the 1st of each month from April 2027 to
March 2028 the calendar run makes the next three months (the 5 entities are passed in test mode). Every morning the
reminder run goes. Most deadlines are marked done (with an acknowledgement number) the evening before they are due;
every eighth one is marked done a few days late, and every thirteenth is never marked.

Pass mark: generated dates equal the hand-typed reference calendar (demo_data/fin5/reference.json) 100%; reminders stop
when an acknowledgement is recorded 100%; every overdue item raises an alert.
"""
import json
import os
import zlib
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

REF = os.path.join(R.ROOT, "demo_data", "fin5", "reference.json")
IST = timezone(timedelta(hours=5, minutes=30))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def at(d, h, m=0):
    return datetime(d.year, d.month, d.day, h, m, tzinfo=IST)


def reference(ref):
    want = set()
    for ek, obs in ref["expected"].items():
        for ob in obs:
            if isinstance(ob, list):
                want.add((ek, ob[0], ob[1]))
            else:
                name = ob.replace(" 24", "").replace(" 22", "")
                for d in ref["lists"][ob]:
                    want.add((ek, name if not name.startswith("Advance tax") else "Advance tax", d))
    return want


def main():
    ref = json.load(open(REF))
    R.clear(["fin_deadlines"])
    lo, hi = ref["window"]
    start, end = date.fromisoformat(lo), date.fromisoformat(hi)
    errors = []
    # 1. the calendar runs
    x = start
    while x <= end:
        if x.day == 1:
            st, ans = R.post("fin5-main01-test", {"now": iso(at(x, 10, 35)), "entities": ref["entities"]})
            if st != 200 or (ans.get("result") or {}).get("status") != "done":
                errors.append(f"calendar {x}: HTTP {st} {str(ans)[:300]}")
        x += timedelta(days=1)
    rows = R.rows("fin_deadlines")
    got = {(r["entity"], "Advance tax" if r["obligation"].startswith("Advance tax") else r["obligation"], r["due_date"]) for r in rows if lo <= r["due_date"] <= hi}
    want = reference(ref)
    # 2. done marks: the evening before the due date; every 8th a few days late; every 13th never
    plan = {}
    for r in rows:
        h = zlib.crc32(r["record_key"].encode())
        due = date.fromisoformat(r["due_date"])
        if due > end:
            continue
        if h % 13 == 0:
            plan[r["record_key"]] = None
        elif h % 8 == 0:
            plan[r["record_key"]] = at(due + timedelta(days=3), 18)
        else:
            plan[r["record_key"]] = at(due - timedelta(days=1), 18)
    done_at = {}
    reminders, overdue_alerts = [], {}
    x = start
    marks = sorted((t, k) for k, t in plan.items() if t)
    mi = 0
    while x <= end:
        now = at(x, 9, 50)
        while mi < len(marks) and marks[mi][0] < now:
            t, k = marks[mi]
            st, ans = R.post("fin5-main03-test", {"deadline": k, "ack_no": f"ACK{zlib.crc32(k.encode()) % 10**8:08d}", "now": iso(t)})
            if st != 200 or (ans.get("result") or {}).get("status") != "done":
                errors.append(f"done {k}: HTTP {st} {str(ans)[:200]}")
            done_at[k] = t
            mi += 1
        st, ans = R.post("fin5-main02-test", {"now": iso(now)})
        res = ans.get("result") or {}
        if st != 200 or res.get("status") != "done":
            errors.append(f"reminders {x}: HTTP {st} {str(ans)[:300]}")
        for rm in res.get("reminders") or []:
            reminders.append((rm["key"], now))
        for ov in res.get("overdue") or []:
            overdue_alerts.setdefault(ov["key"], []).append(x)
        x += timedelta(days=1)
    after_done = [(k, str(t)) for k, t in reminders + [(k, at(d, 9, 50)) for k, ds in overdue_alerts.items() for d in ds] if k in done_at and t > done_at[k]]
    # every deadline not done by the end of its due date must get an overdue alert the next morning, and every day until done
    missed = []
    for k, t in plan.items():
        due = date.fromisoformat(next(r["due_date"] for r in rows if r["record_key"] == k))
        done_t = done_at.get(k)
        if done_t and done_t < at(due + timedelta(days=1), 9, 50):
            continue
        last = min(end, (done_t.date() if done_t else end))
        days = [due + timedelta(days=i) for i in range(1, (last - due).days + 1)]
        if done_t:
            days = [d for d in days if at(d, 9, 50) < done_t]
        if any(d not in overdue_alerts.get(k, []) for d in days):
            missed.append((k, len(days), len(overdue_alerts.get(k, []))))
    over_n = sum(1 for k, t in plan.items() if not (t and t < at(date.fromisoformat(next(r['due_date'] for r in rows if r['record_key'] == k)) + timedelta(days=1), 9, 50)))
    metrics = {
        "generated dates equal the reference (both ways)": round(100.0 * len(got & want) / max(1, len(got | want)), 1),
        "reference deadlines missing": len(want - got), "deadlines not in the reference": len(got - want),
        "reminders or alerts after the acknowledgement": len(after_done),
        "overdue deadlines without a daily alert": len(missed),
        "runs or marks that failed": len(errors),
        "deadlines in the year / overdue ones": f"{len(want)} / {over_n}", "reminders sent": len(reminders),
    }
    marks_ = {"generated dates equal the reference (both ways)": (">=", 100.0), "reference deadlines missing": ("==", 0), "deadlines not in the reference": ("==", 0),
              "reminders or alerts after the acknowledgement": ("==", 0), "overdue deadlines without a daily alert": ("==", 0), "runs or marks that failed": ("==", 0)}
    ok = R.report("FIN-5 replay: 5 entities, April 2027 to March 2028", metrics, marks_)
    for z in sorted(want - got)[:10]:
        print("  - missing:", z)
    for z in sorted(got - want)[:10]:
        print("  - extra:", z)
    for z in after_done[:5] + missed[:5] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
