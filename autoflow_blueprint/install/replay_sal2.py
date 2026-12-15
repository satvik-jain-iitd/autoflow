#!/usr/bin/env python3
"""
replay_sal2.py - plays demo_data/sal2/scenarios.json through SAL-2 on YOUR n8n and scores it against the TUC sheet's pass mark.

    python3 install/replay_sal2.py            (needs SAL-2 published: install.py --publish --publish-system SAL-2)

Pass mark (TUC sheet v1, written before any run): on the 40 scenarios
  100% of offered slots are free and inside working hours; 0 double bookings (also when two clicks come at once);
  100% of confirmations carry date, time and place; 100% of expired, reused, sibling and made-up links refused.
The table sal_bookings is emptied first (only on an n8n on this computer).
"""
import json
import os
import threading
from datetime import datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sal2", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
HOURS = (9, 19, {0, 1, 2, 3, 4, 5})   # Config: open, close, days (Monday = 0)
BUFFER_MIN = 10


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def parse(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def offer(lead, now):
    st, ans = R.post("sal2-main01-test", dict(lead, now=iso(now)))
    return st, ans.get("result") or {}, ans


def click(token, now):
    st, ans = R.post("sal2-main02-test", {"t": token, "now": iso(now)})
    return st, ans.get("result") or {}, ans


def in_hours(s, e):
    a, b = parse(s).astimezone(IST), parse(e).astimezone(IST)
    return a.weekday() in HOURS[2] and a.date() == b.date() and a.hour + a.minute / 60 >= HOURS[0] and b.hour + b.minute / 60 <= HOURS[1]


def booked_now():
    return [r for r in R.rows("sal_bookings") if r.get("status") == "booked"]


def main():
    d = json.load(open(DATA))
    R.clear(["sal_bookings"])
    now = parse(d["start"])
    slot_checks, slot_ok, conf_checks, conf_ok, refuse_checks, refuse_ok = 0, 0, 0, 0, 0, 0
    lines, errors = [], []

    def check_offer(res, label):
        nonlocal slot_checks, slot_ok
        busy = [(parse(r["start"]), parse(r["end"])) for r in booked_now()]
        for sl in res.get("slots", []):
            s, e = parse(sl["start"]), parse(sl["end"])
            free = not any(s < b + timedelta(minutes=BUFFER_MIN) and e > a - timedelta(minutes=BUFFER_MIN) for a, b in busy)
            slot_checks += 1
            ok = free and in_hours(sl["start"], sl["end"]) and s >= now
            slot_ok += ok
            if not ok:
                errors.append(f"{label}: offered slot {sl['start']} free={free} in_hours={in_hours(sl['start'], sl['end'])}")

    def check_conf(ans, label):
        nonlocal conf_checks, conf_ok
        text = ((ans.get("draft") or {}).get("text") or "")
        row = ans.get("offer_row") or {}
        st = parse(row.get("start", d["start"])).astimezone(IST)
        want = [f"{st.day} {st.strftime('%b')}", f"{st.strftime('%I').lstrip('0')}:{st.strftime('%M')} {st.strftime('%p').lower()}", d["place"]]
        conf_checks += 1
        ok = all(w in text for w in want)
        conf_ok += ok
        if not ok:
            errors.append(f"{label}: confirmation misses {[w for w in want if w not in text]}")

    def refused(res, want, label):
        nonlocal refuse_checks, refuse_ok
        refuse_checks += 1
        ok = res.get("status") == want
        refuse_ok += ok
        if not ok:
            errors.append(f"{label}: expected {want}, got {res.get('status')}")

    for s in d["scenarios"]:
        label = f"{s['id']} {s['kind']}"
        st, res, ans = offer(s["lead"], now)
        if st != 200 or res.get("status") != "offered":
            errors.append(f"{label}: offer failed HTTP {st} {res.get('status')} {str(ans)[:200]}")
            lines.append((s["id"], s["kind"], "offer failed")); now += timedelta(minutes=d["step_minutes"]); continue
        check_offer(res, label)
        tokens = [x["token"] for x in res["slots"]]
        t_click = now + timedelta(minutes=d["click_after_minutes"])
        k = s["kind"]
        if k == "normal":
            _, r1, a1 = click(tokens[min(s["pick"], len(tokens) - 1)], t_click)
            if r1.get("status") == "booked":
                check_conf(a1, label)
            else:
                errors.append(f"{label}: expected booked, got {r1.get('status')}")
            got = r1.get("status")
        elif k == "pair":
            st2, res2, _ = offer(s["lead2"], now)
            check_offer(res2, label + " (2nd lead)")
            same = [x["token"] for x in res2.get("slots", []) if x["start"] == res["slots"][0]["start"]]
            _, r1, a1 = click(tokens[0], t_click)
            if r1.get("status") == "booked":
                check_conf(a1, label)
            if same:
                _, r2, _ = click(same[0], t_click + timedelta(minutes=1))
                refused(r2, "taken", label + " (2nd click same time)")
                got = f"{r1.get('status')}+{r2.get('status')}"
            else:
                got = f"{r1.get('status')}+no shared time"
        elif k == "race":
            st2, res2, _ = offer(s["lead2"], now)
            same = [x["token"] for x in res2.get("slots", []) if x["start"] == res["slots"][0]["start"]]
            out = {}
            ths = [threading.Thread(target=lambda key, tok: out.__setitem__(key, click(tok, t_click)[1]), args=(key, tok))
                   for key, tok in (("a", tokens[0]), ("b", same[0] if same else tokens[0]))]
            [t.start() for t in ths]
            [t.join() for t in ths]
            statuses = sorted([out["a"].get("status"), out["b"].get("status")])
            got = "+".join(statuses)
            refuse_checks += 1
            ok = statuses.count("booked") == 1
            refuse_ok += ok
            if not ok:
                errors.append(f"{label}: race gave {statuses}")
        elif k == "expired":
            _, r1, _ = click(tokens[0], now + timedelta(hours=d["hold_hours"], minutes=30))
            refused(r1, "expired", label)
            got = r1.get("status")
        elif k == "reused":
            _, r1, a1 = click(tokens[0], t_click)
            if r1.get("status") == "booked":
                check_conf(a1, label)
            _, r2, _ = click(tokens[0], t_click + timedelta(minutes=2))
            refused(r2, "already_booked", label + " (2nd click)")
            got = f"{r1.get('status')}+{r2.get('status')}"
        elif k == "sibling":
            _, r1, a1 = click(tokens[0], t_click)
            if r1.get("status") == "booked":
                check_conf(a1, label)
            _, r2, _ = click(tokens[1], t_click + timedelta(minutes=2))
            refused(r2, "expired", label + " (other time of the same offer)")
            got = f"{r1.get('status')}+{r2.get('status')}"
        else:  # invalid
            _, r1, _ = click("f" * 32, t_click)
            refused(r1, "invalid", label)
            got = r1.get("status")
        lines.append((s["id"], k, got))
        now += timedelta(minutes=d["step_minutes"])

    final = booked_now()
    doubles = 0
    for i, a in enumerate(final):
        for b in final[i + 1:]:
            if parse(a["start"]) < parse(b["end"]) and parse(a["end"]) > parse(b["start"]):
                doubles += 1
                errors.append(f"double booking: {a['record_key']} and {b['record_key']} at {a['start']}")
    for l in lines:
        print("  %s  %-8s %s" % l)
    metrics = {"offered slots free and in working hours": round(100.0 * slot_ok / max(1, slot_checks), 1),
               "double bookings in sal_bookings": doubles,
               "confirmations with date, time and place": round(100.0 * conf_ok / max(1, conf_checks), 1),
               "expired, reused, sibling, made-up, race refused": round(100.0 * refuse_ok / max(1, refuse_checks), 1),
               "bookings made": len(final)}
    marks = {"offered slots free and in working hours": (">=", 100.0), "double bookings in sal_bookings": ("==", 0),
             "confirmations with date, time and place": (">=", 100.0), "expired, reused, sibling, made-up, race refused": (">=", 100.0)}
    ok = R.report(f"SAL-2 replay: {len(d['scenarios'])} scenarios, {slot_checks} offered slots, {conf_checks} confirmations, {refuse_checks} refusals", metrics, marks)
    for e in errors[:30]:
        print("  - " + e)
    json.dump({"metrics": metrics, "lines": lines, "errors": errors}, open(os.path.join(R.HERE, f"replay_sal2_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
