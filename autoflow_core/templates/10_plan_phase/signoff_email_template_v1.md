# Sign-Off Email Template — v1.0

> Standardised email wording for the mandatory sign-off gate.
> Per `autoflow_plan.md §2.2` and `§3.1`: client must reply with "APPROVED" before Build phase starts.

---

**Subject:** `[{{Client_Name}}] Sign-off required: {{Artifact_Name}} v{{Version}} — please reply with "APPROVED"`

**Body:**

Hi {{Client_Contact_Name}},

Following our discussion, please find the {{Artifact_Name}} attached / linked below:

**What's included:**
- {{Item 1 — e.g., PBOs and PBUCs identified for your business}}
- {{Item 2 — e.g., Proposed TUCs (workflows) with descriptions}}
- {{Item 3 — e.g., Data schema for each workflow}}
- {{Item 4 — e.g., Success criteria for each workflow}}

**Version:** {{Version}}
**Date:** {{Date}}

**To approve:** Please reply to this email with the word **"APPROVED"**.

If you have any changes or questions, please reply with your feedback and I'll revise.

**What happens next:**
Once approved, our team will begin building the {{N}} workflows. You'll hear from us within {{X business days}} with a demo invitation.

Best,
{{Consultant_Name}}
{{Company}}

---

_Master template: `autoflow_core/templates/10_plan_phase/signoff_email_template_v1.md`_
_Last validated against engine v9 — 2026-05-19_
