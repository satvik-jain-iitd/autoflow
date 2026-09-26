# Unit Test — TUC-1.1a — Ingest RSS Lead Data — v1

> Per-TUC test with mock inputs and pass/fail assertions.
> `deploy_benchmark_v9.py` consumes the mock payload + assertions.

---

**TUC ID:** `TUC-1.1a`
**TUC Name:** `Ingest RSS Lead Data`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "feedCount": 4,
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires daily at 08:00 UTC with triggerTimestamp | Success |
| 2 | HTTP Request | Returns parsed RSS JSON from TechCrunch, Techmeme, YourStory, Inc42 | Success |
| 3 | MongoDB Insert | Inserts into `rss_lead_data` collection with full item JSON | Success |

## Success Assertions

- [ ] `triggerTimestamp` is populated and valid ISO8601
- [ ] All 4 RSS feeds return status 200
- [ ] Each feed returns >= 1 item parsed
- [ ] Items inserted into `rss_lead_data` have `feedSource`, `publishedDate`, `title`, `link`, `summary`
- [ ] MongoDB insert returns acknowledged: true

## Failure Assertions

- [ ] When a feed URL returns 404 → workflow logs error + continues remaining feeds
- [ ] When a feed returns malformed XML → workflow skips that feed, logs warning
- [ ] When MongoDB is unreachable → workflow retries 3x then fails with alert
- [ ] When all 4 feeds fail → workflow still completes with zero-count summary

## Edge Cases — Influencer Marketing Specific

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Invalid/malformed RSS feed | Non-XML response from feed URL | Log warning, skip feed, continue remaining feeds |
| Empty feed (no new items) | `<rss><channel><item></item></channel></rss>` with no items | Complete successfully, log "0 new items" |
| Duplicate link across feeds | Same article URL in TechCrunch and Techmeme | Store both — dedup handled downstream in TUC-1.1d |
| Feed timeout > 10s | Feed server hangs | Timeout, log error, continue next feed |
| Rate-limited feed server | HTTP 429 from feed source | Retry 1x with 5s backoff, skip if still 429 |

## Test Data Location

| TUC ID | WDD Path | Synthetic Data Path |
|--------|----------|-------------------|
| TUC-1.1a | `clients/Miraya_Media_House/plan_artifacts/03_wdd_TUC-1.1a_MIR_v1.md` | `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.1a/` |

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.1a --client MIR
```

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
