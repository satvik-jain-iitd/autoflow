# OPS_RUNBOOK.md — Miraya Media House

This document provides exact commands and procedures for maintaining the AutoFlow system and recovering from common incidents.

---

## 1. Core Infrastructure Access

### Server Access (Oracle VM)
The system runs on an Oracle ARM VM (`80.225.198.184`).
- **Command**: `ssh -i ~/.ssh/oracle_new opc@80.225.198.184` (or `ssh oracle` via `~/.ssh/config` alias)
- **User**: `opc` (Oracle Linux default)

### Database Access (MongoDB)
- **Host**: `localhost:27017` (on VM)
- **Access**: External access requires an SSH tunnel: `ssh -L 27017:localhost:27017 ...`
- **Database**: `autoflow`

### Orchestrator (n8n)
- **UI**: [https://n8n.linkright.in](https://n8n.linkright.in)
- **API Base**: `/api/v1`
- **Key Path**: `~/Desktop/Secrets/autoflow/.env` (`N8N_API_KEY`)

---

## 2. Standard Deployment & Restart

### Programmatic Patching
To update a workflow safely without manual UI editing:
1. Prepare a Python script following the **Deactivate -> PUT -> Activate** pattern.
2. Include the **IPv4 DNS Patch** in the script:
   ```python
   import socket
   orig = socket.getaddrinfo
   def patched(*args, **kwargs):
       return [r for r in orig(*args, **kwargs) if r[0] == socket.AF_INET]
   socket.getaddrinfo = patched
   ```
3. Run the script: `python3 /tmp/patch_workflow_xyz.py`

### VM Process Management (Ollama/Services)
If local models or the stack need a restart:
- **Docker Compose**: `cd autoflow_core/infra && docker-compose restart`
- **Ollama (local models)**: `systemctl restart ollama`

---

## 3. Incident History & Recovery (2026-06-05/06)

| # | Symptom | Root Cause | Fix Procedure / Command |
|:---:|:---|:---|:---|
| 1 | R1/R1b Scouts producing 0 leads. | RSS feeds dead/blocked (Inc42/Entrackr). | Replaced RSS chain with 6-node SerpAPI niche search pipeline. |
| 2 | R2-Drafter failing to find leads. | Invalid MongoDB syntax in query + TZ mismatch. | Patched query (limit in options) + set TZ to `Asia/Kolkata`. |
| 3 | R3-ReplyTracker drops all replies. | Gmail header case-sensitivity + field mismatch. | Patched `Filter_RepliesOnly` to use `id`/`threadId` detection. |
| 4 | Observability logs missing (404). | `SUB-obs-log` webhook used GET instead of POST. | Updated webhook trigger to `POST` method. |
| 5 | Obs events stored as mangled JSON. | `JSON.stringify` used as key name in Mongo node. | Rebuilt `obs_events` collection with queryable fields. |
| 6 | AI workflows stuck / empty output. | Cerebras keys dead and hard-pinned in workflows. | Removed hard-pins; defaulted to pool (Mistral-first). |
| 7 | TUC1.1a Hourly ingest failing. | RSS connection drop kills entire run. | Added node-level retry and error-tolerance (Ignore Error). |
| 8 | LegacyInc42 producing junk data. | Score node replaced lead data + sink was a stub. | Rebuilt using `paired-item` to recover data; configured sink. |
| 9 | TUC1.1e inserting `url=null`. | Property path mismatch in parsing node. | Rebuilt parse node + switched to MongoDB Upsert on `url`. |
| 10 | Dashboard/KPI reports silently empty. | Mongo 0-result kills downstream chain execution. | Enabled `alwaysOutputData=true` on all Mongo Find nodes. |
| 11 | Hot Reply Alert failing (Bad Request). | UAT test payload missing `chat_id`. | Added fallback `chat_id` (`-1003399716516`) in build node. |

---

## 4. Monitoring & Triage

### Daily Health Dashboard
- **Frequency**: 09:00 IST daily via Telegram.
- **Triage Steps**:
    1. Check **Health Icon**: 🟢 (Good), 🟡 (Warning), 🔴 (Critical).
    2. If 🔴: Check `obs_events` collection for error messages.
    3. Verify n8n execution log for the failing TUC ID.

### Emergency Rollback
If a patch breaks a workflow:
1. Locate the backup JSON in `clients/Miraya_Media_House/deployed_workflows/_backups_2026-06-05/`.
2. `PUT` the backup JSON to the n8n API via script or manual import.

---

## 5. Cross-References
- [WORKFLOW_CATALOG.md](WORKFLOW_CATALOG.md) — Map of TUC IDs and purposes.
- [DATA_MODEL.md](DATA_MODEL.md) — Field names for manual database inspection.
- [CREDENTIALS.md](CREDENTIALS.md) — Inventory of credential IDs.
