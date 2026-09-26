# Unit Test — TUC-2.3a — Generate Client Proposal Deck — v1

---

**TUC ID:** `TUC-2.3a`
**TUC Name:** `Generate Client Proposal Deck`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_proposal_001",
  "payload": {
    "brand_name": "Glow Cosmetics",
    "brand_brief": "Clean beauty brand launching new skincare line for Gen Z. Need 5 micro-influencers for 3-month Instagram campaign.",
    "campaign_goal": "Increase brand awareness and drive sales of new moisturizer line among 18-25 women",
    "timeline": "3 months starting July 2026",
    "budget_range": {"min": 50000, "max": 75000},
    "matches": [
      {"creator_name": "Alice Johnson", "handle": "@alicecreates", "niche": "Beauty", "platform": "Instagram", "followers": 45000, "similarity_score": 0.92},
      {"creator_name": "Bob Smith", "handle": "@bobskincare", "niche": "Skincare", "platform": "Instagram", "followers": 32000, "similarity_score": 0.88}
    ]
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook Trigger | Receives POST on `/generate-proposal` | Success |
| 2 | AI Agent | Returns structured proposal content with summary, recommendations, budget, timeline | Success |
| 3 | Google Slides API | Creates proposal deck from template | Success |
| 4 | Slack Notify | Sends confirmation to #campaigns-mir | Success |

## Success Assertions

- [ ] AI output includes all sections: executive summary, creator recommendations, budget allocation, expected outcomes, timeline
- [ ] Google Slides created with correct title "Proposal — {brand_name} — {date}"
- [ ] Template placeholders replaced with AI content
- [ ] Slack notification includes link to slides URL

## Failure Assertions

- [ ] When OpenAI returns 429 → retries 3x
- [ ] When Google Slides template not found → logs error, returns AI content as plain text
- [ ] When Slack send fails → proposal still created (Slack is non-critical)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Brand brief with no budget | `budget_range: null` | Default to "budget undisclosed" in proposal, continue |
| Empty matches array | No creators found | Generate proposal with "recommended creators TBD" section |
| Very long brand brief | 10,000+ chars | Truncate to fit model context window |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-2.3a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-2.3a --client MIR
```
