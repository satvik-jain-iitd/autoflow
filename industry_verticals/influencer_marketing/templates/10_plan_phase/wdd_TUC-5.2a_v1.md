# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-5.2a`
**TUC Name:** `Trigger AI Video Translation`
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
| Trigger Configuration | Method: POST; Path: `/translate-video`; Response: JSON |
| Sample Payload (JSON) | `{"campaignId": "CAM-001", "creatorId": "CR-042", "videoUrl": "https://storage.googleapis.com/{{bucket}}/raw/creator_video_001.mp4", "originalLanguage": "hi", "targetLanguages": ["en", "ta", "te", "bn", "mr", "es", "fr", "de"], "contentType": "talking_head", "quality": "standard", "callbackUrl": "https://{{n8n_host}}/webhook/translation-callback"}` |

## 2. Node Sequence

```
Step 1: Webhook — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - path: /translate-video
    - method: POST
    - responseMode: lastNode
  Credentials: N/A (public webhook)
  Colour zone: Blue

Step 2: HTTP Request (HeyGen/Dubverse) — Purple (AI)
  Type: n8n HTTP Request Node
  Parameters:
    - method: POST
    - url: https://api.heygen.com/v2/video_translate (or Dubverse equivalent)
    - headers:
        - Authorization: Bearer {{heygen_api_key}}
        - Content-Type: application/json
    - body:
        - video_url: {{video_url}}
        - source_language: {{original_language}}
        - target_languages: {{target_languages}}
        - quality: {{quality}}
        - webhook_url: {{callback_url}}
        - metadata:
            - campaignId: {{campaign_id}}
            - creatorId: {{creator_id}}
    - responseFormat: json
  Credentials: {{heygen_credential_id}}
  Colour zone: Purple
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook | Blue | Ingestion |
| 2 | HTTP Request (HeyGen) | Purple | AI |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| campaignId | string | Yes | `CAM-001` | Campaign reference |
| creatorId | string | Yes | `CR-042` | Creator roster ID |
| videoUrl | string | Yes | `https://storage.googleapis.com/{{bucket}}/raw/video.mp4` | Publicly accessible video URL |
| originalLanguage | string | Yes | `hi` | ISO 639-1 language code |
| targetLanguages | array[string] | Yes | `["en","ta","te","bn","mr"]` | List of target languages |
| contentType | string | No | `talking_head` | Content type hint for AI |
| quality | string | No | `standard` | standard/premium |
| callbackUrl | string | Yes | `https://{{n8n_host}}/webhook/translation-callback` | Where HeyGen sends completion |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Webhook | videoUrl | string | Passed to HeyGen API |
| Webhook | targetLanguages | array[string] | Passed as list |
| Webhook | callbackUrl | string | Used for async completion |
| HeyGen API | translationJobId | string | Job ID from HeyGen |
| HeyGen API | status | string | "submitted" or error |
| HeyGen API | estimatedCompletion | string | ETA from provider |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| translationJobId | string | Yes | Provider job identifier |
| status | string | Yes | "submitted" on success |
| videoUrl | string | Yes | Source video URL (echoed) |
| targetLanguages | array[string] | Yes | Languages requested |
| estimatedCompletion | string | No | Provider ETA if available |
| submittedAt | string (ISO8601) | Yes | Submission timestamp |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| HeyGen API returns 401 (invalid key) | Stop workflow + alert admin immediately | HTTP Request |
| Invalid video URL (404/unreachable) | Reject webhook with 400: "Video URL not accessible" | Webhook |
| Target language not supported by provider | Remove unsupported language from list, submit remainder | HTTP Request |
| HeyGen rate limit (429) | Retry 3x exp backoff; if still limited, queue for next batch | HTTP Request |
| Video duration exceeds provider limit (e.g., >30 min) | Reject with 413 + suggest truncation | Webhook |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Translation job submitted to HeyGen/Dubverse within 10s of webhook receipt
- [ ] All requested target languages included in the API call
- [ ] Callback URL correctly registered with provider for async notification
- [ ] Translation job ID returned and logged for tracking
- [ ] Invalid video URL returns HTTP 400 within 5s

## 6. Synthetic Data Set

Location: `{{path_to_synthetic_data}}/TUC-5.2a/`
Format: JSON array of 5 test cases covering:
- Happy path (Hindi → 4 Indian languages)
- Happy path (English → 3 European languages)
- Single target language
- Invalid video URL
- Unsupported language code

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{heygen_credential_id}} | Credential | HeyGen API key with translation scope |
| {{heygen_api_key}} | Config | Bearer token for HeyGen API |
| {{media_storage_bucket}} | Config | Source bucket for video files |
| {{n8n_host}} | Config | Public n8n hostname for callback URL |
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
