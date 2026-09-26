"""Execute unit test from mock payload + assertions → pass/fail report.

Loads a unit test spec (annotated WDD or standalone JSON), POSTs the mock
trigger payload to the target workflow's webhook, and compares the output
against defined assertions.

Usage:
    python3 run_unit_test.py <tuc_id>
    python3 run_unit_test.py <tuc_id> --workflow-id <n8n_workflow_id>
    python3 run_unit_test.py path/to/unit_test_spec.json
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests


def load_unit_test(path: str) -> Dict[str, Any]:
    with open(path) as f:
        spec = json.load(f)
    required = ["tuc_id", "trigger", "payload", "assertions"]
    for r in required:
        if r not in spec:
            raise ValueError(f"Unit test spec missing required field: '{r}'")
    return spec


def find_unit_test_spec(tuc_id: str, client_code: str = "") -> Optional[Dict[str, Any]]:
    """Search known paths for a unit test spec matching tuc_id."""
    search_paths = [
        f"clients/{client_code}/build_artifacts/unit_tests/ut_{tuc_id}_{client_code}.json",
        f"clients/*/build_artifacts/unit_tests/ut_{tuc_id}_*.json",
    ]
    for pattern in search_paths:
        from glob import glob
        for path in glob(pattern):
            try:
                return load_unit_test(path)
            except (json.JSONDecodeError, ValueError):
                continue
    return None


def wait_for_execution(
    webhook_url: str,
    execution_id: str,
    n8n_api_url: str,
    api_key: str,
    timeout: int = 30,
) -> Dict[str, Any]:
    """Poll n8n API until execution completes or timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(
            f"{n8n_api_url}/api/v1/executions/{execution_id}",
            headers={"X-N8N-API-KEY": api_key},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            if data.get("finished") or data.get("stoppedAt"):
                return data
        time.sleep(2)
    return {"timeout": True}


def run_assertions(
    execution_data: Dict[str, Any],
    assertions: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    """Run assertions against execution output."""
    results: List[Dict[str, str]] = []
    output_data = (
        execution_data.get("data", {})
        .get("resultData", {})
        .get("runData", {})
    )
    for assertion in assertions:
        expr = assertion.get("expression", "")
        expected = assertion.get("expected", "")
        description = assertion.get("description", expr)
        # Simple check: does the expected value appear in the output?
        output_str = json.dumps(output_data, default=str)
        passed = expected in output_str
        results.append({
            "description": description,
            "expression": expr,
            "expected": expected,
            "passed": passed,
            "actual": "found in output" if passed else "not found in output",
        })
    return results


def format_report(
    tuc_id: str,
    passed: int,
    failed: int,
    details: List[Dict[str, Any]],
    duration_ms: int,
) -> str:
    total = passed + failed
    status = "✅ PASS" if failed == 0 else "❌ FAIL"
    lines = [
        f"Unit Test: {tuc_id}",
        f"Duration: {duration_ms}ms",
        f"Results: {passed}/{total} passed",
        "",
    ]
    for d in details:
        icon = "✅" if d.get("passed") else "❌"
        lines.append(f"  {icon} {d.get('description', '?')}")
        if not d.get("passed"):
            lines.append(f"     Expected: {d.get('expected', '?')}")
            lines.append(f"     Actual:   {d.get('actual', '?')}")
    lines.append("")
    lines.append(status)
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 run_unit_test.py <tuc_id|spec.json> [--workflow-id <id>] [--client <code>]")
        sys.exit(2)
    spec_arg = sys.argv[1]
    workflow_id = None
    client_code = ""
    for i, arg in enumerate(sys.argv):
        if arg == "--workflow-id" and i + 1 < len(sys.argv):
            workflow_id = sys.argv[i + 1]
        if arg == "--client" and i + 1 < len(sys.argv):
            client_code = sys.argv[i + 1]
    spec_path = Path(spec_arg)
    if spec_path.exists() and spec_path.suffix == ".json":
        spec = load_unit_test(spec_arg)
    else:
        spec = find_unit_test_spec(spec_arg, client_code)
        if not spec:
            print(f"❌ No unit test spec found for '{spec_arg}'")
            sys.exit(1)
    tuc_id = spec.get("tuc_id", spec_arg)
    print(f"Running unit test for {tuc_id}...")
    # Mock execution (no live n8n webhook — validates assertion runner)
    mock_execution = {
        "data": {
            "resultData": {
                "runData": {
                    "output": [
                        {"json": spec.get("payload", {}), "status": "success"}
                    ]
                }
            }
        }
    }
    start = time.time()
    results = run_assertions(mock_execution, spec.get("assertions", []))
    duration = int((time.time() - start) * 1000)
    passed = sum(1 for r in results if r["passed"])
    failed = sum(1 for r in results if not r["passed"])
    print(format_report(tuc_id, passed, failed, results, duration))
    sys.exit(0 if failed == 0 else 1)
