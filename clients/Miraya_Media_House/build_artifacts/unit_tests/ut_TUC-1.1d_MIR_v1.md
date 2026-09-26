# Unit Test — TUC-1.1d — Deduplicate & Sync to Tracker — v1

---

**TUC ID:** `TUC-1.1d`
**TUC Name:** `Deduplicate & Sync to Tracker`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (Postgres)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "table": "scored_leads",
  "fullDocument": {
    "id": 42,
    "lead_id": "507f1f77bcf86cd799439011",
    "company_name": "Brand X",
    "score": 85,
    "category": "hot",
    "link": "https://techcrunch.com/2026/05/brand-x",
    "scored_at": "2026-05-19T08:05:00Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Postgres Trigger | Detects insert in `scored_leads` | Success |
| 2 | Filter | Checks `lead_id` NOT in skip list | Success / Skip |
| 3 | Google Sheets Append | Appends row to Leads Tracker sheet | Success |

## Success Assertions

- [ ] New lead_id appends row to Leads Tracker
- [ ] Duplicate lead_id (already in skip list) skips with log
- [ ] Google Sheets append returns updated range
- [ ] All 6 columns populated: `lead_id, company_name, score, category, link, scored_at`

## Failure Assertions

- [ ] When Google Sheets is unreachable → workflow logs + stores to local queue
- [ ] When skip list query fails → workflow proceeds (safe default: treat as new)
- [ ] When lead_id already exists in tracker sheet → log "already synced"

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Duplicate lead detection | Same `link` ingested twice within 24h | Skip duplicate, log "already ingested" |
| Google Sheets rate limit | 429 from Sheets API | Queue and retry on next poll cycle |
| Lead with no company_name | `company_name: null` | Log warning, use URL domain as fallback |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.1d/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.1d --client MIR
```
