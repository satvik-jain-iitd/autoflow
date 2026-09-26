# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-2.1b`
**TUC Name:** `Sync Roster Stats from Social Platforms`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 2 — Streamline Creator Matching (Conversion)`
**PBUC Traced To:** `PBUC 2.1 — Creator Roster Database Management`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Schedule |
| Trigger Node | n8n Schedule Trigger |
| Trigger Configuration | Cron: `0 6 * * 1` (weekly, Monday at 06:00 UTC) |
| Sample Payload (JSON) | `{"triggerTimestamp": "{{$now}}", "weekStart": "{{date:YYYY-MM-DD}}", "weekEnd": "{{date:YYYY-MM-DD}}"}` |

## 2. Node Sequence

```
Step 1: Schedule — Blue (Ingestion)
  Type: n8n Schedule Trigger
  Parameters:
    - cronExpression: 0 6 * * 1
    - timezone: UTC
  Credentials: N/A
  Colour zone: Blue

Step 2a: HTTP Request (Instagram API) — Blue (Ingestion)
  Type: n8n HTTP Request Node
  Parameters:
    - method: GET
    - url: https://graph.facebook.com/v{{api_version}}/{{ig_business_id}}/insights
    - queryParams: metric=reach,impressions,follower_count,profile_views; period=week
    - authentication: oauth2
  Credentials: {{instagram_graph_credential_id}}
  Colour zone: Blue

Step 2b: HTTP Request (TikTok API) — Blue (Ingestion)
  Type: n8n HTTP Request Node
  Parameters:
    - method: GET
    - url: https://open-api.tiktok.com/v2/user/info/
    - queryParams: fields=followers_count,following_count,likes_count,video_count
    - authentication: bearer
  Credentials: {{tiktok_credential_id}}
  Colour zone: Blue

Step 2c: HTTP Request (YouTube API) — Blue (Ingestion)
  Type: n8n HTTP Request Node
  Parameters:
    - method: GET
    - url: https://www.googleapis.com/youtube/v3/channels
    - queryParams: part=statistics; id={{channel_id}}
    - authentication: oauth2
  Credentials: {{youtube_data_credential_id}}
  Colour zone: Blue

Step 3: MongoDB Update — Green (Output)
  Type: n8n MongoDB Node
  Parameters:
    - operation: bulkWrite
    - collection: creator_roster
    - operations: updateOne (upsert by handle)
    - update: { $set: { stats: { instagram: {...}, tiktok: {...}, youtube: {...} }, stats_refreshed_at: "{{$now}}" } }
  Credentials: MongoDB-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Schedule | Blue | Ingestion |
| 2a | Instagram API | Blue | Ingestion |
| 2b | TikTok API | Blue | Ingestion |
| 2c | YouTube API | Blue | Ingestion |
| 3 | MongoDB Update | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| triggerTimestamp | string | Yes | "2026-05-19T06:00:00Z" | Schedule timestamp |
| weekStart | string | Yes | "2026-05-12" | Monday of current week |
| weekEnd | string | Yes | "2026-05-18" | Sunday of current week |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Instagram API | ig_stats | object | follower_count, reach, impressions |
| TikTok API | tiktok_stats | object | followers_count, likes_count, video_count |
| YouTube API | yt_stats | object | subscriber_count, view_count, video_count |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| creator_handle | string | Yes | Unique creator handle |
| stats.instagram | object | No | Null if creator not on Instagram |
| stats.instagram.followers | number | No | Current follower count |
| stats.instagram.reach | number | No | Weekly reach |
| stats.tiktok | object | No | Null if not on TikTok |
| stats.tiktok.followers | number | No | Current follower count |
| stats.youtube | object | No | Null if not on YouTube |
| stats.youtube.subscribers | number | No | Current subscriber count |
| stats_refreshed_at | string | Yes | ISO8601 update timestamp |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Instagram API rate limit | Retry 3x exp backoff, skip remaining creators | Instagram API |
| TikTok API auth failure | Log error, continue with Instagram/YouTube | TikTok API |
| YouTube API quota exceeded | Skip YouTube, log warning, continue | YouTube API |
| Creator not found on platform | Log warning, store null for that platform | Each API |
| API returns stale data (>24h old) | Accept with warning flag | Each API |
| MongoDB bulkWrite partial failure | Log failed handles, retry 1x | MongoDB |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Stats refreshed for all roster creators weekly
- [ ] Each platform's API called with valid credentials
- [ ] MongoDB documents updated with platform-specific stats
- [ ] Missing platform (creator not on TikTok) stored as null
- [ ] API failures on one platform don't block others
- [ ] `stats_refreshed_at` timestamp updated on every document
- [ ] Execution completes within 10 min (covers all roster creators)

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.1b/`
Format: JSON array of 5 test cases covering:
- Happy path (creator on all 3 platforms)
- Creator on Instagram only (TikTok/YouTube null)
- API rate limit on one platform
- Empty roster (no creators to sync)
- Stale API data scenario

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{instagram_graph_credential_id}} | Credential | Facebook Graph API (Instagram Business) |
| {{tiktok_credential_id}} | Credential | TikTok API access token |
| {{youtube_data_credential_id}} | Credential | YouTube Data API OAuth2 |
| MongoDB-MIR | Credential | MongoDB read/write access at `mongodb://localhost:27017/miraya` |
| TUC-2.1a | Workflow | Must be deployed — populates creator roster |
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
