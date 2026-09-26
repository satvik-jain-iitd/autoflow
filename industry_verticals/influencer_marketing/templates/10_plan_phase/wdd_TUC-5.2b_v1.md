# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-5.2b`
**TUC Name:** `Store Localized Asset & Update CRM`
**Client:** `{{client_name}}`
**PBO Traced To:** `PBO 5 — Content Scaling & Hyper-Localization (Upsell)`
**PBUC Traced To:** `PBUC 5.2 — Multi-Language Deep-Fake Localization`
**Version:** `v1`
**Date:** `{{YYYY-MM-DD}}`

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Node |
| Trigger Configuration | Method: POST; Path: `/translation-callback`; This endpoint registered as webhook_url with HeyGen/Dubverse |
| Sample Payload (JSON) | `{"job_id": "hg-trans-abc123", "status": "completed", "video_url": "https://cdn.heygen.com/output/translated_video_en.mp4", "source_language": "hi", "target_language": "en", "metadata": {"campaignId": "CAM-001", "creatorId": "CR-042"}, "duration_seconds": 120, "file_size_mb": 45.2, "completed_at": "2026-05-19T16:30:00Z"}` |

## 2. Node Sequence

```
Step 1: Webhook — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - path: /translation-callback
    - method: POST
    - responseMode: lastNode
    - options: respondWith: {"received": true}
  Credentials: N/A (public webhook)
  Colour zone: Blue

Step 2: S3 Upload — Green (Action)
  Type: n8n AWS S3 Node
  Parameters:
    - operation: upload
    - bucket: {{localized_assets_bucket}}
    - key: "localized/{{campaign_id}}/{{target_language}}/{{filename}}.mp4"
    - fileUrl: {{translated_video_url}}
    - metadata:
        - campaignId: {{campaign_id}}
        - creatorId: {{creator_id}}
        - sourceLanguage: {{source_language}}
        - targetLanguage: {{target_language}}
        - originalJobId: {{job_id}}
  Credentials: {{aws_s3_credential_id}}
  Colour zone: Green

Step 3: Postgres Update — Green (Action)
  Type: n8n Postgres Node
  Parameters:
    - operation: insert
    - table: localized_assets
    - columns:
        - campaignId: {{campaign_id}}
        - creatorId: {{creator_id}}
        - sourceLanguage: {{source_language}}
        - targetLanguage: {{target_language}}
        - assetUrl: {{s3_url}}
        - fileSizeBytes: {{file_size_bytes}}
        - durationSeconds: {{duration_seconds}}
        - translationJobId: {{job_id}}
        - status: "stored"
        - storedAt: {{$now}}
  Credentials: {{postgres_credential_id}}
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook | Blue | Ingestion |
| 2 | S3 Upload | Green | Action |
| 3 | Postgres Update | Green | Action |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| job_id | string | Yes | `hg-trans-abc123` | Provider job identifier |
| status | string | Yes | `completed` | Must be "completed" to proceed |
| video_url | string | Yes | `https://cdn.heygen.com/output/video_en.mp4` | Temporary CDN URL from provider |
| source_language | string | Yes | `hi` | Original language code |
| target_language | string | Yes | `en` | Translated language code |
| metadata.campaignId | string | Yes | `CAM-001` | Passed from original request |
| metadata.creatorId | string | Yes | `CR-042` | Passed from original request |
| duration_seconds | number | Yes | `120` | Video length |
| file_size_mb | number | Yes | `45.2` | File size |
| completed_at | string (ISO8601) | Yes | `2026-05-19T16:30:00Z` | Provider completion timestamp |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Webhook | status | string | Must equal "completed" |
| Webhook | videoUrl | string | Temporary CDN URL for download |
| S3 Upload | s3Url | string | Permanent S3 object URL |
| S3 Upload | s3Key | string | Object key in bucket |
| S3 Upload | s3Etag | string | ETag for integrity check |
| Postgres Update | assetId | number | Auto-incremented PK |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| assetId | number | Yes | Postgres primary key |
| campaignId | string | Yes | Campaign reference |
| targetLanguage | string | Yes | Localized language |
| assetUrl | string | Yes | Permanent S3 URL |
| status | string | Yes | "stored" or "failed" |
| storedAt | string (ISO8601) | Yes | Storage completion time |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| HeyGen video URL returns 404 (expired) | Retry with provider download API; if unavailable, flag for manual re-translation | S3 Upload |
| S3 upload fails (connection error) | Retry 3x exp backoff; if still fails, save to staging queue | S3 Upload |
| Postgres insert fails (schema violation) | Log full payload to error collection; S3 object already stored (partial success) | Postgres Update |
| Callback received with status = "failed" | Log to error collection with failure reason from provider; do NOT proceed to S3/Postgres | Webhook |
| Duplicate callback (same job_id received twice) | Check if assetUrl already exists; skip if already processed | Webhook |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Localized video file stored in S3 within 60s of callback receipt
- [ ] Postgres `localized_assets` table updated with asset link, language, and status
- [ ] Failed translation callbacks are logged without attempting S3/Postgres operations
- [ ] Duplicate callbacks for the same job_id are idempotently handled
- [ ] S3 object metadata includes campaignId, creatorId, and language tags

## 6. Synthetic Data Set

Location: `{{path_to_synthetic_data}}/TUC-5.2b/`
Format: JSON array of 5 test cases covering:
- Happy path (completed callback with valid video URL)
- Failed translation (status = "failed" with reason)
- Expired CDN URL (HTTP 404 on download)
- Duplicate callback (same job_id)
- Missing metadata fields

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{aws_s3_credential_id}} | Credential | Write access to localized_assets bucket |
| {{postgres_credential_id}} | Credential | Write access to localized_assets table |
| {{localized_assets_bucket}} | Config | S3 bucket name for storing localized videos |
| TUC-5.2a | Workflow | Must be deployed first (submits the translation job) |
| Sub-workflow ErrorLogger_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `{{client_name}}`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
