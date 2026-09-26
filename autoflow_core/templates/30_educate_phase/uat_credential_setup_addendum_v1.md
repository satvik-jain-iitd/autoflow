# UAT Credential Setup Addendum — v1.0

> Standalone credential setup guide extracted from UAT template for reuse.
> Screenshots stored in `autoflow_core/templates/00_engine_standards/screenshots/`.

---

## Google OAuth2 (Sheets, Gmail, Drive)

1. Go to n8n → **Credentials** → **Add Credential**
2. Search for `Google OAuth2 API`
3. Click **"Connect account"** — an OAuth window will open
4. Sign in with the Google account that owns the target sheets/drive
5. Grant all requested permissions
6. On success: you'll be redirected back to n8n with a green ✅
7. **Name the credential**: `GoogleSheets-{{ClientCode}}`

**Validation:** Click the "Test" button → wait 5s → green ✅

## Slack

1. Go to n8n → **Credentials** → **Add Credential**
2. Search for `Slack API`
3. Click **"Connect Slack"** → sign in with workspace
4. Grant permissions:
   - `channels:read`, `channels:manage`
   - `chat:write`, `chat:write.public`
   - `users:read`
5. On success: green ✅
6. **Name the credential**: `Slack-{{ClientCode}}`

**Validation:** Click "Test" → expected: `{ "ok": true }`

## Telegram Bot API

1. Open Telegram → search for `@BotFather`
2. Send `/newbot`
3. Choose a name (e.g., `{{Client_Name}} Bot`)
4. Choose a username (e.g., `{{client}}_auto_bot`)
5. BotFather replies with a token: `123456:ABC-DEF1234...`
6. Copy this token
7. n8n → Credentials → Telegram API → paste token
8. **Name the credential**: `Telegram-{{ClientCode}}`

**Validation:** Send `/start` to your bot → n8n receives the webhook

## MongoDB

1. Get the MongoDB connection URI from your infrastructure team
   - Format: `mongodb://username:password@host:port/database`
2. n8n → Credentials → MongoDB → paste URI
3. Test connection → green ✅
4. **Name the credential**: `MongoDB-{{ClientCode}}`

**Validation:** Click "Test" → expected: `{ "ok": true, "serverVersion": "8.0.x" }`

## OpenAI / LLM API Key

1. Copy your API key from the provider dashboard
2. n8n → Credentials → OpenAI → paste key
3. **Name the credential**: `OpenAI-{{ClientCode}}`

**Validation:** Click "Test" → expected: green ✅

---

_Screenshots for each OAuth flow: `00_engine_standards/screenshots/`_
_Last validated against engine v9 — 2026-05-19_
