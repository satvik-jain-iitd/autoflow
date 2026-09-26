# Unit Test — TUC-1.2b — Generate Personalized Draft — v1

---

**TUC ID:** `TUC-1.2b`
**TUC Name:** `Generate Personalized Draft`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (MongoDB)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "lead_context",
  "fullDocument": {
    "_id": "507f1f77bcf86cd799439022",
    "lead_id": "507f1f77bcf86cd799439011",
    "company_name": "Brand X",
    "contact_name": "Jane Doe",
    "contact_title": "Head of Marketing",
    "about_text": "Brand X is an AI-powered creator marketplace connecting brands with micro-influencers...",
    "recent_posts": ["Excited to announce our Series A!", "We're hiring for 10 new roles"],
    "pain_points": ["Manual influencer discovery", "ROI tracking is fragmented"]
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | MongoDB Trigger | Detects insert in `lead_context` | Success |
| 2 | AI Agent | Returns JSON with subject, body, personalization_notes | Success |
| 3 | MongoDB Insert Draft | Inserts into `outreach_drafts` | Success |
| 4 | Postgres Update | Updates `scored_leads` with `outreach_status = 'draft_ready'` | Success |

## Success Assertions

- [ ] AI response has valid JSON with `subject`, `body`, `personalization_notes`
- [ ] Draft subject references company name
- [ ] Draft body uses Sanika's brand voice (witty, casual, confident, "we" not "I")
- [ ] Body includes personalization from about_text or recent_posts
- [ ] `outreach_drafts` document has `status: "pending_review"`
- [ ] Postgres `scored_leads` updated with `draft_ref`

## Failure Assertions

- [ ] When OpenAI returns 429 → retries 3x with exponential backoff
- [ ] When AI returns invalid JSON → workflow logs error, retries 1x
- [ ] When contact_name is missing → generates generic draft with [Name] placeholder
- [ ] Never auto-sends — output goes to review queue (CLAUDE.md rule #3)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Rate-limited LLM API | Inject 429 from OpenAI | Retry 3x exponential backoff, then skip + log |
| Empty about_text | No LinkedIn profile data | Generate draft based on company name + industry only |
| Contact with no name | `contact_name: null` | Use company greeting "Hi Brand X team!" |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.2b --client MIR
```
