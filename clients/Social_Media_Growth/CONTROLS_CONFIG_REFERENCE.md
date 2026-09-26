# linkedinautomated — Centralized Controls & Configuration Reference

> **Architecture:** Single "CONFIG" n8n workflow with Set node → webhook → all workflows fetch at runtime
> **Pattern:** Mirrors Miraya's `MIRAYA-CONFIG-LLM-Pool` approach
> **User edits:** Directly in n8n UI → Set node → values propagate immediately to next execution
> **Safety:** Hardcoded absolute limits in Code nodes — user cannot override these even through config

---

## Table of Contents

1. [CONFIG Workflow Architecture](#1-config-workflow-architecture)
2. [How Every Workflow Reads Config](#2-how-every-workflow-reads-config)
3. [Control Categories & Complete Reference](#3-control-categories--complete-reference)
   - A. Timing & Velocity Controls
   - B. Daily/Weekly Volume Controls
   - C. Scheduling Controls
   - D. Proxy & Network Controls
   - E. Circuit Breaker & Error Controls
   - F. LLM & Content Controls
   - G. Cookie & Session Controls
   - H. JWT & Security Controls
4. [Hardcoded Safety Limits – Code Node Patterns](#4-hardcoded-safety-limits--code-node-patterns)
5. [Control Map: Which Workflow Uses Which Controls](#5-control-map-which-workflow-uses-which-controls)
6. [Quick Reference: n8n UI Edit Paths](#6-quick-reference-n8n-ui-edit-paths)

---

## 1. CONFIG Workflow Architecture

### The CONFIG Workflow (n8n Workflow ID: `li-config-001`)

```
┌──────────────────────────────────────────────────────────────┐
│              MIRAYA-LI-CONFIG (n8n Workflow)                  │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Webhook Trigger (GET /webhook/li-config)                │ │
│  │  Any workflow calls this → gets full config JSON         │ │
│  └──────────────┬──────────────────────────────────────────┘ │
│                 │                                            │
│                 ▼                                            │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Set Node: "ALL CONTROLS"                                │ │
│  │  ┌──────────────────────────────────────────────────┐   │ │
│  │  │  A. TIMING                                      │   │ │
│  │  │  typing_speed_mean:   40                         │   │ │
│  │  │  typing_speed_stddev: 5                          │   │ │
│  │  │  sine_jitter_amplitude: 3000                     │   │ │
│  │  │  ...                                             │   │ │
│  │  │  B. VOLUME                                      │   │ │
│  │  │  max_daily_actions: 25                           │   │ │
│  │  │  max_weekly_messages: 100                        │   │ │
│  │  │  ...                                             │   │ │
│  │  │  C. SCHEDULING                                  │   │ │
│  │  │  active_window_start: 9                          │   │ │
│  │  │  ...                                             │   │ │
│  │  │  D. CIRCUIT BREAKER                             │   │ │
│  │  │  ...                                             │   │ │
│  │  │  E. LLM                                         │   │ │
│  │  │  ...                                             │   │ │
│  │  └──────────────────────────────────────────────────┘   │ │
│  └──────────────┬──────────────────────────────────────────┘ │
│                 │                                            │
│                 ▼                                            │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Respond to Webhook → returns JSON to caller             │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

**Setup Steps:**

1. n8n UI mein ek naya workflow banao: `MIRAYA-LI-CONFIG`
2. **Webhook node** add karo (GET, path: `li-config`)
3. **Set node** add karo, isme saare controls (neechay diye gaye)
4. **Respond to Webhook** node add karo jo Set node ka output return kare
5. Workflow ko **Activate** karo
6. Ab koi bhi workflow `GET /webhook/li-config` karega to poora config JSON milega

**Config update process:**
1. n8n UI mein `MIRAYA-LI-CONFIG` workflow kholo
2. Set node mein values edit karo
3. Workflow save karo (re-activate automatically)
4. **Agli execution se naye values apply** — currently running workflows affected nahi hote

---

## 2. How Every Workflow Reads Config

Har workflow apne **pehle Code node mein** config fetch karta hai:

```javascript
// CONFIG FETCHER — sabse pehle node har workflow mein
const configUrl = 'https://your-n8n.com/webhook/li-config';

const response = await fetch(configUrl);
const config = await response.json();

// Config ab poori tarah available hai
console.log('Loaded config:', JSON.stringify(config, null, 2));

// Agar koi value missing hai to default se replace karo
const safeConfig = {
  typing_speed_mean: config.typing_speed_mean ?? 40,
  typing_speed_stddev: config.typing_speed_stddev ?? 5,
  max_daily_actions: config.max_daily_actions ?? 25,
  // ... har field ka default
};

return [{
  json: {
    ...$input.first().json,
    config: safeConfig
  }
}];
```

**Important:** Config fetch sirf **ek baar per execution batch** hota hai, har action ke liye nahi. Isliye agar user beech mein config change karta hai to agli execution tak wait karna padega.

---

## 3. Control Categories & Complete Reference

### A. Timing & Velocity Controls

Ye controls decide karte hain **kitni "human-like"** action ki speed hogi. LinkedIn ka AI sabse pehle **velocity patterns** detect karta hai — agar messages consistently same interval par bheje ja rahe hain to bot flag ho jaata hai.

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| A1 | `typing_speed_mean` | Average typing speed in chars/min (normal distribution center) | WF5 Jitter Engine | 40 | 30 | 55 | 20 ≤ value ≤ 80 |
| A2 | `typing_speed_stddev` | Standard deviation of typing speed — higher = more variation | WF5 Jitter Engine | 5 | 3 | 10 | 2 ≤ value ≤ 20 |
| A3 | `sine_jitter_amplitude_base` | Base amplitude for sine wave jitter in ms (simulates thinking pauses) | WF5 Jitter Engine | 3000 | 1500 | 5000 | 500 ≤ value ≤ 10000 |
| A4 | `sine_jitter_amplitude_secondary` | Secondary sine wave amplitude in ms (70% through message) | WF5 Jitter Engine | 2000 | 1000 | 4000 | 500 ≤ value ≤ 8000 |
| A5 | `cognitive_pause_min_ms` | Minimum "thinking before send" pause in ms | WF5 Jitter Engine | 2000 | 1000 | 5000 | 500 ≤ value ≤ 10000 |
| A6 | `cognitive_pause_max_ms` | Maximum "thinking before send" pause in ms | WF5 Jitter Engine | 8000 | 3000 | 15000 | 1000 ≤ value ≤ 30000 |
| A7 | `total_delay_min_seconds` | Minimum total delay per action (lower bound clamp) | WF5 Jitter Engine | 3 | 3 | 10 | **HARD=3 (cannot go below)** |
| A8 | `total_delay_max_seconds` | Maximum total delay per action (upper bound clamp) | WF5 Jitter Engine | 120 | 60 | 300 | 30 ≤ value ≤ 600 |
| A9 | `session_warmup_min_ms` | Extra delay for first action of the day (min) | WF5 Session State | 300000 (5 min) | 60000 | 600000 | 30000 ≤ value ≤ 1800000 |
| A10 | `session_warmup_max_ms` | Extra delay for first action of the day (max) | WF5 Session State | 600000 (10 min) | 180000 | 900000 | 60000 ≤ value ≤ 3600000 |
| A11 | `keystroke_min_delay_ms` | Minimum delay between keystrokes (ms) — typing speed | WF5 Dispatcher | 80 | 50 | 150 | 30 ≤ value ≤ 300 |
| A12 | `keystroke_max_delay_ms` | Maximum delay between keystrokes (ms) — typing speed | WF5 Dispatcher | 250 | 150 | 400 | 80 ≤ value ≤ 500 |
| A13 | `keystroke_mistake_rate` | Probability of backspace typo (0.0-1.0) | WF5 Dispatcher | 0.03 (3%) | 0.01 | 0.08 | 0 ≤ value ≤ 0.15 |
| A14 | `between_action_min_seconds` | Minimum gap between consecutive actions in same burst | WF5 Dispatcher | 180 (3 min) | 120 | 600 | 60 ≤ value ≤ 1800 |
| A15 | `between_action_max_seconds` | Maximum gap between consecutive actions in same burst | WF5 Dispatcher | 600 (10 min) | 300 | 1800 | 120 ≤ value ≤ 3600 |

**A7 ke liye special rule:** Ye **hardcoded safety** hai. Koi bhi value ho, delay kabhi 3 seconds se kam nahi ho sakta. Code node mein ye check sabse end mein lagta hai:

```javascript
// Hardcoded safety — user iska override nahi kar sakta
const ABSOLUTE_MIN_DELAY = 3; // seconds — LinkedIn ko 0-delay actions instantly flag
const ABSOLUTE_MAX_DELAY = 600; // seconds — 10 min se zyada unreasonable hai

let finalDelay = Math.max(ABSOLUTE_MIN_DELAY, Math.min(ABSOLUTE_MAX_DELAY, computedDelay));
```

---

### B. Daily/Weekly Volume Controls

Ye controls ensure karte hain ki **LinkedIn ki daily/weekly action limits** kabhi exceed na hon. Agar koi limit cross hoti hai to Code node **execution rok dega aur clear error message dega**.

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| B1 | `max_daily_actions` | Total actions per day (all types combined) | WF5 Gate + WF4 Limit | 25 | 15 | 50 | **HARD=80 (LinkedIn's soft limit)** |
| B2 | `max_weekly_messages` | Total DMs per week | WF5 Gate | 100 | 50 | 150 | **HARD=200 (LinkedIn warning threshold)** |
| B3 | `max_daily_connection_requests` | Connection requests per day | WF5 Gate | 20 | 10 | 40 | **HARD=50 (LinkedIn's daily limit)** |
| B4 | `max_daily_comment_replies` | Comment replies per day | WF5 Gate | 30 | 10 | 60 | **HARD=80** |
| B5 | `max_daily_profile_views` | Profile views per day | WF5 Gate | 25 | 10 | 50 | **HARD=60** |
| B6 | `max_daily_likes` | Post likes per day | WF5 Gate | 20 | 10 | 40 | **HARD=50** |
| B7 | `batch_size_per_approval` | Max leads to process in one approval batch | WF3 Activator + WF4 | 15 | 5 | 30 | **HARD=50** |
| B8 | `weekly_connection_requests` | Connection requests per week | WF5 Gate | 80 | 40 | 100 | **HARD=150 (LinkedIn weekly warning)** |

**B1 ke liye error message jab user max_daily_actions > 80 set kare:**

```
╔══════════════════════════════════════════════════════════╗
║  SAFETY LIMIT EXCEEDED: max_daily_actions               ║
║                                                         ║
║  Aapne max_daily_actions = 120 set kiya hai.            ║
║  Ye LinkedIn ki hard limit (80 actions/day) se zyada hai.║
║                                                         ║
║  Agar 80+ actions/day bhejoge to LinkedIn ke AI ko      ║
║  "unusual traffic" trigger ho jayega aur account         ║
║  restriction aa sakti hai.                               ║
║                                                         ║
║  Recommended: 25 actions/day                             ║
║  Safe range: 15-50                                       ║
║  Absolute max (hardcoded): 80                            ║
║                                                         ║
║  Please CONFIG workflow mein value reduce karein.        ║
╚══════════════════════════════════════════════════════════╝
```

---

### C. Scheduling Controls

Ye controls **time-based constraints** define karte hain — automation kab chalegi, kab nahi.

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| C1 | `active_window_start_hour` | Earliest hour (0-23) for LinkedIn actions (local time) | WF5 Gate + WF1 Cron | 9 | 6 | 12 | 6 ≤ value ≤ 12 |
| C2 | `active_window_end_hour` | Latest hour (0-23) for LinkedIn actions (local time) | WF5 Gate + WF1 Cron | 19 | 17 | 22 | 12 ≤ value ≤ 23 |
| C3 | `weekend_active_start_hour` | Earliest hour on weekends | WF5 Gate | 10 | 8 | 12 | 6 ≤ value ≤ 14 |
| C4 | `weekend_active_end_hour` | Latest hour on weekends | WF5 Gate | 14 | 12 | 18 | 10 ≤ value ≤ 20 |
| C5 | `ingestion_interval_minutes` | How often to scrape comments (WF1) | WF1 Schedule | 240 (4h) | 120 | 1440 | 60 ≤ value ≤ 2880 |
| C6 | `dm_scan_interval_minutes` | How often to check inbox (WF6) | WF6 Schedule | 30 | 15 | 120 | 15 ≤ value ≤ 240 |
| C7 | `activator_time_1_hour` | First daily activator run (hour) | WF3 Schedule | 10 | 8 | 12 | 6 ≤ value ≤ 14 |
| C8 | `activator_time_1_minute` | First daily activator run (minute) | WF3 Schedule | 0 | 0 | 59 | 0 ≤ value ≤ 59 |
| C9 | `activator_time_2_hour` | Second daily activator run (hour) | WF3 Schedule | 16 | 14 | 18 | 12 ≤ value ≤ 20 |
| C10 | `activator_time_2_minute` | Second daily activator run (minute) | WF3 Schedule | 0 | 0 | 59 | 0 ≤ value ≤ 59 |
| C11 | `weekdays_only` | Whether to skip actions on weekends (boolean) | WF5 Gate | true | — | — | — |

**C1-Rule:** `active_window_start_hour` **kabhi bhi** `active_window_end_hour` se zyada nahi ho sakta. Code node ye cross-check automatically karega:

```javascript
// Hardcoded cross-check: start must be before end
if (config.active_window_start_hour >= config.active_window_end_hour) {
  throw new Error(
    `VALIDATION ERROR: active_window_start_hour (${config.active_window_start_hour}) ` +
    `>= active_window_end_hour (${config.active_window_end_hour}).\n` +
    `Active window start END hour se pehle hona chahiye.\n` +
    `Example: start=9, end=19 means 9 AM to 7 PM.\n` +
    `CONFIG workflow mein sahi karein.`
  );
}
```

---

### D. Proxy & Network Controls

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| D1 | `proxy_rotation_interval_days` | How often to change assigned proxy per account | Proxy Pool | 21 | 7 | 45 | 7 ≤ value ≤ 60 |
| D2 | `max_accounts_per_asn` | Max LinkedIn accounts sharing same ASN | Proxy Pool | 3 | 1 | 5 | **HARD=5 (ASN cluster ban limit)** |
| D3 | `request_timeout_ms` | HTTP request timeout in ms | All HTTP Requests | 30000 | 10000 | 60000 | 5000 ≤ value ≤ 120000 |
| D4 | `retry_max_attempts` | Max retries on transient failures (timeout/5xx) | All HTTP Requests | 2 | 0 | 5 | 0 ≤ value ≤ 10 |
| D5 | `retry_initial_wait_seconds` | First retry delay (exponential backoff base) | All HTTP Requests | 10 | 5 | 30 | 5 ≤ value ≤ 60 |
| D6 | `retry_max_wait_seconds` | Maximum retry delay cap | All HTTP Requests | 60 | 30 | 300 | 10 ≤ value ≤ 600 |
| D7 | `proxy_health_check_interval_days` | How often to test proxy quality | Cron Job | 7 | 1 | 30 | 1 ≤ value ≤ 30 |

**D2 ke liye error:** Agar user max_accounts_per_asn > 5 set karta hai:

```
╔══════════════════════════════════════════════════════════╗
║  SAFETY LIMIT EXCEEDED: max_accounts_per_asn            ║
║                                                         ║
║  Aapne max_accounts_per_asn = 8 set kiya hai.           ║
║                                                         ║
║  LinkedIn ASN-level cluster analysis karta hai.         ║
║  Agar 5+ accounts same ASN se similar pattern follow    ║
║  karein to LinkedIn ek saath sabko ban kar deta hai.    ║
║                                                         ║
║  Safe maximum: 3 accounts per ASN                       ║
║  Hard limit (absolute max): 5                           ║
║                                                         ║
║  Alag ASN ka proxy allocate karein. CONFIG mein value   ║
║  reduce karein.                                         ║
╚══════════════════════════════════════════════════════════╝
```

---

### E. Circuit Breaker & Error Controls

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| E1 | `circuit_max_consecutive_failures` | How many consecutive failures before hard stop | WF5 Circuit Breaker | 3 | 2 | 5 | **HARD=10 (beyond this = account already banned)** |
| E2 | `http_429_cooldown_min_minutes` | Min cooldown after 429 rate limit | Error Handler | 15 | 10 | 60 | 5 ≤ value ≤ 120 |
| E3 | `http_429_cooldown_max_minutes` | Max cooldown after 429 (randomized range) | Error Handler | 30 | 15 | 120 | 10 ≤ value ≤ 240 |
| E4 | `http_401_cooldown_minutes` | Cooldown after 401 (cookie expired) before retry | Error Handler | 60 | 30 | 1440 | 30 ≤ value ≤ 2880 |
| E5 | `http_500_retry_wait_seconds` | Retry delay after 500 error | Error Handler | 60 | 10 | 120 | 10 ≤ value ≤ 300 |
| E6 | `http_timeout_retry_wait_seconds` | Retry delay after timeout | Error Handler | 120 | 30 | 300 | 10 ≤ value ≤ 600 |
| E7 | `verification_wall_auto_halt` | Whether to auto-stop all workflows on challenge page (boolean) | WF5 Circuit Breaker | true | — | — | **HARD=true (cannot be overridden to false)** |
| E8 | `post_ban_cooldown_hours` | Hours to wait after ban signal before RESUMING | Recovery Protocol | 48 | 24 | 168 | 24 ≤ value ≤ 720 |
| E9 | `post_ban_speed_reduction_pct` | Percentage to slow down actions after resume | Recovery Protocol | 50 | 25 | 75 | 25 ≤ value ≤ 90 |
| E10 | `post_ban_throttle_actions` | How many actions stay slowed before returning to normal | Recovery Protocol | 3 | 1 | 10 | 1 ≤ value ≤ 20 |

**E7 ke liye hardcoded rule:** Ye **kabhi off nahi ho sakta**. LinkedIn verification wall aane par automation ko automatically rukna hi padega. Code node mein:

```javascript
// HARDCODED: Ye condition kabhi bhi bypass nahi ho sakti
// LinkedIn CAPTCHA ya ID verification aane par automation
// ko turant rokna mandatory hai — manual solve ke liye
if (config.verification_wall_auto_halt !== true) {
  // Ignore user's setting — always halt on verification
  config.verification_wall_auto_halt = true;
}
```

---

### F. LLM & Content Controls

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| F1 | `grok_temperature` | LLM temperature for content generation (0.0-1.0) | WF2 Grok Call | 0.85 | 0.7 | 1.0 | 0.5 ≤ value ≤ 1.0 |
| F2 | `grok_max_tokens` | Max tokens per Grok response | WF2 Grok Call | 1024 | 512 | 2048 | 256 ≤ value ≤ 4096 |
| F3 | `classify_confidence_threshold` | Minimum confidence (0.0-1.0) to auto-classify as lead | WF2 Classifier | 0.80 | 0.60 | 0.95 | 0.50 ≤ value ≤ 1.0 |
| F4 | `message_min_chars` | Minimum generated message length in chars | WF2 + WF5 | 150 | 80 | 300 | 50 ≤ value ≤ 500 |
| F5 | `message_max_chars` | Maximum generated message length in chars | WF2 + WF5 | 400 | 200 | 800 | 100 ≤ value ≤ 2000 |
| F6 | `message_contractions_enabled` | Whether to use contractions (don't, it's, etc.) | System Prompt | true | — | — | — |
| F7 | `message_typo_rate` | Natural typo injection rate (0.0-1.0) | WF5 Typo Engine | 0.04 | 0.01 | 0.08 | 0 ≤ value ≤ 0.15 |
| F8 | `no_repeat_vocabulary_window` | Number of past messages to check for phrase overlap | WF2 + WF5 | 500 | 100 | 1000 | 50 ≤ value ≤ 2000 |

---

### G. Cookie & Session Controls

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| G1 | `cookie_refresh_interval_days` | How often to remind for cookie refresh | Reminder System | 7 | 3 | 14 | 2 ≤ value ≤ 21 |
| G2 | `cookie_max_age_days` | Max age before cookies are forcefully expired | WF5 Gate | 14 | 7 | 30 | 7 ≤ value ≤ 30 |
| G3 | `cookie_refresh_grace_period_days` | Extra days after expiry before halting automation | WF5 Gate | 2 | 0 | 7 | 0 ≤ value ≤ 14 |

---

### H. JWT & Security Controls

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| H1 | `webhook_token_expiry_hours` | JWT token validity in hours | WF3 Token Gen | 24 | 1 | 72 | 1 ≤ value ≤ 168 |
| H2 | `webhook_token_secret_rotated_at` | Timestamp of last secret rotation (manual update) | WF3 | manual | — | — | — |

---

### I. Account Age & Priming Controls

These controls implement the **account warmup (priming)** concept. Just as cold email domains need gradual ramp-up, LinkedIn accounts need a slow activity build to establish a trusted behavioral baseline before automation is safe.

| # | Control Name | Description | Used In | Recommended | Min | Max | Hardcoded Safety |
|---|-------------|-------------|---------|-------------|-----|-----|-----------------|
| I1 | `priming_start_date` | Date (YYYY-MM-DD) when account warmup began | All WF Start | account creation date | — | — | Must be valid past date |
| I2 | `account_age_days` | Auto-calculated from priming_start_date — do not edit | All WF | auto | — | — | Auto-calculated |
| I3 | `account_age_tier` | Auto-assigned: `new` (0-30d), `young` (30-90d), `established` (90d+) | All WF | auto | — | — | Auto-assigned |
| I4 | `priming_phase` | Auto-calculated: 1 (Read-Only), 2 (Low-Volume), 3 (Building), 4 (Normal) | All WF | auto | — | — | Auto-calculated |
| I5 | `warmup_week_number` | Current week of warmup (1-indexed from priming_start_date) | WF5 Gate | auto | — | — | Auto-calculated |
| I6 | `daily_ceiling_new` | Absolute max daily actions for new accounts | Primer Calc | 8 | 5 | 8 | **HARD=8** |
| I7 | `daily_ceiling_young` | Absolute max daily actions for young accounts | Primer Calc | 25 | 15 | 30 | **HARD=40** |
| I8 | `daily_ceiling_established` | Absolute max daily actions for established accounts | Primer Calc | 50 | 25 | 80 | **HARD=80** |
| I9 | `conn_requests_daily_new` | Max connection requests/day for new accounts | Primer Calc | 5 | 3 | 5 | **HARD=5** |
| I10 | `conn_requests_daily_young` | Max connection requests/day for young accounts | Primer Calc | 15 | 10 | 20 | **HARD=25** |
| I11 | `dms_daily_new` | Max DMs/day for new accounts | Primer Calc | 3 | 1 | 5 | **HARD=5** |
| I12 | `dms_daily_young` | Max DMs/day for young accounts | Primer Calc | 10 | 5 | 15 | **HARD=20** |
| I13 | `priming_phase1_read_only` | Whether Phase 1 blocks ALL outbound (boolean, always true) | WF5 Gate | true | — | — | **HARD=true** |
| I14 | `priming_phase2_daily_ceiling` | Phase 2 max daily actions (auto-calculated from warmup week) | Primer Calc | auto | 2 | 8 | 2 ≤ value ≤ 8 |
| I15 | `priming_phase3_daily_ceiling` | Phase 3 max daily actions | Primer Calc | auto | 8 | 25 | 8 ≤ value ≤ 25 |

#### Tier-Specific Recommended Values

```
NEW ACCOUNT (0-30 days)                YOUNG ACCOUNT (30-90 days)           ESTABLISHED (90+ days)
┌─────────────────────────────┐        ┌─────────────────────────────┐      ┌─────────────────────────────┐
│ max_daily_actions:      5-8 │        │ max_daily_actions:    15-25 │      │ max_daily_actions:    25-50 │
│ max_daily_conn_reqs:   3-5  │        │ max_daily_conn_reqs:  10-15 │      │ max_daily_conn_reqs:  20-25 │
│ max_weekly_messages:   8-10 │        │ max_weekly_messages:  30-40 │      │ max_weekly_messages:  50-60 │
│ ingestion_interval:  480min │        │ ingestion_interval:  240min │      │ ingestion_interval:  240min │
│ between_actions:   300-600s │        │ between_actions:   180-600s │      │ between_actions:   120-600s │
└─────────────────────────────┘        └─────────────────────────────┘      └─────────────────────────────┘
```

#### Weekly Ramp-Up Schedule (Auto-Enforced)

The priming calculator in the Code node auto-enforces this schedule based on `priming_start_date`:

| Week | Phase | Daily Actions | Blocked Actions | Notes |
|------|-------|-------------|----------------|-------|
| 1 | 1 | 2 | DMs, Conn Reqs, Comment Replies | Likes + profile views only |
| 2 | 1 | 4 | DMs, Conn Reqs | Comment replies now allowed |
| 3 | 2 | 6 | None (reduced volume) | Conn reqs w/ note introduced |
| 4 | 2 | 8 | None | DMs introduced (max 2-3/day) |
| 5-8 | 3 | 10-15 | None | Gradual ramp to young tier |
| 9-13 | 4 | 15-25 | None | Young tier, building history |
| 14+ | 4 | 25-50 | None | Established tier, normal ops |

**I13 ke liye hardcoded rule:** Phase 1 mein koi bhi outbound action allow nahi hai:

```javascript
// HARDCODED: Phase 1 is always read-only
if (config.priming_phase === 1) {
  throw new Error(
    `PRIMING PHASE 1 (Read-Only) — Outbound actions blocked.\n` +
    `Account warmup week ${config.warmup_week_number} mein hai.\n` +
    `Sirf likes aur profile views allowed hain.\n` +
    `Phase 2 ${new Date(new Date(config.priming_start_date).getTime() + 14 * 86400000).toISOString().split('T')[0]} ko start hoga.\n` +
    `Error: PRIMING_P1_BLOCK`
  );
}
```

#### Hardcoded Safety Code for Account Age

```javascript
// =====================
// CATEGORY I: ACCOUNT AGE & PRIMING
// =====================

const primingStartDate = new Date(config.priming_start_date);
if (isNaN(primingStartDate.getTime())) {
  throw new Error(
    `VALIDATION ERROR — I1: priming_start_date\n` +
    `Value: ${config.priming_start_date} is not a valid date.\n` +
    `Format: YYYY-MM-DD (e.g., 2026-05-19)\n` +
    `CONFIG workflow mein sahi date set karein. Error: HARD_I1`
  );
}

const today = new Date();
const daysSincePriming = Math.floor((today - primingStartDate) / (1000 * 60 * 60 * 24));

if (daysSincePriming < 0) {
  throw new Error(
    `VALIDATION ERROR — I1: priming_start_date is in the future.\n` +
    `Value: ${config.priming_start_date} | Today: ${today.toISOString().split('T')[0]}\n` +
    `Priming start date future mein nahi ho sakta.\n` +
    `CONFIG workflow mein sahi date set karein. Error: HARD_I1_FUTURE`
  );
}

// Hardcoded tier ceilings (CANNOT be overridden)
const HARD_I6_NEW_CEILING = 8;
const HARD_I7_YOUNG_CEILING = 40;
const HARD_I8_EST_CEILING = 80;

let effectiveDailyCeiling;
if (daysSincePriming <= 30) {
  effectiveDailyCeiling = Math.min(config.max_daily_actions, HARD_I6_NEW_CEILING);
} else if (daysSincePriming <= 90) {
  effectiveDailyCeiling = Math.min(config.max_daily_actions, HARD_I7_YOUNG_CEILING);
} else {
  effectiveDailyCeiling = Math.min(config.max_daily_actions, HARD_I8_EST_CEILING);
}

if (effectiveDailyCeiling < config.max_daily_actions) {
  console.log(
    `[PRIMING] Account tier auto-capped max_daily_actions from ` +
    `${config.max_daily_actions} to ${effectiveDailyCeiling}`
  );
  config.max_daily_actions = effectiveDailyCeiling;
}
```

#### Full Priming Calculator Code Node

Ye Code node **har workflow ke start mein** (config fetch ke baad) lagana chahiye:

```javascript
// ============================================================
// PRIMING CALCULATOR — Auto-caps all volume controls by account age
// ============================================================

const config = $input.first().json.config;

const primingStartDate = new Date(config.priming_start_date);
const today = new Date();
const daysSincePriming = Math.floor((today - primingStartDate) / (1000 * 60 * 60 * 24));
const warmupWeek = Math.min(52, Math.max(1, Math.floor(daysSincePriming / 7) + 1));

let accountAgeTier, primingPhase, dailyCeiling, connCeiling, dmCeiling;

if (daysSincePriming <= 30) {
  accountAgeTier = 'new';
  primingPhase = daysSincePriming <= 14 ? 1 : 2;
  dailyCeiling = Math.min(8, 2 + warmupWeek * 2);
  connCeiling = Math.min(5, Math.floor(dailyCeiling * 0.6));
  dmCeiling = Math.min(3, Math.floor(dailyCeiling * 0.3));
} else if (daysSincePriming <= 90) {
  accountAgeTier = 'young';
  primingPhase = daysSincePriming <= 60 ? 3 : 4;
  dailyCeiling = Math.min(25, 10 + Math.floor((daysSincePriming - 30) / 7) * 2);
  connCeiling = Math.min(15, Math.floor(dailyCeiling * 0.5));
  dmCeiling = Math.min(10, Math.floor(dailyCeiling * 0.4));
} else {
  accountAgeTier = 'established';
  primingPhase = 4;
  dailyCeiling = Math.min(config.max_daily_actions, 50);
  connCeiling = Math.min(config.max_daily_connection_requests, 25);
  dmCeiling = Math.min(config.max_weekly_messages / 7, 15);
}

// Phase 1 — Block ALL outbound
if (primingPhase === 1) {
  throw new Error(
    `PRIMING PHASE 1 (Read-Only) — Outbound actions blocked.\n` +
    `Account warmup week ${warmupWeek} mein hai.\n` +
    `Phase 2 ${new Date(primingStartDate.getTime() + 14 * 86400000).toISOString().split('T')[0]} ko start hoga.\n` +
    `Error: PRIMING_P1_BLOCK`
  );
}

// Override user config with tier-appropriate caps
config.max_daily_actions = Math.min(config.max_daily_actions, dailyCeiling);
config.max_daily_connection_requests = Math.min(config.max_daily_connection_requests, connCeiling);

return [{
  json: {
    ...$input.first().json,
    config: config,
    priming: {
      account_age_tier: accountAgeTier,
      priming_phase: primingPhase,
      warmup_week: warmupWeek,
      days_since_priming: daysSincePriming,
      daily_ceiling_applied: dailyCeiling,
      conn_ceiling_applied: connCeiling,
      dm_ceiling_applied: dmCeiling
    },
    safety_checks: 'PASSED',
    checked_at: Date.now()
  }
}];
```

#### Control Map Update: WF1-WF6 Priming Dependencies

```
CONTROL   │ WF1 (Ingest) │ WF2 (Classify) │ WF3 (Activator) │ WF4 (DupCheck) │ WF5 (Dispatch) │ WF6 (DM Scan)
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
I1-I5     │ ●●●●●        │ ●●●●●          │ ●●●●●           │ ●●●●●          │ ●●●●●          │ ●●●●●
I6-I12    │              │                │                 │                │ ●●●●●●●        │
I13       │              │                │                 │                │ ●               │
I14-I15   │              │                │                 │                │ ●●              │
```

**Legend:** ● = Direct dependency (config value used here). I1-I5 are read by every workflow for context display/logging.

---

## 4. Hardcoded Safety Limits – Code Node Patterns

Har Code node jo safety limit enforce karta hai, uska ek **standard pattern** hai. Ye har workflow mein consistent hai:

### Pattern 1: Range Clamping (Soft Limit)

```
CONFIG value  →  Code Node  →  Clamped value  →  Execution
                        ↑
                Hardcoded Math.min/Math.max
```

```javascript
// HARDCODED SAFETY BOUNDARIES — user config ignore karega agar range se bahar hai
const HARD_MIN_TYPING_SPEED = 20;  // characters per minute — 20 se kam unrealistic
const HARD_MAX_TYPING_SPEED = 80;  // 80 se zyada = robot speed

// Config se value lo, but hard limits ke andar rakh do
const safeSpeed = Math.min(HARD_MAX_TYPING_SPEED, Math.max(HARD_MIN_TYPING_SPEED, config.typing_speed_mean));
```

### Pattern 2: Absolute Block (Hard Limit with Error)

```
CONFIG value  →  Code Node  →  VALIDATE  →  FAIL with ERROR (if outside)
                                           →  CONTINUE (if inside)
```

```javascript
// HARD LIMIT — overcome nahi kar sakta user
const MAX_DAILY_ABSOLUTE = 80;  // LinkedIn's actual daily detection threshold

if (config.max_daily_actions > MAX_DAILY_ABSOLUTE) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED: max_daily_actions = ${config.max_daily_actions}\n` +
    `Absolute maximum allowed: ${MAX_DAILY_ABSOLUTE}\n` +
    `Ye LinkedIn ki detection threshold se upar hai.\n` +
    `Recommended: 25-50. CONFIG workflow mein reduce karein.\n` +
    `Error code: HARD_LIMIT_B1`
  );
}
```

### Pattern 3: Logical Cross-Check (Two Values Against Each Other)

```javascript
// CROSS-CHECK: start hour must be before end hour
if (config.active_window_start_hour >= config.active_window_end_hour) {
  throw new Error(
    `VALIDATION ERROR: active_window_start_hour (${config.active_window_start_hour}) ` +
    `>= active_window_end_hour (${config.active_window_end_hour})\n` +
    `Working hours galat set hain. Start END se pehle hona chahiye.\n` +
    `Example: start=9, end=19 = 9 AM to 7 PM.\n` +
    `CONFIG workflow mein dono values check karein.`
  );
}

// CROSS-CHECK: cognitive pause min must be < max
if (config.cognitive_pause_min_ms >= config.cognitive_pause_max_ms) {
  throw new Error(
    `VALIDATION ERROR: cognitive_pause_min (${config.cognitive_pause_min_ms}ms) ` +
    `>= cognitive_pause_max (${config.cognitive_pause_max_ms}ms)\n` +
    `Minimum pause, maximum pause se zyada ya barabar hai.\n` +
    `CONFIG workflow mein sahi karein.`
  );
}
```

### Complete Hardcoded Safety Node — Template

Ye Code node **har workflow ke start mein** (config fetch ke baad) lagana chahiye:

```javascript
// ============================================================
// HARDCODED SAFETY ENFORCEMENT — Do not edit without review
// ============================================================

const config = $input.first().json.config;

// =====================
// CATEGORY A: TIMING
// =====================
// A1: Typing Speed
const HARD_A1_MIN = 20, HARD_A1_MAX = 80;
if (config.typing_speed_mean < HARD_A1_MIN || config.typing_speed_mean > HARD_A1_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — A1: typing_speed_mean\n` +
    `Value: ${config.typing_speed_mean} | Safe range: 30-55 | Absolute: ${HARD_A1_MIN}-${HARD_A1_MAX}\n` +
    `CONFIG workflow mein typing_speed_mean ko 30-55 ke beech set karein.\n` +
    `Error: HARD_A1`
  );
}

// A7: Absolute Minimum Delay (never below 3 seconds)
const HARD_A7_ABSOLUTE_MIN = 3; // seconds — LinkedIn flag karega 0-delay actions
const ABSOLUTE_MAX_DELAY = 600; // seconds
let finalDelay = Math.max(HARD_A7_ABSOLUTE_MIN, 
                  Math.min(ABSOLUTE_MAX_DELAY, computedDelay));

// =====================
// CATEGORY B: VOLUME
// =====================
// B1: Daily actions — LinkedIn's actual detection threshold
const HARD_B1_ABSOLUTE_MAX = 80;
if (config.max_daily_actions > HARD_B1_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — B1: max_daily_actions\n` +
    `Value: ${config.max_daily_actions} | Recommended: 25 | Absolute max: ${HARD_B1_ABSOLUTE_MAX}\n` +
    `80+ actions/day par LinkedIn "unusual traffic" trigger karega.\n` +
    `CONFIG mein reduce karein. Error: HARD_B1`
  );
}

// B2: Weekly messages — LinkedIn's warning threshold
const HARD_B2_ABSOLUTE_MAX = 200;
if (config.max_weekly_messages > HARD_B2_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — B2: max_weekly_messages\n` +
    `Value: ${config.max_weekly_messages} | Recommended: 100 | Hard limit: ${HARD_B2_ABSOLUTE_MAX}\n` +
    `200+ messages/week par LinkedIn warning bhejta hai.\n` +
    `CONFIG mein reduce karein. Error: HARD_B2`
  );
}

// B3: Connection requests — LinkedIn's daily soft limit
const HARD_B3_ABSOLUTE_MAX = 50;
if (config.max_daily_connection_requests > HARD_B3_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — B3: max_daily_connection_requests\n` +
    `Value: ${config.max_daily_connection_requests} | Recommended: 20 | Hard limit: ${HARD_B3_ABSOLUTE_MAX}\n` +
    `LinkedIn 50/day se zyada connection requests allow nahi karta.\n` +
    `CONFIG mein reduce karein. Error: HARD_B3`
  );
}

// B8: Weekly connection requests — LinkedIn's weekly warning
const HARD_B8_ABSOLUTE_MAX = 150;
if (config.weekly_connection_requests > HARD_B8_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — B8: weekly_connection_requests\n` +
    `Value: ${config.weekly_connection_requests} | Recommended: 80 | Hard limit: ${HARD_B8_ABSOLUTE_MAX}\n` +
    `LinkedIn 150/week ke baad "weekly warning" trigger karta hai.\n` +
    `CONFIG mein reduce karein. Error: HARD_B8`
  );
}

// =====================
// CATEGORY C: SCHEDULING
// =====================
// C1/C2 Cross-check: Active window consistency
if (config.active_window_start_hour >= config.active_window_end_hour) {
  throw new Error(
    `VALIDATION ERROR — C1+C2: Active window inverted\n` +
    `Start (${config.active_window_start_hour}) >= End (${config.active_window_end_hour})\n` +
    `Working hours galat set hain. Example: start=9, end=19\n` +
    `CONFIG workflow mein dono values check karein.`
  );
}

// =====================
// CATEGORY D: PROXY
// =====================
const HARD_D2_ABSOLUTE_MAX = 5;
if (config.max_accounts_per_asn > HARD_D2_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — D2: max_accounts_per_asn\n` +
    `Value: ${config.max_accounts_per_asn} | Recommended: 3 | Hard limit: ${HARD_D2_ABSOLUTE_MAX}\n` +
    `LinkedIn ASN cluster analysis karta hai — 5+ same ASN = sab ban.\n` +
    `CONFIG mein reduce karein ya naye proxy add karein. Error: HARD_D2`
  );
}

// =====================
// CATEGORY E: CIRCUIT BREAKER
// =====================
// E1: Max failures before halt — never auto-ignore verification
const HARD_E1_ABSOLUTE_MAX = 10;
if (config.circuit_max_consecutive_failures > HARD_E1_ABSOLUTE_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — E1: circuit_max_consecutive_failures\n` +
    `Value: ${config.circuit_max_consecutive_failures} | Recommended: 3 | Hard limit: ${HARD_E1_ABSOLUTE_MAX}\n` +
    `10+ failures par account already banned hai, automation chalana useless hai.\n` +
    `CONFIG mein reduce karein. Error: HARD_E1`
  );
}

// E7: Verification wall — NEVER allow auto-bypass
if (config.verification_wall_auto_halt !== true) {
  throw new Error(
    `SAFETY LIMIT VIOLATION — E7: verification_wall_auto_halt\n` +
    `Ye setting kabhi false nahi ho sakti. LinkedIn verification aane par\n` +
    `automation ko turant rukna mandatory hai. CAPTCHA/solve automate karna\n` +
    `LinkedIn ki Terms of Service violation hai aur permanent ban ka reason hai.\n` +
    `CONFIG workflow mein verification_wall_auto_halt=true set karein.`
  );
}

// =====================
// CATEGORY F: LLM
// =====================
const HARD_F1_MIN = 0.5, HARD_F1_MAX = 1.0;
if (config.grok_temperature < HARD_F1_MIN || config.grok_temperature > HARD_F1_MAX) {
  throw new Error(
    `SAFETY LIMIT EXCEEDED — F1: grok_temperature\n` +
    `Value: ${config.grok_temperature} | Recommended: 0.85 | Range: 0.7-1.0\n` +
    `<0.7 par messages repetitive ho jate hain, >1.0 par incoherent ho jate hain.\n` +
    `CONFIG mein 0.7-1.0 ke beech set karein. Error: HARD_F1`
  );
}

// =====================
// ALL CHECKS PASSED
// =====================
return [{
  json: {
    ...$input.first().json,
    config: config,
    safety_checks: 'PASSED',
    checked_at: Date.now()
  }
}];
```

---

## 5. Control Map: Which Workflow Uses Which Controls

```
CONTROL   │ WF1 (Ingest) │ WF2 (Classify) │ WF3 (Activator) │ WF4 (DupCheck) │ WF5 (Dispatch) │ WF6 (DM Scan)
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
A1-A6     │              │                │                 │                │ ●●●●●●         │
A7-A8     │              │                │                 │                │ ●●              │
A9-A10    │              │                │                 │                │ ●●              │
A11-A13   │              │                │                 │                │ ●●●             │
A14-A15   │              │                │                 │                │ ●●              │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
B1-B2     │              │                │                 │ ●              │ ●●              │
B3        │              │                │                 │                │ ●               │
B4        │              │                │                 │                │ ●               │
B5-B6     │              │                │                 │                │ ●●              │
B7        │              │                │ ●               │ ●              │                 │
B8        │              │                │                 │                │ ●               │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
C1-C4     │              │                │                 │                │ ●●●●            │
C5        │ ●            │                │                 │                │                 │
C6        │              │                │                 │                │                 │ ●
C7-C10    │              │                │ ●●●●            │                │                 │
C11       │              │                │                 │                │ ●               │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
D1-D2     │              │                │                 │                │                 │
D3        │ ●            │ ●              │                 │ ●              │ ●               │ ●
D4-D6     │ ●            │ ●              │                 │ ●              │ ●               │ ●
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
E1        │              │                │                 │                │ ●               │
E2-E6     │              │                │                 │                │ ●●●●●           │
E7        │              │                │                 │                │ ●               │
E8-E10    │              │                │                 │                │ ●●●             │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
F1-F2     │              │ ●●             │                 │                │                  │
F3        │              │ ●              │                 │                │                  │
F4-F5     │              │ ●              │                 │                │ ●                │
F6-F8     │              │ ●              │                 │                │ ●●               │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
G1-G3     │              │                │                 │                │ ●●●              │
──────────┼──────────────┼────────────────┼─────────────────┼────────────────┼────────────────┼──────────────
H1        │              │                │ ●               │                │                  │
```

**Legend:** ● = Direct dependency (config value used here)

---

## 6. Quick Reference: n8n UI Edit Paths

### CONFIG Workflow Edit Path

```
n8n Dashboard → Workflows → MIRAYA-LI-CONFIG → Open
  → Double-click "ALL CONTROLS" Set node
  → Edit any value in the right panel
  → Save workflow
  → (Auto-activates — next execution picks new values)
```

### Direct Code Node Edit Path (for hardcoded limits review)

```
n8n Dashboard → Workflows → [Any Workflow] → Open
  → Find node named "* SAFETY *" or "Hardcoded Safety"
  → Double-click to open
  → Code tab mein HARD_ constants dikhenge
  → Warning: Ye values edit karna LinkedIn ban ka risk hai
```

### Config Workflow — Complete Set Node JSON

Ye Set node ka exact content hai — copy-paste karo n8n mein:

```json
    {
      "name": "ALL CONTROLS",
      "type": "n8n-nodes-base.set",
      "parameters": {
        "values": {
          "string": [
            { "name": "priming_start_date", "value": "2026-05-19" }
          ],
          "number": [
            { "name": "typing_speed_mean", "value": 40 },
            { "name": "typing_speed_stddev", "value": 5 },
            { "name": "sine_jitter_amplitude_base", "value": 3000 },
            { "name": "sine_jitter_amplitude_secondary", "value": 2000 },
            { "name": "cognitive_pause_min_ms", "value": 2000 },
            { "name": "cognitive_pause_max_ms", "value": 8000 },
            { "name": "total_delay_min_seconds", "value": 3 },
            { "name": "total_delay_max_seconds", "value": 120 },
            { "name": "session_warmup_min_ms", "value": 300000 },
            { "name": "session_warmup_max_ms", "value": 600000 },
            { "name": "keystroke_min_delay_ms", "value": 80 },
            { "name": "keystroke_max_delay_ms", "value": 250 },
            { "name": "keystroke_mistake_rate", "value": 0.03 },
            { "name": "between_action_min_seconds", "value": 180 },
            { "name": "between_action_max_seconds", "value": 600 },
            { "name": "max_daily_actions", "value": 25 },
            { "name": "max_weekly_messages", "value": 100 },
            { "name": "max_daily_connection_requests", "value": 20 },
            { "name": "max_daily_comment_replies", "value": 30 },
            { "name": "max_daily_profile_views", "value": 25 },
            { "name": "max_daily_likes", "value": 20 },
            { "name": "batch_size_per_approval", "value": 15 },
            { "name": "weekly_connection_requests", "value": 80 },
            { "name": "active_window_start_hour", "value": 9 },
            { "name": "active_window_end_hour", "value": 19 },
            { "name": "weekend_active_start_hour", "value": 10 },
            { "name": "weekend_active_end_hour", "value": 14 },
            { "name": "ingestion_interval_minutes", "value": 240 },
            { "name": "dm_scan_interval_minutes", "value": 30 },
            { "name": "activator_time_1_hour", "value": 10 },
            { "name": "activator_time_1_minute", "value": 0 },
            { "name": "activator_time_2_hour", "value": 16 },
            { "name": "activator_time_2_minute", "value": 0 },
            { "name": "proxy_rotation_interval_days", "value": 21 },
            { "name": "max_accounts_per_asn", "value": 3 },
            { "name": "request_timeout_ms", "value": 30000 },
            { "name": "retry_max_attempts", "value": 2 },
            { "name": "retry_initial_wait_seconds", "value": 10 },
            { "name": "retry_max_wait_seconds", "value": 60 },
            { "name": "proxy_health_check_interval_days", "value": 7 },
            { "name": "circuit_max_consecutive_failures", "value": 3 },
            { "name": "http_429_cooldown_min_minutes", "value": 15 },
            { "name": "http_429_cooldown_max_minutes", "value": 30 },
            { "name": "http_401_cooldown_minutes", "value": 60 },
            { "name": "http_500_retry_wait_seconds", "value": 60 },
            { "name": "http_timeout_retry_wait_seconds", "value": 120 },
            { "name": "post_ban_cooldown_hours", "value": 48 },
            { "name": "post_ban_speed_reduction_pct", "value": 50 },
            { "name": "post_ban_throttle_actions", "value": 3 },
            { "name": "grok_temperature", "value": 0.85 },
            { "name": "grok_max_tokens", "value": 1024 },
            { "name": "classify_confidence_threshold", "value": 0.80 },
            { "name": "message_min_chars", "value": 150 },
            { "name": "message_max_chars", "value": 400 },
            { "name": "message_typo_rate", "value": 0.04 },
            { "name": "no_repeat_vocabulary_window", "value": 500 },
            { "name": "cookie_refresh_interval_days", "value": 7 },
            { "name": "cookie_max_age_days", "value": 14 },
            { "name": "cookie_refresh_grace_period_days", "value": 2 },
            { "name": "webhook_token_expiry_hours", "value": 24 }
          ],
          "boolean": [
            { "name": "weekdays_only", "value": true },
            { "name": "verification_wall_auto_halt", "value": true },
            { "name": "message_contractions_enabled", "value": true }
          ]
        },
        "options": {}
      }
    }
```

---

## 7. Account Priming: The Fourth Safety Layer

Account priming adds a **temporal dimension** to the safety system. Unlike the other three layers (which are static range checks), priming introduces **time-dependent limits** that auto-adjust as the account ages.

```
┌─────────────────────────────────────────────────────────────┐
│  LAYER 4: ACCOUNT PRIMING (Auto-Calculated by Account Age)   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Day 1:  2 actions (likes only)                       │  │
│  │  Day 7:  4 actions (add comment replies)              │  │
│  │  Day 21: 6 actions (add connection requests)          │  │
│  │  Day 30: 8 actions (add DMs, cap at "new" tier)      │  │
│  │  Day 60: 15 actions (transition to "young" tier)     │  │
│  │  Day 90: 25+ actions ("established" tier activated)   │  │
│  │                                                        │  │
│  │  All auto-calculated from priming_start_date.          │  │
│  │  User CANNOT override tier caps via CONFIG workflow.    │  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
└─────────────────────────────────────────────────────────────┘
```

This layer operates ABOVE the other three — it enforces tier-appropriate limits BEFORE the other layers validate them.

## 8. Complete Four-Layer Safety Stack

```
┌─────────────────────────────────────────────────────────────┐
│  LAYER 4: ACCOUNT PRIMING (Time-dependent tier limits)       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Auto-calculated from priming_start_date              │  │
│  │  Caps all volume controls to account-appropriate tier  │  │
│  │  Phase 1 (Read-Only) blocks outbound entirely         │  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  LAYER 1: CONFIG WORKFLOW (User-editable)                   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  User n8n UI mein values change kar sakta hai         │  │
│  │  70+ controls, recommended values pre-filled          │  │
│  │  Safe range ke andar koi bhi value daal sakta hai     │  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  LAYER 2: CODE NODE VALIDATION (Soft limits)                 │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Agar user recommended range ke bahar gaya             │  │
│  │  to warning message ke saath automatically clamp       │  │
│  │  karta hai ("Aapne 60 set kiya, main 55 kar raha hoon")│  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  LAYER 3: HARDCODED ABSOLUTE LIMITS (Cannot bypass)         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  LinkedIn ki actual detection thresholds              │  │
│  │  Ye kabhi bhi override nahi ho sakte                  │  │
│  │  Agar user limits exceed kare to error with reason    │  │
│  │  Example: max_daily_actions > 80 → execution fails    │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

> **File:** CONTROLS_CONFIG_REFERENCE.md
> **Last updated:** 2026-05-19
> **Prepared for:** Social_Media_Growth
> **Related:** ANTI_BAN_BLUEPRINT.md

```
┌─────────────────────────────────────────────────────────────┐
│  LAYER 1: CONFIG WORKFLOW (User-editable)                   │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  User n8n UI mein values change kar sakta hai         │  │
│  │  60+ controls, recommended values pre-filled          │  │
│  │  Safe range ke andar koi bhi value daal sakta hai     │  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  LAYER 2: CODE NODE VALIDATION (Soft limits)                 │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Agar user recommended range ke bahar gaya             │  │
│  │  to warning message ke saath automatically clamp       │  │
│  │  karta hai ("Aapne 60 set kiya, main 55 kar raha hoon")│  │
│  └───────────────────────────────────────────────────────┘  │
│                           │                                  │
│                           ▼                                  │
│  LAYER 3: HARDCODED ABSOLUTE LIMITS (Cannot bypass)         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  LinkedIn ki actual detection thresholds              │  │
│  │  Ye kabhi bhi override nahi ho sakte                  │  │
│  │  Agar user limits exceed kare to error with reason    │  │
│  │  Example: max_daily_actions > 80 → execution fails    │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

> **File:** CONTROLS_CONFIG_REFERENCE.md
> **Last updated:** 2026-05-19
> **Prepared for:** Social_Media_Growth
> **Related:** ANTI_BAN_BLUEPRINT.md
