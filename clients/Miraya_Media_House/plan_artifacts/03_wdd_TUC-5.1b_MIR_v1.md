# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-5.1b`
**TUC Name:** `Schedule Repurposed UGC to Social`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 5 — Content Scaling & Hyper-Localization (Upsell)`
**PBUC Traced To:** `PBUC 5.1 — AI-Powered UGC Repurposing Pipeline`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (MongoDB Change Stream) |
| Trigger Node | n8n MongoDB Trigger Node (Change Stream) |
| Trigger Configuration | Watch collection: `content_metadata`; Filter: `{"fullDocument.processingStatus": "completed"}` |
| Sample Payload (JSON) | `{"operationType": "insert", "fullDocument": {"campaignId": "CAM-001", "creatorId": "CR-042", "transcription": "...", "keywordTags": ["skincare", "review"], "hookSuggestions": ["This changed my skin in 7 days"], "optimalClips": [{"start": 5, "end": 20, "reason": "best hook moment"}], "processingStatus": "completed", "processedAt": "2026-05-19T15:10:00Z"}}` |

## 2. Node Sequence

```
Step 1: MongoDB Trigger — Blue (Ingestion)
  Type: n8n MongoDB Trigger Node
  Parameters:
    - operation: watch
    - collection: content_metadata
    - filter: {"fullDocument.processingStatus": "completed"}
    - batchSize: 1
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 2: Postiz API — Green (Action)
  Type: n8n HTTP Request Node
  Parameters:
    - method: POST
    - url: https://api.postiz.com/v1/schedules
    - headers:
        - Authorization: Bearer {{postiz_api_token}}
        - Content-Type: application/json
    - body:
        - mediaUrls: ["{{video_clip_url}}" or "{{original_media_url}}"]
        - caption: "{{best_hook}}\n\n{{keyword_hashtags}}"
        - scheduledAt: {{optimal_posting_time}}
        - platforms: ["instagram", "youtube_shorts", "facebook"]
        - campaignId: {{campaign_id}}
        - creatorId: {{creator_id}}
    - retryOnFail: true
  Credentials: Postiz-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | MongoDB Trigger | Blue | Ingestion |
| 2 | Postiz API | Green | Action |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| operationType | string | Yes | `insert` | Change stream operation |
| fullDocument.campaignId | string | Yes | `CAM-001` | Campaign reference |
| fullDocument.creatorId | string | Yes | `CR-042` | Creator roster ID |
| fullDocument.transcription | string | Yes | `Full transcript text...` | Original language |
| fullDocument.englishTranslation | string | Yes | `English translation...` | For English posts |
| fullDocument.keywordTags | array[string] | Yes | `["skincare","review"]` | Max 10 tags |
| fullDocument.hookSuggestions | array[string] | Yes | `["This changed my skin"]` | Best hooks |
| fullDocument.optimalClips | array[object] | Yes | `[{"start":5,"end":20}]` | Clip timestamps |
| fullDocument.processingStatus | string | Yes | `completed` | Gate condition |
| fullDocument.processedAt | string (ISO8601) | Yes | `2026-05-19T15:10:00Z` | Completion time |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| MongoDB Trigger | campaignId | string | Passed to Postiz |
| MongoDB Trigger | bestHook | string | First hook suggestion (primary) |
| MongoDB Trigger | keywordHashtags | string | Tags formatted as #tag1 #tag2 |
| MongoDB Trigger | clipUrl | string | Repurposed clip URL (from prior processing) |
| MongoDB Trigger | optimalPostingTime | string (ISO8601) | Configurable per platform strategy |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| postizScheduleId | string | Yes | Postiz schedule reference |
| platformStatuses | object | Yes | Per-platform status (queued/scheduled/failed) |
| scheduledAt | string (ISO8601) | Yes | When post is scheduled |
| campaignId | string | Yes | Original campaign reference |
| status | string | Yes | "scheduled" or "failed" |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| MongoDB change stream connection lost | Auto-reconnect with resume token | MongoDB Trigger |
| Postiz API returns 401 (invalid token) | Stop workflow + alert admin via Slack #alerts-mir | Postiz API |
| Postiz API rate limit (429) | Retry 3x exp backoff; queue for next batch if persists | Postiz API |
| Missing media URL in content_metadata | Skip scheduling for that document; log warning | Postiz API |
| Duplicate trigger (same document processed twice) | Check if postizScheduleId already exists; skip if scheduled | MongoDB Trigger |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Repurposed content scheduled on Postiz (Docker on Oracle VM) within 2 minutes of MongoDB metadata insertion
- [ ] Caption includes best hook suggestion + keyword hashtags
- [ ] Content scheduled on target platforms (Instagram, YouTube Shorts, Facebook)
- [ ] Duplicate metadata inserts do not create duplicate schedules
- [ ] Postiz returns valid schedule ID confirming creation

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-5.1b/`
Format: JSON array of 4 test cases covering:
- Happy path (valid metadata with all fields)
- Missing media URL in metadata
- Duplicate MongoDB insert (same campaignId+creatorId)
- Postiz API 401 error

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| MongoDB-MIR | Credential | Read access to content_metadata collection (change stream) at `mongodb://localhost:27017/miraya` |
| Postiz-MIR | Credential | Postiz API token with schedule:write scope (Docker on Oracle VM) |
| {{postiz_api_token}} | Config | Bearer token for Postiz API |
| TUC-5.1a | Workflow | MUST be deployed first — generates the content_metadata |
| Sub-workflow ErrorLogger_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `Miraya Media House`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
