# Unit Test — TUC-2.1b — Sync Roster Stats from Social Platforms — v1

---

**TUC ID:** `TUC-2.1b`
**TUC Name:** `Sync Roster Stats from Social Platforms`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires weekly on Monday at 06:00 UTC | Success |
| 2a | Instagram API | Returns reach, impressions, follower_count, profile_views | Success |
| 2b | TikTok API | Returns followers_count, following_count, likes_count, video_count | Success |
| 2c | YouTube API | Returns subscriber_count, view_count, video_count | Success |
| 3 | MongoDB Update | bulkWrite updates all creator stats | Success |

## Success Assertions

- [ ] All three platform APIs return valid stats
- [ ] MongoDB bulkWrite upserts by creator handle
- [ ] `stats_refreshed_at` timestamp updated
- [ ] If a platform is unavailable, others still update

## Failure Assertions

- [ ] When Instagram token is expired → logs error, continues with TikTok + YouTube
- [ ] When TikTok API is rate-limited → skips TikTok, retries on next cycle
- [ ] When MongoDB is unreachable → full retry 3x

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Creator has no Instagram | No IG business ID | Skip Instagram for that creator, log reason |
| Zero followers on a platform | New TikTok account with 0 | Update with 0, no exclusion |
| API returns partial data | Instagram returns impressions but not reach | Partial update, log missing fields |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-2.1b --client MIR
```
