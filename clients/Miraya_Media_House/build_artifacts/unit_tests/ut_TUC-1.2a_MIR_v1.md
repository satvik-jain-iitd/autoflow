# Unit Test — TUC-1.2a — Scrape Deep Lead Context — v1

---

**TUC ID:** `TUC-1.2a`
**TUC Name:** `Scrape Deep Lead Context`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_abc123",
  "payload": {
    "lead_id": "507f1f77bcf86cd799439011",
    "company_name": "Brand X",
    "linkedin_url": "https://linkedin.com/company/brand-x",
    "score": 85,
    "contact_name": "Jane Doe",
    "contact_title": "Head of Marketing"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook Trigger | Receives POST on `/webhook/lead-hot` | Success |
| 2 | IF (Hot Lead Check) | Routes to scrape branch when score >= 70 | Success |
| 3 | Agent Browser | Returns scraped LinkedIn profile + posts data | Success |
| 4 | MongoDB Insert | Inserts into `lead_context` with full scraped data | Success |

## Success Assertions

- [ ] IF node correctly routes score >= 70 to scrape branch
- [ ] IF node correctly stops on score < 70 with log
- [ ] Scraped data includes `about_text`, `recent_posts`, `pain_points`
- [ ] MongoDB insert has fields: `lead_id`, `scraped_data`, `scraped_at`
- [ ] Contact info (name, title) preserved through pipeline

## Failure Assertions

- [ ] When LinkedIn URL is invalid → logs error, creates partial context entry
- [ ] When LinkedIn returns 429 → retries with longer backoff
- [ ] When webhook payload missing `score` → defaults to 0, routes to skip branch
- [ ] When `linkedin_url` is absent → inserts basic context (no scrape)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Expired social token | Inject 401 from LinkedIn API | Stop, notify error workflow, log credential_id for rotation |
| Score just below threshold | `score: 69` | Skip scrape, log "Below hot threshold (70)" |
| LinkedIn profile has no posts | Profile exists but 0 posts | Insert profile data with empty posts array |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.2a --client MIR
```
