#!/usr/bin/env python3
"""results.py - one page that shows which input gave which output, made from the saved demo runs.

  python3 blueprint/reader/results.py            (writes demo_data/snapshots/RESULTS.md)
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SNAP = os.path.join(ROOT, "demo_data", "snapshots")
ORDER = [c["id"] for c in json.load(open(os.path.join(ROOT, "blueprint", "reader", "cases.json")))["cases"]]
PATHS = {"sales_reply": "a new enquiry", "support_handoff": "a customer we know", "log_only": "not a sales message", "fallback": "the AI did not answer"}
quote = lambda t: "\n".join("> " + x if x.strip() else ">" for x in re.sub(r"<[^>]+>", "", str(t)).strip().split("\n"))
short = lambda v: (lambda s: s if len(s) <= 160 else s[:157] + "...")(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)).replace("\n", " / ").replace("|", "\\|")

out = ["# Demo runs: which input gave which output", "",
       "Made by `blueprint/reader/results.py` from the records in this folder. Nothing here is typed by hand.",
       "The runs use the real step code of the built workflows, outside n8n. No AI was called, no message was sent and no person was asked.",
       "Each case lists what was a stand-in. The people and the messages are demo data.", ""]
recs = {c: json.load(open(os.path.join(SNAP, c + ".json"))) for c in ORDER}
out += ["| Case | Started by | Workflow runs | Messages it would send |", "|---|---|---|---|"]
for c, d in recs.items():
    out.append(f"| [{c}](#{c}) | {d['runs'][0]['name']} | {len(d['runs'])} | {len(d['would_send'])} |")
for c, d in recs.items():
    out += ["", f"## {c}", "", d["about"], "", f"Clock of the run: {d['clock']}", "", "**Input**", ""]
    res = d["output"].get("result") if isinstance(d["output"], dict) else None
    desk = res and "intent" in res   # an enquiry that went through the SAL-1 desk
    row = next((r for r in d["tables_after"].get("sal1_enquiries", []) if desk and r["record_key"] == res["record_id"]), None)
    if row:
        out += [quote(row["message"])]
    else:
        inp = {k: v for k, v in d["input"].items() if k != "settings"} if isinstance(d["input"], dict) else d["input"]
        out += ["```json", json.dumps(inp, ensure_ascii=False, indent=1), "```"] if inp else ["Nothing. The clock started the run."]
    out += ["", "**Output**", ""]
    if desk:
        out += [f"- Kind: {res['intent'].replace('_', ' ')}. Urgent: {'yes' if res['urgency'] == 'high' else 'no'}. Service: {res['service'] or 'not named'}.",
                f"- Still missing: {', '.join(res['missing_fields']) or 'nothing'}.", f"- Path: {PATHS[res['path']]}. Final status in the list: `{res['status']}`."]
        if row["reply_text"]:
            out += ["- The reply (written, not sent):", "", quote(row["reply_text"])]
    else:
        keep = res or {k: v for k, v in d["output"].items() if k in ("due", "slots", "document", "checklist", "alerted")}
        out += ["```json", json.dumps(keep, ensure_ascii=False, indent=1), "```"]
    for m in d["would_send"]:
        out += ["", f"Message it would send by {m['by']} to `{m['to']}`:", "", quote(m["text"])]
    out += ["", "**Stand-ins in this case**", ""] + ["- " + (s if isinstance(s, str) else s["what"]) for s in d["stand_ins"]]
    first = next((r for r in d["runs"] if "_MAIN_" not in r["workflow"] and not r["workflow"].startswith("CORE")), d["runs"][0])   # the desk that does the work
    out += ["", f"**Step by step, {first['name']}**", "", "| Step | What changed in the data |", "|---|---|"]
    for s in first["steps"]:
        facts = [x for x in s.get("changed", []) if x.get("value") not in ("", None, [], {})]   # only what was added or changed
        ch = "; ".join(f"`{x['field']}` = {short(x['value'])}" for x in facts[:8]) or "nothing added"
        more = len(facts) - 8
        out.append(f"| {s['step']}. {s['title']} | {ch if s['ran'] else 'did not run'}{f'; and {more} more' if more > 0 else ''} |")
    out += ["", f"Every step of every run in this case: `{c}.json`."]
open(os.path.join(SNAP, "RESULTS.md"), "w").write("\n".join(out) + "\n")
print("wrote RESULTS.md,", len(recs), "cases")
