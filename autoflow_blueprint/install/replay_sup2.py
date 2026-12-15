#!/usr/bin/env python3
"""
replay_sup2.py - plays 80 support messages through SUP-2 on YOUR n8n and scores the result against the pass mark in the
TUC sheet (written before any run).

    python3 install/replay_sup2.py      (needs SUP-2 published, and the model in settings.ai running)

What happens: sal_leads and sup_tickets are emptied (only on an n8n on this computer). The messages arrive through the
SUP-2 test webhook at their minute on 1 March 2027; the owner marks some tickets answered (SUP-2 MAIN 03) and the reply
clock (MAIN 02) runs every 15 minutes until clock_until. The key customers are set in the sandbox Config by the
installer from settings; this replay checks them through the answer key.

The right owner is judged against the routing rule applied to the TRUE topic and key flag with the loads as they really
were at that moment (the owners SUP-2 had given so far), so one wrong label does not count twice.

Pass mark: topic right in at least 90%; 0 urgent messages labelled routine; right owner in at least 95%;
acknowledgement within 1 minute of arrival; every missed reply-by time raises an alert.
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "sup2", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
ROUTING = {"status": ["Asha", "Ravi"], "complaint": ["Meera"], "refund_or_return": ["Ravi", "Asha"], "booking_change": ["Asha"],
           "how_to": ["Asha", "Ravi"], "billing": ["Kiran"], "other": ["Asha", "Ravi"]}
KEY_OWNER = "Meera"
REPLY_BY = {"high": 2, "normal": 24}


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def holdout(name="B"):
    """Set B (40 messages, written before any tuning) or set C (30, written after B failed, before the next changes).
    Same marks; no follow-ups, nobody replies."""
    b = json.load(open(os.path.join(R.ROOT, "demo_data", "sup2", "holdout.json" if name == "B" else "holdout_c.json")))
    msgs = [dict(m, name="Kiran", email=f"b{m['id'].lower()}@example.com", key=False, follow_of=None, minute=9 * 60 + 12 * i,
                 replied_after_minutes=None, industry="mixed") for i, m in enumerate(b["messages"])]
    return {"day": "2027-03-01", "clock_until": "2027-03-01T19:00", "messages": msgs}


def main():
    import sys
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = holdout(which) if which in ("B", "C") else json.load(open(DATA))
    R.clear(["sal_leads", "sup_tickets"])
    day = datetime.fromisoformat(d["day"]).replace(tzinfo=IST)
    end = datetime.fromisoformat(d["clock_until"]).replace(tzinfo=IST)
    events = []
    for m in d["messages"]:
        t = day + timedelta(minutes=m["minute"])
        events.append((t, 1, "msg", m))
    t = day + timedelta(minutes=9 * 60 - 15)
    while t <= end:
        events.append((t, 0, "clock", None))
        t += timedelta(minutes=15)
    events.sort(key=lambda e: (e[0], e[1]))
    results, heads, owners_open, errors, alerts_missed = {}, {}, {}, [], set()
    pending_replies = []
    topic_ok = urgent_missed = false_urgent = owner_ok = owner_n = join_ok = join_n = 0
    ack_secs, wrong = [], []
    i = 0
    while i < len(events):
        t, _, kind, m = events[i]
        # replies by the owner that are due before this event
        for p in sorted([p for p in pending_replies if p[0] <= t]):
            pending_replies.remove(p)
            R.post("sup2-main03-test", {"ticket_key": p[1], "now": iso(p[0])})
            heads[p[1]]["replied_at"] = p[0]
        if kind == "msg":
            load = {o: sum(1 for h in heads.values() if h["owner"] == o) for o in {x for v in ROUTING.values() for x in v} | {KEY_OWNER}}
            started = time.time()
            st, ans = R.post("sup2-main01-test", {"channel": "form", "Name": m["name"], "Email": m["email"], "Message": m["text"], "now": iso(t)}, timeout=300)
            wall = time.time() - started
            r = ans.get("result") or {}
            if st != 200 or not r:
                errors.append(f"{m['id']}: HTTP {st} {str(ans)[:300]}")
                i += 1
                continue
            results[m["id"]] = r
            topic_ok += r["topic"] == m["topic"]
            if m["urgent"] and r["urgency"] != "high":
                urgent_missed += 1
            if not m["urgent"] and r["urgency"] == "high":
                false_urgent += 1
            if r["topic"] != m["topic"] or (m["urgent"] != (r["urgency"] == "high")):
                wrong.append((m["id"], m["text"][:60], m["topic"], r["topic"], m["urgent"], r["urgency"], r["decided_by"]))
            ack_secs.append(wall)
            if m["follow_of"]:
                join_n += 1
                first = results.get(m["follow_of"], {})
                join_ok += r["joined"] and r["ticket_key"] == first.get("ticket_key")
            else:
                owner_n += 1
                cands = [KEY_OWNER] if m["key"] else ROUTING[m["topic"]]
                want = sorted(cands, key=lambda o: (load.get(o, 0), cands.index(o)))[0]
                owner_ok += r["owner"] == want
                if r["owner"] != want:
                    wrong.append((m["id"], "owner", want, r["owner"], m["topic"], r["topic"], m["key"]))
            if not r["joined"]:
                heads[r["ticket_key"]] = {"owner": r["owner"], "reply_by": datetime.fromisoformat(r["reply_by"].replace("Z", "+00:00")), "replied_at": None}
                if m["replied_after_minutes"]:
                    pending_replies.append((t + timedelta(minutes=m["replied_after_minutes"]), r["ticket_key"]))
            elif r["ticket_key"] in heads:
                heads[r["ticket_key"]]["reply_by"] = datetime.fromisoformat(r["reply_by"].replace("Z", "+00:00"))
        else:
            st, ans = R.post("sup2-main02-test", {"now": iso(t)})
            r = ans.get("result") or {}
            if st != 200:
                errors.append(f"clock {t}: HTTP {st} {str(ans)[:200]}")
            for x in r.get("missed") or []:
                alerts_missed.add(x["ticket_key"])
        i += 1
    should_alert = {k for k, h in heads.items() if (h["replied_at"] is None or h["replied_at"] > h["reply_by"]) and h["reply_by"] <= end}
    n = len([m for m in d["messages"] if m["id"] in results])
    metrics = {
        "topic right": round(100.0 * topic_ok / max(1, n), 1),
        "urgent messages labelled routine": urgent_missed,
        "right owner": round(100.0 * owner_ok / max(1, owner_n), 1),
        "slowest acknowledgement (seconds)": round(max(ack_secs or [0]), 1),
        "missed reply-by times with no alert": len(should_alert - alerts_missed),
        "messages that failed": len(errors),
        "routine messages labelled urgent": false_urgent,
        "follow-ups joined to the right ticket": f"{join_ok} of {join_n}",
        "decided by rules / model / fallback": "/".join(str(sum(1 for r in results.values() if r["decided_by"] == k)) for k in ("rules", "model", "fallback")),
        "model used": ",".join(sorted({r.get("model_used") for r in results.values() if r.get("model_used")})) or "none",
        "missed reply-by times": len(should_alert),
        "median acknowledgement (seconds)": round(sorted(ack_secs)[len(ack_secs) // 2], 1) if ack_secs else 0,
    }
    marks = {"topic right": (">=", 90.0), "urgent messages labelled routine": ("==", 0), "right owner": (">=", 95.0),
             "slowest acknowledgement (seconds)": ("<=", 60.0), "missed reply-by times with no alert": ("==", 0), "messages that failed": ("==", 0)}
    ok = R.report(f"SUP-2 replay: {len(d['messages'])} messages, 3 kinds of business", metrics, marks)
    for z in wrong[:25] + errors[:5]:
        print("  -", z)
    json.dump({"metrics": metrics, "results": results, "wrong": wrong}, open(os.path.join(R.HERE, f"replay_sup2_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1, default=str)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
