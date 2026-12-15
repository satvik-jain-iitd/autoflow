#!/usr/bin/env python3
"""
replay_mkt4.py - drafts MKT-4's newsletter for each demo month on YOUR n8n (test mode: link status from the demo map,
nothing sent to any list) and scores it against the pass mark in the TUC sheet (written before any run).

    python3 install/replay_mkt4.py            (March to May; needs MKT-3 and MKT-4 published)
    python3 install/replay_mkt4.py --set H    (June and July; run once, at the end)

Pass mark (TUC sheet): 100% of items from the month's material; 100% of links in the drafts work; the brand check
passed; 0 newsletters sent to a list.
Scorer fix after the first seen run (11 Dec): the demo repeats some titles across months, so a text counts as foreign
only when no item of the month has it; and only the links of the items a draft uses must be checked and listed.
"""
import json
import os
import sys

import replay_lib as R

RULES = [{"record_key": "B1", "kind": "banned", "channel": "all", "value": "cheap", "fix": "good value"},
         {"record_key": "B2", "kind": "claim", "channel": "all", "value": "guaranteed", "fix": "say what it covers"},
         {"record_key": "B3", "kind": "name", "channel": "all", "value": "Kavery=>Kaveri", "fix": ""}]
OWNER = "owner@example.com"


def main():
    which = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "A"
    d = json.load(open(os.path.join(R.ROOT, "demo_data", "mkt4", "holdout.json" if which == "H" else "scenarios.json")))
    R.clear(["mkt_updates", "mkt_posts", "sup_tickets", "mkt_newsletters", "mkt_brand_rules", "mkt_checks"])
    R.insert("mkt_brand_rules", RULES)
    R.insert("mkt_updates", d["updates"])
    R.insert("mkt_posts", [{k: v for k, v in p.items()} for p in d["posts"]])
    R.insert("sup_tickets", d["tickets"])
    every_title = {u["record_key"]: u["title"] for u in d["updates"]}
    every_title.update({p["record_key"]: p["text"] for p in d["posts"]})
    link_of = {u["record_key"]: u.get("link", "") for u in d["updates"]}
    link_of.update({p["record_key"]: p.get("url", "") for p in d["posts"]})
    errors, notes = [], []
    items_n = items_ok = links_n = links_ok = brand_n = brand_ok = sent_list = drafts = right_none = 0
    for m in d["months"]:
        st, ans = R.post("mkt4-main01-test", {"from": m["from"], "to": m["to"], "link_status": d["link_status"], "now": m["to"] + "T10:00:00.000Z"}, timeout=600)
        res = (ans.get("result") or {}) if isinstance(ans, dict) else {}
        if st != 200 or not res.get("status"):
            errors.append(f"{m['from']}: HTTP {st} {str(ans)[:300]}")
            continue
        if res.get("sent_to") not in ("", OWNER):
            sent_list += 1
        if not m["material"]:
            right_none += int(res["status"] == "no material")
            if res["status"] != "no material":
                notes.append(f"{m['from']}: drafted with no material")
            continue
        drafts += 1
        text = res.get("text") or ""
        used = [res.get("main")] + list(res.get("items") or [])
        for k in used:
            items_n += 1
            items_ok += int(k in m["material"])
        # Nothing from another month, and no post that was never posted, may show up in the text. A text counts as
        # foreign only when no item of this month's material has the same text (the demo repeats some titles).
        own = {every_title.get(k) for k in m["material"]}
        for k, t in every_title.items():
            if k not in m["material"] and t and t not in own and t in text:
                items_n += 1
                notes.append(f"{m['from']}: text from {k} that is not this month's material")
        for link in [w for w in text.split() if w.startswith("http")]:
            links_n += 1
            ok = d["link_status"].get(link, 0) == 200
            links_ok += ok
            if not ok:
                notes.append(f"{m['from']}: broken link left in: {link}")
        # Every broken link of an item the draft uses must be listed for the owner (unused items are not checked).
        used_links = {link_of.get(k, "") for k in used} - {""}
        must_list = sorted(x for x in used_links if d["link_status"].get(x) != 200)
        if sorted(res.get("broken") or []) != must_list:
            notes.append(f"{m['from']}: broken links listed {res.get('broken')}, should be {must_list}")
            links_n += 1
        brand_n += 1
        brand_ok += int(res.get("brand") == "pass")
        if res.get("main") != m["main"]:
            notes.append(f"{m['from']}: main story {res.get('main')}, expected {m['main']} (info)")
        if res.get("faq") != m["faq"]:
            notes.append(f"{m['from']}: question {res.get('faq')!r}, expected {m['faq']!r} (info)")
        print(f"\n  {m['from']} draft (main {res.get('main')}, broken {res.get('broken')}, brand {res.get('brand')}):\n" + "\n".join("    " + x for x in text.split("\n")))
    rows = R.rows("mkt_newsletters")
    metrics = {"items from the month's material": round(100.0 * items_ok / max(1, items_n), 1),
               "links in the drafts that work": round(100.0 * links_ok / max(1, links_n), 1),
               "drafts that pass the brand check": round(100.0 * brand_ok / max(1, brand_n), 1),
               "newsletters sent to a list": sent_list + sum(1 for r in rows if r.get("sent_to") not in ("", OWNER)),
               "runs that failed": len(errors)}
    marks = {"items from the month's material": (">=", 100.0), "links in the drafts that work": (">=", 100.0),
             "drafts that pass the brand check": (">=", 100.0), "newsletters sent to a list": ("==", 0), "runs that failed": ("==", 0)}
    print(f"\n  info: {drafts} drafts; empty months answered 'no material': {right_none}; newsletter rows saved: {len(rows)}")
    ok = R.report(f"MKT-4 replay, set {which}: {len(d['months'])} month(s)", metrics, marks)
    for z in notes[:12] + errors[:5]:
        print("  -", z)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
