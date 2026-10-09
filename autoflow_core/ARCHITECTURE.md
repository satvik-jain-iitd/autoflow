# AutoFlow System Architecture

This document serves as the definitive technical guide to the AutoFlow Agent's infrastructure, hybrid database strategy, and data routing protocols.

## 1. System Infrastructure

*   **Orchestrator:** Self-hosted **n8n** instance at `https://n8n.linkright.in`.
*   **Host VM:** Oracle Cloud ARM64 VM (`80.225.198.184`) with 24GB RAM and 4 OCPUs.
*   **Control Plane:** Telegram Bot (**Aurora**) acting as the command-and-control interface for founders and consultants.

## 2. Smart Hybrid Database Strategy

We employ a strict dual-database architecture to optimize performance and cleanly separate operational logic from business data.

### A. PostgreSQL (The Structured CRM Layer)
*   **Instance:** Running as a Docker container (`postiz_postiz-db_1`) on the Oracle VM.
*   **Role:** The source of truth for **Relational & Business-Critical Data**.
*   **Data Types:**
    *   Structured Lead statuses and CRM records (The 18-column standard).
    *   Calculated metrics (Lead Scores, Conversion Rates).
    *   Financial attribution data (CAC, ROAS, creator payouts).
*   **Why Postgres:** Ensures data integrity, ACID compliance for financial tracking, and powers bi-directional syncing with Google Sheets.

### B. MongoDB (The AI Intelligence & Raw Data Lake)
*   **Instance:** Native installation (v8.0.20) running on the Oracle VM (Port `27017`).
*   **Role:** The repository for **Unstructured Data & AI Knowledge**.
*   **Data Types:**
    *   Raw ingested JSON payloads (RSS, Product Hunt, Twitter/X).
    *   Unstructured scraped context (Full LinkedIn profiles, post histories).
    *   AI-generated content drafts and iteration logs.
    *   High-fidelity n8n Node Library metadata (The "Bareeki" Knowledge Base).
    *   Vector Embeddings for semantic creator-to-brand matching.
*   **Why MongoDB:** High-performance storage for schema-less data and native support for Vector Search required for AI agents.

## 3. Secrets & Security Management

*   **Secure Vault:** All raw environment variables and API keys (N8N, LLMs, DBs) are stored in `~/Desktop/Secrets/autoflow/.env`.
*   **Git Protection:** The `secrets/` folder and `.env` files are globally ignored via `.gitignore` to prevent repository exposure.
*   **Integration Credentials:** System-wide credentials (OAuth, API Tokens) are managed via n8n's native secure store and referenced only by their internal IDs.
