# Unit Test — TUC-2.1a — Ingest Creator from LinkedIn Outreach — v1

---

**TUC ID:** `TUC-2.1a`
**TUC Name:** `Ingest Creator from LinkedIn Outreach`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_creator_001",
  "payload": {
    "creator_name": "Alice Johnson",
    "creator_handle": "@alicecreates",
    "platform": "Instagram",
    "niche": "Beauty & Lifestyle",
    "followers": 45000,
    "linkedin_url": "https://linkedin.com/in/alicejohnson",
    "email": "alice@example.com",
    "submitted_by": "abhijeet@mirayamediahouse.com",
    "notes": "Good engagement rate, posted about similar brands"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook Trigger | Receives POST on `/creator-submit` | Success |
| 2 | Google Sheets Append | Appends row to Creator Roster sheet | Success |
| 3 | MongoDB Enrichment | Upserts into `creator_roster` with enrichment_status: "pending" | Success |

## Success Assertions

- [ ] All 10 fields appended to Google Sheets Creator Roster
- [ ] MongoDB upsert matches by creator_handle
- [ ] `enrichment_status` set to "pending"
- [ ] `submitted_at` timestamp recorded

## Failure Assertions

- [ ] When Google Sheets API returns 429 → retries with backoff
- [ ] When MongoDB upsert fails → logs error, still has Sheets record
- [ ] When required fields missing (creator_name, handle, platform) → rejects with 400

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Duplicate handle | Same @alicecreates submitted again | Upsert updates existing record |
| Creator with no email | `email: null` | Insert with empty email, continue |
| Very high follower count | `followers: 5000000` | Insert normally (no validation cap) |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.1a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-2.1a --client MIR
```
