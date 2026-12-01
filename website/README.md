# AutoFlow website

Marketing site for AutoFlow, deployed at https://autoflow.satvik-jain.com.

## Deployment
This is a self-contained static HTML website. In Vercel, import the private `satvik-jain-iitd/autoflow` repository and set the project Root Directory to `website`. Select Other as the framework preset (or static) and leave build/output commands empty if Vercel detects the static index automatically.

Add `autoflow.satvik-jain.com` in Vercel Domains, then add only the DNS record Vercel specifies in GoDaddy. Do not change root-domain records for satvik-jain.com.

## Contact form
The current form opens the visitor's email application with a prefilled message addressed to hello@satvik-jain.com. Before launch, verify that inbox or replace the mailto flow with a server-side form endpoint / n8n webhook. Never expose webhook secrets in browser code.

## Content integrity
No invented customer logos, testimonials, case studies or performance metrics are used. Add verified proof points when available.
