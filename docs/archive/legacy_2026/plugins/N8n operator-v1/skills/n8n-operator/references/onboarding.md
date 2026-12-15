# Onboarding

Runs once, the first time the skill is used. Produces
`~/.n8n-operator/profile.md`. Everything after that session reads the profile
instead of asking.

Keep it to about five minutes. Discover what you can yourself rather than asking
— every question you answer with a command is a question they do not have to
think about.

## Order matters

Discover first, ask second, confirm last. Arriving with facts already in hand
makes the questions shorter and shows them the skill is already working.

## Step 1 — Discover what you can

Run these yourself. Do not show them the commands.

```bash
# Is the instance reachable and is the API on?
curl -s -o /dev/null -w "%{http_code}" https://<their-url>/healthz
curl -s -o /dev/null -w "%{http_code}" https://<their-url>/api/v1/executions
```

`401` on the second one is good news — it means the API is enabled and just wants
a key. `404` means the public API is off and they need to turn it on before
anything else works.

Once a key is in `N8N_API_KEY`:

```bash
n8n-cli workflow list --format=json
n8n-cli credential list --format=json
n8n-cli execution list --limit=20 --format=json
n8n-cli project list --format=json
```

From those four you learn: what they have built, what they can connect to, what
runs and what fails, and whether they use projects.

Look at the workflow list before you ask them anything about how they work. Node
choices, naming, whether sub-workflows are already in use — it is all there.

## Step 2 — Ask only what you could not discover

Five questions, no more. Each one earns its place because no command answers it.

1. **Self-hosted or n8n Cloud?** If self-hosted, where — their own server, a
   VPS, a container? This changes what is reachable and who can restart it.
2. **What are you trying to get done with n8n?** Their goals, in their words.
   Not "what workflows do you want" — what outcome they are after.
3. **Anything the workflows must never do?** Send to real customers during
   testing, write to a production table, spend money. Their guardrails.
4. **Which AI models do you prefer, if you use any?** And do they have a reason —
   cost, quality, a provider they are locked into.
5. **Anything else running alongside n8n?** A database, a vector store, a
   spreadsheet everything lands in. This is where things like a MongoDB vector
   setup get captured.

If they do not know an answer, write "not yet known" and move on. Do not stall
onboarding on a detail.

## Step 3 — Confirm and write

Show them the profile as plain sentences, not as a file. "Here is what I have —
tell me what is wrong." Then write it.

## The profile

Lives at `~/.n8n-operator/profile.md`. Start from `assets/profile-template.md`.

```markdown
# n8n Profile

## Instance
- Hosting: self-hosted / cloud
- URL: <url>
- n8n version: <version>
- API: enabled / disabled
- Runs on: <server description>

## What else is in the stack
- <database, vector store, anything workflows depend on>

## Credentials that exist
- <name> (<type>) — connected
- <name> (<type>) — connected

## Goals
- <what they are trying to achieve, in their words>

## Guardrails
- <things workflows must never do>

## Preferences
- Nodes: <ones they favour or avoid, with the reason if given>
- AI models: <preferred, with reason>
- Naming: <how they name workflows>
- Working style: <anything about how they want to be told things>

## Notes
- <anything else worth remembering>
```

## Secrets rule

The profile records that a credential exists and what it is called. It never
records the credential itself. No API keys, no tokens, no passwords, no paths to
key files sitting next to an IP address.

The key lives in `N8N_API_KEY` in their environment. If they paste a key into
chat, tell them to rotate it — a key in a transcript is a key that leaked — and
show them how to set the environment variable instead.

The test: if the profile were read aloud in a room, would anything in it be a
problem? If yes, it does not belong there.

## Keeping it current

Append to the profile whenever you learn something durable:

- They state a preference — "I hate the Code node" goes under Preferences.
- They connect a new credential — add it.
- They upgrade n8n — update the version.
- A guardrail emerges — "never run this against the live sheet" — add it.

Do not append transient things. Today's bug, this week's workflow-in-progress,
what you are about to do next — none of that is profile material. The test is
whether it will still be true and still useful in a month.

Do not announce profile updates. Just make them.
