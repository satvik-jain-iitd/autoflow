# ARCHIVE — DO NOT RUN

These files use direct LinkedIn login / scraping via Playwright, Safari, or Peekaboo.

**Satvik's main LinkedIn account was banned** because of these scripts (2026-05).

## Quarantined scripts

- `linkedin_diagnostic.py` — Playwright login (DETECTED by LinkedIn)
- `linkedin_unit_test.py` — Playwright (same)
- `linkedin_mass_scraper.py` — Safari + Peekaboo vision (session-bound, still risky)
- `native_stealth_scraper.py` — AppleScript + SafetyGovernor (still your account)
- `voyager_extractor.py` — LinkedIn Voyager API (detected)
- `voyager_safari.py` — Voyager via Safari (detected)

## Replacement

Use the **DevTools snippet** approach instead:

→ `/Users/satvikjain/Documents/Miraya/clients/Miraya_Media_House/linkedin_snippet/`

The snippet runs **manually** while Satvik is browsing LinkedIn normally in his own browser.
LinkedIn sees a normal human session. Zero automation footprint. Zero ban risk.

## Hard rule

**NEVER** un-archive these scripts without a written incident review.
Any automated LinkedIn login from this VM = re-ban risk for whichever account is used.
