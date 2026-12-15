# AutoFlow website design system

Version 1.4, 2026-12-15 (the map sorts the shared blocks by the kind of work they do; 1.3 added the systems map on the home page, one name per job, and the menu opening the explorer; 1.2 rebuilt the job explorer on the focus view; 1.1 added it). This file locks the look and the rules of the website in `website/`. Every page reads from one stylesheet, `website/assets/site.css`, whose token block matches the values below. Change a value here and there together.

## What the site is for

A first-time visitor understands in 10 seconds what AutoFlow does for their business, and books a call.

- **Visitor:** an owner or manager of a small or mid-sized business. Not technical. Often on a phone.
- **One action:** "Book a call", always in those words.
- **Story:** the answer first, then the five pillars in a fixed order, then how it works, then how to start, then the call.
- **Pillar order:** Marketing, Sales, Support, Finance, Operations. Never reordered.

## Colour

| Token | Value | Use |
|---|---|---|
| `--color-paper` | `#f1f0ea` | Page background |
| `--color-paper-2` | `#e8e7df` | Bands and wells |
| `--color-paper-3` | `#dce4df` | Second well step |
| `--color-card` | `#f8f7f3` | Cards and form fields |
| `--color-ink` | `#101b22` | Text, primary button, ink bands |
| `--color-ink-2` | `#2c373c` | Secondary text |
| `--color-muted` | `#4d5a5f` | Meta text, field edges |
| `--color-rule` | `#c9cbc3` | Hairlines |
| `--color-accent` | `#176b8a` | Links on hover, numerals, check marks, focus ring |
| `--color-accent-ink` | `#f7f6f1` | Text on the accent |
| `--color-signal` | `#a4491e` | The "You approve" tag |
| `--color-on-ink` | `#f1f0ea` | Text on ink bands |
| `--color-on-ink-2` | `#c4cfcc` | Secondary text on ink bands |
| `--color-accent-on-ink` | `#8fc5d0` | Accent on ink bands |

The accent is a signal, not a fill. It stays under about 5% of any screen. The logo's orange `#d87543` appears only in the logo.

## Type

- **One family:** Archivo, for headings and body. No monospace labels.
- **Weights:** 400 body, 500 labels and links, 600 headings and buttons. 700 is the logo only.
- **Sizes at 1440px:** hero 72px, pillar hero and statement 60px, section heading 52px, item title 25px, lead 21px, body 16px, labels 14px.
- **Headings:** tracking -0.03em, line height 1.02 to 1.1, balanced wrapping.
- **Labels:** sentence case, never capitals, never letter-spaced.

## Space and shape

- **Spacing scale:** 2, 4, 8, 12, 16, 24, 40, 64, 96, 144px. No other padding, margin or gap values.
- **Container:** 1440px wide with 64px gutters (24px on tablets, 16px on phones).
- **Section gaps:** 120, 144 or 176px, mixed.
- **Radius:** 8px for buttons and fields, 12px for cards and wells.
- **Depth:** hairlines and tinted wells. No shadows on the page.

## Components

- **Header:** logo, four links, one "Book a call" button. Sticky. Under 960px the links move into a menu and the button stays.
- **The route:** five numbered stops on one line. It is the home hero's picture, the numbering of the home page sections, and the "you are here" strip on every pillar page.
- **The approval message:** the one product picture. Three parts only: what came in, what AutoFlow prepared, the Approve and Edit buttons. It is a sample and sits in a `data-slot`, so a real screenshot can replace it later.
- **Buttons:** one filled button style (ink, turns blue on hover), one outlined style, one underlined text link. 52px tall, 44px in the header.
- **Steps:** a numbered list with large blue numerals.
- **Today / With AutoFlow:** two wells side by side, three lines each.
- **Jobs:** rows with a title, one line, and a "You approve" tag where a person signs off.
- **Close:** an ink band with "Book a call" and the link to the next stop.
- **Job explorer:** the one working tool on the site, at `/how-it-works/`. See "The job explorer" below.

## Words

- Hero heading: 7 words or fewer. Hero sentence: about 12 words.
- About 80 words on any one screen.
- Plain business words. The tool name n8n stays out of headings.
- Headings state the conclusion of their screen.
- No labels above headings, no slogans, no "X, not Y" lines, no dashes in copy.
- No invented numbers, clients, quotes or logos. Pricing is described, never quoted.

## Pictures

- At most three parts in any picture.
- Real tool icons from `website/assets/icons/`. One line-icon set for interface marks.
- No dense workflow diagrams. Nothing that must animate to be understood.

## Motion

Hover and press responses only. No scroll reveals. Everything works with motion switched off.

## The job explorer

One page, `/how-it-works/`, is a tool and not a story page. A visitor picks a job and steps through it, one moment at a time. Since 2026-12-15 the page is built on the **focus view**.

The shell (a tree on the left, search, keys) follows the lesson view of the course site designed-to-scale.vercel.app (by Dilum Sanjaya), which Satvik chose as the model on 2026-12-14. Only the structure and the behaviour are borrowed. The colours, the font, the icons, the words and the code are AutoFlow's own. The page has its own stylesheet, `website/assets/explore.css`. It uses the tokens above. The only values it adds are five colours for the 3D parts, listed below.

**The idea.** Think of a film camera on a long road. The road is the job. It can be as long as it likes. The camera never tries to show the whole road. It follows the car, which is the current moment, and keeps it in the middle. Nothing is ever shrunk to fit.

**The promises.** Each one is a check in `docs/website/sweep_focus.mjs`, run at every moment of every job.

1. The current node is in the middle of the stage, at a size you can read. It is never cut off and nothing covers it.
2. The node before and every way on are in view: on the stage, or as a chip on the edge of the stage.
3. The job is one line of steps, left to right. A choice forks into rows. It never wraps.
4. This step uses, this moment and Goes out sit side by side. New and changed fields are marked.
5. A panel never needs its own scroll bar. Older rows fold behind one button.
6. The steps line slides so the current step is always fully in view.
7. The whole picture is drawn from the build by script. A new workflow needs no drawing.

**The parts of the page:**

- **Top bar:** the site header. "How it works" is marked as the current stop, and a search button sits before "Book a call".
- **Left, the tree:** five folders, the pillars in their fixed order. A folder opens to its jobs. The open job lists its workflows, the ways that job runs. A count shows how many jobs of the folder were stepped through, and a box at the bottom shows the total.
- **The heading:** the job and the workflow, small facts beside it (what starts it, whether a person approves, how many steps, and a mark when demo values are shown), and one sentence.
- **The steps line:** the whole job as numbered steps on one connected line. The moments of a step sit on the line as beads. When there are more steps than fit, the line slides so the current step stays in view.
- **The stage:** the real wiring of the job. Every node is a 3D part with its name under it. Wires join them as the build wired them. The camera keeps the current node in the middle. Each step is a band with its name riding along the top. Ways that are not taken stay on the stage, faded.
- **Three panels:** "This step uses" (the fields this step reads, each with where it came from; everything else the record holds is one line, "and N carried along", which opens the whole record with the used fields marked), the moment itself (its part, its action, its name, its step, its ways on, where information leaves the business, what the next step will use, Back and Next), and "Goes out" (what this moment added or changed). At most 4 rows in "This step uses" on a wide screen and 6 on a phone; the rest fold behind the same line.
- **Search:** Ctrl K or Cmd K opens a search over every job and every step.

**The kit.** Every node is one of 15 kinds: 13 actions, "Work it out" (a node that changes the record but fits no action), and plumbing (drawn as a small dot, skipped by Back and Next). A test door is never drawn. A choice node is always "Decide", whatever its name says. Each action has one home, and the home sets the colours of its part.

| Home | Actions | Top | Left side | Right side |
|---|---|---|---|---|
| Outside | Arrive, Send | `--part-out-a` `#f0b08c` | `--logo-b` | `--color-signal` |
| AutoFlow | Understand, Decide, Write, Check the time, Do many at once, Files and links, Work it out | `--part-af-a` `#a9d6bd` | `--part-af-b` `#4f9a73` | `--color-success` |
| Your records | Look up or save, Write the run log | `--logo-d` | `--part-rec-b` `#5ea3b3` | `--color-accent` |
| Your team | A person approves, Tell the team | `--color-muted` | `--color-ink-2` | `--color-ink` |
| Safety and plumbing | Safety check, plumbing | `--color-card` | `--part-safe-b` `#dcdbd2` | `--color-rule` |

A part has an ink outline and a sign on its top face (ink, or the card colour on the dark team parts). These colours carry no text. A new kind of work costs one new sign and one line in the kit. Nothing else is ever drawn by hand.

**The stage in numbers.** A node is 136px wide with its name. Columns are 155px apart and rows 125px. The camera zooms out only for neighbours that still fit, and never below 0.72, so a name is never smaller than about 9px. A neighbour that does not fit waits as a chip: at the left or right edge when it is far to the side, in one row along the bottom (or the top) when it is below (or above). On a stage narrower than 480px every chip goes to the bottom row. A chip never covers the current node. A yes or no choice names its two ways ("Yes: Skip the model", "No: Ask the model").

**Words in the panels.** A record field is shown by a plain name from one list in `docs/website/build_graph.py`. A box of a form keeps the form's own label. Example values are shown only where the build's own demo data has them, and each carries the word "Demo".

**Bookkeeping names never take a row** in "This step uses": Team alert, Team was told, Why not now, Chosen path, Record number, Result, Send result, Stop reason, Rows from your records, Summary, Today's date. The list is `BOOKKEEPING` in `docs/website/build_flow.py`. It was proposed on 15 Dec 2026 and waits for Satvik and Sanika to confirm it. A step that reads only these names says "It reads only the workflow's own notes."

**The plain sentences.** These are the only words typed by hand in the panels. `check_io.py` holds the same list a second time, and `walk_io.mjs` compares the page with it at every moment.

| Where | When | Words |
|---|---|---|
| This step uses | the first moment only | Nothing yet. This is where the work arrives. |
| This step uses | a "Config" step | It reads nothing. It loads your settings. |
| This step uses | it reads only settings | It reads only your settings. |
| This step uses | it reads only bookkeeping names | It reads only the workflow's own notes. |
| This step uses | it reads your records | It asks your records: the <table> table. |
| This step uses | anything else | It reads nothing from the record. |
| This step uses, fold line | more rows, or fields not read here | and N more it uses, M carried along |
| Middle | the step hands information outside | Sends: <up to 3 fields>, to <who>. (or "Can send:" when a shared step asks the AI model only when its own rules cannot decide) |
| Middle | every moment but the last | Next step uses: <up to 3 fields> (or "Next step: " and the short form of the sentences above) |
| Next button, tooltip | every moment but the last | Next: <name>. It uses: <fields> |

Who gets it: the AI model, the person it is for, your team, the person who approves, the payment service, the page it is posted on, the speech-to-text service.

**What this page may do that the story pages may not:**

- **More than three parts and more than 80 words.** It is an app screen. One moment is explained at a time.
- **A dense diagram.** The stage is a diagram, but the camera shows only the part of it around the current moment, and the panels explain that moment beside it.
- **Motion.** When a moment opens, the camera slides to it (420ms), the wire that leads to it draws itself once, a ring pulses three times around it, and new fields rise into place. Nothing loops. With motion switched off on the device nothing slides, draws or pulses, and every state is still drawn. Nothing has to animate to be understood.
- **A label above a heading.** The middle panel shows the action and "Moment 3 of 20" above the name of the node.
- **Thin bordered boxes side by side.** The steps line with the stage, and the three panels, are separate boxes with a hairline. No box sits inside another box, and there are still no shadows.

**What still holds:** sentence case everywhere, one "Book a call" action, AA contrast in every state, 44px controls on touch screens, a visible focus ring, and every name on the stage comes from the workflow build through `docs/website/build_graph.py`, never typed into the page.

**Sizes:** from 1200px the tree sits at the side and the whole tool fits one screen. From 960px to 1200px the tree becomes a drawer behind an "All jobs" button. Under 960px it is one column, the page scrolls, and Back and Next stay at the bottom of the screen while the tool is in view. Under 640px the steps line and the stage run from edge to edge. On a screen 800px high or less, the heading takes one line and the small facts step aside, so the stage keeps its room. On a screen 700px high or less the panels and the stage both give a little. On the smallest phones (360px wide or less) the stage is a little taller, so a choice with five ways still has room for its chips.

**Known limits (2026-12-15):** the page was tested in Chrome only. The panels show the names of fields, not their values, except for a few demo values on one journey. "Many at once" is not drawn yet. The 20 shared steps are named but cannot be opened as journeys. Five nodes are shown as "Work it out" although they only pass work on.

**Left out on purpose:** the model's language switch and dark theme (the site has one language and one theme), and its Practice, Blueprints and Cheatsheets pages (AutoFlow has no real content for them yet).

## The systems map

The home page shows every job on one map, in the section before "Every job works the same way". The idea and the first form are Bhavya's.

- **What it is:** five columns, one per pillar, in the site's order. Each column has the pillar's number and name (a link to its page) and its five jobs (each a link to its steps on `/how-it-works/`). Under the columns one panel names the shared Core blocks.
- **True by script:** `docs/website/build_map.py` writes it from the pillar pages and the build. No name and no number in it is typed.
- **One name per job:** the name on the pillar page is the name everywhere: on the map, in the explorer's tree, in its heading and in its search.
- **The shared blocks, sorted by the kind of work they do.** A shared block does not belong to one pillar, so the panel does not sort by pillar. It sorts by what a block does, in seven kinds: Take in and send out, Understand, Write, Check the time, Files and links, Your records, Your team.
- **One language with the explorer.** The kinds are the explorer's own kit (see "The kit" above). An action of the home "AutoFlow" is a kind of its own, under the explorer's name for it. The actions of the homes "Outside", "Your records" and "Your team" stand together. Each kind shows the explorer's sign for one of its actions, drawn as a thin ink line. The script reads the action of each block from `SHARED_STEP_ACTION` in `build_graph.py` and the signs from `assets/explore.js`, so the map and `/how-it-works/` cannot drift apart.
- **A kind:** a sign, its name and the number of its blocks on one line with an ink hairline under it, then its blocks. A block is one line: its plain name ("Approve", never a workflow code) and, in quiet grey, how many of the 25 jobs use it ("18 of 25"). A block that no job uses yet says "no job yet". Inside a kind the most used block comes first.
- **A sign never stands alone.** It is decoration: the name beside it says the kind in words.
- **Columns of kinds:** four from 1100px, two from 560px, one below. Never three: that would leave the seventh kind alone in a row, and three equal columns that each open on an icon are a look the design gate rejects. The gap between columns is the same as between the pillar columns. A block's name and number stay on one line at every width.
- **Size marks:** the map is at most 1,260px tall at 1440px wide and at most 3,300px at 390px wide. The browser test fails above that.
- **A job name stays on one line.** The columns: five from 1400px, three from 900px, two from 560px, one below. The test fails if a name wraps at any of 15 widths.
- **Shape:** no boxes around the columns. A hairline under each row, a small chevron at its end, a 48px row so a thumb can hit it. The Core panel is the only filled area.
- **Words it must not say:** that every job asks for approval, or that every job uses every shared block. Approve is in 18 of the 25, and six blocks are used by one job each. The test fails on such words. Every number in the panel's words is counted by the script, and the test counts it again its own way.

## The menu

"How it works" opens the page `/how-it-works/` on every page. The short three-step section of the home page keeps its own link, "Step through a real job".

## Breakpoints

960px (tablet: one column, menu button) and 640px (phone). A further step at 360px keeps the header on one line, and under 300px the logo drops its word. Every page is checked at 320, 375, 390, 768, 1024, 1280, 1440 and 1920px.

## Page pattern for a pillar

1. Route strip with this stop marked, outcome heading, one sentence, Book a call, the approval message.
2. Today and with AutoFlow.
3. Five jobs, one line each.
4. One job in four steps.
5. Book a call and the next stop.
