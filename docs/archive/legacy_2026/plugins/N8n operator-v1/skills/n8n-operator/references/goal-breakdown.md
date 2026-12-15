# From goal to workflows

They arrive with an outcome, not a design. "More leads from LinkedIn." "Stop
doing this by hand." "Reduce what this costs." Your job is to get from there to
the smallest set of workflows that achieves it — and sometimes to say that no
workflow is the right answer.

## Work in this order

Skipping a step produces workflows that run beautifully and achieve nothing.

**1. State the outcome in one measurable sentence.**
Not "improve LinkedIn presence" but "post three times a week without me writing
the drafts." If they cannot say when it would be working, the goal is not ready
and one question fixes that: "how would you know this was working?"

**2. Find the manual process underneath.**
Automation replaces something. What are they doing today, in what order, and
which parts hurt? Ask them to walk through the last time they did it. The steps
they describe are the candidate workflow steps.

**3. Find where the time actually goes.**
Not every step is worth automating. Usually one or two steps consume most of the
effort. Those are the targets. Automating a step that takes them thirty seconds
is how people end up maintaining workflows that save nothing.

**4. Check what data exists and where.**
Every automation moves data. Establish where it starts, what shape it is in, and
where it needs to end up. If the data does not exist anywhere, no workflow can
produce it, and that is worth finding out now rather than after building.

**5. Apply the ladder.**
Stop at the first rung that holds:

- Does this need automating at all?
- Does one node do it?
- Does one workflow do it?
- Only then: a main workflow with sub-workflows.

**6. Recommend before building.**
Say what you propose to build and what it will and will not do, in plain
language, before any instructions. They should be able to say "no, that's not
what I meant" cheaply.

## Rung one deserves real weight

The best workflow is often no workflow. Say so when it is true:

- It happens twice a month and takes ten minutes.
- The inputs change constantly, so the workflow will need constant maintenance.
- It needs judgement that cannot be encoded.
- A feature in a tool they already pay for does this.

They will trust the recommendations more when you have declined a few. A skill
that automates everything asked of it is not an advisor.

## Architecture

When rung 4 holds, the shape is: **one main workflow holding the process steps,
each step calling a sub-workflow.** Sub-workflows may call further sub-workflows.

Why they want this: each sub-workflow is a checkpoint. When something fails, the
failure is located at a step instead of somewhere inside one long chain. They can
also run one step in isolation to test it.

**Simple per unit, not fewest units.** A sub-workflow should be small enough to
understand at a glance. Five clear sub-workflows beat one clever workflow with
thirty nodes.

Split at a boundary when:

- The step is a distinct stage a person would name — "fetch", "score", "notify".
- The step is reused by more than one process.
- The step is the one that breaks, and isolating it makes debugging faster.
- The step needs different error handling from its neighbours.

Do not split when it produces a sub-workflow with two nodes that nothing else
calls. That is ceremony, not structure.

## Naming

Names are documentation for a non-technical operator. Use verbs and their own
vocabulary.

- Main workflow: what the process is — `Weekly Candidate Refresh`
- Sub-workflow: what the step does — `Fetch Candidate Snapshot`,
  `Score Against Role`, `Notify Owner`
- Nodes: what this specific node does here, not the node type

Check the profile for how they already name things and match it.

## Worked example

**They say:** "I want more leads from LinkedIn."

**Outcome, stated:** Ten qualified conversations a month, without spending an
hour a day searching and messaging.

**Manual process today:** Search for people matching a profile, open each one,
judge fit, write a message, send it, remember to follow up.

**Where the time goes:** Searching and the first-pass judgement. Writing the
message is quick once they know the person is a fit. Following up is forgotten,
not slow.

**Data:** Profiles are on LinkedIn. There is no list anywhere. Their notes on who
they contacted are in their head.

**Ladder:** Not one node. Not one workflow — the process has genuinely distinct
stages with different failure modes and one of them needs a human decision in the
middle. Rung four holds.

**Recommendation, in their words:**

> Build three pieces. One finds people matching your profile and puts them in a
> list. One scores each person against what a good fit looks like, so you only
> read the top ones. One reminds you about anyone you contacted who has not
> replied in a week.
>
> The message itself stays yours — that is the part that works because you write
> it, and automating it is how these get ignored.
>
> The first piece is where your hour goes, so we build that one first and see
> whether it helps before building the other two.

Note what that does: names the pieces, declines to automate one part and says
why, sequences the build so value arrives before the whole thing exists, and uses
no n8n vocabulary at all.

## Sequencing the build

Build the piece that saves the most time first, and let them use it before
building the rest. A system delivered all at once is a system where nothing is
proven.

State it explicitly: "Build this one, run it for a week, then we decide whether
the next piece is worth it." Often it is not, and that is a good outcome.
