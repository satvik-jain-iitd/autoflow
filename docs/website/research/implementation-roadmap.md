# AutoFlow Website --- Implementation Roadmap

**Status:** Research completed; implementation not started by this
document.\
**Target:** Improve the existing AutoFlow homepage and create three
dedicated static landing pages.

## 1. Pages to build

1.  Sales & Customer Support
2.  Social Media & Content
3.  Finance & Accounting

## 2. Project guardrails

-   Preserve the existing HTML5 + vanilla CSS + vanilla JavaScript
    stack.
-   Extend the current website; do not rebuild it from scratch.
-   Keep the existing brand identity and reusable components.
-   Avoid unnecessary frameworks, dependencies, external APIs and paid
    services.
-   Do not invent customer logos, testimonials, metrics, integrations or
    performance claims.
-   Do not change unrelated website sections while building one landing
    page.
-   Work on the published feature branch and use PRs into `dev`; do not
    push directly to `main`.

## 3. Phased implementation

### Phase 0 --- Pre-build foundations

1.  Confirm the current Git branch and clean/dirty working tree.
2.  Review the latest `website/` source and existing design
    tokens/components.
3.  Run a Lighthouse baseline on the live homepage and save the report.
4.  Confirm the existing URL/canonical conventions and Vercel
    static-root setup.
5.  Confirm which contact CTA behaviour is intended; current contact
    brief builder is frontend-only.
6.  Research target search intent and keywords for each pillar and its
    ICPs.
7.  Create a page brief for each pillar: audience, problem, offer, use
    cases, objections, FAQs and CTA.
8.  Define shared design tokens and component patterns before
    implementation.

**Deliverables:** baseline report, keyword/content brief, page outlines
and shared design specification.

### Phase 1 --- Shared design system and reusable patterns

Define and document: - Colour tokens, typography, spacing scale and
content widths. - Header, footer, buttons, CTA blocks, cards,
FAQ/accordion patterns and proof/trust blocks. - Diagram and workflow
illustration style. - Responsive rules for mobile/tablet/desktop. -
Motion principles and reduced-motion fallback. - SEO metadata and
JSON-LD templates.

Keep shared elements consistent, but avoid making all three pages look
like identical clones.

### Phase 2 --- Build landing pages

Recommended order:

1.  Sales & Customer Support
2.  Finance & Accounting
3.  Social Media & Content

For each page: - Build a clear hero with a specific value proposition. -
Describe the target customer's operational pain points. - Show relevant
workflows/use cases for the pillar's ICPs. - Explain AutoFlow's Discover
→ Plan → Build → Educate → Empower approach. - Show only integrations
and capabilities that are actually supported. - Include relevant FAQs
and a clear CTA. - Add page-specific title, description, canonical, Open
Graph metadata and appropriate structured data. - Add links back to the
homepage and related pages. - Keep important copy in crawlable HTML.

### Phase 3 --- Technical SEO and AEO implementation

-   Add/validate `robots.txt`.
-   Add/validate `sitemap.xml` with canonical public URLs only.
-   Create an accurate `llms.txt` only if it is useful as a curated
    index; treat it as an optional convention.
-   Ensure no accidental `noindex` or robots blocking on production
    pages.
-   Validate canonical, title, description, H1/H2 hierarchy, Open Graph
    and Twitter metadata.
-   Check JSON-LD against visible content and the appropriate schema
    types.
-   Check internal links, redirects, 404s, image alt text and image
    dimensions.
-   Verify that important content is not hidden behind JavaScript-only
    rendering.
-   Avoid keyword stuffing and unsupported claims.

### Phase 4 --- Testing and optimisation

Use: - Lighthouse for performance, SEO, accessibility and best
practices. - Playwright for desktop/mobile layouts, navigation, forms,
CTA behaviour and browser errors. - axe-core for automated accessibility
checks. - html-validate if configured.

Test: - Mobile, tablet and desktop widths. - Keyboard-only navigation,
focus visibility and reduced-motion mode. - All links, buttons, forms
and mailto/copy interactions. - Images, fonts, console errors and
network failures. - Metadata and structured data on every landing
page. - Lighthouse reports before/after changes.

Fix the highest-impact issues first. Do not chase a perfect score by
harming usability or adding unnecessary code.

### Phase 5 --- Analytics and launch

-   Configure PostHog before launch.
-   Define a minimal event plan: page views, primary CTA clicks,
    contact-form/brief interactions and successful lead handoff where
    measurable.
-   Respect privacy and consent requirements applicable to the audience.
-   Verify Vercel preview deployment and production routes.
-   Merge each feature PR into `dev` after review.
-   Once all pages are tested in `dev`, create a PR from `dev` to `main`
    for Satvik's review/approval.
-   Monitor performance, conversions, search indexing and AI referral
    signals after launch.

## 4. Git workflow

-   Current work began on `feature/sales-support`.
-   Keep each landing-page change isolated in a feature branch from
    `dev`.
-   Create PRs with base `dev`.
-   Never push directly to protected `main`.
-   Ask Satvik to review and approve the final `dev` → `main` PR.

## 5. Recommended tools --- do not install all

  -----------------------------------------------------------------------
  Stage                   Tool                    Use
  ----------------------- ----------------------- -----------------------
  Baseline/final audits   Lighthouse              First and last audit

  Crawl/regression        SEO Crawl Audit OR      Pick one after trial
                          GoCrawl                 

  AEO/GEO checks          GEO Optimizer Skill     Evaluate
                                                  crawler/content
                                                  readiness

  Design critique         Hallmark OR Impeccable  Pick one

  Design references       Landing Kit, Awesome    Study and adapt
                          DESIGN.md               

  Browser tests           Playwright              Use

  Accessibility           axe-core                Use with Playwright

  Markup validation       html-validate           Optional

  Analytics               PostHog                 Planned

  Real-user vitals        web-vitals              Optional if needed
  -----------------------------------------------------------------------

## 6. Completion criteria

A landing page is ready for review when: - Its audience and offer are
immediately clear. - Content is accurate and specific to the pillar. -
It has a distinct, polished design consistent with AutoFlow. - Mobile
and desktop layouts work. - Metadata, canonical, social tags and
structured data are valid. - Internal links and CTAs work as intended. -
Accessibility and browser checks have no unresolved critical issues. -
Lighthouse findings have been reviewed and important issues fixed. - No
unrelated files or pages were changed. - The feature branch is pushed
and a PR to `dev` is ready.
