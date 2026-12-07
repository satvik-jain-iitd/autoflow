# AutoFlow website

Marketing site for AutoFlow, deployed at https://autoflow.satvik-jain.com.

## Deployment
This is a self-contained static HTML website. It is hosted on Cloudflare Pages (project `autoflow`) at https://autoflow.satvik-jain.com.

Every push to `main` that changes `website/**` runs the GitHub Action `.github/workflows/deploy-website.yml`. It deletes this README, then uploads the `website` folder with `wrangler pages deploy`. You can also run it by hand from the Actions tab (workflow_dispatch).

The repo needs two secrets: `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. Never put their values in a file.

## Contact form
The current enquiry form is a front-end preview only and does not transmit or store submissions. Before launch, connect a verified business inbox through a server-side form endpoint or n8n webhook. Never expose webhook secrets in browser code.

## Content integrity
No invented customer logos, testimonials, case studies or performance metrics are used. Add verified proof points when available.
