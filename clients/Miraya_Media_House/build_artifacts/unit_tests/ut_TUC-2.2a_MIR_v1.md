# Unit Test — TUC-2.2a — Generate Creator Embeddings — v1

---

**TUC ID:** `TUC-2.2a`
**TUC Name:** `Generate Creator Embeddings`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (Postgres)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "table": "creator_roster",
  "fullDocument": {
    "id": 101,
    "creator_name": "Alice Johnson",
    "handle": "@alicecreates",
    "niche": "Beauty & Lifestyle",
    "platform": "Instagram",
    "followers": 45000,
    "bio": "Beauty influencer sharing makeup tutorials and skincare reviews. Love clean beauty brands!",
    "categories": ["makeup", "skincare"]
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Postgres Trigger | Detects insert in `creator_roster` | Success |
| 2 | Embeddings API | Returns 1536-dimension embedding vector from OpenAI | Success |
| 3 | MongoDB Insert | Upserts into `creator_embeddings` with embedding + metadata | Success |

## Success Assertions

- [ ] Embedding API returns array of 1536 floats
- [ ] MongoDB document has all fields: creator_id, creator_name, handle, niche, platform, embedding
- [ ] Upsert merges with existing record if creator already embedded
- [ ] `created_at` timestamp recorded

## Failure Assertions

- [ ] When OpenAI returns 429 → retries 3x exponential backoff
- [ ] When creator has no bio → generates embedding from name + handle + niche only
- [ ] When MongoDB upsert fails → logs error, retries 1x

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Empty bio field | `bio: null` | Embed using name + handle + niche only |
| Very long bio | 5000+ chars | Truncate to model token limit before embedding |
| Duplicate creator_id | Same creator re-inserted | Upsert replaces old embedding |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.2a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-2.2a --client MIR
```
