"""Patches obs_log calls into all active MIRAYA workflows.

Fetches each workflow JSON from n8n, adds a fire-and-forget HTTP node
that POSTs to miraya-sub-obs-log on the 'completed' event, then pushes
back via PUT — preserving activation state.

Target workflows + obs checkpoint node:
    R1  Scout-IN        XOFPMkibQe89piKo  →  Save_Lead
    R1b Scout-US        gyNptHuJpIc3M3UN  →  Save_Lead
    R2  Drafter         qdu12hT5mYFGJSIz  →  Mark_Drafted
    R3  ReplyTracker    7d950YmQBE6vs9b4  →  Update_IntentTag
    2.3 PitchOutline    bG2Gv9nQgyYQ5gxj  →  Store_PitchMongo

Run:
    python3 autoflow_core/scripts/patch_obs_logging.py
    python3 autoflow_core/scripts/patch_obs_logging.py --dry-run
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engine"))

import json, os, uuid
import requests
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE    = "https://n8n.linkright.in"
HEADERS     = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}
OBS_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-obs-log"

OBS_NODE_NAME = "Log_ObsEvent"

# workflow_id → (tuc_id, checkpoint_node_name)
PATCH_TARGETS = {
    "XOFPMkibQe89piKo": ("TUC-1.1a", "Save_Lead"),
    "gyNptHuJpIc3M3UN": ("TUC-1.1b", "Save_Lead"),
    "qdu12hT5mYFGJSIz": ("TUC-1.2b", "Mark_Drafted"),
    "7d950YmQBE6vs9b4": ("TUC-1.3a", "Update_IntentTag"),
    "bG2Gv9nQgyYQ5gxj": ("TUC-2.3",  "Store_PitchMongo"),
}


def _id():
    return uuid.uuid4().hex[:10]


def _obs_node(tuc_id: str, x: int, y: int) -> dict:
    body = (
        '={{ JSON.stringify({'
        f' tuc_id: "{tuc_id}",'
        ' client_code: "MIRAYA",'
        ' event: "completed",'
        ' status: "success",'
        ' duration_ms: 0,'
        ' metadata: {}'
        ' }) }}'
    )
    return {
        "parameters": {
            "method": "POST",
            "url": OBS_WEBHOOK,
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "Content-Type", "value": "application/json"}
            ]},
            "sendBody": True, "specifyBody": "json",
            "jsonBody": body,
            "options": {"timeout": 3000},
        },
        "id": _id(), "name": OBS_NODE_NAME,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "continueOnFail": True,   # never block the main flow
    }


def fetch_workflow(wid: str) -> dict:
    r = requests.get(f"{N8N_BASE}/api/v1/workflows/{wid}", headers=HEADERS)
    r.raise_for_status()
    return r.json()


def already_patched(workflow: dict) -> bool:
    return any(n.get("name") == OBS_NODE_NAME for n in workflow.get("nodes", []))


def patch_workflow(workflow: dict, tuc_id: str, checkpoint: str) -> dict:
    """Add obs_log node + wire as parallel output from checkpoint node."""
    nodes = workflow["nodes"]
    conns = workflow["connections"]

    # Find checkpoint node position for placement
    cp_node = next((n for n in nodes if n.get("name") == checkpoint), None)
    if not cp_node:
        raise ValueError(f"Checkpoint node '{checkpoint}' not found in workflow '{workflow.get('name')}'")

    cx, cy = cp_node["position"]
    obs = _obs_node(tuc_id, cx + 250, cy + 200)
    nodes.append(obs)

    # Add parallel output: checkpoint → obs_log (alongside existing outputs)
    cp_conns = conns.setdefault(checkpoint, {"main": []})
    if not cp_conns["main"]:
        cp_conns["main"].append([])
    # Append to output[0] (parallel with existing targets)
    cp_conns["main"][0].append({"node": OBS_NODE_NAME, "type": "main", "index": 0})

    return workflow


def push_workflow(wid: str, workflow: dict) -> bool:
    existing = fetch_workflow(wid)
    payload = {
        "name": existing.get("name", workflow.get("name")),
        "nodes": workflow["nodes"],
        "connections": workflow["connections"],
        "settings": workflow.get("settings", {}),
        "staticData": existing.get("staticData"),
    }
    r = requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}", headers=HEADERS, json=payload)
    if r.status_code != 200:
        print(f"  ❌ PUT {wid} — {r.status_code} {r.text[:200]}")
        return False
    active = r.json().get("active", False)
    print(f"  ✅ {wid}  active={active}")
    return True


def main():
    dry_run = "--dry-run" in sys.argv
    if dry_run:
        print("DRY RUN — no changes pushed\n")

    results = {"patched": [], "skipped": [], "failed": []}

    for wid, (tuc_id, checkpoint) in PATCH_TARGETS.items():
        print(f"\n── {tuc_id}  ({wid})  checkpoint={checkpoint}")
        try:
            wf = fetch_workflow(wid)
            name = wf.get("name", wid)

            if already_patched(wf):
                print(f"  ⏭  already has {OBS_NODE_NAME} — skip")
                results["skipped"].append(wid)
                continue

            patched = patch_workflow(wf, tuc_id, checkpoint)
            print(f"  ✔  node added → {name}")

            if dry_run:
                print(f"  (dry run — would push {len(patched['nodes'])} nodes)")
                results["patched"].append(wid)
                continue

            ok = push_workflow(wid, patched)
            if ok:
                results["patched"].append(wid)
            else:
                results["failed"].append(wid)

        except Exception as e:
            print(f"  ❌ ERROR — {e}")
            results["failed"].append(wid)

    print(f"\n{'='*50}")
    print(f"Patched:  {len(results['patched'])}  {results['patched']}")
    print(f"Skipped:  {len(results['skipped'])}  {results['skipped']}")
    print(f"Failed:   {len(results['failed'])}  {results['failed']}")


if __name__ == "__main__":
    main()
