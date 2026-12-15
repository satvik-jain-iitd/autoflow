#!/usr/bin/env python3
"""
replay_mkt1.py - sends MKT-1's demo recordings (as transcript segments, test mode) to YOUR n8n and scores the drafts
against the pass mark in the TUC sheet (written before any run). The last step sends the first recording again: it
must be answered 'already done' with no new posts.

    python3 install/replay_mkt1.py            (six recordings; needs MKT-3 and MKT-1 published)
    python3 install/replay_mkt1.py --set H    (two unseen recordings; run once, at the end)

Pass mark (TUC sheet): 100% of quotes are in the transcript; at least 3 ideas per 10 minutes for every recording;
at least 90% of drafts pass the brand check.
"""
import json
import os
import sys

import replay_lib as R

RULES = [{"record_key": "B1", "kind": "banned", "channel": "all", "value": "cheap", "fix": "good value"},
         {"record_key": "B2", "kind": "claim", "channel": "all", "value": "guaranteed", "fix": "say what it covers"},
         {"record_key": "B3", "kind": "name", "channel": "all", "value": "Kavery=>Kaveri", "fix": ""}]


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "mkt1", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["mkt_posts", "mkt_brand_rules", "mkt_checks"])
    R.insert("mkt_brand_rules", RULES)
    errors, notes = [], []
    q_n = q_ok = drafts = brand_ok = strong_hit = filler_used = risky_used = model_kept = 0
    min_rate = 99.0
    for i, rec in enumerate(d["recordings"]):
        body = {"recording_key": rec["recording_key"], "title": rec["title"], "speaker": rec["speaker"], "segments": rec["segments"],
                "now": f"2027-03-{10 + i:02d}T05:00:00.000Z"}
        st, ans = R.post("mkt1-main01-test", body, timeout=900)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "drafted":
            errors.append(f"{rec['recording_key']}: HTTP {st} {res.get('status')} {str(ans)[:300]}")
            continue
        texts = {s["text"] for s in rec["segments"]}
        by_text = {s["text"]: n + 1 for n, s in enumerate(rec["segments"])}
        ds = res.get("drafts") or []
        for x in ds:
            drafts += 1
            q_n += 1
            q_ok += int(x["quote"] in texts and f'"{x["quote"]}"' in x["text"])
            brand_ok += int(x.get("brand") == "pass")
            n = by_text.get(x["quote"], 0)
            strong_hit += int(n in rec["key"]["strong"])
            filler_used += int(n in rec["key"]["filler"])
            risky_used += int(n in rec["key"]["risky"])
            model_kept += int(x.get("by") == "model")
            if x.get("brand") != "pass":
                notes.append(f"{rec['recording_key']} [{n}] brand {x.get('brand')}: {[i.get('kind') for i in x.get('brand_issues') or []]}")
        rate = len(ds) / rec["minutes"] * 10
        min_rate = min(min_rate, rate)
        print(f"  {rec['recording_key']} {rec['minutes']} min: {len(ds)} drafts ({rate:.1f} per 10 min), picks {[by_text.get(x['quote']) for x in ds]}, "
              f"strong {rec['key']['strong']}, model kept {sum(1 for x in ds if x.get('by') == 'model')}, dropped {res.get('moments_dropped')}")
    # The same recording again: nothing new.
    before = len(R.rows("mkt_posts"))
    rec = d["recordings"][0]
    st, ans = R.post("mkt1-main01-test", {"recording_key": rec["recording_key"], "title": rec["title"], "speaker": rec["speaker"], "segments": rec["segments"],
                                          "now": "2027-03-20T05:00:00.000Z"}, timeout=600)
    again = ((ans.get("result") or {}) if isinstance(ans, dict) else {}).get("status")
    after = len(R.rows("mkt_posts"))
    metrics = {"quotes that are in the transcript": round(100.0 * q_ok / max(1, q_n), 1),
               "ideas per 10 minutes, lowest recording": round(min_rate if drafts else 0, 1),
               "drafts that pass the brand check": round(100.0 * brand_ok / max(1, drafts), 1),
               "runs that failed": len(errors),
               "drafts from planted strong moments (info)": f"{strong_hit} of {drafts}",
               "drafts from welcome, sponsor or goodbye (info)": filler_used,
               "drafts from brand-breaking lines (info)": risky_used,
               "drafts picked by the model (info)": f"{model_kept} of {drafts}",
               "same recording again (info)": f"{again}, {after - before} new posts"}
    marks = {"quotes that are in the transcript": (">=", 100.0), "ideas per 10 minutes, lowest recording": (">=", 3.0),
             "drafts that pass the brand check": (">=", 90.0), "runs that failed": ("==", 0)}
    ok = R.report(f"MKT-1 replay, set {which}: {len(d['recordings'])} recordings", metrics, marks)
    for z in notes[:10] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
