# AutoFlow Website --- Optimization Recommendations

## 1. Existing project baseline

Based on the repository audit already performed in Antigravity and the
files uploaded in this conversation:

-   Website source: `website/`
-   Stack: static HTML5, vanilla CSS3 and vanilla JavaScript.
-   Deployment: static site on Vercel, with `website/` as root.
-   Existing page: `website/index.html`, a single-page site with
    hash-anchor navigation.
-   Existing sections: Hero, Capabilities, Core Verticals, Comparison,
    Approach, FAQ, Contact/Brief Builder and Footer.
-   Existing verticals: Sales & Customer Support, Social Media &
    Content, Finance & Accounting.
-   Existing structured data includes Organization, Person, WebSite,
    WebPage, BreadcrumbList, Service and FAQPage.
-   Contact brief builder is frontend-only; it copies/opens an email
    draft rather than posting to a backend.
-   The previous audit identified missing references/files:
    `og-image.png`, `llms.txt`, `sitemap.xml`, and `robots.txt`.
-   No analytics integration was detected in that audit.

Do not assume these findings remain current after any unrecorded code
changes. Recheck the actual branch before implementation.

## 2. Recommended decisions

### SEO

-   Use Google Lighthouse as the first baseline and final audit tool.
-   Choose one site crawler only if needed: trial SEO Crawl Audit and
    GoCrawl; likely start with SEO Crawl Audit because it is
    local-first, has resumable scans and regression snapshots, and does
    not require a separate Go runtime.
-   Use SEO audit skill rules as a checklist, not as unquestionable
    ranking factors.
-   Create and validate `robots.txt` and `sitemap.xml`.
-   Give every landing page a unique title, description, canonical URL,
    Open Graph title/description/image and a meaningful H1.
-   Use descriptive internal links between the homepage and all three
    landing pages.
-   Ensure pages have useful, human-written copy, clear headings,
    working CTAs and fast-loading assets.
-   Avoid keyword stuffing, duplicate boilerplate and thin
    near-identical landing pages.

### AEO / GEO

-   Use GEO Optimizer Skill to audit readiness, after checking its
    install requirements and output.
-   Make key business information and service details visible in the
    page HTML; do not rely on content hidden behind client-side
    interactions.
-   Add accurate, page-specific structured data only when it matches
    visible content.
-   Provide clear, concise answers to real customer questions in the FAQ
    sections.
-   Explain AutoFlow's process, service boundaries, supported
    integrations and trust signals accurately.
-   Consider `llms.txt` as an optional concise index of key pages; do
    not claim it guarantees AI citations or Google ranking gains.
-   Do not deploy Elmo or GEOInflow analytics infrastructure yet;
    PostHog is already planned and we should avoid overlapping systems.
-   Monitor actual AI referrals and brand mentions later, if there is a
    practical measurement method.

### Design

-   Preserve AutoFlow's existing identity and improve consistency rather
    than replacing it with a generic template.
-   Before page coding, define a small shared design specification:
    typography, colour tokens, spacing, content width, buttons, cards,
    icon style, borders, shadows, responsive breakpoints and motion
    rules.
-   Use Landing Kit and Awesome DESIGN.md as references, not as a
    wholesale template.
-   Test Hallmark or Impeccable for design critique; do not enable both
    at once initially.
-   Use real product/process diagrams and relevant visuals where they
    explain the automation. Avoid decorative clutter and generic stock
    imagery.
-   Respect reduced-motion settings. Animation libraries are optional
    and should be added only for a clear interaction benefit.

### Development / QA

-   Use Playwright for desktop/mobile browser tests and critical user
    journeys.
-   Use axe-core for automated accessibility checks, ideally through
    Playwright.
-   Use Lighthouse for performance, SEO and best-practice audits.
-   Add HTML Validate if it catches markup issues that the current
    workflow misses.
-   Keep ESLint and Prettier optional until the JavaScript code size or
    collaboration needs justify them.
-   Do not use the full Web Platform Tests suite for this marketing-site
    task.
-   Test forms and CTAs honestly. The existing contact brief builder is
    not a backend lead form; do not label it as one unless a real
    submission endpoint is implemented.

## 3. Small recommended toolset

  -----------------------------------------------------------------------
  Need                    Recommended choice      When
  ----------------------- ----------------------- -----------------------
  SEO/performance         Lighthouse              Before build, after
  baseline and final                              each major page and
  audit                                           before launch

  Multi-page crawl and    SEO Crawl Audit OR      After pages exist;
  regression tracking     GoCrawl                 choose one

  AEO/GEO readiness audit GEO Optimizer Skill     After page content and
                                                  technical metadata
                                                  exist

  Design critique         Hallmark OR Impeccable  During design and after
                                                  first implementation

  Design references       Landing Kit + Awesome   Before page authoring
                          DESIGN.md               

  Browser testing         Playwright              During and after
                                                  development

  Accessibility           axe-core via Playwright During and after
                                                  development

  HTML validation         html-validate           Optional, before merge

  Behaviour analytics     PostHog                 Before launch

  Real-user Web Vitals    web-vitals              Only if PostHog does
                                                  not meet the
                                                  measurement requirement
  -----------------------------------------------------------------------

## 4. What not to install

-   Do not install all 40 repositories.
-   Do not install two SEO crawlers at once.
-   Do not install Lighthouse twice because it appears in two
    categories.
-   Do not install both GSAP and Anime.js for a few minor animations.
-   Do not deploy both Elmo and GEOInflow while PostHog is planned.
-   Do not migrate the website to React/Next.js merely because a design
    skill uses those stacks.
-   Do not add tools that require paid APIs or separate servers unless
    the business value is clear.
