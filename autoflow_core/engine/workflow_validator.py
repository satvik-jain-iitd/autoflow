"""Post-deploy n8n workflow validator (Layer 2).

After a workflow is deployed to n8n, this validator:
  1. Fetches the server-side stored version (n8n may normalize fields).
  2. Re-runs the static linter (workflow_linter) on the server version.
  3. Verifies every referenced credential ID exists on the n8n instance.
  4. Pulls recent executions for the workflow and classifies any node errors:
     - credential   → ACCEPTABLE (creds missing is expected during build)
     - config       → NOT acceptable (e.g. Ollama localhost retry storm)
     - transient    → ACCEPTABLE (network/rate-limit, will self-heal)
     - unknown      → flagged for human review

Output: structured per-node verdict (CLI-friendly + importable).

Usage:
    python3 workflow_validator.py <workflow_id>
    python3 workflow_validator.py <workflow_id> --json
"""

import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE_URL = "https://n8n.linkright.in"

# --- Error classification ------------------------------------------------

CREDENTIAL_PATTERNS = [
    re.compile(r"credential", re.I),
    re.compile(r"unauthori[sz]ed", re.I),
    re.compile(r"401|403", re.I),
    re.compile(r"no.*api.*key", re.I),
]
TRANSIENT_PATTERNS = [
    re.compile(r"timeout", re.I),
    re.compile(r"econnreset|enotfound|ehostunreach", re.I),
    re.compile(r"rate.?limit|429|too many requests", re.I),
    re.compile(r"socket hang up", re.I),
]
CONFIG_PATTERNS = [
    re.compile(r"localhost|0\.0\.0\.0", re.I),
    re.compile(r"required.*missing|missing.*required", re.I),
    re.compile(r"invalid.*url|invalid.*parameter", re.I),
    re.compile(r"could not.*resolve", re.I),
    re.compile(r"econnrefused", re.I),  # service not reachable = config (host/port wrong)
]


def classify_error(message: str) -> str:
    if not message:
        return "unknown"
    for p in CREDENTIAL_PATTERNS:
        if p.search(message):
            return "credential"
    for p in CONFIG_PATTERNS:
        if p.search(message):
            return "config"
    for p in TRANSIENT_PATTERNS:
        if p.search(message):
            return "transient"
    return "unknown"


# --- n8n API helpers -----------------------------------------------------

def _headers() -> Dict[str, str]:
    return {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}


def fetch_workflow(workflow_id: str) -> Optional[Dict[str, Any]]:
    r = requests.get(f"{N8N_BASE_URL}/api/v1/workflows/{workflow_id}", headers=_headers(), timeout=20)
    if r.status_code != 200:
        return None
    return r.json()


def fetch_credentials_index() -> Dict[str, Dict[str, Any]]:
    """Returns {cred_id: cred_obj} for every credential the API exposes."""
    try:
        r = requests.get(f"{N8N_BASE_URL}/api/v1/credentials", headers=_headers(), timeout=20)
        if r.status_code != 200:
            return {}
        data = r.json().get("data", r.json() if isinstance(r.json(), list) else [])
        return {c.get("id"): c for c in data if isinstance(c, dict) and c.get("id")}
    except Exception:
        return {}


def fetch_recent_executions(workflow_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    params = {"workflowId": workflow_id, "limit": limit, "includeData": "true"}
    r = requests.get(f"{N8N_BASE_URL}/api/v1/executions", headers=_headers(), params=params, timeout=30)
    if r.status_code != 200:
        return []
    payload = r.json()
    return payload.get("data", payload if isinstance(payload, list) else [])


# --- Per-node checks -----------------------------------------------------

def check_credential_refs(workflow: Dict[str, Any],
                          cred_index: Dict[str, Dict[str, Any]]) -> List[Tuple[str, str, str, str]]:
    """For every node referencing a credential ID, verify the credential exists."""
    findings: List[Tuple[str, str, str, str]] = []
    for n in workflow.get("nodes", []):
        creds = n.get("credentials") or {}
        for cred_type, cred_ref in creds.items():
            cred_id = (cred_ref or {}).get("id") if isinstance(cred_ref, dict) else None
            if not cred_id:
                continue
            if cred_id not in cred_index:
                # If credentials API is empty (some n8n perm setups), skip rather than spam errors
                if cred_index:
                    findings.append(("credential", n.get("name", "?"), cred_type,
                                     f"references missing credential id '{cred_id}'"))
    return findings


def walk_execution_errors(executions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Returns list of {execution_id, node, message, classification}."""
    out: List[Dict[str, Any]] = []
    for ex in executions:
        ex_id = ex.get("id")
        finished = ex.get("finished", False)
        data = ex.get("data") or {}
        result_data = (data.get("resultData") or {}) if isinstance(data, dict) else {}
        run_data = result_data.get("runData") or {}
        # Top-level execution error
        ex_err = result_data.get("error") or {}
        if ex_err.get("message"):
            out.append({
                "execution_id": ex_id,
                "node": ex_err.get("node", {}).get("name", "?") if isinstance(ex_err.get("node"), dict) else "?",
                "message": ex_err.get("message"),
                "classification": classify_error(ex_err.get("message", "")),
                "finished": finished,
            })
        # Per-node errors
        for node_name, runs in run_data.items():
            for run in runs or []:
                err = run.get("error") if isinstance(run, dict) else None
                if not err:
                    continue
                msg = err.get("message") if isinstance(err, dict) else str(err)
                out.append({
                    "execution_id": ex_id,
                    "node": node_name,
                    "message": msg,
                    "classification": classify_error(msg or ""),
                    "finished": finished,
                })
    return out


# --- Public API ----------------------------------------------------------

def validate_deployed(workflow_id: str) -> Dict[str, Any]:
    workflow = fetch_workflow(workflow_id)
    if not workflow:
        return {"ok": False, "error": f"Workflow {workflow_id} not found or API unreachable"}

    lint_findings = lint_workflow(workflow)
    cred_findings = check_credential_refs(workflow, fetch_credentials_index())
    executions = fetch_recent_executions(workflow_id)
    runtime_errors = walk_execution_errors(executions)

    blocking = [e for e in runtime_errors if e["classification"] in ("config", "unknown")]
    acceptable = [e for e in runtime_errors if e["classification"] in ("credential", "transient")]
    lint_errs = [f for f in lint_findings if f[0] == ERR]

    return {
        "ok": not lint_errs and not blocking,
        "workflow_id": workflow_id,
        "workflow_name": workflow.get("name"),
        "active": workflow.get("active"),
        "node_count": len(workflow.get("nodes", [])),
        "lint_findings": lint_findings,
        "credential_findings": cred_findings,
        "runtime_blocking": blocking,
        "runtime_acceptable": acceptable,
        "executions_checked": len(executions),
    }


def format_report(report: Dict[str, Any]) -> str:
    if "error" in report:
        return f"❌ {report['error']}"
    lines = [
        f"Workflow: {report['workflow_name']} ({report['workflow_id']})",
        f"Active: {report['active']} | Nodes: {report['node_count']} | Executions checked: {report['executions_checked']}",
        "",
    ]
    if report["lint_findings"]:
        lines.append("--- Pre-execution lint ---")
        lines.append(format_findings(report["lint_findings"]))
        lines.append("")
    if report["credential_findings"]:
        lines.append("--- Missing credentials (acceptable during build) ---")
        for cls, node, field, msg in report["credential_findings"]:
            lines.append(f"  {node} :: {field} — {msg}")
        lines.append("")
    if report["runtime_blocking"]:
        lines.append("🔴 --- BLOCKING runtime errors ---")
        for e in report["runtime_blocking"]:
            lines.append(f"  [{e['classification']}] {e['node']}: {e['message']}")
        lines.append("")
    if report["runtime_acceptable"]:
        lines.append("🟡 --- Acceptable runtime errors (credential/transient) ---")
        for e in report["runtime_acceptable"]:
            lines.append(f"  [{e['classification']}] {e['node']}: {e['message']}")
        lines.append("")
    verdict = "✅ PASS" if report["ok"] else "❌ FAIL"
    lines.append(verdict)
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 workflow_validator.py <workflow_id> [--json]")
        sys.exit(2)
    wf_id = sys.argv[1]
    as_json = "--json" in sys.argv[2:]
    report = validate_deployed(wf_id)
    if as_json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print(format_report(report))
    sys.exit(0 if report.get("ok") else 1)
