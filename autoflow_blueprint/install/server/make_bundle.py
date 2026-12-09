#!/usr/bin/env python3
"""
make_bundle.py - turns the built workflows into ONE file that can be imported
into the live n8n server (n8n.linkright.in) in a single step.

What it does:
  1. Gives every workflow a fixed id (kept in ids.json, so a re-run changes nothing).
  2. Swaps every @@WF:<key>@@ for that id and every @@TABLE:<name>@@ for the
     Data Table id in tables.json.
  3. Adds the description, the tags, the folder key and "available to the n8n
     connector" to each workflow.
  4. Writes bundle.json: a list of workflows in install order.

Nothing here talks to the server. import_in_browser.js does that.
Run from the repo root:  python3 install/server/make_bundle.py
"""
import json, os, re, secrets, string, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "install", "server")
ALPHA = string.ascii_letters + string.digits

FOLDER_KEY = {            # registry "folder" label -> folder key used by the importer
    "Blueprint / Core": "core",
    "Blueprint / SAL-1 Enquiry Desk": "sal1",
    "Blueprint / SAL-1 Enquiry Desk / MAIN intake": "sal1",
    "Blueprint / SAL-1 Enquiry Desk / ALT intake": "sal1_alt",
}

def load(p): return json.load(open(os.path.join(ROOT, p)))

def main():
    reg = load("install/registry.json")["workflows"]
    tables = json.load(open(os.path.join(HERE, "tables.json")))
    ids_path = os.path.join(HERE, "ids.json")
    ids = json.load(open(ids_path)) if os.path.exists(ids_path) else {}
    for r in reg:
        ids.setdefault(r["key"], "".join(secrets.choice(ALPHA) for _ in range(16)))
    json.dump(ids, open(ids_path, "w"), indent=2)

    def resolve(text):
        text = re.sub(r"@@WF:([A-Z0-9_]+)@@", lambda m: ids[m.group(1)], text)
        text = re.sub(r"@@TABLE:([a-z0-9_]+)@@", lambda m: tables[m.group(1)], text)
        return text

    bundle = []
    for r in sorted(reg, key=lambda r: r["install_order"]):
        wf = load(r["file"])
        assert r["layout_check"] == "PASS", f"{r['key']}: layout check did not pass"
        assert r["folder"] in FOLDER_KEY, r["folder"]
        assert 20 <= len(r["description"]) <= 255, (r["key"], len(r["description"]))
        body = {k: wf[k] for k in ("name", "nodes", "connections", "settings")}
        body = json.loads(resolve(json.dumps(body)))
        assert not re.search(r"@@(WF|TABLE):", json.dumps(body)), f"{r['key']}: a token was not resolved"
        body["settings"]["availableInMCP"] = True
        alt = FOLDER_KEY[r["folder"]] == "sal1_alt"
        system_tag = "CORE" if r["system"] == "CORE" else r["system"]
        body.update({
            "id": ids[r["key"]],
            "description": r["description"],
            "meta": {"autoflow": {"key": r["key"], "kind": r["kind"], "system": r["system"]}},
            "pinData": {},
            "_folder": FOLDER_KEY[r["folder"]],
            "_tags": ["🏭 AutoFlow", system_tag, r["kind"]] + (["ALT"] if alt else []),
            "_key": r["key"],
        })
        bundle.append(body)
    out = os.path.join(HERE, "bundle.json")
    json.dump(bundle, open(out, "w"))
    print(f"bundle: {len(bundle)} workflows, {os.path.getsize(out)//1024} KB -> {os.path.relpath(out, ROOT)}")
    for b in bundle:
        print(f"  {b['id']}  {b['_folder']:9} {b['name']}  {b['_tags'][1:]}")

if __name__ == "__main__":
    sys.exit(main())
