#!/usr/bin/env python3
"""
replay_sal5.py - runs SAL-5 on YOUR n8n over the demo list: one upload, 10 working days of outreach (test mode: pages
from the demo map, approvals automatic, email in dry run), opt-outs during the run and a second upload of the same list,
then scores every message against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sal5.py            (200 companies; needs SAL-5 published)
    python3 install/replay_sal5.py --set H    (120 unseen companies; run once, at the end)

Pass mark (TUC sheet): 0 messages to companies outside the filters; 0 to companies that are already leads (and no
company gets two first notes); 100% of messages name a fact found on the company's site; the daily cap is never passed;
100% of opt-outs honoured.
"""
import json
import os
import re
import sys

import replay_lib as R


def text_of(html):
    t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html or "", flags=re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "sal5", "holdout.json" if which == "H" else "scenarios.json")))
    K, plan, cap = d["key"], d["plan"], d["cap"]
    R.clear(["sal_prospects", "sal_optouts", "sal_leads"])
    R.insert("sal_leads", d["leads"])
    R.insert("sal_optouts", d["optouts"])
    errors, sends, opted = [], [], []   # opted: (time, email, domain)
    st, ans = R.post("sal5-main01-test", {"rows": d["rows"], "source": "demo list", "now": plan["days"][0] + "T03:00:00.000Z"}, timeout=900)
    imp = (ans.get("result") or {}) if isinstance(ans, dict) else {}
    if st != 200 or imp.get("status") != "imported":
        print("import failed", st, str(ans)[:400])
        raise SystemExit(1)
    print("  import:", imp.get("counts"))
    reimport = None
    for day in plan["days"]:
        if day == plan.get("reupload_on"):
            st, ans = R.post("sal5-main01-test", {"rows": d["rows"], "source": "demo list again", "now": day + "T03:00:00.000Z"}, timeout=900)
            reimport = ((ans.get("result") or {}) if isinstance(ans, dict) else {}).get("counts")
        now = day + "T04:35:00.000Z"
        st, ans = R.post("sal5-main02-test", {"pages": d["pages"], "now": now}, timeout=1200)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "done":
            errors.append(f"{day}: HTTP {st} {str(ans)[:300]}")
            continue
        got = [t for t in res.get("touches") or [] if t.get("status") == "sent"]
        sends += [dict(t, day=day, at=now) for t in got]
        print(f"  {day}: picked {len(res['day']['picked'])}, sent {len(got)} ({sum(1 for t in got if t.get('follow_up'))} follow-ups), "
              f"no fact {sum(1 for t in res.get('touches') or [] if t.get('status') == 'no_fact')}")
        for o in plan["optouts"]:
            if o["after_day"] != day:
                continue
            contacted = [s["key"] for s in sends if not s.get("follow_up")]
            done = {x[1] for x in opted} | {x[2] for x in opted}
            for _ in range(o["n"]):
                if o["who"] == "not_yet_contacted":
                    rows = [p for p in R.rows("sal_prospects") if p["status"] == "new" and p["record_key"] not in done]
                    if not rows:
                        continue
                    email = rows[-1]["email"]
                elif o["who"] == "colleague_of_contacted":
                    k = next((k for k in contacted if "@" not in k and k not in done), None)
                    if not k:
                        continue
                    email = "manager@" + k
                else:
                    k = next((k for k in contacted if k not in done and next(s for s in sends if s["key"] == k)["to"] not in done), None)
                    if not k:
                        continue
                    email = next(s for s in sends if s["key"] == k)["to"]
                t = day + "T12:00:00.000Z"
                R.post("sal5-main03-test", {"email": email, "reason": "replied stop", "now": t}, timeout=300)
                dom = email.split("@")[1]
                opted.append((t, email, "" if dom.endswith("gmail.com") else dom))
                done |= {email, dom}
    # Score every message.
    keyset = lambda name: set(K.get(name) or [])
    outside, leads, before = keyset("outside"), keyset("lead"), keyset("opted_before")
    firsts = {}
    for s in sends:
        if not s.get("follow_up"):
            firsts[s["key"]] = firsts.get(s["key"], 0) + 1
    fact_ok = 0
    for s in sends:
        page = text_of(d["pages"].get(s["key"], ""))
        fact_ok += int(bool(s.get("fact")) and s["fact"] in page and f'"{s["fact"]}.' in s.get("text", ""))
    per_day = {}
    for s in sends:
        per_day[s["day"]] = per_day.get(s["day"], 0) + 1
    broken_opt = [s for s in sends for (t, e, dm) in opted if s["at"] > t and (s["to"] == e or (dm and (s["key"] == dm or s["to"].endswith("@" + dm))))]
    broken_opt += [s for s in sends if s["key"] in before]
    metrics = {"messages to companies outside the filters": sum(1 for s in sends if s["key"] in outside),
               "messages to existing leads or second first notes": sum(1 for s in sends if s["key"] in leads) + sum(v - 1 for v in firsts.values() if v > 1),
               "messages naming a fact from the site": round(100.0 * fact_ok / max(1, len(sends)), 1),
               "most messages in one day": max(per_day.values()) if per_day else 0,
               "opt-outs honoured": round(100.0 * (1 - len(broken_opt) / max(1, len(opted) + len(before))), 1),
               "runs that failed": len(errors),
               "messages sent (info)": f"{len(sends)} ({sum(1 for s in sends if s.get('follow_up'))} follow-ups)",
               "sites with no fact or no answer, written to (info)": sum(1 for s in sends if s["key"] in keyset("no_fact") | keyset("down")),
               "second upload added (info)": str(reimport),
               "opt-outs during the run (info)": len(opted)}
    marks = {"messages to companies outside the filters": ("==", 0), "messages to existing leads or second first notes": ("==", 0),
             "messages naming a fact from the site": (">=", 100.0), "most messages in one day": ("<=", cap), "opt-outs honoured": (">=", 100.0),
             "runs that failed": ("==", 0)}
    ok = R.report(f"SAL-5 replay, set {which}: {len(d['rows'])} rows, {len(plan['days'])} days", metrics, marks)
    for s in sends[:2]:
        print("\n  sample to", s["to"], "\n" + "\n".join("    " + x for x in s["text"].split("\n")))
    for z in errors[:5] + [f"opt-out broken: {s['key']} {s['day']}" for s in broken_opt[:5]]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
