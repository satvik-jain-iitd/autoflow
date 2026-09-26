# UAT Credential Setup Addendum — v1.0

> Standalone credential setup guide for influencer marketing integrations.
> Screenshots stored in `autoflow_core/templates/00_engine_standards/screenshots/`.
> Each section has a validation step: **paste the test response here** to confirm setup.

---

## Google OAuth2 (Sheets, Gmail, Drive)

**Why needed:** Read/write lead trackers (Sheets), send outreach emails (Gmail), store proposal decks (Drive).

### Steps

1. Go to n8n → **Credentials** → **Add Credential**
2. Search for `Google OAuth2 API`
3. Click **"Connect account"** — an OAuth window will open
4. Sign in with the Google Workspace account that owns the agency's sheets/drive
5. Grant all requested permissions (Sheets, Gmail, Drive scopes)
6. On success: you'll be redirected back to n8n with a green ✅
7. **Name the credential**: `GoogleSheets-{{ClientCode}}`

### Validation

- Click "Test" button in n8n → wait 5s
- Expected: green checkmark ✅
- **Paste the test response here:** ________________________

[SCREENSHOT: Google OAuth2 consent screen showing requested permissions]

---

## Slack

**Why needed:** Post workflow alerts, send match notifications, receive error reports.

### Steps

1. Go to n8n → **Credentials** → **Add Credential**
2. Search for `Slack API`
3. Click **"Connect Slack"** → sign in with agency workspace
4. Grant permissions:
   - `channels:read`, `channels:manage`
   - `chat:write`, `chat:write.public`
   - `users:read`
5. On success: green ✅
6. **Name the credential**: `Slack-{{ClientCode}}`

### Validation

- Click "Test" → expected: `{ "ok": true }`
- **Paste the test response here:** ________________________

[SCREENSHOT: Slack OAuth permission screen with selected scopes]

---

## Telegram Bot API

**Why needed:** Content approval workflow — brand managers approve/reject via Telegram buttons. Also powers Aurora bot.

### Steps

1. Open Telegram → search for `@BotFather`
2. Send `/newbot`
3. Choose a name (e.g., `{{Client_Name}} Bot`)
4. Choose a username (e.g., `{{client}}_auto_bot`) — must end in `bot`
5. BotFather replies with a token: `123456:ABC-DEF1234...`
6. Copy this token — **this is the only time you'll see it**
7. n8n → Credentials → **Add Credential** → search `Telegram API`
8. Paste the bot token
9. **Name the credential**: `Telegram-{{ClientCode}}`
10. Add the bot to the agency's approval group chat:
    - Open group → Add Members → search `@{{client}}_auto_bot`
    - Bot will join and start listening for /start

### Validation

- Send `/start` to your bot in a private chat
- Expected: bot replies or n8n receives the webhook
- **Paste the bot's response here:** ________________________

[SCREENSHOT: BotFather conversation showing /newbot and token response]

---

## MongoDB

**Why needed:** Primary data store — lead data, creator rosters, scoring results, execution logs.

### Steps

1. Get the MongoDB connection URI from your infrastructure team
   - Format: `mongodb://username:password@host:27017/database`
   - Or Atlas: `mongodb+srv://username:password@cluster.mongodb.net/database`
2. n8n → Credentials → **Add Credential** → search `MongoDB`
3. Paste the full connection URI
4. Optionally specify the default database name
5. **Name the credential**: `MongoDB-{{ClientCode}}`

### Validation

- Click "Test" → expected: `{ "ok": true, "serverVersion": "8.0.x" }`
- **Paste the test response here:** ________________________

[SCREENSHOT: MongoDB credential form in n8n with connection URI filled in]

---

## Postiz API

**Why needed:** Schedule repurposed content to social platforms (Instagram, TikTok, YouTube, etc.).

### Steps

1. Log in to Postiz → **Settings** → **API Tokens**
2. Click **Generate New Token**
3. Select scopes:
   - `content:read` (to verify)
   - `content:write` (to schedule)
   - `schedules:read`
   - `schedules:write`
4. Copy the generated token
5. n8n → Credentials → **Add Credential** → search `Postiz API`
6. Paste the token
7. Enter the base URL: `{{postiz_base_url}}` (usually `https://api.postiz.com`)
8. **Name the credential**: `Postiz-{{ClientCode}}`

### Validation

- n8n → Postiz node → "Test"
- Expected: returns list of connected social platforms
- **Paste the test response here:** ________________________

[SCREENSHOT: Postiz API token generation screen with scopes selected]

---

## Stripe (Test Mode)

**Why needed:** Calculate and execute creator payouts based on campaign performance (TUC-6.1b).

### Steps

1. Log in to Stripe Dashboard → **Developers** → **API Keys**
2. Ensure you're in **test mode** (toggle in sidebar — yellow badge)
3. Copy the **Secret key** (starts with `sk_test_`)
4. n8n → Credentials → **Add Credential** → search `Stripe API`
5. Paste the secret key
6. **Name the credential**: `Stripe-Test-{{ClientCode}}`

### Validation

- Click "Test" → expected: green checkmark ✅
- Optionally: n8n → Stripe node → operation "List products" → should return test products
- **Paste the test response here:** ________________________

[SCREENSHOT: Stripe Dashboard → API Keys page with test mode toggle visible]

---

## Shopify API

**Why needed:** Track influencer-driven sales via UTM parameters in Shopify webhooks (TUC-6.1a).

### Steps

1. Log in to Shopify Admin → **Settings** → **Notifications** → **Webhooks**
2. Click **Create webhook**
3. Event: **Order creation**
4. Format: **JSON**
5. URL: `{{n8n_webhook_url}}/webhook/shopify-order`
6. Copy the **Webhook secret** (Shopify generates this)
7. n8n → Credentials → **Add Credential** → search `Shopify API`
8. Enter:
   - Store URL: `{{store_name}}.myshopify.com`
   - Admin API access token (generate from Shopify Admin → Apps → Manage private apps)
   - Shared secret (from step 6)
9. **Name the credential**: `Shopify-{{ClientCode}}`

### Validation

- Place a test order in Shopify (use a product with UTM params)
- Check n8n → Executions → filter by webhook → confirm received
- **Paste the webhook payload snippet here:** ________________________

[SCREENSHOT: Shopify Admin → Webhook creation form]

---

## HeyGen / Dubverse API

**Why needed:** AI video translation and lip-sync for multi-language content localization (TUC-5.2a).

### Steps

1. Log in to HeyGen → **Settings** → **API Keys**
2. Click **Create API Key**
3. Select permissions: `video:translate`, `video:status`
4. Copy the API key
5. n8n → Credentials → **Add Credential** → search `HeyGen API`
6. Paste the key
7. **Name the credential**: `HeyGen-{{ClientCode}}`

### Validation

- n8n → HeyGen node → "Test"
- Expected: account info returned (name, credits remaining)
- **Paste the test response here:** ________________________

[SCREENSHOT: HeyGen API key generation page]

---

## OpenAI / LLM API Key

**Why needed:** AI lead scoring, content generation, email drafting, semantic creator matching — used across TUC-1.1c, 1.2b, 2.2a, 2.2b, and more.

### Steps

1. Log in to OpenAI → **API Keys** (or Anthropic/Groq depending on model choice)
2. Click **Create new secret key**
3. Copy the key (starts with `sk-...`)
4. n8n → Credentials → **Add Credential** → search `OpenAI`
5. Paste the key
6. Select the default model (e.g., `gpt-4o-mini` for cost efficiency)
7. **Name the credential**: `OpenAI-{{ClientCode}}`

### Validation

- Click "Test" → expected: green checkmark ✅
- **Paste the test response here:** ________________________

[SCREENSHOT: OpenAI API key creation page with key name and permissions]

---

## Summary: All Credentials

| # | Credential | n8n Name | Validated |
|---|---|---|---|
| 1 | Google OAuth2 | `GoogleSheets-{{ClientCode}}` | ☐ |
| 2 | Slack API | `Slack-{{ClientCode}}` | ☐ |
| 3 | Telegram Bot | `Telegram-{{ClientCode}}` | ☐ |
| 4 | MongoDB | `MongoDB-{{ClientCode}}` | ☐ |
| 5 | Postiz API | `Postiz-{{ClientCode}}` | ☐ |
| 6 | Stripe (Test) | `Stripe-Test-{{ClientCode}}` | ☐ |
| 7 | Shopify API | `Shopify-{{ClientCode}}` | ☐ |
| 8 | HeyGen/Dubverse | `HeyGen-{{ClientCode}}` | ☐ |
| 9 | OpenAI/LLM | `OpenAI-{{ClientCode}}` | ☐ |

All validated: ☐ Yes → proceed to Part B: UAT Scenarios

---

[SCREENSHOT: n8n credentials list showing all 9 credentials with green checkmarks]

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
