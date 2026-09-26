# Unit Test — TUC-3.1a — Request Content Approval — v1

---

**TUC ID:** `TUC-3.1a`
**TUC Name:** `Request Content Approval`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_approval_001",
  "payload": {
    "campaignId": "CAM-001",
    "creatorId": "CR-042",
    "contentUrl": "https://drive.google.com/file/abc123",
    "contentType": "video",
    "caption": "Check out this amazing product that changed my skincare routine! #ad #glowcosmetics",
    "brandName": "Glow Cosmetics",
    "submittedBy": "creator@example.com",
    "submittedAt": "2026-05-19T14:30:00Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook | Receives POST on `/content-approval` | Success |
| 2 | Telegram | Sends approval request to Sanika with inline keyboard | Success |

## Success Assertions

- [ ] Telegram message includes campaignId, creatorId, contentType, contentUrl
- [ ] Inline keyboard has 3 buttons: Approve, Revise, Reject
- [ ] Each button's callback_data encodes campaignId and creatorId
- [ ] Approved Telegram chat is Sanika's

## Failure Assertions

- [ ] When Telegram API is down → queues request, retries 3x
- [ ] When payload missing campaignId → rejects with 400
- [ ] When contentUrl is inaccessible → still sends request (approver checks)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Missing caption | `caption: null` | Send without caption preview |
| Unknown contentType | `contentType: "tiktok_duet"` | Send normally (no validation) |
| Duplicate submission | Same campaignId+creatorId within 1hr | Log "already pending", skip duplicate notification |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-3.1a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-3.1a --client MIR
```
