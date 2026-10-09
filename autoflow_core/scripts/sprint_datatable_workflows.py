"""
Deploy / update Data Table + Eval workflows.

Usage:
  python3 autoflow_core/scripts/sprint_datatable_workflows.py

The script runs the linter first and aborts if any PLACEHOLDER remains.
Existing workflows (have 'id') → deactivate → PUT update → reactivate (if was active).
New workflows (no 'id') → POST create (inactive by default).
API payload: only {name, nodes, connections, settings} — other keys cause 400.
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'engine'))

import json, os, requests
from dotenv import load_dotenv
from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))

N8N_BASE = "https://n8n.linkright.in"
HEADERS = {"X-N8N-API-KEY": os.getenv("N8N_API_KEY"), "Content-Type": "application/json"}

WORKFLOW_FILES = [
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-PBO1-TUC1.1b-LeadScoring.json",
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-PBO1-TUC1.1d-LeadSheetSync.json",
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-PBO1-TUC1.3b-IntentClassify.json",
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-PBO2-TUC2.1a-CreatorRosterPaste.json",
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-EVAL-LeadScoring.json",
    "clients/Miraya_Media_House/deployed_workflows/MIRAYA-EVAL-IntentClassify.json",
]

PUSH_KEYS = {"name", "nodes", "connections", "settings"}


def load(path):
    with open(path) as f:
        return json.load(f)


def push_keys(wf):
    return {k: v for k, v in wf.items() if k in PUSH_KEYS}


def is_active(wf_id):
    r = requests.get(f"{N8N_BASE}/api/v1/workflows/{wf_id}", headers=HEADERS)
    return r.status_code == 200 and r.json().get("active", False)


def deactivate(wf_id):
    requests.post(f"{N8N_BASE}/api/v1/workflows/{wf_id}/deactivate", headers=HEADERS)


def activate(wf_id):
    requests.post(f"{N8N_BASE}/api/v1/workflows/{wf_id}/activate", headers=HEADERS)


def update(wf_id, payload):
    r = requests.put(f"{N8N_BASE}/api/v1/workflows/{wf_id}", headers=HEADERS, json=payload)
    return r.status_code, r.text[:300]


def create(payload):
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=payload)
    return r.status_code, r.json()


def main():
    errors = 0
    for path in WORKFLOW_FILES:
        wf = load(path)
        name = wf.get("name", path)

        findings = lint_workflow(wf)
        if any(f[0] == ERR for f in findings):
            print(f"❌ LINT FAIL — {name}")
            print(format_findings(findings))
            errors += 1
            continue

        payload = push_keys(wf)
        wf_id = wf.get("id")

        if wf_id:
            was_active = is_active(wf_id)
            if was_active:
                deactivate(wf_id)
            status, body = update(wf_id, payload)
            if status == 200:
                if was_active:
                    activate(wf_id)
                    print(f"✅ UPDATED+ACTIVATED  {wf_id}  {name}")
                else:
                    print(f"✅ UPDATED  {wf_id}  {name}")
            else:
                print(f"❌ UPDATE FAIL  {wf_id}  {name}: {status} {body}")
                errors += 1
        else:
            status, resp = create(payload)
            if status in (200, 201):
                new_id = resp.get("id")
                print(f"✅ CREATED  {new_id}  {name}")
            else:
                print(f"❌ CREATE FAIL  {name}: {status} {str(resp)[:200]}")
                errors += 1

    if errors:
        print(f"\n{errors} error(s). Fix above before deploying.")
        sys.exit(1)
    else:
        print("\nAll workflows deployed. Verify in n8n UI.")


if __name__ == "__main__":
    main()
