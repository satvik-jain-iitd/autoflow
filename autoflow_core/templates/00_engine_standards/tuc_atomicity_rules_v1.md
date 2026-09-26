# TUC Atomicity Rules — v1.0

> Defines the correct size and structure for a Technical Use Case.
> Generator validates new TUCs against these rules. Linter checks node count.

## What is an Atomic TUC?

A single, independently deployable automation sequence that meets ALL criteria:

1. **Single trigger** — One event starts the flow (webhook, schedule, sheet change, etc.)
2. **Single primary outcome** — One business result (send email, create CRM record, post message, etc.)
3. **≤ 8 nodes** — Main path only (error branches, sub-workflow calls don't count)
4. **No more than 2 external service interactions** — Keeps credential management simple
5. **Testable in isolation** — Synthetic trigger payload produces deterministic output

## Naming Convention

```
TUC-<PBUC><letter>
```

Examples:
- `TUC-1.1a` — First TUC under PBUC 1.1
- `TUC-2.3b` — Second TUC under PBUC 2.3

## Schema Documentation Requirement

Every TUC MUST document:
- Trigger payload schema (field names, types, sample values)
- Intermediate data shapes (what each node transforms)
- Final output schema (what the workflow produces)
- All credential types needed

Location: In the TUC's WDD (Workflow Design Document).

## When to Split a TUC

Split when a single TUC would:

| Condition | Example |
|---|---|
| Two independent triggers | Webhook + Schedule in same flow |
| > 8 main-path nodes | Split at a natural boundary (e.g., after enrichment, before send) |
| Two unrelated outcomes | "Send email AND update CRM" — these should be two TUCs |
| Different credential domains | Google Sheets + Slack + AWS — split at the boundaries |
| Different robustness levels | One path needs retry+DLQ, another doesn't |

## Examples

### Good (Atomic)
```
TUC-1.1a: Webhook → Enrich → IF(isVIP) → SendEmail → SlackNotify
Nodes: 5 ✓, Single trigger ✓, Single outcome ✓
```

### Bad (Too Large)
```
TUC-1.1a: Schedule → Scrape → Clean → Enrich → Classify → IF(VIP) → Email → Slack → CRM → Sheets
Nodes: 10 ✗, Multiple outcomes ✗
Fix: Split at "Classify" — TUC-1.1a (scrape→classify), TUC-1.1b (classify→notify)
```

### Good (Sub-workflow)
```
TUC-2.1a: Webhook → Execute Workflow(EmailWithRetry) → Log
Nodes: 3 (sub-workflow has 5 internal nodes, doesn't count) ✓
```

## DAG Depth Limits

- Main path: ≤ 8 nodes
- Branch depth (after IF/Switch): ≤ 3 nodes per branch
- Sub-workflow nesting: ≤ 2 levels deep
- Error branches: unlimited (they should be simple notifications)

## Robustness Levels

| Level | Retry | DLQ | Error Workflow | Monitoring | Use Case |
|---|---|---|---|---|---|
| L1 (Basic) | — | — | — | Execution log only | Internal utilities, dev/test |
| L2 (Standard) | HTTP: 3 retries, exp backoff | MongoDB `dlq.<client>.<tuc>` | Attached | n8n execution view | Client-facing, low business impact |
| L3 (Mission-critical) | All external nodes: 5 retries | DLQ + alert | Attached + on-call notify | Eval collector + Aurora alert | Revenue-critical, payment, customer data |

---

_Last validated against engine v9 — 2026-05-19_
