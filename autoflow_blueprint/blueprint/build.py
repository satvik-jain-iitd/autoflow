#!/usr/bin/env python3
"""
build.py - builds every workflow JSON in this blueprint, lays it out with the
canvas skill's placer, checks it with the canvas checker, and writes:

  workflows/<system>/<key>.json   one file per workflow, ready to import
  install/registry.json           every workflow: key, name, kind, system, demo role, calls, credentials, tables
  install/datatables.json         every Data Table and its columns

Run:  python3 blueprint/build.py            (from the repo root)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import core  # noqa: E402
import sal1  # noqa: E402
from settings import BASE_SETTINGS, DATATABLES  # noqa: E402

try:
    import systems  # noqa: E402  (other systems; optional while building in batches)
except ImportError:
    systems = None


def check_layout(path, is_main):
    cmd = ["node", os.path.join(HERE, "layout", "layout_check.js"), path] + (["--main"] if is_main else [])
    out = subprocess.run(cmd, capture_output=True, text=True)
    return out.returncode == 0, (out.stdout + out.stderr).strip()


def folder_for(system):
    return {"CORE": "core"}.get(system, system.lower().replace("-", ""))


ALT_NEEDS_CREDENTIAL = {"telegram", "slack", "emailSend", "googleSheets", "googleCalendar", "googleDrive", "emailReadImap"}


def main():
    wfs = core.build_core(BASE_SETTINGS) + sal1.build_sal1(BASE_SETTINGS)
    if systems:
        wfs += systems.build_all(BASE_SETTINGS)
    registry, fails = [], []
    for w in wfs:
        data = w.placed()
        # n8n 2.x refuses to publish a workflow while an enabled node lacks its credential.
        # So every ALT node that needs one arrives switched off. To use it: add the credential, then enable the node.
        for n in data["nodes"]:
            if (n["name"].startswith("ALT:") and n["type"].split(".")[-1] in ALT_NEEDS_CREDENTIAL) or n["name"].startswith("LIVE:"):
                n["disabled"] = True
                n["notes"] = ("Switched off until you use it. Add the credential, then enable this node. " + (n.get("notes") or "")).strip()
        sub = folder_for(w.system)
        role = "alt" if "ALT intake" in (w.folder or "") else "main"
        d = os.path.join(ROOT, "workflows", sub, role if w.kind == "MAIN" and w.system != "CORE" else "")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, w.key + ".json")
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        ok, msg = check_layout(path, w.kind == "MAIN")
        if not ok:
            fails.append((w.key, msg))
        registry.append({"key": w.key, "name": w.name, "kind": w.kind, "system": w.system,
                         "demo_role": role if w.kind == "MAIN" else "used by MAIN and ALT",
                         "description": w.description, "file": os.path.relpath(path, ROOT),
                         "folder": w.folder, "calls": sorted(w.calls), "credentials": w.credentials,
                         "tables": w.tables, "nodes": len([n for n in data["nodes"] if n["type"] != "n8n-nodes-base.stickyNote"]),
                         "layout_check": "PASS" if ok else "FAIL"})
    os.makedirs(os.path.join(ROOT, "install"), exist_ok=True)
    order = sorted(registry, key=lambda r: (0 if r["kind"] == "SUB" and r["system"] == "CORE" else 1 if r["kind"] == "SUB" else 2,
                                            -len(r["calls"]) if r["kind"] == "SUB" else 0, r["key"]))
    # Install order: a SUB must exist before any workflow that calls it.
    done, ordered = set(), []
    pending = list(order)
    while pending:
        progressed = False
        for r in list(pending):
            if all(c in done for c in r["calls"]):
                ordered.append(r); done.add(r["key"]); pending.remove(r); progressed = True
        if not progressed:
            raise SystemExit("call loop between: " + ", ".join(r["key"] for r in pending))
    for i, r in enumerate(ordered, 1):
        r["install_order"] = i
    with open(os.path.join(ROOT, "install", "registry.json"), "w") as f:
        json.dump({"workflows": ordered}, f, indent=2)
    with open(os.path.join(ROOT, "install", "datatables.json"), "w") as f:
        json.dump(DATATABLES, f, indent=2)
    if systems:
        with open(os.path.join(ROOT, "install", "folders.json"), "w") as f:
            json.dump({"folders": systems.SYSTEM_FOLDERS, "folder_of": systems.FOLDER_OF}, f, indent=2)
    print(f"built {len(registry)} workflows; layout PASS {len(registry) - len(fails)}, FAIL {len(fails)}")
    for k, msg in fails:
        print(f"--- {k}\n{msg[:1500]}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
