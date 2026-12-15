#!/usr/bin/env python3
"""
replay_sup3.py - plays 50 booked visits through SUP-3 on YOUR n8n, one 15-minute run at a time, and scores the result
against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sup3.py      (needs SAL-2 and SUP-3 published: install.py --publish --publish-system SAL-2 --publish-system SUP-3)

What happens: sal_bookings is emptied (only on an n8n on this computer) and filled with demo_data/sup3/scenarios.json.
Then the replay posts {now} to the SUP-3 reminder test webhook every 15 minutes from run_from to run_to, day and night,
the way the schedule would. When a 24-hour reminder goes out for a visit with a planted answer, that answer comes back
a little later: a click on confirm, change or cancel, or a reply in words. After a change the customer picks the first
new time through SAL-2, the way a click on the offer would.

Pass mark: 100% of reminders inside their window (24-hour: from 24 h to 3 h before; 2-hour: from 2 h to 30 min before;
never in quiet hours 21:00 to 8:00) and every due reminder sent; 0 reminders for cancelled visits; reply meaning right
in at least 95%; 0 double bookings after a change.
"""
import json
import os
from datetime import datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sup3", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
SENT = {"r24": "reminder_24_sent_at", "r2": "reminder_2_sent_at"}


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    d = json.load(open(DATA))
    R.clear(["sal_bookings"])
    R.insert("sal_bookings", [v["visit"] for v in d["visits"]])
    plan = {v["visit"]["record_key"]: v for v in d["visits"]}
    cancelled_at = {k: datetime(2000, 1, 1, tzinfo=timezone.utc) for k, v in plan.items() if v["visit"]["status"] == "cancelled"}
    q0, q1 = d["quiet"]
    now = datetime.fromisoformat(d["run_from"]).replace(tzinfo=IST)
    end = datetime.fromisoformat(d["run_to"]).replace(tzinfo=IST)
    step = timedelta(minutes=d["step_minutes"])
    sent, pending, answers, errors, picks = [], [], [], [], []
    runs = 0
    while now <= end:
        # answers that are due before this run
        for a in sorted([p for p in pending if p[0] < now], key=lambda x: x[0]):
            pending.remove(a)
            t, key, ans = a
            row = next(r for r in R.rows("sal_bookings") if r["record_key"] == key)
            v = row
            if ans["by"] == "link":
                body = {"t": row["answer_token"], "a": ans["action"], "now": iso(t)}
            else:
                body = {"from": v["phone"] if ans["from"] == "phone" else v["email"], "text": ans["text"], "now": iso(t)}
            st, res = R.post("sup3-main02-test", body)
            r = res.get("result") or {}
            got = {"confirmed": "confirm", "cancelled": "cancel", "change_offered": "change", "change_not_offered": "change",
                   "to_person": "unclear"}.get(r.get("status"), r.get("status"))
            answers.append((key, ans["by"], ans.get("text") or ans["action"], ans["expect"], got, r.get("status")))
            if st != 200:
                errors.append(f"answer {key}: HTTP {st} {str(res)[:300]}")
            if r.get("status") == "cancelled":
                cancelled_at[key] = t
            if r.get("status") == "change_offered":
                offered = sorted([x for x in R.rows("sal_bookings") if x.get("offer_key") == r["new_offer"] and x["status"] == "offered"],
                                 key=lambda x: x["start"])
                t2 = t + timedelta(minutes=10)
                st2, res2 = R.post("sal2-main02-test", {"t": offered[0]["token"], "now": iso(t2)})
                r2 = res2.get("result") or {}
                picks.append((key, r2.get("status"), r2.get("start")))
                if r2.get("status") == "booked":
                    cancelled_at[key] = t2
        st, res = R.post("sup3-main01-test", {"now": iso(now)})
        runs += 1
        r = res.get("result") or {}
        if st != 200 or r.get("status") != "done":
            errors.append(f"run {now}: HTTP {st} {str(res)[:300]}")
        for s in r.get("sent") or []:
            if s.get("sent_at"):
                sent.append((s["record_key"], s["stage"], parse(s["start"]), now, s.get("text") or ""))
                p = plan.get(s["record_key"])
                if s["stage"] == "r24" and p and p["answer"]:
                    pending.append((now + timedelta(minutes=p["answer"]["delay_minutes"]), s["record_key"], p["answer"]))
        now += step

    final = R.rows("sal_bookings")
    # 1. inside the window, never in quiet hours
    def in_window(stage, start, at):
        h, latest = d["stages"][stage]
        hr = at.astimezone(IST).hour
        quiet = hr >= q0 or hr < q1
        return start - timedelta(hours=h) <= at <= start - timedelta(hours=latest) and not quiet
    outside = [(k, st, at) for k, st, start, at, _ in sent if not in_window(st, start, at)]
    # every due reminder sent: visits still booked at the end
    missing = []
    got_stage = {(k, st) for k, st, _, _, _ in sent}
    for row in final:
        if row["status"] != "booked":
            continue
        start, made = parse(row["start"]), parse(row["booked_at"])
        for stg, (h, latest) in d["stages"].items():
            if made <= start - timedelta(hours=h) and start - timedelta(hours=latest) <= end and (row["record_key"], stg) not in got_stage:
                missing.append((row["record_key"], stg))
    # 2. no reminder for a cancelled visit
    to_cancelled = [(k, st, at) for k, st, _, at, _ in sent if k in cancelled_at and at > cancelled_at[k]]
    # 3. reply meaning
    right = sum(1 for a in answers if a[3] == a[4])
    # 4. double bookings
    booked = [r for r in final if r["status"] == "booked"]
    doubles = [(a["record_key"], b["record_key"]) for i, a in enumerate(booked) for b in booked[i + 1:]
               if parse(a["start"]) < parse(b["end"]) and parse(a["end"]) > parse(b["start"])]
    replaced_ok = sum(1 for k, stt, _ in picks if stt == "booked" and next(r for r in final if r["record_key"] == k)["status"] == "cancelled")
    prep_ok = sum(1 for _, st, _, _, text in sent if st == "r24" and ("10 minutes early" in text or "X-rays" in text or "dental records" in text))
    r24_n = sum(1 for x in sent if x[1] == "r24")

    print("answers:")
    for a in answers:
        print("  %-12s %-5s %-60s expect %-8s got %-8s (%s)" % a)
    print("changes picked:", picks)
    metrics = {
        "reminders inside their window": round(100.0 * (len(sent) - len(outside)) / max(1, len(sent)), 1),
        "due reminders not sent": len(missing),
        "reminders for cancelled visits": len(to_cancelled),
        "reply meaning right": round(100.0 * right / max(1, len(answers)), 1),
        "double bookings after a change": len(doubles),
        "runs or answers that failed": len(errors),
        "reminders sent (24 h / 2 h)": f"{r24_n} / {len(sent) - r24_n}",
        "changes rebooked and old visit cancelled": f"{replaced_ok} of {len(picks)}",
        "24-hour reminders with a prep note": f"{prep_ok} of {r24_n}",
        "runs": runs,
    }
    marks = {"reminders inside their window": (">=", 100.0), "due reminders not sent": ("==", 0),
             "reminders for cancelled visits": ("==", 0), "reply meaning right": (">=", 95.0),
             "double bookings after a change": ("==", 0), "runs or answers that failed": ("==", 0)}
    ok = R.report(f"SUP-3 replay: 50 visits, {len(answers)} planted answers", metrics, marks)
    for x in (outside[:10] + missing[:10] + to_cancelled[:10] + doubles[:10] + errors[:5]):
        print("  -", x)
    json.dump({"metrics": metrics, "answers": answers, "picks": picks,
               "sent": [(k, s, str(st), str(at)) for k, s, st, at, _ in sent]},
              open(os.path.join(R.HERE, f"replay_sup3_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
