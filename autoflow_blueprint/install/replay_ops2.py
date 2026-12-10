#!/usr/bin/env python3
"""
replay_ops2.py - plays 25 new customers through OPS-2 on YOUR n8n and scores the result against the pass mark in the TUC
sheet (written before any run).

    python3 install/replay_ops2.py      (needs SAL-2 and OPS-2 published: install.py --publish --publish-system SAL-2 --publish-system OPS-2)

What happens: ops_onboarding, ops_projects, ops_tasks and sal_bookings are emptied (only on an n8n on this computer). Day
by day from first_day to last_day: the owner starts onboardings at 10:30, the reminder run goes at 11:15, customers send
intake forms at 15:00 and the owner ticks contract signed / advance paid at 16:00, all through the OPS-2 test webhooks.
The replay keeps its own list of what each customer has sent and works out the expected status itself.

Pass mark: "ready" only when every required item (and every owner check) is in, 100%; reminders only for missing items,
100%; every project gets its template tasks with owners, 100%.
"""
import json
import os
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "ops2", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
CHECKS = {"Contract signed": "contract_signed", "Advance paid": "advance_paid"}


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def at(d, hm):
    h, m = map(int, hm.split(":"))
    return datetime(d.year, d.month, d.day, h, m, tzinfo=IST)


def main():
    d = json.load(open(DATA))
    R.clear(["ops_onboarding", "ops_projects", "ops_tasks", "sal_bookings"])
    first, last = date.fromisoformat(d["first_day"]), date.fromisoformat(d["last_day"])
    have = {c["key"]: set() for c in d["customers"]}
    ticks = {c["key"]: set() for c in d["customers"]}
    tokens, started, errors = {}, {}, []
    st_checks = st_ok = false_ready = rem_checks = rem_ok = 0
    wrong, wrong_rem, projects_seen, reminders = [], [], {}, []

    def expect(c):
        req = d["required"].get(c["service"], [])
        miss = [k for k in req if k not in have[c["key"]]]
        done = not miss
        ready = done and ticks[c["key"]] >= set(CHECKS.values())
        return ("ready" if ready else "project_open" if done else "waiting_intake"), miss

    def check(c, res, when):
        nonlocal st_checks, st_ok, false_ready
        want, miss = expect(c)
        st_checks += 1
        ok = res.get("status") == want and sorted(res.get("missing") or []) == sorted(miss)
        st_ok += ok
        if res.get("status") == "ready" and want != "ready":
            false_ready += 1
        if not ok:
            wrong.append((c["key"], when, want, miss, res.get("status"), res.get("missing")))
        if res.get("project"):
            projects_seen[c["key"]] = projects_seen.get(c["key"], 0) + 1

    x = first
    while x <= last:
        n = (x - first).days + 1
        events = []
        for c in d["customers"]:
            if c["start_day"] == n or c.get("start_again_day") == n:
                events.append((at(x, d["start_time_ist"]), "start", c, None))
            for f in c["forms"]:
                if f["day"] == n:
                    events.append((at(x, d["form_time_ist"]), "form", c, f))
            for t in c["ticks"]:
                if t["day"] == n:
                    events.append((at(x, d["tick_time_ist"]), "tick", c, t))
        events.append((at(x, d["reminder_time_ist"]), "remind", None, None))
        for t, kind, c, payload in sorted(events, key=lambda e: e[0]):
            if kind == "start":
                st, ans = R.post("ops2-main01-test", {"name": c["name"], "email": c["email"], "service": c["service"], "now": iso(t)})
                res = ans.get("result") or {}
                if st != 200:
                    errors.append(f"start {c['key']}: HTTP {st} {str(ans)[:300]}")
                want = "not started: unknown service: Logo design" if c["kind"] == "unknown_service" else ("already onboarding" if c["key"] in started else "welcome_sent")
                st_checks += 1
                if res.get("status") == want:
                    st_ok += 1
                else:
                    wrong.append((c["key"], "start", want, [], res.get("status"), None))
                if res.get("token"):
                    tokens[c["key"]] = res["token"]
                started.setdefault(c["key"], t)
            elif kind == "form":
                st, ans = R.post("ops2-main02-test", {"token": tokens.get(c["key"], "none"), "fields": payload["fields"], "files": payload["files"], "now": iso(t)})
                res = ans.get("result") or {}
                if st != 200:
                    errors.append(f"form {c['key']}: HTTP {st} {str(ans)[:300]}")
                    continue
                have[c["key"]] |= set(payload["fields"]) | {f["item"] for f in payload["files"]}
                check(c, res, f"form day {n}")
            elif kind == "tick":
                st, ans = R.post("ops2-main03-test", {"customer_key": c["key"], "check": payload["check"], "now": iso(t)})
                res = ans.get("result") or {}
                if st != 200:
                    errors.append(f"tick {c['key']}: HTTP {st} {str(ans)[:300]}")
                    continue
                if c["kind"] == "unknown_service":
                    continue
                ticks[c["key"]].add(CHECKS[payload["check"]])
                check(c, res, f"tick day {n}")
            else:
                st, ans = R.post("ops2-main04-test", {"now": iso(t)})
                res = ans.get("result") or {}
                if st != 200 or res.get("status") not in ("done", "not now"):
                    errors.append(f"remind {x}: HTTP {st} {str(ans)[:300]}")
                for s in res.get("sent") or []:
                    if s.get("outcome") != "sent":
                        continue
                    c = next(c for c in d["customers"] if "OB-" + c["key"] == s["onboarding_key"])
                    _, miss = expect(c)
                    rem_checks += 1
                    reminders.append((c["key"], str(x), s["missing"]))
                    if sorted(s["missing"]) == sorted(miss) and miss:
                        rem_ok += 1
                    else:
                        wrong_rem.append((c["key"], str(x), s["missing"], miss))
                    if x.weekday() >= 5:
                        errors.append(f"reminder on a weekend: {c['key']} {x}")
        x += timedelta(days=1)

    projects = R.rows("ops_projects")
    tasks = R.rows("ops_tasks")
    by_project = {}
    for t in tasks:
        by_project.setdefault(t["project_key"], []).append(t)
    should_have = {c["key"] for c in d["customers"] if c["service"] in d["required"] and not expect(c)[1]}
    proj_ok = 0
    proj_bad = []
    for p in projects:
        ts = by_project.get(p["record_key"], [])
        ok = len(ts) == d["tasks_per_service"][p["service"]] and all(t["owner"] and t["due_date"] for t in ts) and p["customer_key"] in should_have
        proj_ok += ok
        if not ok:
            proj_bad.append((p["record_key"], len(ts), [t["owner"] for t in ts]))
    missing_projects = should_have - {p["customer_key"] for p in projects}
    twice = [k for k, v in projects_seen.items() if v > 1]
    ready_rows = R.rows("ops_onboarding")
    ready_end_wrong = [r["customer_key"] for r in ready_rows if (r["status"] == "ready") != (expect(next(c for c in d["customers"] if c["key"] == r["customer_key"]))[0] == "ready")]
    metrics = {
        "status right after every step (ready only when all is in)": round(100.0 * st_ok / max(1, st_checks), 1),
        "'ready' given too early": false_ready + len(ready_end_wrong),
        "reminders that list only the missing items": round(100.0 * rem_ok / max(1, rem_checks), 1),
        "projects with every template task and an owner each": round(100.0 * proj_ok / max(1, len(projects)), 1),
        "customers who should have a project but do not": len(missing_projects),
        "projects opened twice": len(twice),
        "runs, forms or ticks that failed": len(errors),
        "projects / tasks": f"{len(projects)} / {len(tasks)}", "reminders sent": rem_checks,
        "ready at the end": sum(1 for r in ready_rows if r["status"] == "ready"),
    }
    marks = {"status right after every step (ready only when all is in)": (">=", 100.0), "'ready' given too early": ("==", 0),
             "reminders that list only the missing items": (">=", 100.0), "projects with every template task and an owner each": (">=", 100.0),
             "customers who should have a project but do not": ("==", 0), "projects opened twice": ("==", 0), "runs, forms or ticks that failed": ("==", 0)}
    ok = R.report(f"OPS-2 replay: 25 customers, {st_checks} status checks", metrics, marks)
    for z in wrong[:10] + wrong_rem[:10] + proj_bad[:10] + list(missing_projects)[:5] + errors[:5]:
        print("  -", z)
    json.dump({"metrics": metrics, "reminders": reminders, "wrong": wrong},
              open(os.path.join(R.HERE, f"replay_ops2_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1, default=str)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
