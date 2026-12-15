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
A visitor picks one of the 25 jobs and steps through it, one moment at a time. The page is built on the focus view: a tree of jobs on the left, then the steps line, the stage and three panels (This step uses, this moment, Goes out). A camera keeps the current node in the middle of the stage, so a job can be as long as it likes. Each job on a pillar page links to its own view, for example `/how-it-works/#/sal1`. The rules of the page are in `docs/website/DESIGN.md` ("The job explorer").

- **Keys:** left and right arrows step, Ctrl K or Cmd K opens search.
- **Ticks:** a workflow is ticked when its last moment was opened. The ticks are kept in the visitor's own browser (`localStorage`, key `af-explored`). The ticks are never sent anywhere.
- **What the page tells analytics:** two events, through the site's analytics file, with no cookie and nothing kept in the browser: `explorer_job_opened` (the job, its name, and whether it is the 1st, 2nd ... job opened on this visit) and `explorer_job_finished` (the job, its name, its number of moments). "Book a call" on this page is told by the site's own `cta_clicked` event, with `source_page` `/how-it-works/`. Nothing about the visitor is sent.
- **Files:** `how-it-works/index.html`, `assets/explore.css`, `assets/explore.js`, `assets/data/graph.json`, and five small icons in `assets/icons/` (search, folder, chevron, menu, arrow left).

Nothing on the stage is typed by hand. The page reads one data file, `assets/data/graph.json`. Two scripts make it from the workflow build (the folder `autoflow_blueprint/` in this repo): `build_story.py` reads the step boxes, and `build_graph.py` adds every node, its wires and what it adds to the record. At its end `build_graph.py` calls `build_flow.py`, which adds what each step reads ("This step uses"), the boxes of the form that starts a job, and the steps that hand information to someone outside the workflow. A new workflow in the build becomes a new journey on the page. No workflow address or id is in that file.

A job has one name on the whole site: the heading above its "See the steps" link on its pillar page. `build_graph.py` and the systems map both read the names from there (`docs/website/site_names.py`). To rename a job, change that heading, then run the commands below.

One switch decides whether workflow codes such as "SAL1 SUB 10" are shown: `SHOW_CODES` at the top of `docs/website/build_graph.py`. It is off.

To refresh the data after the workflows or a job name change, run these from the repo root:

```bash
python3 docs/website/build_story.py autoflow_blueprint /tmp/af_story.json "$(git log -1 --format=%h -- autoflow_blueprint/workflows)"
python3 docs/website/test_story.py /tmp/af_story.json
python3 docs/website/build_graph.py autoflow_blueprint /tmp/af_story.json website/assets/data/graph.json
python3 docs/website/test_graph.py website/assets/data/graph.json
python3 docs/website/test_flow.py website/assets/data/graph.json
python3 docs/website/build_map.py autoflow_blueprint website
python3 docs/website/test_site.py autoflow_blueprint website
python3 docs/website/check_io.py . /tmp/af_panels.json
```

All five must end with "all checks passed". `test_story.py` checks the build as a whole (149 workflows, 419 steps, 1,667 parts). `test_graph.py` checks the file the page loads (61 journeys, 338 steps, 1,486 nodes, 1,486 wires, 1,066 moments), that every journey holds together, and that no address, email, id, workflow code or secret-looking text is in it. If the build grows, the counts change: change the pass marks at the top of a test only after the new counts are agreed. `/tmp/af_story.json` is a working file. The site does not ship it.

To check the page itself after any change to it, serve the site and run the two browser tests:

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory website
node docs/website/check_explorer.mjs http://127.0.0.1:8765 /tmp/explorer-shots
node docs/website/sweep_focus.mjs http://127.0.0.1:8765
node docs/website/check_map.mjs http://127.0.0.1:8765
node docs/website/walk_io.mjs http://127.0.0.1:8765 /tmp/af_panels.json
```

- `test_flow.py` checks what `build_flow.py` added: 28 jobs show the 86 boxes of their form, no bookkeeping name is a row, every field read has a plain name, and the moments that hand information outside (team 35, approver 31, the person it is for 27, the AI model 4, the AI model only sometimes 29, payment 2, public page 1, speech-to-text 1).
- `check_explorer.mjs` is the click-through (79 checks): stepping, the address, the 25 links from the pillar pages and from the map on the home page, choices, chips, the steps line, the tree, search, the drawer, the phone bar, motion switched off, the error state, the saved ticks, "This step uses" and the next-step line, and the three things the page tells analytics. Its last line must read "all 79 click-through checks passed".
- `sweep_focus.mjs` walks every moment of every journey (1,066) at four screen sizes and checks the promises of the focus view. Its last line must read "every promise held at every moment of every journey". To walk other screen sizes too, name them: `node docs/website/sweep_focus.mjs http://127.0.0.1:8765 1366x650,1920x1080`.

- `check_io.py` checks a second way what the page says each step uses and gives. It shares no code with `build_graph.py` or `build_flow.py` (only the list of bookkeeping names). It finds every node, field and wire of every journey again in the build, checks that "Starts from" names the start the walk shows, and that example values say what the demo data says. It checks that the form boxes shown are the form's own boxes, that every field in "This step uses" is named in the build where that step can read it, and (a plain second reading of the code) that no field the code reads is left out. It also writes down what the panels and the two lines in the middle must show at every moment.
- `walk_io.mjs` reads that file and, in a real browser, compares it with "This step uses", "Goes out", the line about sending and the line about the next step, at every moment of every journey (1,066), at four screen sizes (1440x900, 1280x800, 1100x720 and a 390px phone). It also checks that "This step uses" shows at most 4 rows on a wide screen and 6 on a phone, and never needs its own scroll bar on a wide screen. Its last line must read "every panel at every moment shows what the build says".
- **Example values ("Demo: ...")** are shown on two journeys: "Form enquiry" and "Email enquiry". The build's demo data holds enquiries that arrived by web form and by email, and a journey shows an enquiry only if it arrived on that journey's own channel. For the other journeys the build holds no saved run to read values from. Nothing is typed by hand.
- `check_map.mjs` looks at the systems map on the home page (22 checks): 5 columns, 25 links, the shared blocks (every kind with its sign, name and blocks, every block on one line with its number, the size of the map), every width from 320px to 1920px, no job name on two lines, the keyboard, and the page with JavaScript switched off. Its last line must read "all 22 map checks passed".

All three need Playwright and Chrome. Their first lines say how to point at them.

Two older tests in `tests/` open all ten pages: `node tests/csp_no_console_errors.mjs` (no console error under the site's security header) and `node tests/posthog_no_storage.mjs` (no cookie and nothing stored in the browser). Bhavya wrote the wider page lists.

To send someone the page before it is live, make one file that holds everything (styles, script, data and icons):

```bash
python3 docs/website/make_preview.py website how-it-works/index.html /tmp/autoflow-how-it-works-preview.html
```

## The systems map (home page)

The section "All 25 jobs on one map" shows the five pillars with their 25 jobs, and under them the shared Core blocks ("Under the jobs: 22 shared blocks"). Each job opens its steps on `/how-it-works/`. The idea and the first form are Bhavya's.

- **It is written by a script.** Everything between `<!-- map:start` and `<!-- map:end -->` in `index.html` comes from `docs/website/build_map.py`. Do not edit it by hand: the test fails when the page and the script differ.
- **Where its facts come from:** the pillars and job names from the five pillar pages, the Core blocks and every number from the build. A job "uses" a block when one of its workflows calls it, or calls another block that calls it.
- **How the shared blocks are shown:** sorted by the kind of work they do, in seven kinds (Understand, Write, Your records ...). The kinds, their names and their signs are the job explorer's own: the script reads each block's action from `SHARED_STEP_ACTION` in `build_graph.py` and the signs from `assets/explore.js`. The list of kinds is `KINDS_OF_WORK` at the top of `build_map.py`. A new shared block with a new action needs one line there, or the script stops and says so.
- **The number beside a block** is how many of the 25 jobs use it. `test_site.py` counts it a second way, on its own (it reads the workflow files as plain text). If the script and the test ever disagree, the test fails.
- **Styles:** the `.sysmap` rules at the end of `assets/site.css`. No new file is loaded and it needs no JavaScript.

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
