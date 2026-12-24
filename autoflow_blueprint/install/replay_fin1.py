#!/usr/bin/env python3
"""
replay_fin1.py - plays 80 invoices through FIN-1 on YOUR n8n, one simulated working morning at a time, and scores the
result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_fin1.py      (needs FIN-1 published: install.py --publish --publish-system FIN-1)

What happens: fin_invoices and fin_reminder_log are emptied (only on an n8n on this computer) and filled from
demo_data/fin1/scenarios.json. Every day the replay posts {now: that day 10:50 India time} to the FIN-1 test webhook.
Between runs it plays the events: money arrives (an update of paid_amount, as the bank match would do), or the customer
replies (a promise with a date, a dispute, "already paid") through the FIN-1 reply test webhook. Six invoices are added
when they are already 10 days overdue. One run at 8 pm and the Sundays check that nothing goes out of hours.

The expected notes are worked out here from the rule, on their own: stage k is due on (due date + days[k]) moved to the
next working day; an invoice found late gets the stage meant for that day; paid, disputed, promised (until the date
passes), "paid, please check" and no-email invoices get nothing; the +30 stage is a call for the owner.

Pass mark: 0 notes on paid, promised or disputed invoices; 100% right stage on the right day; 100% of amounts in the
notes equal the row (the balance: amount minus paid); 0 notes outside business hours.
"""
import json
import os
import re
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "fin1", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def at(d, h, m=0):
    return datetime(d.year, d.month, d.day, h, m, tzinfo=IST)


def inr(x):
    """₹ with Indian grouping and two decimals, the way the notes write it."""
    s = f"{x:.2f}"
    whole, frac = s.split(".")
    neg = whole.startswith("-")
    whole = whole.lstrip("-")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return ("-" if neg else "") + "₹" + whole + "." + frac


def oracle(d):
    """Expected notes [(key, stage, day, balance)] and the events to play [(time, key, what, payload)]."""
    hol = set(d["holidays"])
    working = lambda x: x.weekday() <= 5 and x.isoformat() not in hol
    def nxt(x):
        while not working(x):
            x += timedelta(days=1)
        return x
    start, end = date.fromisoformat(d["start_day"]), date.fromisoformat(d["end_day"])
    notes, events = [], []
    for inv in d["invoices"]:
        r, ev = inv["row"], inv["event"]
        key, due, amount = r["record_key"], date.fromisoformat(r["due_date"]), float(r["amount"])
        paid = float(r["paid_amount"] or 0)
        promise = date.fromisoformat(r["promise_date"]) if r["promise_date"] else None
        disputed, status, attempts = r["dispute"] == "yes", "open", 0
        appears = due + timedelta(days=ev["days_after_due"]) if ev and ev["kind"] == "appears" else None
        if appears:
            events.append((at(appears, 8), key, "appear", None))
        fired, pending = False, []   # pending: [(day it takes effect, change)]
        day_of = lambda j: nxt(due + timedelta(days=d["days"][j]))
        x = start
        while x <= end:
            for p in [p for p in pending if p[0] < x]:
                pending.remove(p)
                kind, val = p[1]
                if kind == "paid":
                    paid = val
                elif kind == "promise":
                    promise = val
                elif kind == "dispute":
                    disputed = True
                elif kind == "claim":
                    status = "check_payment"
            if working(x) and (not appears or x >= appears) and status == "open":
                bal = round(amount - paid, 2)
                if bal <= 0 or disputed or (promise and promise >= x) or not r["customer_email"]:
                    pass
                elif attempts < len(d["days"]) and day_of(attempts) <= x:
                    k = attempts
                    while k + 1 < len(d["days"]) and day_of(k + 1) <= x:
                        k += 1
                    attempts = k + 1
                    notes.append((key, attempts, x, bal))
                    if attempts == d["call_stage"]:
                        status = "with_owner"
                    if ev and not fired and ev.get("after") and attempts >= ev["after"]:
                        fired = True
                        t = at(x, 15)
                        if ev["kind"] == "payment":
                            new_paid = amount if not ev["part"] else round(amount * 0.4, 2)
                            events.append((t, key, "payment", new_paid))
                            pending.append((x, ("paid", new_paid)))
                        elif ev["kind"] == "promise":
                            pdate = x + timedelta(days=ev["days"])
                            events.append((t, key, "reply", {"text": ev["words"].format(d=pdate.strftime("%d %b")), "expect": "promised", "date": str(pdate)}))
                            pending.append((x, ("promise", pdate)))
                            if ev["pays_before"]:
                                pay_day = pdate - timedelta(days=1)
                                events.append((at(pay_day, 15), key, "payment", amount))
                                pending.append((pay_day, ("paid", amount)))
                        elif ev["kind"] == "dispute":
                            events.append((t, key, "reply", {"text": ev["words"], "expect": "disputed"}))
                            pending.append((x, ("dispute", True)))
                        else:
                            events.append((t, key, "reply", {"text": ev["words"], "expect": "check_payment"}))
                            pending.append((x, ("claim", True)))
            x += timedelta(days=1)
    return notes, sorted(events, key=lambda e: e[0])


def main():
    d = json.load(open(DATA))
    hol = set(d["holidays"])
    want_notes, events = oracle(d)
    late = {i["row"]["record_key"] for i in d["invoices"] if i["event"] and i["event"]["kind"] == "appears"}
    R.clear(["fin_invoices", "fin_reminder_log"])
    R.insert("fin_invoices", [i["row"] for i in d["invoices"] if i["row"]["record_key"] not in late])
    rows_by = {i["row"]["record_key"]: i["row"] for i in d["invoices"]}
    amount = {k: float(r["amount"]) for k, r in rows_by.items()}
    paid_now = {k: float(r["paid_amount"] or 0) for k, r in rows_by.items()}
    blocked_from = {}   # key -> time from which no note may go (paid, disputed, claim) ; promise handled by window
    # key -> (time the promise was made, date it runs to). A note sent before the promise was made is fine.
    promise_until = {k: (datetime(2000, 1, 1, tzinfo=timezone.utc), date.fromisoformat(r["promise_date"])) for k, r in rows_by.items() if r["promise_date"]}
    for k, r in rows_by.items():
        if r["dispute"] == "yes" or (r["paid_amount"] and float(r["paid_amount"]) >= float(r["amount"])):
            blocked_from[k] = datetime(2000, 1, 1, tzinfo=timezone.utc)
    got, money_bad, replies, errors, runs = [], [], [], [], []
    hh, mm = map(int, d["run_time_ist"].split(":"))
    stamps = []
    x = date.fromisoformat(d["start_day"])
    while x <= date.fromisoformat(d["end_day"]):
        stamps.append(at(x, hh, mm))
        x += timedelta(days=1)
    stamps.append(datetime.fromisoformat(d["late_run"]).replace(tzinfo=IST))
    stamps.sort()
    ei = 0
    for now in stamps:
        while ei < len(events) and events[ei][0] < now:
            t, k, what, val = events[ei]
            if what == "appear":
                R.insert("fin_invoices", [rows_by[k]])
            elif what == "payment":
                R.update("fin_invoices", k, {"paid_amount": str(val)})
                paid_now[k] = val
                if val >= amount[k]:
                    blocked_from[k] = t
            else:
                st, ans = R.post("fin1-main02-test", {"from": rows_by[k]["customer_email"], "text": val["text"], "now": iso(t)})
                res = ans.get("result") or {}
                replies.append((k, val["text"], val["expect"], res.get("status"), val.get("date", ""), res.get("promise_date", "")))
                if st != 200:
                    errors.append(f"reply {k}: HTTP {st} {str(ans)[:200]}")
                if val["expect"] == "promised":
                    promise_until[k] = (t, date.fromisoformat(val["date"]))
                else:
                    blocked_from[k] = t
            ei += 1
        st, ans = R.post("fin1-main01-test", {"now": iso(now)})
        res = ans.get("result") or {}
        runs.append((now.strftime("%a %d %b %H:%M"), st, res.get("status"), res.get("reason", ""), len(res.get("sent") or []), ans.get("_seconds")))
        if st != 200 or res.get("status") not in ("done", "not now"):
            errors.append(f"run {now}: HTTP {st} {str(ans)[:300]}")
        for s in res.get("sent") or []:
            if s.get("outcome") in ("sent", "owner_told"):
                got.append((s["record_key"], s["stage"], now.date(), now, s))
                if s.get("kind") == "note":
                    bal = round(amount[s["record_key"]] - paid_now[s["record_key"]], 2)
                    # A customer who paid a part is thanked for it: that one amount must equal paid_amount. Every other amount is the balance.
                    text, part = s.get("text") or "", paid_now[s["record_key"]]
                    thanks = f"Thank you for the {inr(part)} you have already paid"
                    found = re.findall(r"₹[\d,]+\.\d{2}", text.replace(thanks, "", 1) if part else text)
                    if not found or any(f != inr(bal) for f in found):
                        money_bad.append((s["record_key"], s["stage"], found, inr(bal)))

    want = {(k, st, dy) for k, st, dy, _ in want_notes}
    have = {(k, st, dy) for k, st, dy, _, _ in got}
    on_blocked = [(k, st, dy) for k, st, dy, now, _ in got
                  if (k in blocked_from and now > blocked_from[k]) or (k in promise_until and now > promise_until[k][0] and promise_until[k][1] >= dy)]
    off_hours = [(k, st, dy) for k, st, dy, now, _ in got
                 if dy.weekday() == 6 or dy.isoformat() in hol or not (9 <= now.astimezone(IST).hour < 19)]
    notes_n = sum(1 for g in got if g[4].get("kind") == "note")
    calls_n = len(got) - notes_n
    reply_ok = sum(1 for r in replies if r[2] == r[3] and (r[2] != "promised" or r[4] == r[5]))
    for r in replies:
        print("  reply %-14s %-62s expect %-13s got %-13s %s %s" % r)
    metrics = {
        "notes on paid, promised or disputed invoices": len(on_blocked),
        "right stage on the right day": round(100.0 * len(want & have) / max(1, len(want)), 1),
        "notes or calls that were not due": len(have - want),
        "amounts in notes equal the row": round(100.0 * (notes_n - len(money_bad)) / max(1, notes_n), 1),
        "notes outside business hours": len(off_hours),
        "runs or replies that failed": len(errors),
        "notes / calls for the owner": f"{notes_n} / {calls_n}",
        "replies read right": f"{reply_ok} of {len(replies)}",
        "runs": len(runs),
    }
    marks = {"notes on paid, promised or disputed invoices": ("==", 0), "right stage on the right day": (">=", 100.0),
             "notes or calls that were not due": ("==", 0), "amounts in notes equal the row": (">=", 100.0),
             "notes outside business hours": ("==", 0), "runs or replies that failed": ("==", 0)}
    ok = R.report(f"FIN-1 replay: 80 invoices, {len(want)} expected notes and calls", metrics, marks)
    for z in (sorted(want - have)[:10]):
        print("  - missing:", z)
    for z in (sorted(have - want)[:10]):
        print("  - not due:", z)
    for z in on_blocked[:10] + money_bad[:10] + errors[:5]:
        print("  -", z)
    json.dump({"metrics": metrics, "runs": runs, "replies": replies, "got": [(k, s, str(dy)) for k, s, dy, _, _ in got]},
              open(os.path.join(R.HERE, f"replay_fin1_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1, default=str)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
