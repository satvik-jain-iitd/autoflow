# Pre-Demo Runbook — v1.0

> The demo always breaks because creds expire or test data drifts.
> Run this 60 minutes before the demo. No exceptions.

---

## T-60 Checks (One Hour Before)

### Credentials
- [ ] All OAuth tokens valid (test: open n8n → workflow → test step)
- [ ] Sandbox credentials active (not expired)
- [ ] Email service: send a test email to yourself
- [ ] Slack: post test message to target channel
- [ ] Any API keys: quick curl test

### Sandbox Data
- [ ] Synthetic data seeded (check MongoDB: `db.sit.<client>.count()`)
- [ ] No stale data from previous demo runs
- [ ] Trigger payloads prepared (file open on desktop)

### Infrastructure
- [ ] n8n instance reachable (https://n8n.linkright.in)
- [ ] All workflows in "Active" state
- [ ] Execution history shows recent success (not errors)
- [ ] Screen recording software ready (Loom, QuickTime, etc.)
- [ ] Screen sharing tested (Zoom/Meet/Teams)
- [ ] Backup internet connection available (phone hotspot)

## T-15 Checks

- [ ] Workflows manually triggered once → confirmed successful execution
- [ ] Screen sharing started (share the right monitor/window)
- [ ] All browser tabs open and ready:
  - n8n workflow list (filtered by client tag)
  - SIT evidence / execution logs
  - Demo deck (presenter view)
- [ ] Notifications silenced (Slack, email, calendar)
- [ ] Water bottle + phone on silent

## In-Demo Escape Hatches

| If this happens... | ...do this | Slide to skip to |
|---|---|---|
| Workflow fails on live trigger | "Let me show you a successful run from earlier" | SIT results slide |
| Credential error | "This is a sandbox cred that rotates — production won't have this issue" | Infrastructure slide |
| Network lag / slow execution | "It's usually under 2 seconds — let me show you the logs" | Execution logs screenshot |
| Client asks unrelated question | "Great question — let me note that for our next session" | Park in parking lot |
| Client seems lost | "Let me walk through this more simply..." | Training deck slide 3 |

## Post-Demo Cleanup
- [ ] Send thank-you email within 2 hours
- [ ] Log any questions that came up (→ BRW parking lot or new TUC)
- [ ] Reset sandbox data for next demo

---

_Master template: `autoflow_core/templates/20_build_phase/pre_demo_runbook_v1.md`_
_Last validated against engine v9 — 2026-05-19_
