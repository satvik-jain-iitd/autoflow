#!/usr/bin/env python3
"""
install.py - puts the whole blueprint on an n8n instance.

What it does, in order:
  1. Creates every Data Table in install/datatables.json (skips ones that exist).
  2. Imports every workflow in install order (a SUB before anything that calls it).
  3. Swaps @@WF:<key>@@ for the real workflow id and @@TABLE:<name>@@ for the real table id.
  4. Writes install/ids.json so a second run updates instead of duplicating (house rule: one workflow per job).

It never activates a workflow and never deletes anything.

Usage:
  export N8N_URL=https://<your-n8n>     N8N_API_KEY=<key from Settings > n8n API>
  python3 install/install.py --dry-run     # prints the plan, changes nothing
  python3 install/install.py               # creates or updates
  python3 install/install.py --only SAL-1  # one system (Core is always included)
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDS_FILE = os.path.join(ROOT, "install", "ids.json")


def api(method, path, body=None):
    url = os.environ["N8N_URL"].rstrip("/") + "/api/v1" + path
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-N8N-API-KEY": os.environ["N8N_API_KEY"], "Content-Type": "application/json",
                                          "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> HTTP {e.code}: {e.read().decode()[:400]}")


def load(p):
    with open(os.path.join(ROOT, p)) as f:
        return json.load(f)


def resolve(text, ids, tables):
    def wf(m):
        k = m.group(1)
        if k not in ids:
            raise SystemExit(f"no id yet for workflow {k}; install order is wrong")
        return ids[k]
    text = re.sub(r"@@WF:([A-Z0-9_]+)@@", wf, text)
    return re.sub(r"@@TABLE:([a-z0-9_]+)@@", lambda m: tables.get(m.group(1), m.group(0)), text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="system id, for example SAL-1")
    a = ap.parse_args()
    reg = load("install/registry.json")["workflows"]
    if a.only:
        reg = [r for r in reg if r["system"] in ("CORE", a.only)]
    state = json.load(open(IDS_FILE)) if os.path.exists(IDS_FILE) else {"workflows": {}, "tables": {}}

    # 1. Data Tables
    wanted = load("install/datatables.json")
    if a.dry_run:
        print("Data Tables to create if missing:", ", ".join(wanted))
    else:
        have = {t["name"]: t["id"] for t in api("GET", "/data-tables?limit=250").get("data", [])}
        for name, cols in wanted.items():
            if name in have:
                state["tables"][name] = have[name]
                continue
            res = api("POST", "/data-tables", {"name": name, "columns": [{"name": c, "type": "string"} for c in cols if c not in ("id",)]})
            state["tables"][name] = res["id"]
            print(f"table {name} -> {res['id']}")

    # 2-3. Workflows in order
    ids = dict(state["workflows"])
    later = []  # installed before CORE MAIN 01 existed: error workflow added in a second pass
    for r in sorted(reg, key=lambda r: r["install_order"]):
        wf = load(r["file"])
        if a.dry_run:
            print(f"{r['install_order']:>3}  {'update' if r['key'] in ids else 'create'}  {r['name']}")
            ids.setdefault(r["key"], f"<id of {r['key']}>")
            continue
        part = {k: wf[k] for k in ("name", "nodes", "connections", "settings")}
        if "CORE_MAIN_01" not in ids and part["settings"].get("errorWorkflow"):
            part["settings"] = dict(part["settings"]); part["settings"].pop("errorWorkflow")
            later.append(r)
        body = json.loads(resolve(json.dumps(part), ids, state["tables"]))
        if r["key"] in ids:
            api("PUT", f"/workflows/{ids[r['key']]}", body)
            print(f"updated {r['name']}")
        else:
            res = api("POST", "/workflows", body)
            ids[r["key"]] = res["id"]
            print(f"created {r['name']} -> {res['id']}")
        state["workflows"] = ids
        json.dump(state, open(IDS_FILE, "w"), indent=2)
    # Second pass: give the early workflows their error workflow now that CORE MAIN 01 exists.
    for r in ([] if a.dry_run else later):
        wf = load(r["file"])
        body = json.loads(resolve(json.dumps({k: wf[k] for k in ("name", "nodes", "connections", "settings")}), ids, state["tables"]))
        api("PUT", f"/workflows/{ids[r['key']]}", body)
        print(f"error workflow set on {r['name']}")
    print("done. Nothing was activated. Next: SETUP_FOR_CLAUDE_CODE.md step 6.")


if __name__ == "__main__":
    sys.exit(main())
