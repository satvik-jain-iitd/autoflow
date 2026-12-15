# AutoFlow Website --- GitHub Repository Research Review

**Scope:** 40 originally shortlisted repository entries across SEO,
AEO/GEO, Website Design and Website Development.\
**Project constraint:** Existing AutoFlow website is static HTML5 +
vanilla CSS + vanilla JavaScript, deployed from `website/` on Vercel.
Extend it; do not migrate frameworks without a strong reason.\
**Research date:** 4 December 2026. Repository activity, releases and
requirements can change; re-check before installation.

## How to read the decisions

-   **USE** --- useful candidate to adopt or run during this project. It
    does not mean install immediately.
-   **REFERENCE** --- study its ideas, rules, examples or research; no
    need to add it as a dependency.
-   **OPTIONAL** --- useful only if a specific need appears.
-   **SKIP** --- low relevance, duplicate coverage, excessive complexity
    or unsuitable for the current stack.
-   **VERIFY** --- the exact original entry could not be reliably
    verified; do not install it until corrected.

------------------------------------------------------------------------

## 1. SEO repositories

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------
  \#             Repository                                                                              Type / what it does AutoFlow        Reason and
                                                                                                                             decision        compatibility notes
  -------------- --------------------------------------------------------------------------------------- ------------------- --------------- --------------------
  1              [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse)                   Browser-based audit **USE**         Best baseline and
                                                                                                         tool for                            repeatable final
                                                                                                         performance,                        audit. Works against
                                                                                                         accessibility, best                 static pages without
                                                                                                         practices and SEO.                  becoming a runtime
                                                                                                         Can run in Chrome                   dependency. Already
                                                                                                         DevTools or as a                    the one completed
                                                                                                         Node CLI.                           review in the
                                                                                                                                             uploaded log.
                                                                                                                                             Apache-2.0.

  2              [harlan-zw/unlighthouse](https://github.com/harlan-zw/unlighthouse)                     Runs Lighthouse     **OPTIONAL**    Useful once AutoFlow
                                                                                                         across a whole                      has several landing
                                                                                                         site, discovers                     pages and more URLs.
                                                                                                         URLs and presents                   It requires Node
                                                                                                         multi-page reports.                 \>=22.18.0 and
                                                                                                                                             overlaps with
                                                                                                                                             running Lighthouse
                                                                                                                                             manually. MIT. For
                                                                                                                                             only four pages,
                                                                                                                                             Lighthouse per URL
                                                                                                                                             may be enough.

  3              [StJudeWasHere/seonaut](https://github.com/StJudeWasHere/seonaut)                       Self-hosted SEO     **SKIP for this Requires a Go
                                                                                                         crawler/dashboard   project**       application plus
                                                                                                         that reports broken                 MySQL/Docker-style
                                                                                                         links, redirects,                   deployment. Too much
                                                                                                         missing/duplicate                   infrastructure for a
                                                                                                         metadata and                        small static
                                                                                                         heading problems.                   marketing site;
                                                                                                                                             hosted service may
                                                                                                                                             be explored
                                                                                                                                             separately. MIT.

  4              [eliasdabbas/advertools](https://github.com/eliasdabbas/advertools)                     Python              **REFERENCE**   Valuable for deeper
                                                                                                         marketing/SEO                       research and data
                                                                                                         toolkit: crawl                      analysis, but Python
                                                                                                         websites, parse                     dependencies and
                                                                                                         robots.txt and                      workflows are
                                                                                                         sitemaps, analyse                   unnecessary for the
                                                                                                         logs, SERPs,                        immediate four-page
                                                                                                         keywords and                        build.
                                                                                                         content.                            

  5              [Patience-dot-devl/gocrawl](https://github.com/Patience-dot-devl/gocrawl)               Go crawler with     **EVALUATE /    Strong combined
                                                                                                         pluggable technical possible USE**  audit candidate and
                                                                                                         SEO, redirects,                     can run on Windows.
                                                                                                         links, robots,                      MIT. Requires Go
                                                                                                         sitemap,                            1.27+ according to
                                                                                                         structured-data,                    its current README;
                                                                                                         performance and                     headless checks need
                                                                                                         opt-in AEO/GEO                      Chromium. Compare it
                                                                                                         analyzers; outputs                  with SEO Crawl Audit
                                                                                                         JSON/CSV/HTML and                   before choosing one
                                                                                                         supports MCP.                       crawler.

  6              [MelnixDev/seo-crawl-audit](https://github.com/MelnixDev/seo-crawl-audit)               Local-first crawler **EVALUATE /    MIT, no paid SEO API
                                                                                                         with 40+ checks,    preferred       required, defaults
                                                                                                         HTML reports,       crawler         to bounded crawling
                                                                                                         resumable scans,    candidate**     and respects
                                                                                                         JSON snapshots,                     robots.txt. Node.js
                                                                                                         regression                          20/22/24 CI. Good
                                                                                                         comparisons, GitHub                 for repeatable
                                                                                                         Action and MCP                      audits after each
                                                                                                         support.                            deployment. Do not
                                                                                                                                             install alongside
                                                                                                                                             GoCrawl until we
                                                                                                                                             decide which one is
                                                                                                                                             more suitable.

  7              [seo-skills/seo-audit-skill](https://github.com/seo-skills/seo-audit-skill)             Agent-oriented SEO  **REFERENCE     Useful
                                                                                                         audit tool/skill    first**         checklist/rule
                                                                                                         with hundreds of                    source for the
                                                                                                         rules across                        coding agent. Avoid
                                                                                                         technical SEO,                      treating every
                                                                                                         content,                            heuristic
                                                                                                         performance,                        (e.g. arbitrary
                                                                                                         accessibility and                   word-count or
                                                                                                         structured data.                    title-length ranges)
                                                                                                                                             as a Google ranking
                                                                                                                                             requirement. Verify
                                                                                                                                             its runtime and
                                                                                                                                             licence before
                                                                                                                                             installing.

  8              [sethblack/python-seo-analyzer](https://github.com/sethblack/python-seo-analyzer)       Python crawler and  **REFERENCE /   The basic crawler is
                                                                                                         analyser for site   optional**      aimed at smaller
                                                                                                         structure, word                     HTML sites; AI
                                                                                                         counts, headings,                   analysis requires an
                                                                                                         links and technical                 Anthropic API
                                                                                                         SEO; newer AI                       key/model. Python
                                                                                                         analysis can assess                 stack is not needed
                                                                                                         GEO/content                         for the current
                                                                                                         signals.                            build. The
                                                                                                                                             repository
                                                                                                                                             identifies a
                                                                                                                                             BSD-style licence in
                                                                                                                                             its package
                                                                                                                                             metadata; confirm
                                                                                                                                             exact terms in
                                                                                                                                             LICENSE before
                                                                                                                                             reuse.

  9              [screpylabs/awesome-seo-tools](https://github.com/screpylabs/awesome-seo-tools)         Curated directory   **REFERENCE**   Directory, not a
                                                                                                         of SEO                              tool to install.
                                                                                                         products/tools                      Useful for
                                                                                                         across keyword                      discovering options,
                                                                                                         research, crawlers,                 but verify vendor
                                                                                                         schema, analytics,                  pricing and claims
                                                                                                         performance and                     independently.
                                                                                                         more.                               

  10             [ZensInk/awesome-open-source-seo](https://github.com/ZensInk/awesome-open-source-seo)   Curated list of     **REFERENCE /   Useful discovery
                                                                                                         open-source SEO     VERIFY          list only. Do not
                                                                                                         software and        maintenance**   install the list
                                                                                                         libraries.                          itself; inspect
                                                                                                                                             individual projects
                                                                                                                                             and their current
                                                                                                                                             licences/activity
                                                                                                                                             before choosing.
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------

### SEO conclusion

Use Lighthouse as the baseline. For repeated multi-page crawl audits,
choose **one** of GoCrawl or SEO Crawl Audit after a small trial. Keep
the rest as research/checklist resources. Do not install multiple
overlapping crawlers.

------------------------------------------------------------------------

## 2. AEO / GEO repositories

AEO (Answer Engine Optimization) and GEO (Generative Engine
Optimization) overlap in practice. In this project, the practical work
is to make AutoFlow content crawlable, clear, attributable,
well-structured and useful enough to be selected as a source. No
repository can guarantee AI citations.

  -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  \#             Repository                                                                                            Type / what it does                                      AutoFlow        Reason and compatibility
                                                                                                                                                                                decision        notes
  -------------- ----------------------------------------------------------------------------------------------------- -------------------------------------------------------- --------------- -------------------------
  1              [Auriti-Labs/geo-optimizer-skill](https://github.com/Auriti-Labs/geo-optimizer-skill)                 Open-source GEO audit engine with CLI/Python/MCP         **USE for       MIT. Strongest practical
                                                                                                                       workflows. Checks crawler access, robots, metadata,      audit, after    AEO/GEO audit candidate
                                                                                                                       JSON-LD, content structure, entity signals, discovery    review**        in this shortlist. Its
                                                                                                                       and samples citations.                                                   own documentation says it
                                                                                                                                                                                                measures readiness
                                                                                                                                                                                                signals and cannot
                                                                                                                                                                                                guarantee citations. Use
                                                                                                                                                                                                its audit findings as
                                                                                                                                                                                                evidence, not as an
                                                                                                                                                                                                unquestioned score.

  2              [elmohq/elmo](https://github.com/elmohq/elmo)                                                         Self-hosted AI visibility platform that tracks brand     **SKIP for      MIT, but requires Docker
                                                                                                                       mentions/citations across ChatGPT, Claude, Perplexity,   immediate       Compose, PostgreSQL,
                                                                                                                       Gemini and other answer engines; includes prompts,       website build;  TypeScript app and
                                                                                                                       competitor comparisons, reports and API/MCP.             revisit later** background workers; cloud
                                                                                                                                                                                                plan is paid. It is
                                                                                                                                                                                                monitoring
                                                                                                                                                                                                infrastructure, not a
                                                                                                                                                                                                page-building or on-page
                                                                                                                                                                                                optimisation tool.

  3              Original entry [GAIR-NLP/AutoGEO](https://github.com/GAIR-NLP/AutoGEO)                                **The supplied repository URL could not be verified.**   **CORRECT LINK; Academic research
                                                                                                                       The AutoGEO paper's code is linked to                    REFERENCE       framework that learns
                                                                                                                       [cxcscmu/AutoGEO](https://github.com/cxcscmu/AutoGEO).   only**          generative-engine
                                                                                                                                                                                                preferences and rewrites
                                                                                                                                                                                                content. Research
                                                                                                                                                                                                code/model workflow, not
                                                                                                                                                                                                a practical static-site
                                                                                                                                                                                                plugin. Do not use the
                                                                                                                                                                                                incorrect GAIR-NLP URL.

  4              [GEO-Optim/geo](https://github.com/GEO-Optim/geo)                                                     Official research implementation for the GEO paper,      **REFERENCE**   Apache-2.0. Useful to
                                                                                                                       including GEO-Bench, optimisation methods and evaluation                 understand the research
                                                                                                                       code.                                                                    basis of GEO, but
                                                                                                                                                                                                requires Python/conda and
                                                                                                                                                                                                is not a website plugin
                                                                                                                                                                                                or direct implementation
                                                                                                                                                                                                for AutoFlow.

  5              [AnswerDotAI/llms-txt](https://github.com/AnswerDotAI/llms-txt)                                       Proposal and examples for a root `/llms.txt` Markdown    **REFERENCE;    This is a proposed
                                                                                                                       file that summarises a site and links agents to useful   consider        convention, not a proven
                                                                                                                       pages.                                                   publishing a    Google ranking factor and
                                                                                                                                                                                file**          not a guarantee of AI
                                                                                                                                                                                                citations. AutoFlow can
                                                                                                                                                                                                author a concise,
                                                                                                                                                                                                accurate file manually if
                                                                                                                                                                                                it adds clarity.

  6              [sherwinvishesh/OpenGSO](https://github.com/sherwinvishesh/OpenGSO)                                   Framework-agnostic npm tool that scores AI readability   **EVALUATE; do  Apache-2.0. Interesting
                                                                                                                       and can generate Markdown twins of pages plus            not integrate   for
                                                                                                                       robots.txt, llms.txt and sitemap.xml.                    blindly**       static-site/AI-readable
                                                                                                                                                                                                output, but
                                                                                                                                                                                                middleware/URL-serving
                                                                                                                                                                                                behaviour must be tested
                                                                                                                                                                                                against Vercel static
                                                                                                                                                                                                hosting. First compare
                                                                                                                                                                                                its generated files with
                                                                                                                                                                                                hand-authored static
                                                                                                                                                                                                files.

  7              [AlexjComeau/marmalade](https://github.com/AlexjComeau/marmalade)                                     Open-source AEO/GEO brand-visibility tracker positioned  **REFERENCE /   Public repository, MIT
                                                                                                                       as an alternative to commercial brand-monitoring tools.  later           licence. It is for
                                                                                                                                                                                evaluation**    monitoring brand
                                                                                                                                                                                                recommendations in AI
                                                                                                                                                                                                answers, not directly
                                                                                                                                                                                                improving page HTML.
                                                                                                                                                                                                Review its current
                                                                                                                                                                                                deployment and
                                                                                                                                                                                                provider/API requirements
                                                                                                                                                                                                before considering
                                                                                                                                                                                                self-hosting.

  8              [yaojingang/GEOInflow](https://github.com/yaojingang/GEOInflow)                                       Self-hosted web and AI crawler analytics: visitor        **SKIP for now; MIT, but it is a separate
                                                                                                                       activity, AI-search referrals, crawler logs, content     revisit with    analytics platform with
                                                                                                                       coverage and conversions.                                analytics       database/server
                                                                                                                                                                                strategy**      components. AutoFlow
                                                                                                                                                                                                plans PostHog; avoid
                                                                                                                                                                                                deploying overlapping
                                                                                                                                                                                                analytics systems without
                                                                                                                                                                                                a clear measurement gap.

  9              [Altyzo/awesome-aeo-geo](https://github.com/Altyzo/awesome-aeo-geo)                                   Curated directory of AEO/GEO research, benchmarks,       **REFERENCE**   Directory only. Use to
                                                                                                                       tools, structured-data resources and standards.                          discover sources and
                                                                                                                                                                                                validate claims; no
                                                                                                                                                                                                installation.

  10             [sasateguh/awesome-ai-search-visibility](https://github.com/sasateguh/awesome-ai-search-visibility)   Weekly-updated directory of AI search visibility tools   **REFERENCE**   Directory only. Useful
                                                                                                                       and research, including tracking, llms.txt and                           for monitoring the
                                                                                                                       AI-crawler projects.                                                     evolving field, but check
                                                                                                                                                                                                dates, evidence and
                                                                                                                                                                                                project maturity before
                                                                                                                                                                                                adopting listed tools.
  -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

### AEO/GEO conclusion

The best practical candidate is **GEO Optimizer Skill** for auditing.
Manually implement only justified improvements: crawlable HTML, strong
page content, accurate author/company information, useful FAQs, valid
structured data, robots policy and clear internal links. Treat
`llms.txt` as optional supporting documentation, not a ranking trick. AI
visibility tracking can be a later phase.

**Correction:** The original AutoGEO link appears incorrect. Use
`cxcscmu/AutoGEO` if the academic project is to be referenced.

------------------------------------------------------------------------

## 3. Website Design repositories

  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
  \#             Repository                                                                              Type / what it does  AutoFlow        Reason and compatibility
                                                                                                                              decision        notes
  -------------- --------------------------------------------------------------------------------------- -------------------- --------------- --------------------------
  1              [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill)                         Agent skill for art  **EVALUATE /    Strong anti-generic design
                                                                                                         direction,           possible USE**  workflow. Requires Node
                                                                                                         consistent design                    22+ and
                                                                                                         systems, real                        Chrome/Edge/Chromium for
                                                                                                         imagery, controlled                  its checks. Confirm
                                                                                                         motion and                           installation support for
                                                                                                         browser-based design                 the selected coding agent
                                                                                                         checks.                              before use.

  2              [pbakaus/impeccable](https://github.com/pbakaus/impeccable)                             Design vocabulary    **USE as design Apache-2.0. Useful during
                                                                                                         and agent skills for review          design critique and
                                                                                                         polishing, critique, guidance**      iteration; not a website
                                                                                                         UX audits and                        framework. Check the
                                                                                                         preventing generic                   current agent
                                                                                                         interface patterns.                  integration/installation
                                                                                                                                              route before enabling it
                                                                                                                                              in OpenCode.

  3              [Nutlope/hallmark](https://github.com/Nutlope/hallmark)                                 Anti-AI-slop design  **STRONG        MIT. Explicitly supports
                                                                                                         skill with themes,   candidate for   OpenCode. Requires Node
                                                                                                         real-browser         testing**       18+; rendered browser
                                                                                                         linting, responsive                  checks need Chrome and
                                                                                                         checks and                           Puppeteer Core. It can
                                                                                                         redesign/audit                       redesign existing pages,
                                                                                                         modes.                               so start with `audit` or a
                                                                                                                                              disposable copy---not a
                                                                                                                                              live project-wide
                                                                                                                                              redesign.

  4              [anthropics/skills](https://github.com/anthropics/skills)                               Anthropic's          **REFERENCE**   Useful design principles
                                                                                                         collection of agent                  and prompt structure. It
                                                                                                         skills, including a                  is Anthropic's skills
                                                                                                         `frontend-design`                    implementation; do not
                                                                                                         skill for                            assume every skill
                                                                                                         distinctive visual                   installs unchanged in
                                                                                                         direction and                        OpenCode.
                                                                                                         implementation.                      

  5              [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md)           Collection of        **USE as        MIT collection. Pick
                                                                                                         DESIGN.md files      reference**     selected patterns as
                                                                                                         describing real                      inspiration; do not copy
                                                                                                         brands' design                       another brand wholesale.
                                                                                                         tokens, typography,                  Create an
                                                                                                         layout and component                 AutoFlow-specific design
                                                                                                         rules.                               specification.

  6              [AkashPriyadarshii/design-genius](https://github.com/AkashPriyadarshii/design-genius)   Skill that fuses     **SKIP as an    Repository was archived by
                                                                                                         real design systems  active          its owner on 5 November
                                                                                                         into a custom        dependency;     2026. It also expects a
                                                                                                         DESIGN.md.           REFERENCE       local library of other
                                                                                                                              only**          design repositories.
                                                                                                                                              Prefer maintained
                                                                                                                                              alternatives. MIT.

  7              [dkadts/landing-kit-building](https://github.com/dkadts/landing-kit-building)           Anti-generic         **REFERENCE     Stack matches AutoFlow's
                                                                                                         landing-page         strongly**      static site. However, its
                                                                                                         workflow with locked                 documented workflow is
                                                                                                         design decisions,                    oriented around Claude
                                                                                                         tokens and semantic                  Code/Anthropic Agent SDK,
                                                                                                         HTML/CSS/JS; no                      so adapt the design rules
                                                                                                         framework required.                  rather than assuming its
                                                                                                                                              skills run natively in
                                                                                                                                              OpenCode. MIT.

  8              [greensock/GSAP](https://github.com/greensock/GSAP)                                     Framework-agnostic   **OPTIONAL**    Can work with vanilla JS
                                                                                                         JavaScript animation                 and has no core
                                                                                                         library for                          dependencies. Use only if
                                                                                                         sequenced,                           a specific interaction
                                                                                                         scroll-based and                     genuinely benefits;
                                                                                                         SVG/CSS animation.                   respect reduced-motion
                                                                                                                                              preferences and check the
                                                                                                                                              current GSAP licence terms
                                                                                                                                              before distribution/use.

  9              [juliangarnier/anime](https://github.com/juliangarnier/anime)                           JavaScript animation **OPTIONAL /    Alternative animation
                                                                                                         engine for           choose instead  library. Do not add both
                                                                                                         DOM/SVG/object       of GSAP if      animation libraries for a
                                                                                                         animation.           simpler**       few landing-page effects.
                                                                                                                                              Verify the current
                                                                                                                                              major-version API and
                                                                                                                                              licence before adoption.

  10             [arumwu/design-md-skill](https://github.com/arumwu/design-md-skill)                     Agent skill that     **REFERENCE /   MIT skill, depends on the
                                                                                                         helps choose among   optional**      VoltAgent design library.
                                                                                                         74 real-world                        Useful for exploring
                                                                                                         DESIGN.md brand                      visual directions; use the
                                                                                                         references.                          selected design principles
                                                                                                                                              to produce AutoFlow's own
                                                                                                                                              system rather than imitate
                                                                                                                                              a brand.
  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------

### Design conclusion

For the actual work, test **Hallmark** or **Impeccable** (not both
initially) for critique, and use **Landing Kit** plus **Awesome
DESIGN.md** as references. Define an AutoFlow design system before
coding. Animation is optional; do not add GSAP and Anime.js together.

------------------------------------------------------------------------

## 4. Website Development repositories

  ------------------------------------------------------------------------------------------------------------------------------------------------------
  \#             Repository                                                                      Type / what it     AutoFlow       Reason and
                                                                                                 does               decision       compatibility notes
  -------------- ------------------------------------------------------------------------------- ------------------ -------------- ---------------------
  1              [microsoft/playwright](https://github.com/microsoft/playwright)                 Browser automation **USE**        Excellent for
                                                                                                 and end-to-end                    checking navigation,
                                                                                                 testing across                    forms, CTAs,
                                                                                                 Chromium, Firefox                 responsive layouts
                                                                                                 and WebKit;                       and browser
                                                                                                 supports                          behaviour. It is a
                                                                                                 screenshots,                      development/test
                                                                                                 mobile emulation                  dependency, not a
                                                                                                 and interaction                   runtime website
                                                                                                 tests.                            dependency.

  2              [dequelabs/axe-core](https://github.com/dequelabs/axe-core)                     Automated          **USE through  Good accessibility
                                                                                                 accessibility      Playwright or  coverage. MPL-2.0.
                                                                                                 testing engine for audit          Automated checks do
                                                                                                 web interfaces.    tooling**      not replace keyboard
                                                                                                                                   and screen-reader
                                                                                                                                   testing.

  3              [pa11y/pa11y](https://github.com/pa11y/pa11y)                                   CLI/Node tool for  **OPTIONAL**   Useful, but overlaps
                                                                                                 running WCAG                      with axe-core and
                                                                                                 accessibility                     Lighthouse. Current
                                                                                                 checks on pages.                  Pa11y 10 requires
                                                                                                                                   Node 22.13.0 or
                                                                                                                                   above. Select one
                                                                                                                                   primary accessibility
                                                                                                                                   test path.

  4              [html-validate/html-validate](https://github.com/html-validate/html-validate)   Offline HTML5      **USE /        Directly relevant to
                                                                                                 validator for full optional**     static HTML pages.
                                                                                                 documents and                     Can catch structural
                                                                                                 fragments; checks                 mistakes before
                                                                                                 invalid markup                    deployment. Confirm
                                                                                                 locally.                          the upstream
                                                                                                                                   project's current
                                                                                                                                   licence and release
                                                                                                                                   status before pinning
                                                                                                                                   a version.

  5              [GoogleChrome/web-vitals](https://github.com/GoogleChrome/web-vitals)           Small JavaScript   **OPTIONAL;    Useful for field
                                                                                                 library for        defer          performance
                                                                                                 measuring          decision**     monitoring, but
                                                                                                 real-user Core Web                PostHog is already
                                                                                                 Vitals (LCP, INP,                 planned. Only add it
                                                                                                 CLS, plus                         if we define where
                                                                                                 FCP/TTFB).                        metrics are sent and
                                                                                                                                   how they will be
                                                                                                                                   used. Apache-2.0.

  6              [eslint/eslint](https://github.com/eslint/eslint)                               Static             **OPTIONAL**   Useful if the site's
                                                                                                 analysis/linting                  JavaScript grows or
                                                                                                 for JavaScript to                 we establish lint
                                                                                                 catch code issues                 checks. Adds
                                                                                                 and enforce rules.                configuration and npm
                                                                                                                                   tooling; not
                                                                                                                                   essential for a small
                                                                                                                                   static site. MIT.

  7              [prettier/prettier](https://github.com/prettier/prettier)                       Opinionated        **OPTIONAL /   Helps maintain
                                                                                                 formatter for      useful**       consistent formatting
                                                                                                 HTML, CSS,                        across pages and
                                                                                                 JavaScript, JSON                  shared styles. It
                                                                                                 and other formats.                changes formatting,
                                                                                                                                   not logic. MIT.

  8              [web-platform-tests/wpt](https://github.com/web-platform-tests/wpt)             Large              **SKIP for     Designed for browser
                                                                                                 cross-browser test now**          engines and platform
                                                                                                 suite for web                     conformance, not
                                                                                                 platform                          routine testing of a
                                                                                                 standards.                        small marketing
                                                                                                                                   website.

  9              [GoogleChrome/lighthouse](https://github.com/GoogleChrome/lighthouse)           Same Lighthouse    **USE once;    Do not install or
                                                                                                 project listed     duplicate      configure it twice.
                                                                                                 under SEO.         entry**        It belongs in both
                                                                                                                                   SEO and development
                                                                                                                                   QA.

  10             [pa11y/pa11y-ci](https://github.com/pa11y/pa11y-ci)                             Runs Pa11y         **OPTIONAL**   Useful after sitemap
                                                                                                 accessibility                     and CI checks exist.
                                                                                                 tests across URL                  Redundant if
                                                                                                 lists or a sitemap                Playwright +
                                                                                                 in CI.                            axe-core/Lighthouse
                                                                                                                                   already provide
                                                                                                                                   adequate checks.
  ------------------------------------------------------------------------------------------------------------------------------------------------------

### Development conclusion

Use Playwright for browser testing, Lighthouse for overall audits and
axe-core for accessibility. Add HTML Validate if the build benefits from
automated markup checks. Keep ESLint/Prettier optional and avoid
redundant accessibility tools.

------------------------------------------------------------------------

## Cross-category decisions and corrections

1.  Lighthouse appears twice in the original 40; it is one repository
    and should be counted once for adoption.
2.  SEO crawler choices overlap. Trial GoCrawl and SEO Crawl Audit, then
    choose one.
3.  Accessibility choices overlap. Prefer axe-core integrated with
    Playwright; use Pa11y only if it provides a specific additional
    benefit.
4.  GSAP and Anime.js overlap. Choose at most one, and only if needed.
5.  `GAIR-NLP/AutoGEO` could not be verified as the intended repository.
    The paper links to `cxcscmu/AutoGEO`; use that corrected repository.
6.  Curated "awesome" repositories are directories, not installable
    website tools.
7.  Skills written for Claude/Anthropic environments may need adaptation
    for OpenCode. Verify skill discovery/commands before installation.
8.  No repository should be installed directly into the production
    website simply because it was shortlisted. Separate agent skills,
    developer tools, test dependencies and runtime website libraries.
