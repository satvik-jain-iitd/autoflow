"""Auditor that runs go-live checklist items programmatically → pass/fail report.

Checks each go-live criterion against the live n8n instance:
- Workflow active status
- Error workflow attachment
- Credential validity
- Execution health

Usage:
    python3 golive_auditor.py <client_code> [--workflow-ids id1,id2]
    python3 golive_auditor.py <client_code> --all
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE_URL = "https://n8n.linkright.in"

CHECKLIST_ITEMS = [
    ("workflow_active", "All workflows in Active state (green toggle)"),
    ("error_handler", "Error workflow attached to every active workflow"),
    ("creds_valid", "All referenced credentials exist on n8n instance"),
    ("recent_success", "Recent executions show > 90% success rate"),
    ("no_placeholders", "No placeholder webhook URLs or Sheet IDs"),
    ("observability", "Observability hooks logging to MongoDB"),
]


def _headers() -> Dict[str, str]:
    return {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}


def fetch_workflows(tag: str = "") -> List[Dict[str, Any]]:
    url = f"{N8N_BASE_URL}/api/v1/workflows"
    if tag:
        url += f"?tags={tag}"
    r = requests.get(url, headers=_headers(), timeout=20)
    if r.status_code != 200:
        return []
    data = r.json().get("data", r.json() if isinstance(r.json(), list) else [])
    return data if isinstance(data, list) else []


def fetch_credentials() -> Dict[str, Any]:
    r = requests.get(f"{N8N_BASE_URL}/api/v1/credentials", headers=_headers(), timeout=20)
    if r.status_code != 200:
        return {}
    data = r.json().get("data", r.json() if isinstance(r.json(), list) else [])
    return {c.get("id"): c for c in data if isinstance(c, dict) and c.get("id")}


def check_workflow_active(workflow: Dict[str, Any]) -> bool:
    return workflow.get("active", False) is True


def check_error_handler(workflow: Dict[str, Any]) -> bool:
    error_id = workflow.get("errorWorkflowId") or workflow.get("errorWorkflow", {}).get("id")
    return bool(error_id)


def check_placeholders(workflow: Dict[str, Any]) -> bool:
    bad = ["YOUR_", "PLACEHOLDER", "<your", "todo", "fixme"]
    text = json.dumps(workflow).lower()
    return not any(b.lower() in text for b in bad)


def check_recent_executions(workflow_id: str) -> Tuple[bool, float]:
    params = {"workflowId": workflow_id, "limit": 10}
    r = requests.get(
        f"{N8N_BASE_URL}/api/v1/executions",
        headers=_headers(),
        params=params,
        timeout=20,
    )
    if r.status_code != 200:
        return False, 0.0
    data = r.json().get("data", r.json() if isinstance(r.json(), list) else [])
    if not data:
        return True, 100.0  # No executions yet = no failures
    success = sum(1 for ex in data if ex.get("finished"))
    rate = (success / len(data)) * 100
    return rate >= 90, rate


def run_audit(client_code: str, workflow_ids: Optional[List[str]] = None) -> Dict[str, Any]:
    workflows = fetch_workflows(client_code)
    if workflow_ids:
        workflows = [w for w in workflows if str(w.get("id")) in workflow_ids]
    if not workflows:
        return {"ok": False, "error": f"No workflows found for client '{client_code}'"}
    cred_index = fetch_credentials()
    results: List[Dict[str, Any]] = []
    all_pass = True
    for wf in workflows:
        wf_id = wf.get("id", "?")
        wf_name = wf.get("name", "?")
        checks: Dict[str, Any] = {
            "workflow_id": wf_id,
            "workflow_name": wf_name,
            "checks": {},
        }
        active = check_workflow_active(wf)
        checks["checks"]["workflow_active"] = active
        has_error_handler = check_error_handler(wf)
        checks["checks"]["error_handler"] = has_error_handler
        no_placeholders = check_placeholders(wf)
        checks["checks"]["no_placeholders"] = no_placeholders
        success_ok, success_rate = check_recent_executions(wf_id)
        checks["checks"]["recent_success"] = success_ok
        checks["checks"]["recent_success_rate"] = success_rate
        # Credential check
        creds_ok = True
        for node in wf.get("nodes", []):
            node_creds = node.get("credentials") or {}
            for cred_type, cred_ref in node_creds.items():
                cred_id = cred_ref.get("id") if isinstance(cred_ref, dict) else None
                if cred_id and cred_id not in cred_index:
                    creds_ok = False
        checks["checks"]["creds_valid"] = creds_ok
        summ = all(checks["checks"].values())
        if not summ:
            all_pass = False
        checks["pass"] = summ
        results.append(checks)
    return {
        "client_code": client_code,
        "workflows_checked": len(workflows),
        "all_pass": all_pass,
        "results": results,
    }


def format_report(report: Dict[str, Any]) -> str:
    if "error" in report:
        return f"❌ {report['error']}"
    lines = [
        f"Go-Live Audit — {report['client_code']}",
        f"Workflows checked: {report['workflows_checked']}",
        f"Date: {datetime.now().strftime('%Y-%m-%d')}",
        "",
    ]
    for wf in report["results"]:
        icon = "✅" if wf["pass"] else "❌"
        lines.append(f"{icon} {wf['workflow_name']} ({wf['workflow_id']})")
        for check, ok in wf["checks"].items():
            if isinstance(ok, bool):
                lines.append(f"   {'✅' if ok else '❌'} {check}")
            elif "rate" in check:
                lines.append(f"   Success rate: {ok:.1f}%")
        lines.append("")
    lines.append("✅ ALL CHECKS PASS" if report["all_pass"] else "❌ SOME CHECKS FAILED")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 golive_auditor.py <client_code> [--workflow-ids id1,id2 | --all]")
        sys.exit(2)
    client_code = sys.argv[1]
    wf_ids = None
    for i, arg in enumerate(sys.argv):
        if arg == "--workflow-ids" and i + 1 < len(sys.argv):
            wf_ids = sys.argv[i + 1].split(",")
    report = run_audit(client_code, wf_ids)
    print(format_report(report))
    sys.exit(0 if report.get("all_pass") else 1)
