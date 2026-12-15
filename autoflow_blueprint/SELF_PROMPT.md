# Self-prompt used for this build

Build one zip that Claude Code can unpack, install into any n8n (Render + Supabase first, laptop Docker or Oracle as fallback) and customise per client. Credentials are added later; no fake values.

1. Workflows come from a Python builder (blueprint/), never hand-written JSON. Names follow docs/naming in README.
2. Every MAIN: START HERE note, one Config node with every setting, kill switch, dry_run true.
3. One sticky note per stage, left to right, placed and checked by the canvas skill's scripts.
4. MAIN path (shown in a demo) and ALT paths (built, off until credentials exist) are labelled in node names and folders.
5. Adapters so a new platform is one new branch: intake (form, email, WhatsApp, Telegram, any webhook), records (Data Tables, Supabase, Google Sheets, any API), alerts (Telegram, Slack, email, webhook), replies (email, WhatsApp, SMS, Telegram, webhook), AI (OpenAI-compatible local or keyed, Anthropic).
6. Sub-workflow and table ids are tokens the installer resolves.
7. Approval through an n8n form link, so it works from any chat app; test mode approves automatically for replays.
8. Datasets: rule-based for 6 industries, AI-made for any new industry, same replay and score commands.
9. Client onboarding templates in Google Drive, written to be filled in on a call.
10. Ship in batches; report what is not done.
