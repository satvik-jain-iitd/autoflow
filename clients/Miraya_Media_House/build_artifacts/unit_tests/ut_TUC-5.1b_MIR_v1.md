# Unit Test — TUC-5.1b — Schedule Repurposed UGC to Social — v1

---

**TUC ID:** `TUC-5.1b`
**TUC Name:** `Schedule Repurposed UGC to Social`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (MongoDB)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "content_metadata",
  "fullDocument": {
    "_id": "507f1f77bcf86cd799439055",
    "campaignId": "CAM-001",
    "creatorId": "CR-042",
    "originalMediaUrl": "https://storage.googleapis.com/mir-bucket/raw/video.mp4",
    "transcription": "Full transcript text in original language...",
    "englishTranslation": "English translation...",
    "keywordTags": ["skincare", "review", "glowcosmetics", "beauty"],
    "hookSuggestions": ["This changed my skin in 2 weeks"],
    "optimalClips": [{"start": 5, "end": 20, "reason": "Best hook moment"}],
    "processingStatus": "completed",
    "processedAt": "2026-05-19T15:10:00Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | MongoDB Trigger | Detects insert in `content_metadata` where processingStatus = "completed" | Success |
| 2 | Postiz API | Schedules content on Instagram, YouTube Shorts, Facebook | Success |

## Success Assertions

- [ ] Postiz API receives POST with mediaUrls, caption, scheduledAt, platforms, campaignId, creatorId
- [ ] Platforms include: instagram, youtube_shorts, facebook
- [ ] Caption includes best hook + keyword hashtags
- [ ] API returns 201 with schedule ID

## Failure Assertions

- [ ] When Postiz API returns 429 → retries with backoff, queues for next cycle
- [ ] When Postiz is unreachable → queues schedule request, retries 3x
- [ ] When processingStatus is NOT "completed" → skips (idempotent)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Rate-limited Postiz API | Inject 429 from Postiz schedule endpoint | Queue with backoff, retry on next poll cycle |
| No optimal clips found | `optimalClips: []` | Schedule original full video instead |
| Media URL expired | `originalMediaUrl` returns 410 | Log error, notify ops via Slack |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-5.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-5.1b --client MIR
```
