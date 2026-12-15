# Reaching the instance

Three ways in. Use the simplest one that answers the question — that is usually
the CLI.

## Setup, once

```bash
npm install -g @n8n/cli
export N8N_URL=https://their-instance.example.com
export N8N_API_KEY=<key from Settings → n8n API>
n8n-cli workflow list
```

The key can also live in `~/.n8n-cli/config.json` via
`n8n-cli config set-api-key`, which stores it with restricted permissions. Either
is fine. Never put it in a file inside the project, and never in the profile.

Resolution order if several are set: command-line flags, then environment
variables, then the config file.

If `workflow list` returns an auth error, the key is wrong or expired. If it
returns a connection error, the URL is wrong or the instance is down. If the API
endpoint 404s, the public API is disabled in their settings.

## The commands that matter

Everything supports `--format=json`, which is what you want for reading. The
default table format is for humans.

**Workflows**

```bash
n8n-cli workflow list --format=json
n8n-cli workflow get <id> --format=json
n8n-cli workflow create --stdin < workflow.json
n8n-cli workflow update <id> --stdin < workflow.json
n8n-cli workflow activate <id>
n8n-cli workflow deactivate <id>
```

**Executions — the core of Job 2**

```bash
n8n-cli execution list --format=json
n8n-cli execution list --status=error --limit=10 --format=json
n8n-cli execution get <id> --format=json
n8n-cli execution retry <id>
n8n-cli execution stop <id>
n8n-cli execution delete <id>
```

`execution list` gives you the roster — which runs happened, when, status,
which workflow. `execution get` gives you the run itself, including per-node
data. That is the one that replaces opening nodes by hand.

**Credentials**

```bash
n8n-cli credential list --format=json
n8n-cli credential schema <type>
n8n-cli credential create --type=<type> --name='<name>' --file=cred.json
```

`credential schema` before anything else — it tells you which fields that
credential type needs, so you can walk them through the right screen instead of
guessing.

**Data tables**

```bash
n8n-cli data-table list --format=json
n8n-cli data-table rows <id> --format=json
n8n-cli data-table add-rows <id> --file=rows.json
n8n-cli data-table delete-rows <id> --file=filter.json
```

These matter for test hygiene — if a test wrote rows, this is how you take them
back out.

**Projects and tags** — `project list`, `tag list`, both `--format=json`. Useful
for keeping test workflows away from real ones.

## Read freely, write carefully

Safe without asking: `list`, `get`, `schema`, `export`.

Ask first, every time: `create`, `update`, `delete`, `activate`, `deactivate`,
`add-rows`, `delete-rows`, `retry`, `stop`.

Before a write, say in one sentence what will change and on what. "This will
deactivate the Daily Candidate Sync workflow so it stops running at 9am — ok?"
Then wait.

Their instance is live. A workflow you activate starts firing on a schedule. A
row you delete is gone. Treat every write as production unless they have told you
otherwise.

## Piping and filtering

`--format=json` pipes into `jq`. Use it to answer questions in one command
instead of pulling everything and reading it all.

```bash
# Which workflows are active
n8n-cli workflow list --format=json | jq '.[] | select(.active) | .name'

# Failed runs in the last batch, with their workflow names
n8n-cli execution list --status=error --limit=20 --format=json \
  | jq '.[] | {id, workflowName, startedAt}'
```

`--format=id-only` exists for piping into `xargs`. Use it carefully — it is easy
to bulk-apply a write that way.

## The other two channels

**The public API** is what the CLI talks to. Go direct only when you need a query
the CLI does not expose. Same key, `Authorization` header, `/api/v1/...`.
Self-hosted instances also have an API playground in the UI, which is a good place
to point the user if they want to see what is available.

**MCP** — n8n has a built-in MCP server that lets an AI client build and edit
workflows in the instance conversationally, available from n8n 2.13 onward. It is
genuinely useful, and it is also a live write channel into a production instance.
Do not set it up as part of normal work. If they want it, treat it as its own
decision with its own conversation about scope.

n8n also publishes an official skills repository with capability guides on
expressions, loops, error handling, sub-workflows and debugging. When a question
is about n8n mechanics rather than about their instance or their goal, that
material is more authoritative than guessing — point them at it or read it rather
than inventing an answer.

## When something is not reachable

Do not fake it. If the CLI is not installed, the key is missing, or the instance
is down, say exactly that and what would fix it. A confident answer built on data
you could not retrieve is worse than no answer — they will act on it.
