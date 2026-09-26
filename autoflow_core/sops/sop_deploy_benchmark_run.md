# SOP: Run Deploy Benchmark

> When-to-use, pre-reqs, step-by-step with exact CLI, failure modes, rollback.

---

## When to Use

- Before deploying any new workflow to production
- After modifying existing workflow JSON (pre-deploy check)
- As part of CI/CD pipeline before activation
- Monthly audit of existing deployed workflows

## Pre-Requisites

- n8n instance accessible (https://n8n.linkright.in)
- Workflow JSON file ready for deployment
- Node library up to date (run crawler if new node types used)

## Step-by-Step

```bash
cd ~/Documents/Miraya

# 1. Lint the workflow JSON (pre-deploy check)
python3 autoflow_core/engine/workflow_linter.py path/to/workflow.json

# 2. Run full deploy benchmark (lint + validate + deploy)
python3 autoflow_core/scripts/deploy_benchmark_v9.py path/to/workflow.json

# 3. Check execution logs for the deployed workflow
# Via n8n API:
curl -s -X GET "https://n8n.linkright.in/api/v1/executions?workflowId=<ID>" \
  -H "Authorization: Bearer <TOKEN>"
```

## What Deploy Benchmark v9 Does

1. **Lint**: Runs `workflow_linter.py` on the JSON (node type check, required params, DAG validity)
2. **Validate**: Runs `workflow_validator.py` post-deployment (execution success check)
3. **Deploy**: Uploads workflow to n8n via REST API (create or update)
4. **Report**: Outputs pass/fail with error details at each step

## Failure Modes

| Issue | Likely Cause | Fix |
|---|---|---|
| Lint fails: "Unknown node type" | Node not in library | Crawl the missing node first |
| Lint fails: "Missing required parameter" | JSON incomplete | Add parameter per node library spec |
| Validate fails: "Execution error" | Workflow runs but fails | Check n8n execution logs for details |
| Deploy fails: "401 Unauthorized" | n8n API token expired | Regenerate token in n8n Settings → API |

## Rollback

If deployed workflow is broken:
```bash
# Deactivate the workflow
curl -s -X POST "https://n8n.linkright.in/api/v1/workflows/<ID>/deactivate" \
  -H "Authorization: Bearer <TOKEN>"

# Restore previous version from deployed_workflows/
python3 autoflow_core/scripts/deploy_benchmark_v9.py clients/Miraya_Media_House/deployed_workflows/<PREVIOUS_VERSION>.json
```

---

_SOP version: v1.0 | Last updated: 2026-05-19_
