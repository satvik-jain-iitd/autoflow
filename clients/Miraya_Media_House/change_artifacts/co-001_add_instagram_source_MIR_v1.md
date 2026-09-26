# Change Order — MIR-CO-001 — v1.0

> In-scope expansion: Add Instagram Reel data as creator sourcing signal.
> Lightweight written record (not a full SOW).

---

**CO ID:** `CO-MIR-001`
**Client:** Miraya Media House
**Date:** June 2026
**Version:** v1.0

## Original BRW Reference

Original BRW: `BRW-MIR-001` (v1.0 — dated 2026-05-19)

## Requested Change

**Change description:**
```
Currently, creator sourcing relies on manual LinkedIn DevTools snippet + Google Sheet roster.
There is no social-performance signal to rank creators by engagement or relevance.
This CO adds Instagram Reel data (views, likes, comments, shares, follower growth trend)
as a creator sourcing signal — ingested via Instagram Basic Display API or manual Reel URL paste.

The goal: improve creator match accuracy by incorporating real social proof into the
embedding + scoring pipeline instead of relying solely on bio text.
```

**Trigger for change:**
☐ Client requested during biweekly cadence
☒ New creator source required (Instagram Reel performance data)
☐ New content type added to approval workflow
☐ Payout calculation formula modification
☐ New social platform integration requested
☐ External API/process change required adaptation

## Impact Assessment

### TUCs Added
| New TUC ID | Name | Est. Hours | Robustness |
|---|---|---|---|
| TUC-2.1b (modified) | Sync Instagram Reel Stats | 6h | L2 |

### TUCs Modified
| TUC ID | Name | Change | Est. Hours |
|---|---|---|---|
| TUC-2.1a | Creator Roster Ingest | Add Instagram handle field, add Reel URL column to Sheet | 2h |
| TUC-2.2a | Creator Embeddings | Incorporate Reel engagement metrics into embedding vector | 4h |

### TUCs Removed
| TUC ID | Name | Reason |
|---|---|---|

## Effort Estimate

| Category | Hours | Notes |
|---|---|---|
| TUC development | 6 | New Instagram sync sub-workflow |
| Testing + SIT | 3 | Validate Reel data → embedding pipeline |
| Documentation update | 3 | Update ops guide, creator recipe, tracker columns |
| **Total** | **12** | |

## Price Adjustment

☐ Included in current subscription
☒ One-time fee: ₹15,000
☐ Monthly increase: +₹2,000/mo (monitoring Reel API quota)
☐ Deferred to next SOW

## Timeline Impact

| Milestone | Original Date | Revised Date |
|---|---|---|
| Build complete | N/A | Week 2 |
| Demo | N/A | Week 3 |
| Go-live | N/A | Week 3 |

## Risks

- Instagram Basic Display API may deprecate — need fallback to manual Reel URL scrape
- Reel data without public API means manual paste for each creator (scales poorly beyond 50 creators)
- Need to ensure Reel engagement metrics are normalized (viral outliers don't skew embeddings)

## Influencer-Specific Examples

| CO ID | Request | Typical Effort | Typical Price |
|---|---|---|---|
| CO-MIR-001 | Add Instagram Reel data to creator sourcing (this) | L (12h) | ₹15,000 one-time + ₹2,000/mo |
| CO-MIR-002 | Add automated contract generation for new creators | M (8–10h) | ₹12,000 one-time |
| CO-MIR-003 | Modify Telegram approval to include Reel preview | S (4–6h) | ₹8,000 one-time |

## Sign-Off

**Client:** I approve the above change.

☐ Approved
☐ Changes requested (see comments)

Client name: ________________________ (Sanika / Satvik)
Date: ________________________

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
