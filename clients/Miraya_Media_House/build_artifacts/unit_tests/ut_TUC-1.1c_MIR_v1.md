# Unit Test — TUC-1.1c — Execute AI Lead Scoring — v1

---

**TUC ID:** `TUC-1.1c`
**TUC Name:** `Execute AI Lead Scoring`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (MongoDB)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "rss_lead_data",
  "fullDocument": {
    "_id": "507f1f77bcf86cd799439011",
    "title": "Brand X raises $10M Series A for influencer marketing platform",
    "link": "https://techcrunch.com/2026/05/brand-x",
    "feedSource": "TechCrunch",
    "summary": "Brand X is building an AI-powered creator marketplace and just closed $10M...",
    "publishedDate": "2026-05-18T12:00:00Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | MongoDB Trigger | Detects insert in `rss_lead_data` | Success |
| 2 | AI Agent | Returns `{score, reasoning, category}` JSON | Success |
| 3 | Postgres Insert | Inserts into `scored_leads` table | Success |

## Success Assertions

- [ ] AI score is integer 0-100
- [ ] `reasoning` is non-empty string explaining score
- [ ] `category` is one of: `hot`, `warm`, `cold`
- [ ] Postgres insert includes `lead_id`, `score`, `reasoning`, `category`, `raw_document_ref`, `scored_at`
- [ ] Score >= 70 triggers downstream alert (tested in TUC-1.1c integration)

## Failure Assertions

- [ ] When OpenAI API returns 429 → retries 3x exponential backoff, then skips + logs
- [ ] When OpenAI returns malformed JSON → workflow logs error + continues
- [ ] When Postgres insert fails → workflow logs + retries 1x
- [ ] When `title` or `link` field is missing → workflow skips item gracefully

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Rate-limited LLM API | Inject 429 from OpenAI | Retry 3x exponential backoff, then skip + log |
| Empty title | `{"title": "", "summary": ""}` | Score as 0, category "cold" |
| Non-English content | Hindi/Japanese article title | Still score, include language in reasoning |
| Extremely long summary | 10,000+ chars | Truncate to model context window, process normally |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.1c/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.1c --client MIR
```
