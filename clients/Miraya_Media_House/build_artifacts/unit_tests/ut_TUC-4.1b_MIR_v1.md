# Unit Test — TUC-4.1b — Run Predictive ROI Simulation — v1

---

**TUC ID:** `TUC-4.1b`
**TUC Name:** `Run Predictive ROI Simulation`
**Test Version:** `v1`

## Mock Trigger Payload — Webhook Trigger

```json
{
  "trigger": "webhook",
  "webhookId": "wh_roi_001",
  "payload": {
    "campaignName": "Summer Launch 2026",
    "brand": "Glow Cosmetics",
    "campaignGoal": "Product launch awareness",
    "platform": "Instagram",
    "budget": 50000,
    "durationWeeks": 12,
    "targetAudience": "Gen Z Women 18-25",
    "numCreators": 5,
    "requesterEmail": "satvik@mirayamediahouse.com",
    "notes": "Previous similar campaign had 3.2x ROI"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Webhook | Receives POST on `/roi-simulate` | Success |
| 2 | AI Agent | Returns JSON: predictedROI, predictedRevenue, confidenceScore, riskFactors, optimalBudgetAllocation, similarCampaigns, narrative | Success |
| 3 | MongoDB Insert | Logs simulation to `simulation_logs` | Success |
| 4 | Slack Send | Sends ROI summary to #alerts-mir | Success |

## Success Assertions

- [ ] AI returns valid JSON with all required fields
- [ ] predictedROI is a positive number
- [ ] confidenceScore is 0.0-1.0
- [ ] riskFactors is a non-empty array
- [ ] MongoDB document includes simulationId, campaignParams, prediction, generatedAt, triggeredBy

## Failure Assertions

- [ ] When AI cannot compute → returns lastKnownAvg based on historical data
- [ ] When historical data is empty → returns "insufficient data" with conservative estimate
- [ ] When Slack fails → simulation still logged in MongoDB

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Zero budget | `budget: 0` | Return "invalid parameters" error |
| No historical data | First campaign ever | Return conservative estimate based on industry averages |
| AI returns malformed JSON | Response missing predictedROI | Retry 1x with stricter prompt |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-4.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-4.1b --client MIR
```
