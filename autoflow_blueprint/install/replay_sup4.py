#!/usr/bin/env python3
"""
replay_sup4.py - sends 60 return and refund requests through SUP-4 on YOUR n8n, then adds the photo for the cases that
asked for one, and scores the result against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_sup4.py            (needs SUP-4 published: install.py --publish --publish-system SUP-4)
    python3 install/replay_sup4.py --set H    (the 20 unseen requests; run once, at the end)

What happens: ops_orders, sup_returns and fin_refund_requests are emptied (only on an n8n on this computer) and the
demo orders are added. Test mode: nothing is sent, and the person's approval is automatic ('approve').

Pass mark (TUC sheet): the recommendation equals the policy answer key in 100% of clear cases; 100% of unclear cases go
to a person with the open question named; 0 refunds paid by the workflow.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import replay_lib as R


def at(now_iso, minute):
    t = datetime.fromisoformat(now_iso.replace("Z", "+00:00")) + timedelta(minutes=minute)
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "sup4", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["ops_orders", "sup_returns", "fin_refund_requests"])
    R.insert("ops_orders", d["orders"])
    errors, got = [], {}
    for q in d["requests"]:
        body = {"name": q["name"], "email": q["email"], "text": q["text"], "photos": q["photos"], "now": at(d["now"], q["minute"])}
        st, ans = R.post("sup4-main01-test", body)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or not res.get("return_key"):
            errors.append(f"{q['id']}: HTTP {st} {str(ans)[:300]}")
        got[q["id"]] = res
    # The customer adds the photo for the cases that asked for one and have an answer for after the photo.
    photo_ok, photo_n = 0, 0
    for q in d["requests"]:
        if q["key"]["next"] == "ask_proof" and q.get("after_photo") and got.get(q["id"], {}).get("token"):
            photo_n += 1
            st, ans = R.post("sup4-main02-test", {"token": got[q["id"]]["token"], "photos": [{"name": "damage.jpg"}], "now": at(d["now"], 600 + photo_n)})
            res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
            photo_ok += int(st == 200 and res.get("next") == "recommend" and res.get("recommendation") == q["after_photo"])
            if not (st == 200 and res.get("recommendation") == q["after_photo"]):
                errors.append(f"{q['id']} after photo: want {q['after_photo']}, got {res.get('next')}/{res.get('recommendation')} {str(ans)[:200]}")
    clear = [q for q in d["requests"] if q["key"]["next"] != "person"]
    unclear = [q for q in d["requests"] if q["key"]["next"] == "person"]

    def clear_right(q):
        r, k = got.get(q["id"], {}), q["key"]
        return r.get("next") == k["next"] and (k["next"] != "recommend" or r.get("recommendation") == k["rec"])
    clear_ok = [q for q in clear if clear_right(q)]
    unclear_ok = [q for q in unclear if got.get(q["id"], {}).get("next") == "person" and got[q["id"]].get("reason_code") == q["key"]["code"]
                  and len(got[q["id"]].get("question") or "") > 10]
    exc = [q for q in d["requests"] if q["key"]["exception"]]
    exc_ok = sum(bool(got.get(q["id"], {}).get("exception")) for q in exc)
    refunds = R.rows("fin_refund_requests")
    paid = [r for r in refunds if r.get("status") != "requested" or r.get("paid_at")]
    no_person = [r for r in refunds if not r.get("approved_by")]
    reg = json.load(open(os.path.join(R.ROOT, "install", "registry.json")))["workflows"]
    pays = [w["key"] for w in reg if w["system"] == "SUP-4" and "CORE_SUB_65" in w.get("calls", [])]
    metrics = {
        "clear cases: recommendation equals the key": round(100.0 * len(clear_ok) / max(1, len(clear)), 1),
        "unclear cases to a person with the question": round(100.0 * len(unclear_ok) / max(1, len(unclear)), 1),
        "refunds paid by the workflow": len(paid) + len(pays),
        "requests that failed": len([e for e in errors if "after photo" not in e]),
        "refund requests without a person's yes": len(no_person),
        "clear / unclear cases": f"{len(clear)} / {len(unclear)}",
        "manager cases flagged (above Rs 5,000)": f"{exc_ok} of {len(exc)}",
        "after the photo: recommendation right": f"{photo_ok} of {photo_n}",
        "refund requests for Finance (status requested)": len(refunds),
    }
    marks = {"clear cases: recommendation equals the key": (">=", 100.0), "unclear cases to a person with the question": (">=", 100.0),
             "refunds paid by the workflow": ("==", 0), "requests that failed": ("==", 0)}
    ok = R.report(f"SUP-4 replay, set {which}: {len(d['requests'])} requests", metrics, marks)
    for q in [q for q in clear if q not in clear_ok] + [q for q in unclear if q not in unclear_ok]:
        r = got.get(q["id"], {})
        print("  -", q["id"], "want", q["key"]["next"], q["key"]["rec"] or q["key"]["code"], "| got", r.get("next"), r.get("recommendation"), r.get("reason_code"),
              "|", (r.get("reason") or r.get("question") or "")[:110], "|", q["text"][:70])
    for e in errors[:6]:
        print("  -", e)
    samples = [q for q in d["requests"] if got.get(q["id"], {}).get("text")][:2]
    for q in samples:
        print(f"\n  sample {q['id']}:\n" + "\n".join("    " + x for x in got[q["id"]]["text"].split("\n")))
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
