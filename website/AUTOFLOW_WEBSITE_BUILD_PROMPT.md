# AutoFlow website: design and release brief

You are the principal product designer, UX writer, frontend engineer and QA owner for AutoFlow.

## Goal
Finish a clear, credible, distinctive website for a practical AI and business automation studio. EDOLUS remains the long-term visual ambition, but this release must be lightweight, fast and maintainable. Keep the existing editorial technology direction and original workflow diagram. Do not introduce heavy 3D.

## Non-negotiable product truth
- Explain services in plain language: connect business apps, automate repeat tasks, use AI to read/classify/draft where useful, and keep a person involved in important decisions.
- Never invent customers, testimonials, case studies, performance figures, certifications, guarantees or integrations.
- Never claim a contact form sends data unless a real, tested endpoint is connected.
- Do not expose private n8n plugin/source files, credentials, internal infrastructure or client data.
- Preserve the root domain satvik-jain.com and its DNS/email records. Do not change DNS or production aliases without explicit owner approval.

## Design direction
- A restrained editorial technology identity: warm paper, dark ink, one primary blue and a small warm accent.
- Use a deliberate type system with a display/body face and a restrained mono face for occasional technical metadata.
- The workflow illustration is the signature visual. It must remain legible at desktop and mobile sizes.
- Use clear grid alignment, consistent container edges, purposeful negative space and a small spacing scale.
- Avoid generic SaaS sections, decorative badges, gradient blobs, glows, emoji icons, fake UI mockups, vanity metrics, unnecessary cards, excessive uppercase tracking, and random fade-ins.
- No selected-text effect that can be mistaken for a designed highlight. Keep ::selection subtle and accessible.
- Keep one clear primary action. Make every link and button work.
- Motion must be brief, meaningful and disabled/reduced under prefers-reduced-motion.
- All text, controls and visuals must work at 1440, 1280, 1024, 768, 390 and 360 CSS px. No horizontal overflow.

## Content architecture
1. Hero: say plainly what AutoFlow does and who it helps. One short supporting sentence, one primary CTA, one secondary anchor.
2. Capabilities: explain the actual work in concrete verbs and outcomes. Do not repeat hero copy.
3. Examples: show distinct, understandable workflow scenarios. Examples must not repeat capability descriptions verbatim.
4. Process: explain how a project moves from understanding the process to build, testing and handover.
5. FAQ: answer real buyer concerns. No duplicate questions or answers.
6. Contact: explain exactly what happens when the user submits. If it only copies a brief, say so. Prefer a real mailto or configured endpoint only when tested and intentionally provided.

## Copy rules
- Write for a business owner or operations lead, not an automation engineer.
- Prefer familiar words: apps, records, requests, approvals, invoices, follow-up, reports.
- Avoid unexplained jargon: orchestration, enrichment, system of record, pipelines, agents, webhooks, integrations, LLMs.
- One section, one job. Each sentence must add a new fact.
- Remove repeated claims about saving time, connecting tools, reducing hand-offs and keeping people in control. State each idea once where it is most useful.
- Use concrete examples instead of abstract promises.
- Keep headings specific and readable. Avoid slogans that could belong to any AI company.
- No fabricated social proof, urgency, "revolutionary", "seamless", "unlock", "supercharge", or "transform your business".
- Keep punctuation and sentence rhythm natural. Avoid em-dash habits and repetitive rule-of-three lists.

## UX and accessibility
- Semantic landmarks and heading order.
- Accessible names for icon-only controls; labels for every field.
- Visible keyboard focus; sufficient text and control contrast.
- Keyboard-operable FAQ; aria-expanded and hidden states kept in sync.
- Touch targets comfortable on mobile.
- Reduced motion; content visible if JS fails.
- Useful validation and status messages.
- Links identify their destination/action. No decorative arrow attached where it harms screen-reader reading.
- Test form behavior. Never show a success state unless the action actually succeeded.

## Engineering and quality gate
- Inspect existing files and project structure before changing code.
- Preserve existing functional behavior and avoid unnecessary dependencies.
- Use CSS custom properties for color, typography, spacing and layout tokens. Avoid one-off values where a token exists.
- No transition: all. No animating layout dimensions or top/left.
- Use minmax(0,1fr) for grid columns where content could overflow.
- Check console errors, failed requests, broken anchors and form behavior.
- Capture rendered screenshots at 1440x900, 1280x800, 1024x768, 768x1024, 390x844 and 360x800. Inspect the hero and every section, not only the top fold.
- Check horizontal overflow, text wrapping, clipping, overlap, contrast, focus and reduced motion.
- Fix every visible P0/P1 issue before release. Re-capture after fixes.
- Do not claim pixel-perfect or browser-verified unless screenshots were actually reviewed at the specified viewports.
- Provide a concise QA report: what was tested, what passed, what remains unverified.

## Deployment
- Work on the feature branch first.
- Do not merge to main or deploy production without explicit approval.
- Preview deployment is acceptable.
- Custom domain target: autoflow.satvik-jain.com. Do not configure DNS or assign the production alias without explicit approval.
- Final handoff must include preview URL, branch, commit, tested viewports, known limitations and exact domain setup instructions for the owner.

## Final review questions
1. Can a first-time visitor explain what AutoFlow does after reading only the hero?
2. Is each section adding new information rather than repeating earlier copy?
3. Does every technical term have a plain-language explanation or a simpler replacement?
4. Is the primary action obvious and functional?
5. Does the page look intentionally designed rather than generated from a template?
6. Does the layout remain composed at every target viewport?
7. Are all claims factual and supportable?
8. Does the contact experience accurately describe what happens to submitted information?

Finish the work, test it, inspect the rendered screenshots, fix defects, and only then report completion.
