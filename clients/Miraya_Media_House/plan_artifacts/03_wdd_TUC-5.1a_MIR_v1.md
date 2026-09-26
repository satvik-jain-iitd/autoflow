# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-5.1a`
**TUC Name:** `Generate Auto-Captions & Transcriptions`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 5 — Content Scaling & Hyper-Localization (Upsell)`
**PBUC Traced To:** `PBUC 5.1 — AI-Powered UGC Repurposing Pipeline`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Node |
| Trigger Configuration | Method: POST; Path: `/content-process`; Accepts multipart/form-data (video file URL) or JSON with media URL |
| Sample Payload (JSON) | `{"campaignId": "CAM-001", "creatorId": "CR-042", "mediaUrl": "https://storage.googleapis.com/{{bucket}}/raw/creator_video_001.mp4", "mediaType": "video/mp4", "originalLanguage": "hi", "durationSeconds": 120, "contentTheme": "product_review", "submittedAt": "2026-05-19T15:00:00Z"}` |

## 2. Node Sequence

```
Step 1: Webhook — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - path: /content-process
    - method: POST
    - responseMode: lastNode
    - options: rawBody (for direct file uploads)
  Credentials: N/A (public webhook)
  Colour zone: Blue

Step 2: AI Agent — Purple (AI)
  Type: n8n AI Agent Node
  Parameters:
    - model: gpt-4o-audio-preview (or whisper-1 for transcription). Fallback: Ollama (qwen2.5:1.5b) for basic transcription
    - prompt: "You are a content repurposing AI at Miraya Media House. Given the video/audio file, perform: (1) Full transcription in original language, (2) English translation, (3) Keyword tag extraction (max 10), (4) Hook suggestion — the best 3-second opening line, (5) Optimal clip timestamps — 3 best moments for short-form repurposing with start/end times and reason, (6) Content metadata: sentiment, pacing, key objects mentioned. Return structured JSON."
    - context: {{media_file}} + {{content_theme}}
  Credentials: OpenAI-MIR
  Colour zone: Purple

Step 3: MongoDB Insert — Blue (Ingestion)
  Type: n8n MongoDB Node
  Parameters:
    - operation: insert
    - collection: content_metadata
    - fields:
      - campaignId: {{campaign_id}}
      - creatorId: {{creator_id}}
      - originalMediaUrl: {{media_url}}
      - transcription: {{full_transcript}}
      - englishTranslation: {{english_translation}}
      - keywordTags: {{keyword_tags}}
      - hookSuggestions: {{hook_suggestions}}
      - optimalClips: {{optimal_clip_timestamps}}
      - metadata: {{content_metadata}}
      - processingStatus: "completed"
      - processedAt: {{$now}}
  Credentials: MongoDB-MIR
  Colour zone: Blue
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook | Blue | Ingestion |
| 2 | AI Agent | Purple | AI |
| 3 | MongoDB Insert | Blue | Ingestion |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| campaignId | string | Yes | `CAM-001` | Campaign reference |
| creatorId | string | Yes | `CR-042` | Creator roster ID |
| mediaUrl | string | Yes | `https://storage.googleapis.com/{{bucket}}/raw/video.mp4` | Publicly accessible media URL |
| mediaType | string | Yes | `video/mp4` | MIME type of media |
| originalLanguage | string | Yes | `hi` | ISO language code |
| durationSeconds | number | Yes | `120` | Media length in seconds |
| contentTheme | string | No | `product_review` | Context for AI processing |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Webhook | mediaFile | object | Passed to AI Agent |
| AI Agent | fullTranscript | string | Word-by-word transcription |
| AI Agent | englishTranslation | string | Translated to English |
| AI Agent | keywordTags | array[string] | Max 10 tags |
| AI Agent | hookSuggestions | array[string] | 3 best opening lines |
| AI Agent | optimalClips | array[object] | {start, end, reason} timestamps |
| AI Agent | sentiment | string | positive/neutral/negative |
| AI Agent | pacing | string | fast/moderate/slow |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| campaignId | string | Yes | Passed through |
| creatorId | string | Yes | Passed through |
| transcription | string | Yes | Full transcript in original language |
| englishTranslation | string | Yes | English translation |
| keywordTags | array[string] | Yes | Extracted keywords |
| hookSuggestions | array[string] | Yes | Best hook lines |
| optimalClips | array[object] | Yes | Timestamps for repurposing |
| processingStatus | string | Yes | "completed" or "failed" |
| processedAt | string (ISO8601) | Yes | Processing completion time |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Media URL unreachable/invalid | Reject webhook with 400: "Media URL not accessible" | Webhook |
| Audio transcription fails (low quality audio) | Return partial result with error flag + available text | AI Agent |
| File exceeds AI model size limit (e.g., >25MB) | Reject with 413 + suggestion to compress or use shorter clip | Webhook |
| MongoDB connection lost mid-insert | Retry 3x; if fails, store metadata in local error queue | MongoDB Insert |
| AI Agent request timeout (>5 min) | Split processing: transcript first, analysis second | AI Agent |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Full transcription generated from video/audio within 10 minutes of upload
- [ ] English translation produced alongside original-language transcript
- [ ] Keyword tags (max 10), hook suggestions (min 3), and optimal clip timestamps (min 3) all populated
- [ ] Content metadata document stored in MongoDB with processingStatus = "completed"
- [ ] Failed media URLs return clear error message within 10s

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-5.1a/`
Format: JSON array of 4 test cases covering:
- Happy path (Hindi video with clear audio, 120s)
- Short video (15s, Instagram Reel)
- English audio (no translation needed)
- Corrupted/inaccessible media URL

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| OpenAI-MIR | Credential | GPT-4o-audio-preview or Whisper API access. Fallback: Ollama local |
| MongoDB-MIR | Credential | Write access to content_metadata collection at `mongodb://localhost:27017/miraya` |
| {{media_storage_bucket}} | Config | Source bucket for raw media files |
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
