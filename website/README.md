# AutoFlow website

Marketing site for AutoFlow, deployed at https://autoflow.satvik-jain.com.

## Deployment
This is a self-contained static HTML website. It is hosted on Cloudflare Pages (project `autoflow`) at https://autoflow.satvik-jain.com.

Every push to `main` that changes `website/**` runs the GitHub Action `.github/workflows/deploy-website.yml`. It deletes this README, then uploads the `website` folder with `wrangler pages deploy`. You can also run it by hand from the Actions tab (workflow_dispatch).

The repo needs two secrets: `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. Never put their values in a file.

## Pages
The site follows the five-pillar framework in `autoflow_core/templates/00_engine_standards/pillar_framework_v1.md`. The pillars always appear in this order.

| Page | Address |
|---|---|
| Home | `/` |
| 1. Marketing | `/social-media-automation/` |
| 2. Sales | `/sales-automation/` |
| 3. Support | `/customer-support-automation/` |
| 4. Finance | `/finance-document-automation/` |
| 5. Operations | `/operations-automation/` |
| Step through a job | `/how-it-works/` |
| The Pilot | `/pilot/` |
| Write a brief | `/brief/` |
| Not found | `/404.html` |

Every page loads the same three files: `assets/site.css`, `assets/site.js` and `assets/analytics/posthog.js`. The job explorer page also loads `assets/explore.css` and `assets/explore.js`. The design rules are in `docs/website/DESIGN.md` (kept outside this folder so it is not published).

## The job explorer (`/how-it-works/`)
A visitor picks one of the 25 jobs and steps through it, like a lesson in a course app: a tree of jobs on the left, a stage that draws the route in the middle, the step you are on at the right. Each job on a pillar page links to its own view, for example `/how-it-works/#/sal1`. The address keeps the place: `#/sal1/main-01/3` is the job SAL-1, its first workflow, step 3.

- **Keys:** left and right arrows step, R replays, Space pauses, Ctrl K or Cmd K opens search.
- **Ticks:** a workflow is ticked when its last step was opened. The ticks are kept in the visitor's own browser (`localStorage`, key `af-explored`). Nothing is sent anywhere.
- **Files:** `how-it-works/index.html`, `assets/explore.css`, `assets/explore.js`, `assets/data/story.json`, and seven small icons in `assets/icons/` (search, play, replay, folder, chevron, menu, arrow left).

Nothing on that page is typed by hand. It reads one data file, `assets/data/story.json`, which a script makes from the step boxes of the workflow build (branch `feat/autoflow-pillar-systems`). The step card lists the node names and the workflow code of each step.

To refresh the data after the workflows change, run these from the repo root:

```bash
git fetch origin feat/autoflow-pillar-systems:refs/remotes/origin/feat/autoflow-pillar-systems
mkdir -p /tmp/af_build
git archive origin/feat/autoflow-pillar-systems autoflow_blueprint/workflows autoflow_blueprint/install/registry.json autoflow_blueprint/install/folders.json | tar -x -C /tmp/af_build
python3 docs/website/build_story.py /tmp/af_build/autoflow_blueprint website/assets/data/story.json "$(git rev-parse --short origin/feat/autoflow-pillar-systems)"
python3 docs/website/test_story.py website/assets/data/story.json
```

The test must end with "all checks passed". It checks the counts (149 workflows, 419 steps, 1,667 parts), that every link resolves, and that no internal name, address or secret-looking text is in the file. If the build grows, change the pass marks at the top of the test in the same commit and say why. To change a sentence, change the step box in the workflow build, or add a wording rule to `REWORD` in `docs/website/build_story.py`. Do not edit `story.json` by hand.

To check the page itself after any change to it, serve the site and run the click-through (45 checks: stepping, the stage, keys, pause, the tree, search, the drawer, the phone bar, motion switched off, and the error state):

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory website
node docs/website/check_explorer.mjs http://127.0.0.1:8765 /tmp/explorer-shots
```

## The one action: Book a call
Every "Book a call" button points at the Cal.com booking page `https://cal.com/satvik-jain-maqfy3/30min`. To change it, search the `website` folder for that address and replace it everywhere.

## Chat link (WhatsApp or Telegram)
Pages carry hidden "Chat with us" links marked `data-chat-link`. They stay hidden until `CHAT_URL` at the top of `assets/site.js` holds a real public link. Set it once and the links appear on every page.

## Brief builder
The form on `/brief/` is a front-end tool only. It builds a short brief that the visitor copies or opens in their own email app. It does not transmit or store anything, and the email draft has no recipient filled in. Before treating it as a lead form, connect a verified business inbox through a server-side endpoint or an n8n webhook. Never expose webhook secrets in browser code.

## Content integrity
No invented customer logos, testimonials, case studies or performance metrics are used. The approval messages shown on the pages are samples of the product, not client data. Add verified proof points when available.

## Files no longer used by any page
These are left in place and can be deleted: `customer-support-automation/support.css` and `support.js`, `finance-document-automation/finance.css` and `finance.js`, `social-media-automation/social.css` and `social.js`, and `assets/diagrams/`.
