#!/usr/bin/env python3
"""
replay_mkt3.py - sends 60 demo drafts through MKT-3 on YOUR n8n and scores the checks against the pass mark in the TUC
sheet (written before any run).

    python3 install/replay_mkt3.py            (needs MKT-3 published and the local model running)
    python3 install/replay_mkt3.py --set H    (the 24 unseen drafts; run once, at the end)

Pass mark (TUC sheet): 100% of rule issues caught; at least 85% of tone and claim issues caught; at most 10% false
alarms; every flag quotes words that are in the draft (flags about something missing, like a required line, quote nothing).
"""
import json
import os
import sys

import replay_lib as R

RULE_KINDS = {"banned word", "required line", "name spelling", "length", "links", "hashtags", "alt text"}
KEY_TO_KIND = {"banned": "banned word"}


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "mkt3", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["mkt_brand_rules", "mkt_checks"])
    R.insert("mkt_brand_rules", d["rules"])
    errors = []
    rule_n = rule_ok = tc_n = tc_ok = flags = false_flags = clean_n = clean_flagged = quoted = quoted_ok = 0
    misses = []
    for i, dr in enumerate(d["drafts"]):
        body = {"brand_request": {"draft_key": dr["id"], "channel": dr["channel"], "text": dr["text"], "has_image": dr["has_image"], "alt_text": dr["alt_text"]},
                "now": f"2027-03-20T05:{i % 60:02d}:00.000Z"}
        st, ans = R.post("mkt3-main01-test", body, timeout=300)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or res.get("status") != "checked":
            errors.append(f"{dr['id']}: HTTP {st} {str(ans)[:200]}")
            continue
        got = res.get("issues") or []
        want = {KEY_TO_KIND.get(k, k) for k in dr["key"]["kinds"]}
        kinds = {g["kind"] for g in got}
        for k in want:
            if k in RULE_KINDS:
                rule_n += 1
                rule_ok += int(k in kinds)
            else:
                tc_n += 1
                hit = k in kinds or ({"tone", "claim"} & kinds and k in ("tone", "claim"))
                tc_ok += int(bool(hit))
            if k not in kinds and not (k in ("tone", "claim") and {"tone", "claim"} & kinds):
                misses.append((dr["id"], k, sorted(kinds), dr["text"][-70:]))
        if not want:
            clean_n += 1
            clean_flagged += int(bool(got))
        for g in got:
            flags += 1
            matches = g["kind"] in want or (g["kind"] in ("tone", "claim") and want & {"tone", "claim"})
            false_flags += int(not matches)
            if g.get("quote"):
                quoted += 1
                quoted_ok += int(g["quote"].lower() in dr["text"].lower())
    metrics = {
        "rule issues caught": round(100.0 * rule_ok / max(1, rule_n), 1),
        "tone and claim issues caught": round(100.0 * tc_ok / max(1, tc_n), 1),
        "false alarms (flags not planted)": round(100.0 * false_flags / max(1, flags), 1),
        "flags whose quote is in the draft": round(100.0 * quoted_ok / max(1, quoted), 1),
        "drafts that failed": len(errors),
        "clean drafts flagged": f"{clean_flagged} of {clean_n}",
        "rule / tone-claim issues planted": f"{rule_n} / {tc_n}",
    }
    marks = {"rule issues caught": (">=", 100.0), "tone and claim issues caught": (">=", 85.0), "false alarms (flags not planted)": ("<=", 10.0),
             "flags whose quote is in the draft": (">=", 100.0), "drafts that failed": ("==", 0)}
    ok = R.report(f"MKT-3 replay, set {which}: {len(d['drafts'])} drafts", metrics, marks)
    for z in misses[:12] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
