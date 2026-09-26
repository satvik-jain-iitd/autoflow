# Unit Test — TUC-6.1a — Track Influencer Conversion via UTM — v1

---

**TUC ID:** `TUC-6.1a`
**TUC Name:** `Track Influencer Conversion via UTM`
**Test Version:** `v1`

## Mock Trigger Payload — Shopify Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_shopify_001",
  "payload": {
    "id": 1234567890,
    "order_number": 1001,
    "created_at": "2026-05-19T14:30:00Z",
    "email": "customer@example.com",
    "total_price": "2499.00",
    "currency": "INR",
    "discount_codes": [],
    "note_attributes": [],
    "line_items": [{"id": 1, "product_id": 789, "variant_id": 456, "title": "Product Name", "quantity": 1, "price": "2499.00"}],
    "shipping_address": {"city": "Mumbai"},
    "landing_site": "/products/product-name?utm_source=CR-042&utm_medium=instagram&utm_campaign=CAM-001&utm_content=reel&utm_term=summer_launch",
    "referring_site": "https://www.instagram.com/creator_profile/"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Shopify Webhook | Receives POST on `/shopify-order-created` | Success |
| 2 | Set / Extract UTM | Parses UTM params from landing_site URL, computes commission | Success |
| 3 | IF (Has Influencer UTM) | Routes to attribution branch if utm_source matches creator prefix | Success |
| 4 | Postgres Insert | Inserts attribution record into `attribution_log` | Success |

## Success Assertions

- [ ] UTM params correctly parsed: source=CR-042, medium=instagram, campaign=CAM-001, content=reel, term=summer_launch
- [ ] influencer_id derived from utm_source as "CR-042"
- [ ] commission_amount computed as total_price * commission_rate
- [ ] Postgres attribution_log has all 11 columns populated

## Failure Assertions

- [ ] When utm_source is null → routes to Skip (non-influencer order)
- [ ] When utm_source doesn't match known creator prefix → routes to Skip
- [ ] When Postgres insert fails → logs error, requeues order for retry
- [ ] When landing_site has no query params → logs as organic attribution

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Shopify webhook with missing UTM | `utm_source: null` | Log as organic attribution, still record sale |
| Multiple line items | 3 items in order | Use total_price for commission, not per-item |
| Discount applied | `discount_codes: ["WELCOME10"]` | Commission on discounted total_price |
| Duplicate webhook (Shopify retry) | Same order_id within 5min | Skip duplicate, log "already processed" |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-6.1a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-6.1a --client MIR
```
