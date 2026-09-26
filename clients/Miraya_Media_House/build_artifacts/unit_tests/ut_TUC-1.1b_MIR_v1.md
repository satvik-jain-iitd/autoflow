# Unit Test — TUC-1.1b — Ingest Product Hunt Data — v1

---

**TUC ID:** `TUC-1.1b`
**TUC Name:** `Ingest Product Hunt Data`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "feedCount": 1,
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires daily at 09:00 UTC with triggerTimestamp | Success |
| 2 | HTTP Request | Returns Product Hunt API posts (bearer auth) | Success |
| 3 | MongoDB Insert | Inserts into `producthunt_lead_data` with full post JSON | Success |

## Success Assertions

- [ ] Product Hunt API returns 200 with valid posts array
- [ ] Each post has `name`, `tagline`, `url`, `votesCount`, `createdAt`, `description`
- [ ] MongoDB insert returns acknowledged: true
- [ ] Inserted documents include `fetchedAt` timestamp

## Failure Assertions

- [ ] When Product Hunt API token is expired → workflow logs auth error + alerts `#alerts-mir`
- [ ] When API returns 429 (rate limit) → workflow retries with 60s backoff
- [ ] When MongoDB is unreachable → workflow retries 3x then fails

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Rate-limited API | Inject 429 from Product Hunt | Retry 1x with 60s exponential backoff |
| Empty response (no new products) | `{"data":{"posts":[]}}` | Complete with "0 new posts" log |
| API returns GraphQL error | `{"errors":[{"message":"..."}]}` | Log error, skip fetch, alert Slack |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.1b --client MIR
```
