# Implementation Guidelines — v1.0

> Engineering bar beyond `autoflow_plan.md §5`. Linter consumes these rules. Generator enforces them.

## Naming (Refresher)

| Element | Pattern | Example |
|---|---|---|
| Workflow | `[ClientCode]-[PBO]–[PBUC]–[ShortDesc]` | `MIR-REV-LEADGEN-LinkedInScrape` |
| Node | `Category_Action – Detail` | `Trigger_FacebookLeadAd`, `Filter_IsVIP` |
| Credential | `[Service]-[Purpose]-[ClientCode]` | `GoogleSheets-ACMECRM-ACME` |
| Tag | PBO, PBUC, status (`draft`, `active`, `deprecated`), client code | |

## Credential Pattern

- Production credentials: stored in n8n's native credential store. Referenced by ID only.
- Sandbox/testing credentials: suffix with `-SANDBOX` in credential name.
- Secrets vault: `~/Desktop/Secrets/autoflow/.env` — NEVER commit, NEVER in n8n JSON.
- Key rotation: credentials with expiry dates logged in MongoDB `creds.<client>` collection.

## Error Workflow Attachment

Every active workflow MUST have an error workflow attached:
- Error workflow sends structured alert to Slack/MongoDB/Telegram
- `error_workflow_pattern_v1.json` is the drop-in template
- Linter auto-checks: `workflow_linter.py --check-error-handler`

## Env-Var Convention

| Scope | Mechanism | Example |
|---|---|---|
| Per-workflow | n8n workflow-level variables (Settings → Variables) | `$ROBUSTNESS_LEVEL`, `$DLQ_COLLECTION` |
| Per-n8n instance | n8n environment variables | `N8N_ENCRYPTION_KEY`, `DB_POSTGRESDB_DATABASE` |
| Per-credential | n8n credential store | Credential ID injected in node JSON |

## Idempotency Requirement

- Every workflow that writes data MUST be idempotent
- Use one of: upsert pattern, dedup key (hash trigger payload fields), or `IF(exists)→skip`
- Document the idempotency strategy in the WDD

## Retry / Backoff Defaults

| Node Type | Retries | Backoff | Jitter |
|---|---|---|---|
| HTTP Request | 3 | Exponential (1s, 4s, 16s) | ±500ms |
| Email (SMTP) | 2 | Fixed (5s) | No |
| Database write | 1 | Immediate | No |
| AI/LLM call | 3 | Exponential (2s, 8s, 32s) | ±1s |

## Observability Hooks

Every workflow must log to MongoDB collection `obs.<client>.<tuc>`:
- On start: `{ event: "triggered", tuc: "TUC-1.1a", ts: "...", triggerPayload: {...} }`
- On success: `{ event: "completed", tuc: "TUC-1.1a", ts: "...", duration_ms: N }`
- On error: `{ event: "failed", tuc: "TUC-1.1a", ts: "...", error: "...", node: "..." }`

## Pre-Commit Hooks (for engine code changes)

1. `workflow_linter.py` — passes on all active workflows
2. `deploy_benchmark_v9.py --quick` — passes
3. `gitnexus_detect_changes()` — no unexpected side effects
4. No secrets in diff (`.env`, `llm_key_pool.json`, cred IDs)

---

_Last validated against engine v9 — 2026-05-19_
