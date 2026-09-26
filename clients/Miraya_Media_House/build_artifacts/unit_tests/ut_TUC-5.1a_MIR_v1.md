# Unit Test — TUC-5.1a — Generate Auto-Captions & Transcriptions — v1

---

**TUC ID:** `TUC-5.1a`
**TUC Name:** `Generate Auto-Captions & Transcriptions`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_content_001",
  "payload": {
    "campaignId": "CAM-001",
    "creatorId": "CR-042",
    "mediaUrl": "https://storage.googleapis.com/mir-bucket/raw/video.mp4",
    "contentTheme": "Product review",
    "language": "hi",
    "submittedBy": "creator@example.com"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook | Receives POST on `/content-process` | Success |
| 2 | AI Agent | Returns JSON: full_transcript, englishTranslation, keywordTags, hookSuggestions, optimalClips, contentMetadata | Success |
| 3 | MongoDB Insert | Inserts metadata into `content_metadata` with processingStatus: "completed" | Success |

## Success Assertions

- [ ] AI returns all 6 sections in valid JSON
- [ ] full_transcript is non-empty string (original language)
- [ ] keywordTags contains <= 10 tags
- [ ] optimalClips has start/end timestamps + reason for each
- [ ] MongoDB document has processingStatus: "completed"

## Failure Assertions

- [ ] When media URL is inaccessible → returns error, suggests URL check
- [ ] When AI returns 429 → retries 3x exponential backoff
- [ ] When file is not video/audio → logs warning, processes what it can

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| HeyGen translation callback missing | Timeout on callback_url | Re-ping after 30min, then mark as failed |
| Very long video (> 1 hour) | 90 min video | Process in 15-min segments, merge results |
| Audio-only file (no video) | .mp3 file only | Generate transcript + tags, skip clip suggestions |
| Non-English content | Hindi video | Transcribe in Hindi, provide English translation |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-5.1a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-5.1a --client MIR
```
