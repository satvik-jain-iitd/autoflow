# SOP: Linter Triage

> When-to-use, pre-reqs, step-by-step with exact CLI, failure modes, rollback.

---

## When to Use

- A workflow lint check fails during deploy benchmark
- Pre-commit hook reports lint errors
- Periodic audit of all active workflows
- After n8n version upgrade (node types may change)

## Pre-Requisites

- Workflow JSON file that failed lint
- Access to `autoflow_core/engine/workflow_linter.py`
- Node library in MongoDB (for node type validation)

## Step-by-Step

```bash
cd ~/Documents/Miraya

# 1. Run linter on the failing workflow
python3 autoflow_core/engine/workflow_linter.py path/to/failing_workflow.json

# 2. Read the error output
# Common error categories:
# - UNKNOWN_NODE_TYPE: Node not found in library
# - MISSING_PARAM: Required parameter not set
# - INVALID_PARAM_TYPE: Parameter value wrong type
# - DAG_CYCLE: Workflow has a cycle (not allowed)
# - CRED_MISSING: Credential reference invalid

# 3. For UNKNOWN_NODE_TYPE: check if node exists in n8n but not in library
python3 autoflow_core/crawler/find_missing_nodes.py | grep <node_type>

# 4. For MISSING_PARAM: check node library spec for required fields
# > use n8n_nodes
# > db.nodes.find({nodeType: "<node_type>"}).pretty()

# 5. Fix the JSON and re-run lint
python3 autoflow_core/engine/workflow_linter.py path/to/fixed_workflow.json
```

## Expected Patterns

- **Missing credential IDs**: common when copying workflows between instances
- **Wrong parameter case**: n8n is case-sensitive for parameter keys (`operation` not `Operation`)
- **Expression syntax**: `{{ }}` vs `={{ }}` — ensure correct prefix for expressions
- **Position coordinates**: new nodes get `[0, 0]` — linter warns but doesn't block

## Failure Modes

| Issue | Likely Cause | Fix |
|---|---|---|
| Linter crashes with ImportError | `autoflow_core/engine/` not in sys.path | Scripts auto-insert it; run from project root |
| False positive | Node library stale | Re-crawl node and reindex |
| Linter passes but workflow fails at runtime | Linter only checks static structure | Run `deploy_benchmark_v9.py` for full validation |

## Rollback

Linter is read-only — no rollback needed. It never modifies files.

---

_SOP version: v1.0 | Last updated: 2026-05-19_
