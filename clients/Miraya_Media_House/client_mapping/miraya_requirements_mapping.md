# Blueprint Mapping & Gap Analysis: Miraya Media House

**Client:** Miraya Media House
**Industry:** Influencer Marketing Agency
**Status:** Discovery Phase - 100% Verified Mapping

This document maps Miraya's specific requirements (from playbooks, chat logs, and vision) to the **2026 Best-In-Class Influencer Marketing Blueprint**.

---

## 1. Requirement Mapping (PBO > PBUC > TUC)

| Blueprint PBUC | Miraya's Specific Requirement | Implementation Status |
| :--- | :--- | :--- |
| **PBUC 1.1: Lead Gen** | Dual-track (IN/US), 15 sources (PH, HN, X, Google Alerts), custom scoring rubric. | ✅ Mapped (R1) |
| **PBUC 1.2: Outreach** |Persona-based drafting (Sanika voice), LinkedIn scraping, human-in-the-loop review. | ✅ Mapped (R2) |
| **PBUC 1.3: Follow-ups**| D+3/7/14/21 cadence, IMAP intent classification, hot alerts. | ✅ Mapped (R3) |
| **PBUC 2.1: Roster** | Intern (Abhijeet) LinkedIn outreach, 10% follower rule negotiation, WhatsApp logging. | ✅ Mapped (R5) |
| **PBUC 2.2: Matching** | Semantic vector matching using local Oracle VM embeddings. | ✅ Mapped (R5) |
| **PBUC 3.1: Ops** | Telegram Control Plane (Aurora), Bi-sync with 18-column Excel Tracker. | ✅ Mapped (R0) |
| **PBUC 3.2: Reporting** | Weekly Friday Analyst report, prompt A/B testing (LangFuse). | ✅ Mapped (R6) |

---

## 2. Gap Analysis (Opportunities for Leverage)

Based on the **2026 Best-In-Class** industry standard, Miraya is currently NOT utilizing these high-leverage automations. We recommend pitching these as Phase 2 upsells:

### 🚀 Opportunity 1: AI-Powered UGC Repurposing Pipeline (PBUC 5.1)
*   **The Gap:** Miraya manually manages creator content.
*   **The Recommendation:** Automate the repurposing of raw creator footage into 10+ hook variations for LinkedIn/Twitter, automatically adding captions and B-roll, and scheduling via Postiz. This 10x's content output without hiring more editors.

### 🚀 Opportunity 2: Predictive ROI & Campaign Simulation (PBUC 4.1)
*   **The Gap:** Campaign results are only known after the launch.
*   **The Recommendation:** Use past campaign data stored in Postgres/MongoDB to "simulate" a launch campaign before it starts, predicting ROAS for the brand. This increases client confidence and deal closing rates.

### 🚀 Opportunity 3: Automated Performance-Based Payouts (PBUC 6.1)
*   **The Gap:** Commission and payout calculation for creators is likely manual.
*   **The Recommendation:** Link n8n to Shopify/Stripe to automatically track sales from influencer links and disburse payments based on actual conversion. This reduces admin overhead and aligns creator incentives.

---

## 3. Market Specificity: India vs. US
*   **Miraya IN Strategy:** Focuses on high-volume intern outreach and "10% rule" cost arbitrage.
*   **Miraya US Strategy:** Focuses on casual-witty engagement with AI founders and tech-centric signals (HN/Product Hunt).
