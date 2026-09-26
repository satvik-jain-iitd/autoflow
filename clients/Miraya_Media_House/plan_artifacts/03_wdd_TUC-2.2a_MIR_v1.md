# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-2.2a`
**TUC Name:** `Generate Creator Embeddings`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 2 — Streamline Creator Matching (Conversion)`
**PBUC Traced To:** `PBUC 2.2 — Semantic Creator-to-Brand Matching`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (Postgres new creator insert) |
| Trigger Node | n8n Postgres Trigger |
| Trigger Configuration | Watch table: `creator_roster` on INSERT; poll interval: 10s |
| Sample Payload (JSON) | `{"operationType": "insert", "row": { "id": 101, "creator_name": "Alice Johnson", "handle": "@alicecreates", "platform": "Instagram", "niche": "Beauty & Lifestyle", "followers": 45000, "bio": "Beauty influencer sharing makeup tutorials and skincare routines" }}` |

## 2. Node Sequence

```
Step 1: Postgres Trigger — Blue (Ingestion)
  Type: n8n Postgres Trigger
  Parameters:
    - table: creator_roster
    - event: insert
    - pollInterval: 10s
  Credentials: Postgres-MIR
  Colour zone: Blue

Step 2: Embeddings API — Yellow (Transform)
  Type: n8n HTTP Request Node (OpenAI Embeddings API)
  Parameters:
    - method: POST
    - url: https://api.openai.com/v1/embeddings
    - body: { input: "Creator: {{creator_name}}. Handle: {{handle}}. Niche: {{niche}}. Bio: {{bio}}. Platform: {{platform}}.", model: "text-embedding-3-small" }
    - authentication: bearer
  Credentials: OpenAI-MIR
  Colour zone: Yellow

Step 3: MongoDB Insert — Green (Output)
  Type: n8n MongoDB Node
  Parameters:
    - operation: updateOne (upsert: true)
    - collection: creator_embeddings
    - filter: { creator_id: {{creator_id}} }
    - update: { $set: { creator_id, creator_name, handle, niche, platform, embedding: [...1536 floats], embedding_model: "text-embedding-3-small", created_at: "{{$now}}" } }
  Credentials: MongoDB-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Postgres Trigger | Blue | Ingestion |
| 2 | Embeddings API | Yellow | Transform |
| 3 | MongoDB Insert | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| id | integer | Yes | 101 | Postgres creator ID |
| creator_name | string | Yes | "Alice Johnson" | Full name |
| handle | string | Yes | "@alicecreates" | Unique handle |
| niche | string | Yes | "Beauty & Lifestyle" | Content niche |
| platform | string | Yes | "Instagram" | Primary platform |
| followers | number | Yes | 45000 | Follower count |
| bio | text | No | "Beauty influencer..." | Creator bio/description |
| categories | array[string] | No | ["makeup", "skincare"] | Topic tags |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Embeddings API | embedding | array[float] | 1536-dim vector |
| Embeddings API | model | string | "text-embedding-3-small" |
| Embeddings API | usage_tokens | number | Token count for billing |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| creator_id | integer | Yes | Link to Postgres row |
| creator_name | string | Yes | For human readability |
| handle | string | Yes | For search results |
| niche | string | Yes | For search results |
| platform | string | Yes | For search results |
| embedding | array[float] | Yes | 1536-dim vector |
| embedding_model | string | Yes | "text-embedding-3-small" |
| embedding_dimension | number | Yes | 1536 |
| created_at | string | Yes | ISO8601 |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Embeddings API timeout | Retry 2x exp backoff, then log + skip | Embeddings API |
| Input text too long (>8192 tokens) | Truncate bio, retry | Embeddings API |
| OpenAI API quota exceeded | Queue for retry in 1h, log warning | Embeddings API |
| MongoDB index not created | Fail with clear error — index must exist first | MongoDB |
| Duplicate creator_id in vector store | Upsert (overwrite with new embedding) | MongoDB |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Embeddings computed and stored within 30s of Postgres insert
- [ ] Embedding dimension = 1536 (text-embedding-3-small)
- [ ] Vector stored in MongoDB `creator_embeddings` collection
- [ ] Upsert handles existing creator_id correctly
- [ ] Embeddings generated from concatenated: name + handle + niche + bio + platform
- [ ] Input text truncated to within token limits if needed

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.2a/`
Format: JSON array of 4 test cases covering:
- Happy path (standard creator, valid embedding)
- Creator with very long bio (>8192 tokens)
- Duplicate creator_id (upsert scenario)
- Missing bio field (only name + niche)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Postgres-MIR | Credential | Postgres read access at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| OpenAI-MIR | Credential | OpenAI API key with embeddings access |
| MongoDB-MIR | Credential | MongoDB write access at `mongodb://localhost:27017/miraya` |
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
