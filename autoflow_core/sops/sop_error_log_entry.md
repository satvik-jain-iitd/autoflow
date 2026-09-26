# SOP: ERROR_LOG Entry

> When-to-use, pre-reqs, step-by-step with exact CLI, failure modes, rollback.
> Every error (400, timeout, UI mismatch) → stop, log root cause + fix in session notes BEFORE proceeding.

---

## When to Use

- Any unhandled error during development or deployment
- External API returns 4xx/5xx
- n8n execution fails with unexpected error
- UI mismatch (agent-browser can't find expected element)
- Credential expiry detected during workflow run

This is a MANDATORY step per CLAUDE.md hard rule #8.

## Pre-Requisites

- Error has occurred (don't ignore or retry blindly)
- Error details visible (status code, error message, stack trace)

## Step-by-Step

```bash
# 1. STOP. Do NOT retry or proceed.

# 2. Capture the error details
# - Copy the error message
# - Note the affected workflow/node
# - Capture timestamp

# 3. Log the error in session notes with this format:

# ERROR_LOG ENTRY
# Timestamp: 2026-05-19T14:30:00+05:30
# Workflow: MIR-REV-LEADGEN-LinkedInScrape
# Node: HTTP_EnrichLead
# Error: 429 Too Many Requests
# Root cause: API rate limit exceeded (100 req/min)
# Fix applied: Added Wait node with 1s delay + retry policy
# Status: RESOLVED

# 4. If error is persistent, create a bd issue:
# bd create "Bug: {{Error description}}" --description "Full details from ERROR_LOG" -t bug -p 1

# 5. Only proceed after logging AND fixing the root cause.
```

## Log Template

```
## ERROR_LOG
**Timestamp:** {{ISO datetime}}
**Context:** {{What was happening when error occurred}}
**Error:** {{Error message + stack trace}}
**Workflow/Node:** {{Affected workflow and node}}
**Root cause:** {{Why did it happen?}}
**Fix:** {{What was done to fix it?}}
**Prevention:** {{How to prevent recurrence}}
**Status:** {{RESOLVED / DEFERRED / BLOCKING}}
```

## Common Error Patterns

| Error | Likely Root Cause | Standard Fix |
|---|---|---|
| HTTP 400 | Malformed request body | Validate JSON payload against API spec |
| HTTP 401/403 | Credential expired | Rotate credential in n8n store |
| HTTP 429 | Rate limit exceeded | Add Wait node + retry with exponential backoff |
| HTTP 500 | External service down | Add retry + DLQ pattern |
| Timeout | External service slow | Increase timeout or add async pattern |
| n8n "Cannot read properties" | Expression evaluates to undefined | Add null check in expression: `{{ $json.field ?? "default" }}` |

## Failure Modes

| Issue | Cause | Fix |
|---|---|---|
| Error repeats after fix | Root cause not properly identified | Re-investigate: check error is the same or different |
| Error does not reproduce | Timing-dependent (e.g., rate limit) | Add synthetic stress test to validate fix |
| Fix introduces new error | Fix was incomplete | Roll back fix, re-investigate root cause |

## Rollback

If a fix introduces new errors:
1. Identify which change caused the regression
2. Revert that specific change
3. Re-test original error to confirm it still fails (or whether original fix worked)
4. Log both entries in ERROR_LOG

---

_SOP version: v1.0 | Last updated: 2026-05-19_
