# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-2.2b`
**TUC Name:** `Execute Semantic Brand Search`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 2 — Streamline Creator Matching (Conversion)`
**PBUC Traced To:** `PBUC 2.2 — Semantic Creator-to-Brand Matching`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Webhook |
| Trigger Node | n8n Webhook Trigger |
| Trigger Configuration | Endpoint: `POST /webhook/brand-search`; Auth: {{webhook_secret}} |
| Sample Payload (JSON) | `{"brand_name": "Glow Cosmetics", "brand_brief": "We are a clean beauty brand launching a new skincare line for Gen Z. Looking for creators who make authentic, relatable content around skincare routines, acne positivity, and sustainable packaging. Budget: $5K-$15K per post.", "target_audience": "Gen Z women 18-25", "platform": "Instagram", "budget_range": {"min": 5000, "max": 15000}}` |

## 2. Node Sequence

```
Step 1: Webhook Trigger — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - httpMethod: POST
    - path: brand-search
    - responseMode: responseNode
  Credentials: {{webhook_credential_id}}
  Colour zone: Blue

Step 2: Vector Store (MongoDB) — Purple (Complex Action)
  Type: n8n MongoDB Vector Search Node (or HTTP + Atlas API)
  Parameters:
    - collection: creator_embeddings
    - indexName: {{vector_index_name}}
    - queryVector: {{embedding_of_brand_brief}} (computed inline via embeddings API)
    - numCandidates: 50
    - limit: 5
    - filter: { platform: "{{platform}}" } (if specified)
  Credentials: MongoDB-MIR
  Colour zone: Purple

Step 3: Output — Green (Output)
  Type: n8n Respond to Webhook Node
  Parameters:
    - responseCode: 200
    - responseBody: { matches: [ { creator_name, handle, niche, platform, followers, similarity_score, bio } ], search_metadata: { brand: brand_name, match_count: 5, latency_ms } }
  Credentials: N/A
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Webhook Trigger | Blue | Ingestion |
| 2 | Vector Store | Purple | Complex Action |
| 3 | Output | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| brand_name | string | Yes | "Glow Cosmetics" | Brand for display |
| brand_brief | string | Yes | "We are a clean beauty brand..." | Full brief for embedding |
| target_audience | string | No | "Gen Z women 18-25" | Optional filter |
| platform | string | No | "Instagram" | Optional platform filter |
| budget_range | object | No | `{min: 5000, max: 15000}` | Optional budget filter |
| exclude_creator_ids | array[integer] | No | [1, 2, 3] | Previously contacted |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Embeddings API (inline) | brandEmbedding | array[float] | Computed from brand_brief |
| Vector Search | rawMatches | array[object] | Full match documents |
| Vector Search | similarityScores | array[float] | Cosine similarity (0-1) |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| matches[].creator_name | string | Yes | Creator display name |
| matches[].handle | string | Yes | Social handle |
| matches[].niche | string | Yes | Content niche |
| matches[].platform | string | Yes | Primary platform |
| matches[].followers | number | Yes | Follower count |
| matches[].similarity_score | number | Yes | 0-1 similarity |
| matches[].bio | string | No | Creator bio |
| search_metadata.brand | string | Yes | Brand name from request |
| search_metadata.match_count | number | Yes | Always 5 (or fewer if insufficient) |
| search_metadata.latency_ms | number | Yes | Total search time |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| MongoDB vector index missing | Return 500 with clear "index not found" error | Vector Store |
| Embeddings API call fails | Retry 1x, return 502 if still fails | Inline Embeddings |
| Brand brief too long (>8192 tokens) | Truncate to fit, log warning | Inline Embeddings |
| No creators match platform filter | Return empty matches array, suggest broadening filter | Output |
| Webhook auth failure | Return 401, log attempt | Webhook |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Top-5 creator matches returned within 5s of webhook request
- [ ] Response includes creator name, handle, niche, platform, followers, similarity score
- [ ] Brand brief embedded and used as query vector
- [ ] Match count is 5 (or fewer if roster size < 5)
- [ ] Platform filter respected when provided
- [ ] Similarity scores between 0 and 1, sorted descending
- [ ] Latency metadata included in response

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.2b/`
Format: JSON array of 5 test cases covering:
- Happy path (valid brief, 5 matches returned)
- Brief with platform filter (Instagram only)
- Brand brief too long (truncation)
- No matching creators (empty results)
- Previously excluded creators filtered out

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| {{webhook_credential_id}} | Credential | Webhook endpoint secret |
| MongoDB-MIR | Credential | MongoDB vector search access at `mongodb://localhost:27017/miraya` |
| OpenAI-MIR | Credential | For computing inline brand embedding |
| {{vector_index_name}} | Config | MongoDB Search index name on `creator_embeddings` |
| TUC-2.2a | Workflow | Must be deployed — populates creator embeddings |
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
