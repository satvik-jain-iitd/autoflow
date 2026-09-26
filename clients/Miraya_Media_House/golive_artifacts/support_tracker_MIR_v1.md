# Post-Go-Live Support Tracker — Miraya Media House (MIR) — v1.0

> Bug-report format + triage workflow for Miraya Media House automations.
> Companion doc for the 18-column Google Sheet tracker. Form auto-creates bd issues.

---

## Tab 1: Bug Intake

| Column | Description | Example (MIR) |
|---|---|---|
| Bug ID | Auto-increment | `MIR-BUG-001` |
| Reported On | Date | `2026-06-15` |
| Reporter | Who reported it | `Client: Sanika` / `Internal: Satvik` / `Abhijeet` |
| Workflow ID | n8n workflow ID | `12345` (MIR-REV-LEADGEN-RSS) |
| TUC ID | Related TUC | `TUC-1.1a` (Lead Ingest) |
| Symptom | What went wrong | "RSS feed returning 0 items — TechCrunch URL changed" |
| Repro Steps | Step-by-step | 1. Check TUC-1.1a last execution 2. RSS node returned empty array 3. HTTP 404 on feed URL |
| Severity | P0/P1/P2/P3 | `P2` |
| Status | New/Triaged/In-progress/Fixed/Won't-fix/Verified | `New` |
| Assignee | Who's working on it | `Satvik` |
| Fix Description | What was changed | "Updated TechCrunch RSS URL in RSS Read node" |
| Closed On | Date closed | `2026-06-16` |
| Root Cause Category | Category | `Credential` / `Config` / `Bug` / `Data issue` / `External` / `API limit` |
| Prevention Added | What prevents recurrence | "Added health check on RSS feed response" |

### Severity Definitions (MIR-Specific)

- **P0 — Critical**: Payout failure, campaign deployment blocked, data loss. Fix within **4 hours**.
- **P1 — High**: Major TUC broken (lead gen pipeline, creator matching), no workaround. Fix within **8 hours**.
- **P2 — Medium**: TUC partially broken, workaround exists (e.g., manual creator outreach via LinkedIn snippet). Fix within **48 hours**.
- **P3 — Low**: Cosmetic dashboard issue, reporting discrepancy < 5%. Fix within **next sprint**.

### Influencer-Specific Bug Categories (MIR)

| Category | Examples |
|---|---|
| RSS Feed Down | TechCrunch, Techmeme, YourStory, Inc42 feeds offline |
| Lead Scoring Error | Wrong scores, misclassification India vs US geo |
| Draft Generation | Sanika's brand voice not followed, wrong tone |
| Telegram Bot Down | @Aurora_MIR_bot not responding, token expired |
| Postiz Schedule Failure | Docker container down, API quota exceeded |
| Credential Expired | Google OAuth (6mo), OpenAI key (3mo) |
| LinkedIn Data | DevTools snippet not capturing, manual paste failed |
| MongoDB Issues | Disk full on Oracle VM, connection refused |

## Tab 2: SLA Matrix (MIR-Specific)

| Severity | Response Time | Update Frequency | Escalation |
|---|---|---|---|
| P0 | < 4 hours (payout), < 1 hour (data loss) | Every 2 hours | Satvik (consultant) → CS Manager |
| P1 | < 8 hours | Daily | Satvik |
| P2 | < 48 hours | Weekly | Auto-assigned |
| P3 | Next sprint | Per sprint | Backlog |

Reporter options: Satvik (founder/consultant), Sanika (brand voice/approver), Abhijeet (intern/creator outreach)

## Tab 3: Triage Protocol

1. **Triage** (support receives bug): Set Status = `Triaged`, Assignee = appropriate person (default: Satvik)
2. **Diagnose** (assignee investigates): Root Cause Category filled, check if credential expiry or external API issue
3. **Fix**: Status = `In-progress`, Fix Description drafted
4. **Verify**: Status = `Fixed`, reporter confirms with test execution (Sanika for drafts, Abhijeet for creator data)
5. **Close**: Status = `Verified`, Closed On = today

### Auto-Creation of bd Issues

When a bug is entered with Severity P0 or P1:
- Aurora bot (`@Aurora_MIR_bot`) auto-creates a bd issue
- Links bug ID to bd issue
- Sends Telegram alert to MIR ops group
- For P0 bugs: also alerts Satvik via direct Telegram message

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
