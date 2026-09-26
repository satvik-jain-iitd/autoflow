# SOP: Validator Triage

> When-to-use, pre-reqs, step-by-step with exact CLI, failure modes, rollback.

---

## When to Use

- Post-deploy validation failure during deploy benchmark
- Workflow deployed but execution fails
- Periodic audit of active workflow execution health
- After credential rotation (validate all workflows still authenticate)

## Pre-Requisites

- Workflow deployed and activated on n8n
- n8n API access (token with appropriate scopes)
- `autoflow_core/engine/workflow_validator.py`

## Step-by-Step

```bash
cd ~/Documents/Miraya

# 1. Run validator on a deployed workflow
python3 autoflow_core/engine/workflow_validator.py <workflow_id_or_name>

# 2. Check execution logs
python3 autoflow_core/engine/workflow_validator.py <workflow_id> --logs

# 3. For detailed error inspection, use n8n API directly
curl -s "https://n8n.linkright.in/api/v1/executions?workflowId=<ID>&limit=5" \
  -H "Authorization: Bearer <TOKEN>" | python3 -m json.tool

# 4. Common execution errors:
# - 400 Bad Request: malformed API call from a node
# - 401 Unauthorized: credential expired
# - 429 Too Many Requests: rate limit hit
# - 500 Server Error: external service down

# 5. Fix error, re-deploy, re-validate
python3 autoflow_core/scripts/deploy_benchmark_v9.py path/to/fixed_workflow.json
```

## What Validator Checks

1. **Workflow reachable**: n8n API returns the workflow
2. **Workflow active**: "Active" toggle is on
3. **Can execute**: Triggering the workflow returns success
4. **Error handler**: Error workflow is attached (if configured)
5. **Recent executions**: Last {{N}} executions have > 90% success rate

## Failure Modes

| Issue | Likely Cause | Fix |
|---|---|---|
| "Workflow not found" | Wrong ID or wrong n8n instance | Verify workflow ID in n8n UI |
| "Credentials invalid" | Token expired or rotated | Update credential in n8n store |
| "Execution timeout" | Workflow takes > 60s | Check for infinite loops or slow external APIs |
| "Workflow inactive" | Toggle is off | Activate via API or UI |

## Rollback

```bash
# Deactivate workflow
curl -s -X POST "https://n8n.linkright.in/api/v1/workflows/<ID>/deactivate" \
  -H "Authorization: Bearer <TOKEN>"

# Re-deploy last known-good version
python3 autoflow_core/scripts/deploy_benchmark_v9.py clients/<ClientCode>/deployed_workflows/<LAST_GOOD>.json

# Re-activate
curl -s -X POST "https://n8n.linkright.in/api/v1/workflows/<ID>/activate" \
  -H "Authorization: Bearer <TOKEN>"
```

---

_SOP version: v1.0 | Last updated: 2026-05-19_
