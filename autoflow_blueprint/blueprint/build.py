#!/usr/bin/env python3
"""
build.py - builds every workflow JSON in this blueprint, lays it out with the
canvas skill's placer, checks it with the canvas checker, and writes:

  workflows/<system>/<key>.json   one file per workflow, ready to import
  install/registry.json           every workflow: key, name, kind, system, demo role, calls, credentials, tables
  install/datatables.json         every Data Table and its columns

Run:  python3 blueprint/build.py                  (from the repo root)
      python3 blueprint/build.py --target oracle  (the copy for the Oracle server, written to dist/oracle/)

The Oracle copy is the same build, but a step that calls Facebook, Instagram or LinkedIn by hand (HTTP Request, Code) is
switched off in it. House rule A12, as Satvik changed it on 24 Dec 2026: n8n's own app nodes, such as WhatsApp, may run on a
server too. They use the site's official API with a key that the site gave out for servers, so there is no login of a person
that could get blocked. Every file must pass the session guard (blueprint/guards/target_guard.js deploy <file> oracle), or
the build fails.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

TARGET = ""
if "--target" in sys.argv:
    TARGET = sys.argv[sys.argv.index("--target") + 1]
if TARGET not in ("", "oracle"):
    raise SystemExit("--target must be oracle (or left out)")
OUT = os.path.join(ROOT, "dist", TARGET) if TARGET else ROOT
SESSION_HOSTS = re.compile(r"linkedin\.com|(^|[/.])x\.com|twitter\.com|instagram\.com|reddit\.com|facebook\.com|medium\.com|substack\.com|threads\.net", re.I)
GUARD = os.path.join(HERE, "guards", "target_guard.js")
TARGETS = os.path.join(HERE, "guards", "targets.json")


BY_HAND = {"httpRequest", "code", "function", "functionItem", "executeCommand", "ssh"}  # steps that can call any site


def calls_session_site(n):
    """True for a step that calls such a site by hand. n8n's own app nodes are allowed (house rule A12, 24 Dec 2026)."""
    kind = n["type"].split(".")[-1]
    return (kind in BY_HAND or not n["type"].startswith("n8n-nodes-base.")) and bool(SESSION_HOSTS.search(json.dumps(n.get("parameters", {}))))


def server_safe(n):
    """Oracle copy: a step that calls Facebook, Instagram or LinkedIn by hand becomes a switched-off stub with the same
    name and place, so the canvas and the links stay the same and nothing on the server calls those sites by hand."""
    return {"id": n["id"], "name": n["name"], "type": "n8n-nodes-base.code", "typeVersion": 2, "position": n["position"],
            "disabled": True, "parameters": {"jsCode": "// Not on this server (house rule A12: a server never calls this site by hand, only through n8n's own app node).\n"
                                               "// This step runs only on the laptop n8n.\n"
                                               "return $input.all().map((item) => ({ json: Object.assign({}, item.json, "
                                               "{ error: { message: 'this step runs only on the laptop n8n' } }) }));"},
            "notes": "Not on the Oracle server: this call by hand runs only from the laptop n8n (house rule A12, session guard). n8n's own app node for this site may run here."}

import core  # noqa: E402
import gate  # noqa: E402
import tools  # noqa: E402
from lib import PARKED  # noqa: E402
import sal1  # noqa: E402
from settings import BASE_SETTINGS, DATATABLES  # noqa: E402

if TARGET == "oracle":
    # On the Oracle box n8n runs on the box itself (not in Docker), next to Ollama.
    # 17 Dec 2026: the active route is the API; only the box backup (settings.ai.local) points at the box.
    BASE_SETTINGS["ai"]["local"]["base_url"] = "http://127.0.0.1:11434/v1"
    # 19 Dec 2026: the decision model's box route also points at Ollama on the box itself.
    BASE_SETTINGS["decision"]["box"]["base_url"] = "http://127.0.0.1:11434"

try:
    import systems  # noqa: E402  (other systems; optional while building in batches)
except ImportError:
    systems = None


def check_layout(path, is_main):
    cmd = ["node", os.path.join(HERE, "layout", "layout_check.js"), path] + (["--main"] if is_main else [])
    out = subprocess.run(cmd, capture_output=True, text=True)
    return out.returncode == 0, (out.stdout + out.stderr).strip()


READER = os.path.join(HERE, "reader")
sys.path.insert(0, READER)
import cards as reader_cards  # noqa: E402
# The workflows of each round of the reader notes. A workflow on this list must pass the reader check (reader_check.js).
READER_ROUND = [k for r in json.load(open(os.path.join(READER, "rounds.json")))["rounds"] for k in r["workflows"]]


def data_cards(wfs):
    """Reader notes. Runs every demo case (blueprint/reader/cases.json) through the workflow files with snapshot.js,
    saves the short records in demo_data/snapshots, and fills each data card from the full record. Returns
    {workflow key: {step index: card}}. A card line that names a fact the run did not give stops the build."""
    readers = [w for w in wfs if w.reader()]
    if not readers:
        return {}
    tmp = tempfile.mkdtemp(prefix="autoflow_reader_")
    try:
        os.makedirs(os.path.join(tmp, "workflows"))
        steps = {}
        for w in wfs:
            with open(os.path.join(tmp, "workflows", w.key + ".json"), "w") as f:
                json.dump(w.raw(), f)
            steps[w.key] = [{"title": st["title"], "nodes": [n for row in st["rows"] for n in row if n]} for st in w.steps]
        with open(os.path.join(tmp, "steps.json"), "w") as f:
            json.dump(steps, f)
        short = os.path.join(tmp, "short") if TARGET else os.path.join(ROOT, "demo_data", "snapshots")
        run = subprocess.run(["node", os.path.join(READER, "snapshot.js"), "--workflows", tmp, "--steps", os.path.join(tmp, "steps.json"),
                              "--out", short, "--full", os.path.join(tmp, "full")], capture_output=True, text=True)
        if run.returncode != 0:
            raise SystemExit("reader notes: the snapshot maker failed\n" + (run.stdout + run.stderr).strip())
        records = {}
        for name in os.listdir(os.path.join(tmp, "full")):
            with open(os.path.join(tmp, "full", name)) as f:
                records[name[:-5]] = json.load(f)
        cards = {}
        for w in readers:
            ex = w.example or {}
            rec = records.get(ex.get("case"))
            if not rec:
                raise SystemExit(f"{w.key}: its example case {ex.get('case')!r} is not in blueprint/reader/cases.json")
            runs = [r for r in rec["runs"] if r["workflow"] == w.key and r["call"] == ex.get("call", 0)]
            if not runs:
                raise SystemExit(f"{w.key}: the case {ex['case']} never runs this workflow (call {ex.get('call', 0)})")
            try:
                cards[w.key] = reader_cards.make_cards(w, runs[0], {"started": rec.get("clock")})
            except reader_cards.CardError as e:
                raise SystemExit("reader notes: " + str(e))
        return cards
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_reader(path):
    out = subprocess.run(["node", os.path.join(READER, "reader_check.js"), path], capture_output=True, text=True)
    return out.returncode == 0, (out.stdout + out.stderr).strip()


def folder_for(system):
    return {"CORE": "core"}.get(system, system.lower().replace("-", ""))


ALT_NEEDS_CREDENTIAL = {"telegram", "slack", "emailSend", "googleSheets", "googleCalendar", "googleDrive", "emailReadImap", "whatsApp"}


# CORE SUB 50 is also called by a workflow that is not in this repo (CORE MAIN 02 Model Test), and by itself for a second try.
OPEN_TO_ALL = {"CORE_SUB_50"}


def who_calls(wfs):
    """Reads the calls out of the workflows: who may call a SUB, and which SUB can fail with nobody above it.
    That is a SUB that is started and not waited for, and a SUB that runs once per item and asks a person: its caller goes on
    after the first answer, so a later run that fails would tell nobody (seen on n8n 2.34.6, 24 Dec 2026)."""
    callers, alone, each, calls = {}, set(), set(), {}
    for w in wfs:
        for n in w.nodes:
            if n["type"].split(".")[-1] != "executeWorkflow":
                continue
            m = re.match(r"@@WF:(\w+)@@$", str((n["parameters"].get("workflowId") or {}).get("value")))
            if not m:
                continue
            callers.setdefault(m[1], set()).add(w.key)
            calls.setdefault(w.key, set()).add(m[1])
            if n["parameters"].get("mode") == "each":
                each.add(m[1])
            if (n["parameters"].get("options") or {}).get("waitForSubWorkflow", True) is not True:
                alone.add(m[1])
    asks, grew = {"CORE_SUB_55"}, True
    while grew:
        more = {k for k, c in calls.items() if c & asks} - asks
        asks, grew = asks | more, bool(more)
    alone |= each & asks
    for w in wfs:
        if w.kind != "SUB" or w.system in PARKED:
            continue
        w.alone = w.key in alone
        w.callers = sorted(callers.get(w.key, [])) if w.key not in OPEN_TO_ALL else None


def main():
    wfs = core.build_core(BASE_SETTINGS) + sal1.build_sal1(BASE_SETTINGS)
    if systems:
        wfs += systems.build_all(BASE_SETTINGS)
    registry, fails, reader_fails, reader_checked = [], [], [], 0
    wrong = tools.check(wfs, BASE_SETTINGS)
    if wrong:
        raise SystemExit("known tools on the canvas:\n  " + "\n  ".join(wrong))
    who_calls(wfs)
    for w in wfs:
        w.need = tools.need(w, wfs, server=TARGET == "oracle")
    cards = data_cards(wfs)
    for w in wfs:
        data = w.placed(cards.get(w.key))
        # n8n 2.x refuses to publish a workflow while an enabled node lacks its credential.
        # So every ALT node that needs one arrives switched off. To use it: add the credential, then enable the node.
        if TARGET == "oracle":
            data["nodes"] = [server_safe(n) if calls_session_site(n) else n for n in data["nodes"]]
        for n in data["nodes"]:
            if (n["name"].startswith("ALT:") and n["type"].split(".")[-1] in ALT_NEEDS_CREDENTIAL) or n["name"].startswith("LIVE:"):
                n["disabled"] = True
                n["notes"] = ("Switched off until you use it. Add the credential, then enable this node. " + (n.get("notes") or "")).strip()
        sub = folder_for(w.system)
        role = "alt" if "ALT intake" in (w.folder or "") else "main"
        d = os.path.join(OUT, "workflows", sub, role if w.kind == "MAIN" and w.system != "CORE" else "")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, w.key + ".json")
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        ok, msg = check_layout(path, w.kind == "MAIN")
        if not ok:
            fails.append((w.key, msg))
        reader_ok = None
        if w.reader() or w.key in READER_ROUND:
            reader_checked += 1
            reader_ok, rmsg = check_reader(path)
            if not reader_ok:
                reader_fails.append((w.key, rmsg))
        if TARGET:
            g = subprocess.run(["node", GUARD, "deploy", path, TARGET, "--targets=" + TARGETS], capture_output=True, text=True)
            if g.returncode != 0:
                ok = False
                fails.append((w.key, "session guard: " + (g.stdout + g.stderr).strip()))
        registry.append({"key": w.key, "name": w.name, "kind": w.kind, "system": w.system,
                         "demo_role": role if w.kind == "MAIN" else "used by MAIN and ALT",
                         "description": w.description, "file": os.path.relpath(path, OUT),
                         "folder": w.folder, "calls": sorted(w.calls), "credentials": w.credentials,
                         "tables": w.tables, "nodes": len([n for n in data["nodes"] if n["type"] != "n8n-nodes-base.stickyNote"]),
                         "layout_check": "PASS" if ok else "FAIL"})
        if reader_ok is not None:
            registry[-1]["reader_check"] = "PASS" if reader_ok else "FAIL"
    os.makedirs(os.path.join(OUT, "install"), exist_ok=True)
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
    with open(os.path.join(OUT, "install", "registry.json"), "w") as f:
        json.dump({"workflows": ordered}, f, indent=2)
    with open(os.path.join(OUT, "install", "datatables.json"), "w") as f:
        json.dump(DATATABLES, f, indent=2)
    if systems:
        with open(os.path.join(OUT, "install", "folders.json"), "w") as f:
            json.dump({"folders": systems.SYSTEM_FOLDERS, "folder_of": systems.FOLDER_OF}, f, indent=2)
    print(f"built {len(registry)} workflows{' for ' + TARGET + ' in ' + os.path.relpath(OUT, ROOT) if TARGET else ''}; "
          f"layout{' and session guard' if TARGET else ''} PASS {len(registry) - len(set(k for k, _ in fails))}, FAIL {len(set(k for k, _ in fails))}")
    if reader_checked:
        print(f"reader check PASS {reader_checked - len(reader_fails)}, FAIL {len(reader_fails)} (of {reader_checked} workflows in the reader rounds)")
    for k, msg in fails:
        print(f"--- {k}\n{msg[:1500]}")
    # The gate of the n8n-operator plugin, on the whole build at once: it needs every helper to check the table of tools.
    plugin_ok = True
    if systems:
        gate.write(wfs)
        g = subprocess.run(["node", os.path.join(HERE, "gate", "gate_all.js"), "--dir", os.path.join(OUT, "workflows")], capture_output=True, text=True)
        plugin_ok = g.returncode == 0
        print((g.stdout + g.stderr).strip()[-3000:])
    quiet = os.environ.get("AUTOFLOW_READER_QUIET")
    for k, msg in reader_fails:
        lines = msg.split("\n")
        print(lines[0] if quiet else "--- " + "\n".join(lines[:12]) + (f"\n  ... {len(lines) - 12} more" if len(lines) > 12 else ""))
    return 1 if fails or reader_fails or not plugin_ok else 0


if __name__ == "__main__":
    sys.exit(main())
