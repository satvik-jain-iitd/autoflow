# Unit Test — TUC-2.2b — Execute Semantic Brand Search — v1

---

**TUC ID:** `TUC-2.2b`
**TUC Name:** `Execute Semantic Brand Search`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_search_001",
  "payload": {
    "brand_name": "Glow Cosmetics",
    "brand_brief": "We are a clean beauty brand launching a new skincare line for Gen Z women aged 18-25. Need micro-influencers for Instagram and TikTok who create authentic, relatable content around skincare routines and natural ingredients.",
    "target_audience": "Gen Z women 18-25",
    "platform": "Instagram",
    "budget_range": {"min": 5000, "max": 15000},
    "exclude_creator_ids": [1, 2, 3]
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook Trigger | Receives POST on `/brand-search` | Success |
| 2 | Vector Store | Returns 5 closest creator matches via MongoDB Atlas Vector Search | Success |
| 3 | Output | Responds to webhook with matches + search_metadata | Success |

## Success Assertions

- [ ] Brand brief is embedded and vector search returns top-5 matches
- [ ] Each match has creator_name, handle, niche, platform, followers, similarity_score
- [ ] Platform filter correctly scopes results to Instagram only
- [ ] Excluded creator IDs are not in results
- [ ] Response includes search_metadata (brand_name, match_count, latency_ms)

## Failure Assertions

- [ ] When embedding compute fails → returns error with retry suggestion
- [ ] When vector index is not ready → logs error, returns empty matches
- [ ] When platform filter excludes all results → returns empty matches with explanation

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| No matching creators | Completely unrelated brand brief | Return empty matches array, log "no sufficient matches" |
| Budget range with only min | `{min: 1000, max: null}` | Match by budget >= 1000 (no upper cap) |
| Exclude all creators | `exclude_creator_ids` covers all in DB | Return empty matches |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.2b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-2.2b --client MIR
```
