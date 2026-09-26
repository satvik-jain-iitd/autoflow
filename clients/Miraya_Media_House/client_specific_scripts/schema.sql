-- Miraya Postgres schema — 12h sprint baseline.
-- Apply against the `miraya` database on postiz_postiz-db_1.
-- Idempotent (CREATE TABLE IF NOT EXISTS), safe to re-run.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─────────────────────────────────────────────────────────────────────
-- leads — canonical lead record (sourced from MongoDB lead_raw or csv)
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS leads (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            TEXT,
    email           TEXT,
    linkedin_url    TEXT,
    company         TEXT,
    title           TEXT,
    lead_source     TEXT NOT NULL,                       -- rss/ph/hn/linkedin_csv/manual
    raw_mongo_id    TEXT,                                -- FK to MongoDB lead_raw._id
    score           INT CHECK (score BETWEEN 0 AND 100),
    score_rationale TEXT,
    lead_status     TEXT NOT NULL DEFAULT 'NEW',         -- NEW/SCORED/ENRICHED/CONTACTED/REPLIED/DEAD
    reply_intent    TEXT,                                -- POSITIVE/OOO/DEAD/QUESTION/UNSUB/NULL
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (email),
    UNIQUE (linkedin_url)
);

CREATE INDEX IF NOT EXISTS idx_leads_status ON leads (lead_status);
CREATE INDEX IF NOT EXISTS idx_leads_score  ON leads (score DESC);
CREATE INDEX IF NOT EXISTS idx_leads_source ON leads (lead_source);

-- ─────────────────────────────────────────────────────────────────────
-- drafts — AI-generated outreach drafts pending Sanika approval
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS drafts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id         UUID NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
    subject         TEXT,
    body            TEXT NOT NULL,
    model_used      TEXT,                                -- llama-3.3-70b / sonnet-4-6 / etc.
    prompt_version  TEXT,
    status          TEXT NOT NULL DEFAULT 'DRAFT',       -- DRAFT/REVIEWED/SENT/REJECTED/EDITED
    sanika_decision TEXT,                                -- SEND/EDIT/REJECT/NULL
    telegram_msg_id TEXT,                                -- for callback handling
    gmail_thread_id TEXT,                                -- after send
    sent_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_drafts_lead   ON drafts (lead_id);
CREATE INDEX IF NOT EXISTS idx_drafts_status ON drafts (status);

-- ─────────────────────────────────────────────────────────────────────
-- replies — inbound replies to outbound drafts
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS replies (
    id                 UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    lead_id            UUID REFERENCES leads(id) ON DELETE CASCADE,
    draft_id           UUID REFERENCES drafts(id) ON DELETE SET NULL,
    gmail_thread_id    TEXT NOT NULL,
    gmail_message_id   TEXT NOT NULL UNIQUE,
    raw_mongo_id       TEXT,                              -- FK to MongoDB email_raw._id
    subject            TEXT,
    snippet            TEXT,
    body_text          TEXT,
    from_email         TEXT,
    received_at        TIMESTAMPTZ,
    intent             TEXT,                              -- POSITIVE/OOO/DEAD/QUESTION/UNSUB
    intent_confidence  NUMERIC(4,3),
    alerted            BOOLEAN NOT NULL DEFAULT FALSE,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_replies_thread  ON replies (gmail_thread_id);
CREATE INDEX IF NOT EXISTS idx_replies_intent  ON replies (intent);
CREATE INDEX IF NOT EXISTS idx_replies_alerted ON replies (alerted);

-- ─────────────────────────────────────────────────────────────────────
-- creators — influencer roster for PBO2 matching
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS creators (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            TEXT NOT NULL,
    handle          TEXT,                                -- @instagram or yt channel
    platform        TEXT,                                -- instagram/youtube/twitter
    niche           TEXT,
    followers       INT,
    avg_rate_inr    INT,
    contact_whatsapp TEXT,
    contact_email   TEXT,
    notes           TEXT,
    vector_indexed  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_creators_niche    ON creators (niche);
CREATE INDEX IF NOT EXISTS idx_creators_platform ON creators (platform);

-- ─────────────────────────────────────────────────────────────────────
-- campaigns — brand campaigns and associated creators
-- ─────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS campaigns (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    brand_name      TEXT NOT NULL,
    brief           TEXT,
    creator_ids     JSONB NOT NULL DEFAULT '[]'::JSONB,  -- array of creators.id
    status          TEXT NOT NULL DEFAULT 'PROPOSED',    -- PROPOSED/APPROVED/LIVE/COMPLETE
    start_date      DATE,
    end_date        DATE,
    metrics         JSONB NOT NULL DEFAULT '{}'::JSONB,  -- {reach, engagement, conversions, cac, roas}
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_campaigns_status ON campaigns (status);

-- ─────────────────────────────────────────────────────────────────────
-- updated_at auto-touch trigger
-- ─────────────────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION touch_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$ BEGIN
    PERFORM 1; -- noop to wrap drops
END $$;

DROP TRIGGER IF EXISTS trg_leads_touch     ON leads;
DROP TRIGGER IF EXISTS trg_drafts_touch    ON drafts;
DROP TRIGGER IF EXISTS trg_creators_touch  ON creators;
DROP TRIGGER IF EXISTS trg_campaigns_touch ON campaigns;

CREATE TRIGGER trg_leads_touch     BEFORE UPDATE ON leads
    FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER trg_drafts_touch    BEFORE UPDATE ON drafts
    FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER trg_creators_touch  BEFORE UPDATE ON creators
    FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
CREATE TRIGGER trg_campaigns_touch BEFORE UPDATE ON campaigns
    FOR EACH ROW EXECUTE FUNCTION touch_updated_at();
