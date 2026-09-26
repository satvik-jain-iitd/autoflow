# Unit Test Template — v1.0

> Per-TUC test with mock inputs and pass/fail assertions for influencer marketing TUCs.
> `deploy_benchmark_v9.py` consumes the mock payload + assertions.
> This is a **reference template** — create one copy per TUC with TUC-specific data.

---

**TUC ID:** `{{TUC_ID}}`
**TUC Name:** `{{TUC_Name}}`
**Test Version:** `v{{X}}`

## Mock Trigger Payload — Common Trigger Types

### Schedule Trigger (TUC-1.1a, 1.1b, 2.1b, 3.2a, 4.1a, 4.2a, 5.1b, 6.1b)

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "feedCount": {{N}},
  "clientCode": "{{client_code}}"
}
```

### Webhook Trigger (TUC-1.2a, 2.1a, 2.2b, 2.3a, 3.1a, 4.1b, 5.1a, 5.2a, 6.1a)

```json
{
  "trigger": "webhook",
  "webhookId": "wh_{{uuid}}",
  "payload": {}
}
```

### DB Event Trigger (MongoDB — TUC-1.1c, 1.2b, 1.2c, 1.3b, 1.3c, 2.2a, 3.1b, 5.1b)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "{{collection_name}}",
  "fullDocument": {}
}
```

### Telegram Callback Trigger (TUC-1.2d, 1.3c, 3.1b)

```json
{
  "trigger": "telegram_callback",
  "callbackData": "approve|reject|revise",
  "chatId": "{{chat_id}}",
  "messageId": "{{message_id}}",
  "callbackPayload": {}
}
```

### IMAP Read Trigger (TUC-1.3a)

```json
{
  "trigger": "imap_email",
  "emailId": "{{email_id}}",
  "from": "lead@example.com",
  "subject": "Re: Your outreach",
  "bodyRaw": "{{base64_encoded_body}}",
  "receivedAt": "{{$now}}"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | {{NodeName}} | {{Describe expected output}} | Success / Error |
| 2 | {{NodeName}} | {{Describe expected output}} | Success / Error |
| 3 | {{NodeName}} | {{Describe expected output}} | Success / Error |

## Success Assertions

- [ ] `{{assertion_expression_1}}`
- [ ] `{{assertion_expression_2}}`
- [ ] `{{assertion_expression_3}}`

## Failure Assertions

- [ ] When `{{field}}` is missing → workflow skips item (doesn't fail)
- [ ] When `{{field}}` is malformed → workflow logs error + continues
- [ ] When rate limited (429) → retries & succeeds within 3 attempts

## Edge Cases — Influencer Marketing Specific

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Empty creator profile | `{"name": "", "niche": "", "followers": 0}` | Skip with log — "insufficient profile data" |
| Expired social token | Inject 401 from Instagram/TikTok API | Stop, notify error workflow, log credential_id for rotation |
| Rate-limited LLM API | Inject 429 from OpenAI | Retry 3x exponential backoff, then skip + log |
| Rate-limited Postiz API | Inject 429 from Postiz schedule endpoint | Queue with backoff, retry on next poll cycle |
| Creator with zero engagement | Engagement rate = 0% | Score as low-priority match, do not exclude |
| Brand brief with no budget | `budget_range: null` | Default to "budget undisclosed" in proposal, continue |
| Telegram callback timeout | No response within 24h | Auto-expire approval request, notify sender |
| Invalid/malformed RSS feed | Non-XML response | Log warning, skip feed, continue remaining feeds |
| Duplicate lead detection | Same `link` ingested twice within 24h | Skip duplicate, log "already ingested" |
| IMAP connection failure | Mail server unreachable | Retry 3x with 5min interval, then alert Slack |
| Shopify webhook with missing UTM | `utm_source: null` | Log as organic attribution, still record sale |
| Stripe payout to unlinked creator | No Stripe account linked to creator_id | Skip payout, alert ops team via Slack |
| MongoDB insert exceeds disk | Collection at capacity | Stop workflow, alert with `db.stats()` output |
| HeyGen translation callback missing | Timeout on callback_url | Re-ping after 30min, then mark as failed |

## Test Data Location

Refer to the WDD for each TUC's specific mock data:

| TUC ID | WDD Path | Synthetic Data Path |
|--------|----------|-------------------|
| TUC-{{N}} | `docs/wdd_TUC-{{N}}_v1.md` | `clients/{{ClientCode}}/build_artifacts/unit_tests/ut_TUC-{{N}}_{{ClientCode}}_v1.json` |

Each WDD's §6 (Synthetic Data Set) contains the TUC-specific test cases and mock payload structure.

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py {{TUC_ID}} --client {{ClientCode}}
```

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
