# CREDENTIALS.md — Miraya Media House

This document lists the essential credentials used by the AutoFlow system. 

**STRICT SECURITY RULE**: This document contains only Credential IDs and metadata. **NEVER** store actual API keys, tokens, or passwords in this or any other documentation file.

---

## 1. Active Credentials

These IDs must be used when configuring n8n nodes or deployment scripts.

| Cred ID | Type | Name | # Workflows | Purpose |
|:---|:---|:---|:---|:---|
| `ZId1p3cgYHjx3EM3` | `mongoDb` | MongoDB account | 15 | Primary data storage (leads, drafts, logs). |
| `T8XHKGUOBWGEgp01` | `telegramApi` | telegram-sma-v2 | 9 | Aurora Command Router, founder alerts, and approvals. |
| `Rfh9NxfD35QgSVpw` | `serpApi` | Miraya SerpApi Key | 4 | Google/LinkedIn search for R1/R1b scouting. |
| `0xw98Me4cxVpnw7X` | `gmailOAuth2` | Klickbae8 Gmail | 3 | Sending outreach emails and monitoring replies. |
| `nooATe2brHQ30q1R` | `googleSheetsOAuth2Api` | gsheets-klickbae | 1 | Syncing leads and creator rosters to Google Sheets. |

---

## 2. Infrastructure Context

- **Environment**: Self-hosted n8n instance at `https://n8n.linkright.in`.
- **Database Access**: MongoDB is hosted on the Oracle VM (`80.225.198.184`). Access is restricted to the internal network or via SSH tunnel.
- **Project ID**: `IW9uQ1V084WZWfb2` (Satvik Jain personal project).

---

## 3. Deprecated / Expired Credentials

The following credentials are present in the system but should **not** be used for new workflows:

- **Cerebras Keys**: Status is **DEAD**. Note: These keys are stored directly in the `Config — LLM Pool` workflow (`EPYTY25cRxlz2MmK`) within a Set node, not in the global n8n credential store. They have been removed from the LLM Pool priority and replaced by Mistral/Gemini/Cohere.

---

## 4. Maintenance

To rotate credentials or check usage statistics:
1. Log in to the n8n UI.
2. Navigate to **Settings** -> **Credentials**.
3. Search by the **Name** or **Type** listed in the table above.

---

## 5. Cross-References
- [WORKFLOW_CATALOG.md](WORKFLOW_CATALOG.md) — Detailed list of workflows using these credentials.
- [DATA_MODEL.md](DATA_MODEL.md) — Information on the MongoDB collections accessed by the `mongoDb` credential.
- [OPS_RUNBOOK.md](OPS_RUNBOOK.md) — Procedures for rotating credentials during an incident.
