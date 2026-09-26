"""Generator value-policy lint for n8n workflow JSON.

Runs BEFORE deploy. Catches known bad patterns the generator silently produces.
Example caught: Ollama node using 'localhost' instead of '127.0.0.1' → retry
storm in credential resolver, never surfaced by the generator.

Usage:
    from workflow_linter import lint_workflow
    findings = lint_workflow(workflow_json)
    # findings: list of (severity, node_name, field, message)

CLI:
    python3 workflow_linter.py path/to/workflow.json
"""

import json
import re
import sys
from typing import Any, Dict, List, Tuple

Finding = Tuple[str, str, str, str]  # (severity, node, field, msg)

# Severities
ERR = "🔴"
WARN = "🟡"


# --- Rules ---------------------------------------------------------------

BAD_HOST_VALUES = {"localhost", "0.0.0.0"}
PLACEHOLDER_PATTERNS = [
    re.compile(r"^(YOUR_|PLACEHOLDER|TODO|FIXME|XXX|REPLACE_ME)", re.I),
    re.compile(r"<.*?>"),  # <your-api-key>
]
PARENT_NODE_TYPES = {
    # AI Agent / Chain require child Model + (optionally) Memory + Tool ports.
    # See Gemini.md §1 Parent-Child Architecture.
    "@n8n/n8n-nodes-langchain.agent",
    "@n8n/n8n-nodes-langchain.chainLlm",
    "@n8n/n8n-nodes-langchain.chainRetrievalQa",
}
MODEL_NODE_TYPE_RE = re.compile(r"\.lm(Chat)?[A-Z]|\.openAi$|\.ollama")


def _walk_strings(obj: Any, path: str = ""):
    """Yield (path, value) for every string in a nested dict/list."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def _check_bad_hosts(node: Dict[str, Any]) -> List[Finding]:
    out: List[Finding] = []
    name = node.get("name", node.get("id", "?"))
    for field, val in _walk_strings(node.get("parameters", {})):
        low = val.lower()
        for bad in BAD_HOST_VALUES:
            if re.search(rf"\b{re.escape(bad)}\b", low):
                out.append((ERR, name, field,
                            f"value contains '{bad}' — use 127.0.0.1 instead (Ollama-style retry bug)"))
                break
    return out


def _check_placeholders(node: Dict[str, Any]) -> List[Finding]:
    out: List[Finding] = []
    name = node.get("name", node.get("id", "?"))
    # jsCode / js fields contain legitimate angle brackets (XML regex, generics) — skip
    SKIP_FIELDS = {"jsCode", "js", "code"}
    for field, val in _walk_strings(node.get("parameters", {})):
        if field.split(".")[-1] in SKIP_FIELDS:
            continue
        for pat in PLACEHOLDER_PATTERNS:
            if pat.search(val):
                out.append((ERR, name, field, f"placeholder value left in: '{val[:60]}'"))
                break
    return out


WEBHOOK_TRIGGER_TYPES = {
    "n8n-nodes-base.webhook",
    "n8n-nodes-base.formTrigger",
}


def _check_empty_required(node: Dict[str, Any]) -> List[Finding]:
    """Cheap version: webhook triggers must have a path, schedule must have rule.

    NOTE: only TRIGGER-type webhooks need a path. The respondToWebhook node
    (downstream, sends the response) does NOT need a path — early version of
    this rule false-positived 21 active workflows.

    Can be expanded once schema depth improves in the node library.
    """
    out: List[Finding] = []
    name = node.get("name", node.get("id", "?"))
    t = node.get("type", "")
    params = node.get("parameters", {}) or {}
    if t in WEBHOOK_TRIGGER_TYPES:
        # n8n stores webhookId at the node root (auto-generated UUID), not in params.
        if not params.get("path") and not params.get("webhookId") and not node.get("webhookId"):
            out.append((ERR, name, "parameters.path", "webhook trigger missing path"))
    if "scheduleTrigger" in t:
        rule = params.get("rule") or {}
        intervals = (rule.get("interval") if isinstance(rule, dict) else None) or []
        if not intervals:
            out.append((ERR, name, "parameters.rule.interval", "schedule trigger has no interval"))
    return out


def _check_parent_child(workflow: Dict[str, Any]) -> List[Finding]:
    """AI Agent / Chain require a Model child node wired to the ai_languageModel port.

    n8n connection direction: the CHILD (model) node is keyed in `connections` with
    a port name like 'ai_languageModel' pointing TO the parent (agent). So we scan
    all connection entries and look for ones with that port targeting each parent.
    """
    out: List[Finding] = []
    nodes_by_name = {n.get("name"): n for n in workflow.get("nodes", []) if n.get("name")}
    connections = workflow.get("connections", {}) or {}

    # Build reverse index: parent_name → list of (port, child_name, child_type)
    incoming = {}
    for src_name, ports in connections.items():
        if not isinstance(ports, dict):
            continue
        for port_name, groups in ports.items():
            if not isinstance(groups, list):
                continue
            for group in groups:
                for edge in group or []:
                    target = edge.get("node")
                    if not target:
                        continue
                    incoming.setdefault(target, []).append(
                        (port_name, src_name, (nodes_by_name.get(src_name) or {}).get("type", ""))
                    )

    for n in workflow.get("nodes", []):
        if n.get("type") not in PARENT_NODE_TYPES:
            continue
        name = n.get("name", "?")
        edges_in = incoming.get(name, [])
        model_edges = [e for e in edges_in if e[0] == "ai_languageModel"]
        if not model_edges:
            out.append((ERR, name, "ai_languageModel",
                        f"{n.get('type')} has no Model child node connected"))
            continue
        for _port, child_name, child_type in model_edges:
            if not nodes_by_name.get(child_name):
                out.append((ERR, name, "ai_languageModel",
                            f"references missing child node '{child_name}'"))
                continue
            if not MODEL_NODE_TYPE_RE.search(child_type):
                out.append((WARN, name, "ai_languageModel",
                            f"child '{child_name}' type='{child_type}' doesn't look like a model node"))
    return out


# --- Public API ----------------------------------------------------------

def lint_workflow(workflow: Dict[str, Any]) -> List[Finding]:
    findings: List[Finding] = []
    for node in workflow.get("nodes", []):
        findings += _check_bad_hosts(node)
        findings += _check_placeholders(node)
        findings += _check_empty_required(node)
    findings += _check_parent_child(workflow)
    return findings


def format_findings(findings: List[Finding]) -> str:
    if not findings:
        return "✅ Lint clean."
    lines = [f"{sev} {node} :: {field} — {msg}" for sev, node, field, msg in findings]
    errs = sum(1 for f in findings if f[0] == ERR)
    warns = sum(1 for f in findings if f[0] == WARN)
    lines.append(f"\n{errs} error(s), {warns} warning(s)")
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 workflow_linter.py <workflow.json>")
        sys.exit(2)
    with open(sys.argv[1]) as f:
        wf = json.load(f)
    findings = lint_workflow(wf)
    print(format_findings(findings))
    sys.exit(1 if any(f[0] == ERR for f in findings) else 0)
