# AutoFlow Error Log & Root Cause Analysis

## [2026-05-23] BUG-001: .env Key Loading Failure
- **Symptom:** `os.getenv('SERPAPI_KEY')` returned `None` despite key being present in `.env`.
- **Root Cause:** The `run_shell_command` used to append the key inserted a literal `\n` string prefix and had formatting issues that prevented `python-dotenv` from parsing the key-value pair correctly.
- **Permanent Fix:** Used a robust `sed` and `grep` cleanup script to normalize `.env` line endings and ensure keys start on fresh lines without escape characters.

## [2026-05-23] BUG-003: Webhook HTTP Method Mismatch
- **Symptom:** `POST` requests to `miraya-serpapi-discovery` return 404/Method Not Allowed even when the workflow is active.
- **Root Cause:** The `n8n-nodes-base.webhook` node defaults to `GET` if `httpMethod` is not explicitly defined in the JSON. Even after updating via API, n8n's listener may remain cached on the old method until a manual UI save or a path change occurs.
- **Workaround:** Explicitly set `httpMethod: 'POST'` in the generator and deployment scripts. Change the path to force a listener refresh.
\n\n
