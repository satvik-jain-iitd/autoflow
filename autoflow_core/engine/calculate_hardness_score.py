"""Calculate production hardening score (0-10) for a workflow.

Audits an n8n workflow JSON against hardening checklist:
- Error handler attached (2 pts)
- Retry policy configured (2 pts)
- Dead-letter queue setup (2 pts)
- Observability logging (2 pts)
- Credential hygiene (2 pts)

Usage:
    python3 calculate_hardness_score.py <workflow.json>
    python3 calculate_hardness_score.py <workflow.json> --output score.json
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def load_workflow(path: str) -> Dict[str, Any]:
    """Load n8n workflow JSON."""
    with open(path) as f:
        return json.load(f)


def check_error_handler(workflow: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Check if error handler is attached (2 pts max)."""
    issues = []
    nodes = workflow.get("nodes", [])
    error_nodes = [n for n in nodes if n.get("type") == "n8n-nodes-base.errorTrigger"]

    if not error_nodes:
        issues.append("No error handler workflow attached")
        return 0, issues

    # Check if error handler has downstream actions
    connections = workflow.get("connections", {})
    if not any(connections.get(n.get("name"), {}) for n in error_nodes):
        issues.append("Error handler attached but no downstream nodes")
        return 1, issues

    return 2, []


def check_retry_policy(workflow: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Check if HTTP nodes have retry policy (2 pts max)."""
    issues = []
    nodes = workflow.get("nodes", [])
    http_nodes = [n for n in nodes if "httprequest" in n.get("type", "").lower()]

    if not http_nodes:
        # No HTTP nodes = N/A, award full points
        return 2, []

    points = 0
    for node in http_nodes:
        params = node.get("parameters", {})
        if params.get("retryOnStatus") or params.get("continueOnFail"):
            points += 1

    if points == 0:
        issues.append(f"No retry policy on {len(http_nodes)} HTTP node(s)")
    elif points < len(http_nodes):
        issues.append(f"Retry policy incomplete: {points}/{len(http_nodes)} HTTP nodes")

    return min(2, points), issues


def check_dlq_setup(workflow: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Check if DLQ (MongoDB) logging configured (2 pts max)."""
    issues = []
    nodes = workflow.get("nodes", [])

    # Look for MongoDB nodes with DLQ collection pattern
    mongo_nodes = [n for n in nodes if "mongodb" in n.get("type", "").lower()]

    if not mongo_nodes:
        issues.append("No MongoDB logging configured")
        return 0, issues

    dlq_nodes = []
    for n in mongo_nodes:
        collection = n.get("parameters", {}).get("collection", "")
        if "dlq." in str(collection).lower():
            dlq_nodes.append(n)

    if not dlq_nodes:
        issues.append("MongoDB nodes exist but DLQ pattern (dlq.*) not detected")
        return 1, issues

    return 2, []


def check_observability(workflow: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Check if observability logging configured (2 pts max)."""
    issues = []
    nodes = workflow.get("nodes", [])

    # Look for obs.* collection pattern in MongoDB nodes
    obs_nodes = []
    for n in nodes:
        if "mongodb" in n.get("type", "").lower():
            collection = n.get("parameters", {}).get("collection", "")
            if "obs." in str(collection).lower():
                obs_nodes.append(n)

    if not obs_nodes:
        issues.append("No observability logging to obs.* collection detected")
        return 0, issues

    settings = workflow.get("settings", {})
    if not settings.get("saveManualExecutions"):
        issues.append("saveManualExecutions not enabled")
        return 1, issues

    return 2, []


def check_credential_hygiene(workflow: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Check if credentials are properly stored (2 pts max)."""
    issues = []
    workflow_json = json.dumps(workflow)

    # Check for common hardcoded secret patterns
    dangerous_patterns = [
        "password",
        "api_key",
        "secret",
        "token",
        "Bearer ",
        ".env",
    ]

    hardcoded_found = []
    for pattern in dangerous_patterns:
        if pattern.lower() in workflow_json.lower():
            # This is a heuristic — some false positives possible
            if pattern not in ["token", "Bearer", "secret"]:  # Allow generic matches
                continue
            hardcoded_found.append(pattern)

    if hardcoded_found:
        issues.append(f"Possible hardcoded secrets detected: {', '.join(hardcoded_found)}")
        return 0, issues

    # Check that credential references use IDs, not inline values
    nodes = workflow.get("nodes", [])
    for node in nodes:
        params = node.get("parameters", {})
        auth = params.get("authentication", "")
        if auth and auth not in ["predefinedCredentialType", "oAuth2", "basicAuth"]:
            issues.append(f"Unclear auth method in node {node.get('name')}")
            return 1, issues

    return 2, issues


def calculate_score(workflow: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate hardness score for workflow."""
    checks = [
        ("error_handler", check_error_handler),
        ("retry_policy", check_retry_policy),
        ("dlq_configured", check_dlq_setup),
        ("observability", check_observability),
        ("credential_hygiene", check_credential_hygiene),
    ]

    total_score = 0
    total_max = 0
    details = {}

    for check_name, check_fn in checks:
        score, issues = check_fn(workflow)
        details[check_name] = {
            "score": score,
            "max": 2,
            "issues": issues,
        }
        total_score += score
        total_max += 2

    return {
        "workflow_name": workflow.get("name", "unknown"),
        "total_score": total_score,
        "max_score": total_max,
        "percentage": int((total_score / total_max * 100) if total_max > 0 else 0),
        "pass_l2": total_score >= 8,
        "pass_l3": total_score >= 10,
        "details": details,
    }


def format_report(score_data: Dict[str, Any]) -> str:
    """Format score report as markdown."""
    lines = [
        f"# Production Hardening Score: {score_data['workflow_name']}",
        "",
        f"**Score:** {score_data['total_score']}/{score_data['max_score']} ({score_data['percentage']}%)",
        "",
    ]

    if score_data['pass_l3']:
        lines.append("✅ **L3 Pass** (10/10) — Production ready")
    elif score_data['pass_l2']:
        lines.append("✅ **L2 Pass** (8+/10) — Acceptable with care")
    else:
        lines.append(f"❌ **Fail** ({score_data['total_score']}/10) — Needs hardening before go-live")

    lines.extend(["", "## Audit Details", ""])

    for check_name, check_data in score_data['details'].items():
        issues = check_data['issues']
        score = check_data['score']
        icon = "✅" if score == 2 else "⚠️" if score == 1 else "❌"
        label = check_name.replace("_", " ").title()
        lines.append(f"{icon} **{label}:** {score}/2")
        if issues:
            for issue in issues:
                lines.append(f"   - {issue}")

    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 calculate_hardness_score.py <workflow.json>")
        sys.exit(2)

    workflow_path = sys.argv[1]
    output_path = None

    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv):
            output_path = sys.argv[idx + 1]

    try:
        workflow = load_workflow(workflow_path)
        score_data = calculate_score(workflow)
        report = format_report(score_data)

        print(report)

        if output_path:
            with open(output_path, 'w') as f:
                json.dump(score_data, f, indent=2)
            print(f"\n✅ Score exported to {output_path}")

        sys.exit(0 if score_data['pass_l2'] else 1)

    except FileNotFoundError:
        print(f"❌ File not found: {workflow_path}")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"❌ Invalid JSON: {workflow_path}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
