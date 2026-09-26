# BRW — Business Requirements Workbook — v1.0

> Companion document for the `.xlsx` Business Requirements Workbook.
> Formal client-signed artefact for Plan-phase exit. Structured, not prose.

---

## Tabs

### Tab 1: Cover
- Client name
- Date
- Consultant name
- Version
- Sign-off cell (client types name + date to approve)

### Tab 2: PBO List
| PBO ID | PBO Name | Priority (High/Med/Low) |
|---|---|---|
| PBO-1 | Increase Revenue | High |

### Tab 3: PBUC List (per PBO)
| PBO ID | PBUC ID | PBUC Name | Priority |
|---|---|---|---|
| PBO-1 | PBO-1.1 | Get more qualified leads | High |

### Tab 4: Proposed TUC List (mapped to vertical blueprint)
| TUC ID | TUC Name | PBUC ID | Trigger | Est. Hours | Robustness |
|---|---|---|---|---|---|
| TUC-1.1a | LinkedIn Scrape → CRM | PBO-1.1 | Webhook | 6 | L2 |

### Tab 5: Data Sources & Schemas
| TUC ID | Source System | Data Fields (comma-sep) | Schema Doc Link |
|---|---|---|---|
| TUC-1.1a | LinkedIn Sales Nav | name, title, company, linkedin_url | link to WDD |

### Tab 6: Success Metrics
| TUC ID | Metric | Target | Measurement Method |
|---|---|---|---|
| TUC-1.1a | Time from trigger to email sent | < 2 min | n8n execution log |

### Tab 7: Out-of-Scope
- {{Anything explicitly not included}}

### Tab 8: Deployment Model Choice
☐ Managed Platform (monthly subscription)
☐ On-Prem / Self-Hosted (one-time setup + retainer)

### Tab 9: Pricing & Timeline
| Item | Amount | Timeline |
|---|---|---|
| Setup fee | {{amount}} | Week 1 |
| Monthly subscription | {{amount}} | Ongoing |

### Tab 10: Risks & Assumptions
- {{Assumption 1}}
- {{Risk 1 with mitigation}}

### Tab 11: Sign-Off
Client name: `{{ name }}`
Date: `{{ date }}`
Reply with "APPROVED" to the sign-off email.


_Template file: `autoflow_core/templates/10_plan_phase/brw_business_requirements_workbook_v1.xlsx`_
_Last validated against engine v9 — 2026-05-19_
