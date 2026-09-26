# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-6.1a`
**TUC Name:** `Track Influencer Conversion via UTM`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 6 — Financial Automation (Ops/Upsell)`
**PBUC Traced To:** `PBUC 6.1 — Closed-Loop Attribution & Smart Payouts`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Shopify Webhook |
| Trigger Node | n8n Webhook Node (Shopify-compatible) |
| Trigger Configuration | Method: POST; Path: `/shopify-order-created`; Register in Shopify Admin → Notifications → Webhooks → order/create |
| Sample Payload (JSON) | `{"id": 1234567890, "order_number": 1001, "created_at": "2026-05-19T14:30:00Z", "email": "customer@example.com", "total_price": "2499.00", "currency": "INR", "discount_codes": [], "note_attributes": [], "line_items": [{"id": 1, "product_id": 789, "variant_id": 456, "title": "Product Name", "quantity": 1, "price": "2499.00"}], "shipping_address": {"city": "Mumbai"}, "landing_site": "/products/product-name?utm_source=CR-042&utm_medium=instagram&utm_campaign=CAM-001&utm_content=reel&utm_term=summer_launch", "referring_site": "https://www.instagram.com/creator_profile/"}` |

## 2. Node Sequence

```
Step 1: Shopify Webhook — Blue (Ingestion)
  Type: n8n Webhook Node
  Parameters:
    - path: /shopify-order-created
    - method: POST
    - responseMode: lastNode
    - options: rawBody (for HMAC verification)
  Credentials: Stripe-MIR / Shopify-MIR
  Colour zone: Blue

Step 2: Set / Extract UTM — Yellow (Transform)
  Type: n8n Set Node + n8n Code Node
  Parameters:
    - Set: Extract utm_source, utm_medium, utm_campaign, utm_content, utm_term from landing_site URL
    - Code (JS):
      - Parse query string from landing_site
      - Extract UTM params
      - Derive influencer_id from utm_source
      - Derive campaign_id from utm_campaign
      - Compute commission_amount: total_price * {{commission_rate}} (configurable per creator)
  Credentials: N/A
  Colour zone: Yellow

Step 3: IF (Has Influencer UTM) — Orange (Logic)
  Type: n8n IF Node
  Parameters:
    - conditions:
      - utm_source is not null AND utm_source starts with known creator prefix → route to Attribution branch
      - else → route to Skip (non-influencer order)
  Credentials: N/A
  Colour zone: Orange

Step 4: Postgres Insert — Green (Action)
  Type: n8n Postgres Node
  Parameters:
    - operation: insert
    - table: attribution_log
    - columns:
        - orderId: {{shopify_order_id}}
        - orderNumber: {{order_number}}
        - influencerId: {{influencer_id}}
        - campaignId: {{campaign_id}}
        - utmMedium: {{utm_medium}}
        - utmContent: {{utm_content}}
        - utmTerm: {{utm_term}}
        - orderTotal: {{total_price}}
        - commissionAmount: {{commission_amount}}
        - currency: {{currency}}
        - customerEmail: {{customer_email}}
        - orderCreatedAt: {{created_at}}
        - attributedAt: {{$now}}
  Credentials: Postgres-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Shopify Webhook | Blue | Ingestion |
| 2 | Set / Extract UTM | Yellow | Transform |
| 3 | IF (Has Influencer) | Orange | Logic |
| 4 | Postgres Insert | Green | Action |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| id | number | Yes | `1234567890` | Shopify order ID |
| order_number | number | Yes | `1001` | Human-readable order number |
| created_at | string (ISO8601) | Yes | `2026-05-19T14:30:00Z` | Order creation time |
| total_price | string | Yes | `2499.00` | String — must parse to number |
| currency | string | Yes | `INR` | ISO currency code |
| landing_site | string | No | `/product?utm_source=CR-042&utm_campaign=CAM-001` | Contains UTM params |
| referring_site | string | No | `https://www.instagram.com/` | Traffic source |
| email | string | Yes | `customer@example.com` | Customer identifier |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| UTM Extract | utmSource | string | Creator ID (e.g., CR-042) |
| UTM Extract | utmCampaign | string | Campaign ID (e.g., CAM-001) |
| UTM Extract | utmMedium | string | Platform (e.g., instagram) |
| UTM Extract | utmContent | string | Content type (e.g., reel) |
| UTM Extract | utmTerm | string | Keyword/variant |
| UTM Extract | influencerId | string | Derived from utmSource |
| UTM Extract | commissionAmount | number | total_price × rate |
| IF Node | isInfluencerOrder | boolean | True if UTM source matches known creator |
| Postgres Insert | attributionId | number | Auto-incremented PK |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| orderId | number | Yes | Shopify order ID |
| influencerId | string | Yes (if attributed) | Creator identifier |
| campaignId | string | Yes (if attributed) | Campaign identifier |
| commissionAmount | number | Yes (if attributed) | Computed commission |
| currency | string | Yes | Order currency (INR/USD) |
| attributedAt | string (ISO8601) | Yes | Attribution timestamp |
| wasAttributed | boolean | Yes | True if UTM linked to known influencer |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Missing landing_site (no UTM) | Route to IF → Skip branch; no attribution logged | IF |
| Invalid UTM format (malformed URL) | Parse gracefully, skip attribution, log warning | Set / UTM Extract |
| Influencer ID in UTM does not match known creator | Log to orphan_attributions table for manual review | Postgres Insert |
| Postgres insert fails (constraint violation) | Retry 1x; if fails, log to error queue for replay | Postgres Insert |
| Duplicate Shopify webhook (same order_id) | Use ON CONFLICT (orderId) DO NOTHING upsert | Postgres Insert |

**Robustness Level:** L3 (financial data)

## 5. Success Criteria (Assertions)

- [ ] Order with influencer UTM params attributed in Postgres within 2 minutes of Shopify order creation
- [ ] Commission amount correctly calculated as total_price × commission_rate
- [ ] Orders without UTM params silently skipped (not logged as errors)
- [ ] Duplicate webhook deliveries do not create duplicate attribution records
- [ ] Unknown creator IDs in UTM are captured in orphan_attributions for reconciliation

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-6.1a/`
Format: JSON array of 6 test cases covering:
- Happy path (complete UTM params, known creator)
- Shopify order without landing_site (organic traffic)
- Malformed/partial UTM params
- Duplicate webhook delivery (same order_id)
- Unknown creator ID in UTM
- High-value order with commission computation

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Shopify Webhook | Config | Registered in Shopify admin → order/create |
| Stripe-MIR / Shopify-MIR | Credential | Shopify/Stripe credentials |
| Postgres-MIR | Credential | Write access to attribution_log + orphan_attributions tables at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| {{commission_rate}} | Config | Default commission % (may vary per creator) |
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
