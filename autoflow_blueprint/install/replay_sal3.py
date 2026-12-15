#!/usr/bin/env python3
"""
replay_sal3.py - plays 60 lead histories through SAL-3 on YOUR n8n, one simulated working morning at a time, and
scores the result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sal3.py        (needs SAL-3 published: install.py --publish --publish-system SAL-3)

What happens: the tables sal_leads, sal_bookings and sal1_enquiries are emptied (only on an n8n on this computer) and
filled with demo_data/sal3/scenarios.json. Then every day from start_day to end_day the replay posts {now: that day
10:40 India time} to the SAL-3 test webhook, the way the schedule would. Between runs it plays the events: a lead
replies, books or opts out. One extra run at 8 pm checks that nothing goes out after hours.

The expected touches come from the rule, worked out here independently of the workflow:
  touch k is due on (anchor date + days[k]), moved to the next working day (Mon to Sat, not a holiday);
  never two touches on one day; the anchor is the lead's last message (or our last reply) until the first touch.
A reply that comes before the first follow-up only moves the anchor: the conversation is still going.

Pass mark: 0 messages to leads who replied, booked or opted out; 100% of due leads get the right step on the right
day (and no touch that was not due); at least 90% of drafts name the lead's own service; never more than 4 touches.
"""
import json
import os
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sal3", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
TABLES = ["sal_leads", "sal_bookings", "sal1_enquiries"]


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def local_day(s):
    return parse(s).astimezone(IST).date()


def working(d, holidays):
    return d.weekday() <= 5 and d.isoformat() not in holidays


def next_working(d, holidays):
    while not working(d, holidays):
        d += timedelta(days=1)
    return d


def expected(h, d):
    """The touches the rule asks for: [(step, day)], and the stop time if an event stops the sequence."""
    L, ev, hol = h["lead"], h["event"], set(d["holidays"])
    if L["status"] not in ("new", "following_up") or not L["email"]:
        return [], None
    start, end = date.fromisoformat(d["start_day"]), date.fromisoformat(d["end_day"])
    step = int(L["followup_step"] or 0)
    times = [L[k] for k in ("first_contact_at", "last_inbound_at", "last_outbound_at") if L[k]]
    anchor = L["followup_started_at"] if step > 0 else max(times, key=lambda x: parse(x))
    if ev and ev["after"] == 0:  # wrote again before any follow-up: the quiet starts from that message
        anchor = max(anchor, ev["at"], key=lambda x: parse(x))
    last = local_day(L["last_outbound_at"]) if L["last_outbound_at"] else None
    out, a = [], local_day(anchor)
    while step < min(len(d["days"]), d["max_touches"]):
        due = next_working(a + timedelta(days=d["days"][step]), hol)
        day = max(due, start)
        if last:
            day = max(day, last + timedelta(days=1))
        day = next_working(day, hol)
        if day > end:
            break
        step += 1
        out.append((step, day))
        last = day
        if ev and ev["after"] == step:
            break  # the event comes that afternoon; nothing more is due
    return out, (ev if ev and ev["after"] >= 1 else None)


def main():
    d = json.load(open(DATA))
    hol = set(d["holidays"])
    R.clear(TABLES)
    R.insert("sal_leads", [h["lead"] for h in d["histories"]])
    if d["enquiries"]:
        R.insert("sal1_enquiries", d["enquiries"])
    by_key = {h["lead"]["record_key"]: h for h in d["histories"]}
    plan = {k: expected(h, d) for k, h in by_key.items()}
    want = {(k, st, day) for k, (tl, _) in plan.items() for st, day in tl}
    # events: (time, key, kind). A reply/booking/opt-out after touch k happens on that touch's day at 3 pm India time.
    events = []
    for k, (tl, ev) in plan.items():
        h = by_key[k]
        if h["event"] and h["event"]["after"] == 0:
            events.append((parse(h["event"]["at"]), k, "reply"))
        elif ev and len(tl) >= ev["after"]:
            day = tl[ev["after"] - 1][1]
            events.append((datetime(day.year, day.month, day.day, 15, 0, tzinfo=IST), k, ev["kind"]))
    events.sort()
    stop_at = {k: t for t, k, kind in events if not (by_key[k]["event"] or {}).get("after") == 0}

    got, texts, runs, run_errors = [], {}, [], []
    day = date.fromisoformat(d["start_day"])
    end = date.fromisoformat(d["end_day"])
    hh, mm = map(int, d["run_time_ist"].split(":"))
    ei = 0
    while day <= end:
        stamps = [datetime(day.year, day.month, day.day, hh, mm, tzinfo=IST)]
        if day.isoformat() == d["late_run_day"]:
            lh, lm = map(int, d["late_run_ist"].split(":"))
            stamps.append(datetime(day.year, day.month, day.day, lh, lm, tzinfo=IST))
        for now in stamps:
            while ei < len(events) and events[ei][0] < now:
                t, k, kind = events[ei]
                L = by_key[k]["lead"]
                if kind == "reply":
                    R.update("sal_leads", k, {"last_inbound_at": iso(t), "last_contact_at": iso(t)})
                elif kind == "opt_out":
                    R.update("sal_leads", k, {"opted_out": "true"})
                else:
                    R.insert("sal_bookings", [{"record_key": f"B-{k}", "person_key": k, "email": L["email"], "name": L["name"],
                                               "start": iso(t + timedelta(days=3)), "end": iso(t + timedelta(days=3, minutes=30)),
                                               "status": "booked", "booked_at": iso(t), "service": L["service_interest"]}])
                ei += 1
            st, ans = R.post("sal3-main01-test", {"now": iso(now)}, timeout=900)
            res = ans.get("result") or {}
            runs.append((now.strftime("%a %d %b %H:%M"), st, res.get("status"), res.get("reason", ""), len(res.get("sent") or []),
                         len(res.get("stopped") or []), ans.get("_seconds")))
            if st != 200 or res.get("status") not in ("done", "not now"):
                run_errors.append(f"{now}: HTTP {st} {str(ans)[:300]}")
            for s in res.get("sent") or []:
                if s.get("outcome") in ("sent", "closed"):
                    got.append((s["lead_key"], s["step"], day, now))
                    texts[(s["lead_key"], s["step"])] = (s.get("text") or "", s.get("topic"), s.get("named_topic"))
        day += timedelta(days=1)

    got_set = {(k, st, dy) for k, st, dy, _ in got}
    after_stop = [(k, st, dy) for k, st, dy, now in got if k in stop_at and now > stop_at[k]]
    per_lead = defaultdict(int)
    for k, _, _, _ in got:
        per_lead[k] += 1
    over_max = [k for k, n in per_lead.items() if n > d["max_touches"]]
    bad_day = [(k, st, dy) for k, st, dy, now in got if not working(dy, hol) or not (9 <= now.astimezone(IST).hour < 19)]
    matched = len(want & got_set)
    named = 0
    for (k, st), (text, topic, flag) in texts.items():
        svc = by_key[k]["lead"]["service_interest"] or next((e["service"] for e in d["enquiries"] if e["person_key"] == k), "")
        named += bool(svc) and svc in text
    finals = {r["record_key"]: r for r in R.rows("sal_leads")}
    want_status = {"quiet": "closed_no_reply", "quiet_enquiry_service": "closed_no_reply", "quiet_no_service": "closed_no_reply",
                   "reply_after_1": "replied", "reply_after_2": "replied", "reply_before_1": "closed_no_reply",
                   "booked_after_1": "booked", "booked_after_2": "booked", "opt_out_after_1": "opted_out",
                   "opt_out_after_3": "opted_out", "customer": "customer", "no_email": "new", "mid_sequence": "closed_no_reply"}
    status_ok = sum(finals[k]["status"] == want_status[h["kind"]] for k, h in by_key.items())

    for r in runs:
        print("  %-17s HTTP %s  %-8s %-22s sent %-3s stopped %-3s %ss" % r)
    metrics = {
        "messages after reply, booking or opt-out": len(after_stop),
        "due touches on the right step and day": round(100.0 * matched / max(1, len(want)), 1),
        "touches that were not due": len(got_set - want),
        "drafts that name the lead's own service": round(100.0 * named / max(1, len(texts)), 1),
        "leads over the maximum touches": len(over_max),
        "touches on a closed day, holiday or after hours": len(bad_day),
        "runs that failed": len(run_errors),
        "final lead status as expected (of 60)": status_ok,
        "touches sent / expected": f"{len(got)} / {len(want)}",
    }
    marks = {"messages after reply, booking or opt-out": ("==", 0),
             "due touches on the right step and day": (">=", 100.0), "touches that were not due": ("==", 0),
             "drafts that name the lead's own service": (">=", 90.0), "leads over the maximum touches": ("==", 0),
             "touches on a closed day, holiday or after hours": ("==", 0), "runs that failed": ("==", 0)}
    ok = R.report(f"SAL-3 replay: 60 lead histories, {len(runs)} runs", metrics, marks)
    for e in run_errors[:5]:
        print("  - run error: " + e)
    for k, st, dy in sorted(want - got_set)[:15]:
        print(f"  - missing: {k} step {st} on {dy}")
    for k, st, dy in sorted(got_set - want)[:15]:
        print(f"  - not due: {k} step {st} on {dy}")
    for k, h in by_key.items():
        if finals[k]["status"] != want_status[h["kind"]]:
            print(f"  - status: {k} ({h['kind']}) is {finals[k]['status']}, expected {want_status[h['kind']]}")
    json.dump({"metrics": metrics, "runs": runs, "got": [(k, s, str(dy)) for k, s, dy, _ in got]},
              open(os.path.join(R.HERE, f"replay_sal3_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
