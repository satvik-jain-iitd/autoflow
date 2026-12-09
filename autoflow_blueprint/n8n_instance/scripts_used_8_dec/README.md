# Scripts used on 8 Dec 2026 (kept as a record)

These are the exact scripts that read and tidied the live n8n server on 8 Dec 2026. They are here so the method can be checked. They are not a tool: the folder paths inside point to the session they ran in (`/home/claude/...`), so change those before any reuse.

| Script | What it did |
|---|---|
| `n8n_api.py` | Small helper for the n8n public API. Reads `N8N_API_KEY` from a file each time and never prints it. |
| `label_audit.py` | Read only. Counted default-named nodes and canvas notes per workflow. |
| `digest.py` | Read only. Printed a short digest of each workflow to write its description from. |
| `apply_tags.py` | Put project and role tags on 180 workflows and read each one back. |
| `apply_desc_inactive.py` | Wrote descriptions on the 44 inactive workflows and moved 5 inactive GoServe DEV copies. |
| `apply_desc_active.py` | Wrote descriptions on live workflows, one at a time, with a check after each. |

Know before reuse: through the public API, any update to a LIVE workflow makes n8n publish it again (n8n 2.34.6). See the audit, section 9.
