# New SOW — SOW-MIR-002 — Phase 2: UGC Repurposing Pipeline — v1.0

> Big new request: UGC repurposing pipeline for Miraya Media House.
> Builds on current PBO 1–3. Expands into PBO 5 (Content Scaling).

---

**SOW ID:** `SOW-MIR-002`
**Client:** Miraya Media House
**Date:** June 2026
**Version:** v1.0

---

## Cover

| Field | Value |
|---|---|
| Client name | Miraya Media House |
| SOW title | Phase 2 — UGC Repurposing Pipeline (PBO 5.1) |
| Consultant | Satvik |
| CS Manager (post-handoff) | {{CS_Manager_name}} |
| Dates | Start: July 2026 — End: July 2026 |
| Original BRW ref | `BRW-MIR-001` (v1.0) |

## Executive Summary

Miraya Media House currently manages creator outreach and campaign approvals via automation (PBO 1–3). The next logical expansion is a UGC (User-Generated Content) repurposing pipeline that auto-transcribes, clips, and schedules creator video content across short-form platforms. This SOW covers building PBO 5.1: transcript → repurpose → schedule. Estimated 3-week delivery.

## Background

Current gap analysis shows Miraya's creators produce long-form video content (YouTube, Instagram Reels) that goes to waste after the initial post. There is no automated pipeline to:
- Transcribe video content
- Extract highlight clips
- Repurpose into short-form (Reels, Shorts, TikTok)
- Schedule across platforms via Postiz

This SOW fills that gap by adding PBO 5 (Content Scaling) to Miraya's automation stack.

## Proposed PBOs / PBUCs / TUCs

| PBO ID | PBO Name | PBUC ID | PBUC Name | TUC ID | TUC Name | Est. Hours |
|---|---|---|---|---|---|---|
| PBO-5 | Content Scaling | PBO-5.1 | UGC Repurposing | TUC-5.1a | Ingest Raw Video, Transcribe, Generate Captions | 12 |
| PBO-5 | Content Scaling | PBO-5.1 | UGC Repurposing | TUC-5.1b | Generate Short-Form Clips + Schedule via Postiz | 10 |

**Total: 22 development hours across 2 TUCs**

### TUC-5.1a: Video Ingest + Transcription

- Trigger: New video URL pasted into 18-column tracker (or webhook)
- Preprocessing: Download video → audio extraction → local diarization via Ollama/OpenAI Whisper
- Output: SRT captions, full transcript text, key timestamps
- Storage: MongoDB `mir.content.transcripts`
- Failover: If Whisper unavailable, fallback to OpenAI Whisper API

### TUC-5.1b: Clip Generation + Scheduling

- Input: Transcript with timestamps from TUC-5.1a
- AI step: Identify top-3 highlight segments (engagement score each)
- Output: FFmpeg clip extraction → Postiz schedule with optimized posting times
- Platform targets: Instagram Reels, YouTube Shorts, LinkedIn Video
- Approval: Sanika reviews clips via Telegram before scheduling (human-in-loop maintained)

## Pricing Models

### Option A: Managed Subscription (One-Time Setup + Monthly)

| Item | Amount | Notes |
|---|---|---|
| One-time setup fee | ₹ 75,000 | Covers discovery + build for 2 TUCs (22h dev) |
| Monthly subscription | ₹ 15,000/mo | Ongoing support, monitoring, maintenance, API costs |
| Additional TUCs (post-launch) | ₹ 25,000/TUC | Per change order |
| **Total year 1** | **₹ 2,55,000** | Setup + 12 months subscription |

### Option B: Per-Campaign Fee

| Item | Amount | Notes |
|---|---|---|
| Campaign setup | ₹ 25,000 | One-time per campaign |
| Per-video processing | ₹ 500/video | Covers transcription + clip generation |
| Per-platform scheduling | ₹ 200/platform | Postiz scheduling per platform |

## Deployment Model

☒ **Managed Platform** — Monthly subscription, hosted on our infrastructure (Oracle VM)
☐ **On-Prem / Self-Hosted** — Deployed on client's infrastructure

## Success Criteria (Influencer KPIs)

| TUC ID | Success Metric | Target |
|---|---|---|
| TUC-5.1a | Transcription accuracy (word error rate) | < 10% |
| TUC-5.1b | Clips generated per video | > 3 clips |
| TUC-5.1b | End-to-end time (video ingest → Postiz scheduled) | < 4 hours |
| TUC-5.1b | Sanika approval rate of auto-generated clips | > 80% |

## Timeline

| Phase | Milestone | Target Date |
|---|---|---|
| Plan | BRW signed for PBO 5.1 | Week 1 (Jul 1) |
| Build | TUC-5.1a + 5.1b built + SIT passed | Week 2 (Jul 11) |
| Educate | Training + UAT completed | Week 3 (Jul 18) |
| Go-Live | Production deployment | Week 3 (Jul 21) |
| Empower | Handoff to CS | Week 4 (Jul 25) |
| QBR 1 | First quarterly review | Month 3 (Sep 2026) |

## Out-of-Scope (Explicitly Excluded)

- Multi-language translation / localization (requires HeyGen API — future SOW)
- AI-generated voiceover or lip-sync
- Manual video editing or creative services
- Legal review of repurposed content (rights clearance)
- Platform-specific formatting beyond what FFmpeg handles

## Assumptions

- Client will provide raw video files via Google Drive or direct URL
- Client has valid Postiz API credentials (already deployed in current stack)
- FFmpeg can be installed on Oracle VM (ARM64 — needs aarch64 build)
- OpenAI Whisper API quota sufficient for transcription load (est. 20 videos/month)
- No Instagram Reels API limitations on auto-posting (Postiz handles this)

## Terms

- Payment: Net 15
- Cancellation: 30 days notice
- Data ownership: Client retains all data (including transcripts and clips)
- SLA: P0 < 4h, P1 < 24h (business hours)
- FFmpeg processing runs on Oracle VM (80.225.198.184 — ARM64, 24GB RAM, 4 OCPUs)

## Sign-Off

**Client:** I have read and agree to the terms above.

Client name: ________________________ (Satvik / Sanika)
Title: ________________________
Date: ________________________

---

## CS Handoff Hook

After sign-off:
1. New project shell created: `clients/MIR/sow-002/`
2. CS Manager assigned in tracker
3. Kickoff scheduled per timeline above
4. Credentials needed: OpenAI Whisper API, FFmpeg ARM64 binary for Oracle VM
5. Postiz API already configured — add new scheduling templates for Reels/Shorts

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
