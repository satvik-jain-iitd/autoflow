# AutoFlow Templates — Master Index

> Single source of truth for all consulting-process artifact templates.
> Version-controlled alongside engine code. Per-client copies under `clients/<ClientCode>/`.

## Folder Structure

```
templates/
├── README.md                    ← this file
├── 00_engine_standards/         ← cross-phase standards (blueprints, rules, guidelines)
├── 10_plan_phase/               ← discovery → signed-off Workflow Design Document
├── 20_build_phase/              ← unit test → SIT → demo deck
├── 30_educate_phase/            ← training → ops guide → UAT
├── 40_empower_phase/            ← go-live → support → evals → hardening
├── 50_change_management/        ← change orders → new SOW
└── 60_customer_success/         ← handoff → cadence → QBR → scorecard
```

## Versioning Rules

- Master template version: `v1.0`, `v1.1`, `v2.0` (semantic-lite)
- Per-client instantiated copy: `<prefix>_<artifact>_<ClientCode>_v<X>.<ext>`
  - e.g., `02_brw_MMH_v1.xlsx`
- `v1` = approved master. `v1.1` = small revision. `v2` = re-signed major change.
- Footer on every template: `Last validated against engine vX — YYYY-MM-DD`

## How to Instantiate a Template for a Client

1. Copy master template from `autoflow_core/templates/<phase>/` to `clients/<ClientCode>/<phase_artifacts>/`
2. Rename per naming convention above
3. Replace placeholders (wrapped in `{{double_curly_braces}}`)
4. Update version suffix
5. Commit both master (if changed) and instantiated copy

## Template Lifecycle

- Sprint 1 — Plan-phase foundation (#3, #4, #5, #6, #8, #9, #10)
- Sprint 2 — Build-phase rigor (#1, #11, #12, #13, #14)
- Sprint 3 — Educate + Hardening (#21, #15, #16, #17)
- Sprint 4 — Go-Live + Empower (#18, #19, #20, #24)
- Sprint 5 — Change + CS (#22, #23, #25, #26, #27, #28, #2, #7)
- Sprint 6 — Engine drafters (deferred)

## Audit

- Quarterly: verify templates are in sync with engine behaviour
- `template_diff.py` reports drift per client vs master
- Each template has `Last validated against engine vX` footer

---

_Part of the Miraya AutoFlow template suite. Plan at `clients/Miraya_Media_House/docs/process_templates_plan.md`._
