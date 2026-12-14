# AutoFlow website design system

Version 1.1, 2026-12-14 (adds the job explorer). This file locks the look and the rules of the website in `website/`. Every page reads from one stylesheet, `website/assets/site.css`, whose token block matches the values below. Change a value here and there together.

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

One page, `/how-it-works/`, is a tool and not a story page. A visitor picks a job and steps through it. Its layout follows the lesson view of the course site designed-to-scale.vercel.app (by Dilum Sanjaya), which Satvik chose as the model on 2026-12-14. Only the structure and the behaviour are borrowed. The colours, the font, the icons, the words and the code are AutoFlow's own, and the page has its own stylesheet, `website/assets/explore.css`, which uses the tokens above and adds no colour, font, space or radius.

**The parts, as on the model:**

- **Top bar:** the site header. "How it works" is marked as the current stop, and a search button sits before "Book a call".
- **Left, the tree:** six folders (the five pillars in their fixed order, then the shared steps). A folder opens to its jobs. A count shows how many jobs of the folder were stepped through, and a box at the bottom shows the total.
- **Middle:** the job's name with small facts beside it, one sentence, then the stage and the stepper. The stage draws the route of the job as it is walked: stations appear one by one, a dot travels to the step you are on, four counters add up what happened so far. The stepper lists every step on one line.
- **Right:** the step you are on (its number, its kind, its title, its line, the shared step it uses, the parts inside it), Back and Next, the keys, and under it the other workflows of the job.
- **Search:** Ctrl K or Cmd K opens a search over every job and every step.

**What this page may do that the story pages may not:**

- **More than three parts and more than 80 words.** It is an app screen. One step is explained at a time.
- **A dense diagram.** The stage is a diagram, but it is built up one station at a time and never shown without the step text beside it.
- **Motion.** A dot travels along the route three times when a step opens, new stations pop in, the view slides to fit, counters flash when they change. Replay and Pause control it. With motion switched off on the device nothing moves: the dot rests on the step, Replay and Pause are switched off, and every state is still drawn. Nothing has to animate to be understood.
- **A label above a heading.** The step card shows "Step 3 / 6" and the kind of step above the step's title, as the model does.
- **Thin bordered boxes side by side.** The stage, the stepper, the step card and the list are separate boxes with a hairline. No box sits inside another box, and there are still no shadows.

**What still holds:** sentence case everywhere, one "Book a call" action, AA contrast in every state, 44px controls, a visible focus ring, and every sentence comes from the workflow build through `docs/website/build_story.py`, never typed into the page.

**Sizes:** three columns from 1200px (the whole tool fits one screen, the page scrolls only to the closing band). From 960px to 1200px the tree becomes a drawer behind an "All jobs" button. Under 960px it is one column, the page scrolls, and Back and Next stay at the bottom of the screen while the tool is in view.

**Left out on purpose:** the model's language switch and dark theme (the site has one language and one theme), and its Practice, Blueprints and Cheatsheets pages (AutoFlow has no real content for them yet).

## Breakpoints

960px (tablet: one column, menu button) and 640px (phone). A further step at 360px keeps the header on one line, and under 300px the logo drops its word. Every page is checked at 320, 375, 390, 768, 1024, 1280, 1440 and 1920px.

## Page pattern for a pillar

1. Route strip with this stop marked, outcome heading, one sentence, Book a call, the approval message.
2. Today and with AutoFlow.
3. Five jobs, one line each.
4. One job in four steps.
5. Book a call and the next stop.
