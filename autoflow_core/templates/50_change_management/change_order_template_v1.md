# Change Order Template — v1.0

> In-scope expansions need a lightweight written record (not a full SOW).
> Aurora bot can draft a CO from a request transcript.

---

**CO ID:** `CO-{{ClientCode}}-{{NNN}}`
**Client:** `{{Client_Name}}`
**Date:** `{{YYYY-MM-DD}}`
**Version:** `v{{X}}`

## Original BRW Reference

Original BRW: `{{BRW_ID}}` (v{{X}} — dated {{YYYY-MM-DD}})

## Requested Change

**Change description:**
```
{{Plain language description of what changed and why}}
```

**Trigger for change:**
☐ Client requested during biweekly cadence
☐ New requirement discovered during Build phase
☐ Bug fix that expanded into new functionality
☐ External API/process change required adaptation

## Impact Assessment

### TUCs Added
| New TUC ID | Name | Est. Hours | Robustness |
|---|---|---|---|
| TUC-{{ID}} | {{Name}} | {{Hrs}} | L{{1/2/3}} |

### TUCs Modified
| TUC ID | Name | Change | Est. Hours |
|---|---|---|---|
| TUC-{{ID}} | {{Name}} | {{Description of change}} | {{Hrs}} |

### TUCs Removed
| TUC ID | Name | Reason |
|---|---|---|

## Effort Estimate

| Category | Hours | Notes |
|---|---|---|
| TUC development | {{N}} | |
| Testing + SIT | {{N}} | |
| Documentation update | {{N}} | |
| **Total** | **{{N}}** | |

## Price Adjustment

☐ Included in current subscription
☐ One-time fee: ₹{{Amount}}
☐ Monthly increase: +₹{{Amount}}/mo
☐ Deferred to next SOW

## Timeline Impact

| Milestone | Original Date | Revised Date |
|---|---|---|
| Build complete | {{Date}} | {{Date}} |
| Demo | {{Date}} | {{Date}} |
| Go-live | {{Date}} | {{Date}} |

## Risks

- {{Risk 1}}
- {{Risk 2}}

## Sign-Off

**Client:** I approve the above change.

☐ Approved
☐ Changes requested (see comments)

Client name: ________________________
Date: ________________________

---

_Master template: `autoflow_core/templates/50_change_management/change_order_template_v1.md`_
_Last validated against engine v9 — 2026-05-19_
