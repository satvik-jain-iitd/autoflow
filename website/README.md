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
| Interactive explorer | `/experience/` |
| The Pilot | `/pilot/` |
| Write a brief | `/brief/` |
| Not found | `/404.html` |

Every page loads the same three files: `assets/site.css`, `assets/site.js` and `assets/analytics/posthog.js`. The design rules are in `docs/website/DESIGN.md` (kept outside this folder so it is not published).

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
