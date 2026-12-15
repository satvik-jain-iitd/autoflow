#!/usr/bin/env python3
"""
replay_fin3.py - plays 30 clients' document uploads through FIN-3 on YOUR n8n and scores the result against the pass
mark in the TUC sheet (written before any run).

    python3 install/replay_fin3.py      (needs FIN-3 published: install.py --publish --publish-system FIN-3)

What happens: fin_clients, fin_doc_requests and fin_doc_items are emptied (only on an n8n on this computer) and the 30
clients are added. On 1 July the replay asks for June 2027 (monthly clients) and FY 2026-27 (salaried clients) through
the FIN-3 test webhook. Then, day by day to 12 July: the chase run at 11:05, and the planted uploads at 14:00 through the
upload test webhook (each file with the text it would give). Sundays check that no reminder goes out.

Pass mark: checklist status right 100% (after every upload and at the end); reminders list only the missing items 100%;
a wrong-period, unreadable or locked file is flagged in at least 90%.
"""
import json
import os
from datetime import date, datetime, timedelta, timezone

import replay_lib as R

DATA = os.path.join(R.ROOT, "demo_data", "fin3", "scenarios.json")
IST = timezone(timedelta(hours=5, minutes=30))
RANK = {"missing": 0, "flagged": 1, "review": 2, "received": 3}


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def at(d, hm):
    h, m = map(int, hm.split(":"))
    return datetime(d.year, d.month, d.day, h, m, tzinfo=IST)


def main():
    d = json.load(open(DATA))
    R.clear(["fin_clients", "fin_doc_requests", "fin_doc_items"])
    R.insert("fin_clients", d["clients"])
    plans = {p["client"]: p for p in d["plans"]}
    state = {p["client"]: {it: "missing" for it in p["items"]} for p in d["plans"]}   # what the checklist should say
    day0, end = date.fromisoformat(d["request_day"]), date.fromisoformat(d["end_day"])
    errors, status_checks, status_ok, rem_checks, rem_ok, bad_files, bad_flagged, file_checks, file_ok = [], 0, 0, 0, 0, 0, 0, 0, 0
    tokens, wrong_status, wrong_rem, wrong_files, reminders = {}, [], [], [], []
    for period in ("2027-06", "FY 2026-27"):
        st, ans = R.post("fin3-main01-test", {"period": period, "now": iso(at(day0, d["request_time_ist"]))})
        res = ans.get("result") or {}
        if st != 200:
            errors.append(f"request {period}: HTTP {st} {str(ans)[:300]}")
        for r in res.get("requests") or []:
            tokens[r["client_key"]] = r["token"]
    req_ok = len(tokens) == len(d["clients"])
    x = day0
    while x <= end:
        # the chase run
        st, ans = R.post("fin3-main03-test", {"now": iso(at(x, d["chase_time_ist"]))})
        res = ans.get("result") or {}
        if st != 200 or res.get("status") not in ("done", "not now"):
            errors.append(f"chase {x}: HTTP {st} {str(ans)[:300]}")
        for s in res.get("sent") or []:
            if s.get("outcome") != "sent":
                continue
            ck = s["request_key"].split("-")[1] + "-" + s["request_key"].split("-")[2] + "-" + s["request_key"].split("-")[3]
            want = sorted(k for k, v in state[ck].items() if v in ("missing", "flagged"))
            rem_checks += 1
            reminders.append((ck, str(x), s["missing"]))
            if sorted(s["missing"]) == want:
                rem_ok += 1
            else:
                wrong_rem.append((ck, str(x), s["missing"], want))
            if x.weekday() == 6:
                errors.append(f"reminder on a Sunday: {ck} {x}")
        # the uploads of the day
        for p in d["plans"]:
            for u in p["uploads"]:
                if u["day"] != (x - day0).days + 1:
                    continue
                files = [{"name": f["name"], "size": 1000, "mime": "image/jpeg" if f["name"].endswith(".jpg") else "application/pdf",
                          "text": f["text"], "locked": bool(f.get("locked"))} for f in u["files"]]
                st, ans = R.post("fin3-main02-test", {"token": tokens.get(p["client"], ""), "files": files, "now": iso(at(x, d["upload_time_ist"]))})
                res = ans.get("result") or {}
                if st != 200 or res.get("status") not in ("open", "complete"):
                    errors.append(f"upload {p['client']} {x}: HTTP {st} {str(ans)[:300]}")
                    continue
                got_files = {g["name"]: g for g in res.get("files") or []}
                for f in u["files"]:
                    g = got_files.get(f["name"], {})
                    file_checks += 1
                    ok = g.get("status") == f["want"] and (g.get("item") or "") == f["want_item"]
                    file_ok += ok
                    if not ok:
                        wrong_files.append((p["client"], f["name"], f["want"], f["want_item"], g.get("status"), g.get("item"), g.get("reason")))
                    if f.get("bad"):
                        bad_files += 1
                        bad_flagged += g.get("status") == "flagged"
                    if f["want_item"] and RANK[f["want"]] > RANK[state[p["client"]][f["want_item"]]] or (f["want_item"] and f["want"] == "flagged" and state[p["client"]][f["want_item"]] == "missing"):
                        state[p["client"]][f["want_item"]] = f["want"]
                got_items = {i["item"]: i["status"] for i in res.get("items") or []}
                for it, want in state[p["client"]].items():
                    status_checks += 1
                    if got_items.get(it) == want:
                        status_ok += 1
                    else:
                        wrong_status.append((p["client"], str(x), it, want, got_items.get(it)))
        x += timedelta(days=1)
    # the table at the end
    rows = R.rows("fin_doc_items")
    for r in rows:
        ck = "-".join(r["request_key"].split("-")[1:4])
        status_checks += 1
        if state[ck][r["item"]] == r["status"]:
            status_ok += 1
        else:
            wrong_status.append((ck, "end", r["item"], state[ck][r["item"]], r["status"]))
    reqs = R.rows("fin_doc_requests")
    complete_ok = sum(1 for q in reqs if (q["status"] == "complete") == all(v in ("received", "review") for v in state["-".join(q["record_key"].split("-")[1:4])].values()))
    escalated = sum(1 for q in reqs if q.get("escalated_at"))
    metrics = {
        "checklist status right": round(100.0 * status_ok / max(1, status_checks), 1),
        "reminders that list only the missing items": round(100.0 * rem_ok / max(1, rem_checks), 1),
        "wrong-period, unreadable or locked files flagged": round(100.0 * bad_flagged / max(1, bad_files), 1),
        "runs, uploads or requests that failed": len(errors) + (0 if req_ok else 1),
        "files read as expected": f"{file_ok} of {file_checks}",
        "requests complete exactly when every item is in": f"{complete_ok} of {len(reqs)}",
        "reminders sent": rem_checks, "requests escalated to the accountant": escalated,
    }
    marks = {"checklist status right": (">=", 100.0), "reminders that list only the missing items": (">=", 100.0),
             "wrong-period, unreadable or locked files flagged": (">=", 90.0), "runs, uploads or requests that failed": ("==", 0)}
    ok = R.report(f"FIN-3 replay: 30 clients, {sum(len(u['files']) for p in d['plans'] for u in p['uploads'])} planted files", metrics, marks)
    for z in (wrong_status[:10] + wrong_rem[:10] + wrong_files[:10] + errors[:5]):
        print("  -", z)
    json.dump({"metrics": metrics, "reminders": reminders, "wrong_files": wrong_files},
              open(os.path.join(R.HERE, f"replay_fin3_{R.host().replace(':', '_').replace('.', '_')}.json"), "w"), indent=1)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
