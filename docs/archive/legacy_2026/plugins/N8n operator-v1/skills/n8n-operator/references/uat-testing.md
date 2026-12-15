# Testing before trusting

A workflow that runs without errors is not a workflow that works. The gap between
those two is where their time goes. This closes it.

Four stages: generate scenarios, agree expectations, run and score, clean up.

Do not skip stage 4.

## Stage 1 — Generate scenarios

Not one happy path. A spread of what actually happens to data in the real world.

Build scenarios from the workflow's own shape — look at what each node expects
and construct inputs that stress those expectations. A workflow reading a table
needs different scenarios from one receiving a webhook.

**Always include these, adapted to their data:**

| Scenario | What it catches |
|---|---|
| Everything present and valid | The baseline. Does it work at all. |
| A required field missing | Silent nulls flowing downstream |
| Empty result set — zero rows | Nodes that treat "nothing" as success |
| One record only | Loops and merges that assume many |
| Many records | Pagination limits, timeouts, batching |
| Duplicate records | Upserts, deduplication, double-writes |
| Wrong type — number as text, text where a date is expected | Type drift |
| Very long value | Field limits, truncation |
| Unusual characters — accents, emoji, quotes, newlines | Encoding and escaping |
| Null where a value was assumed | Expressions that produce blanks |

Add scenarios specific to their domain. If it processes candidate records, add
one with no email. If it handles payments, add a zero amount and a negative one.
Ask yourself what would actually arrive on a bad Tuesday.

**Use realistic values.** Not `test1`, `foo`, `asdf`. Names that look like names,
dates in their format, IDs shaped like their real IDs. Realistic data surfaces
formatting bugs that placeholder data hides.

Do not generate fifty scenarios. Eight to twelve covers the ground. More than
that and they will not read the results.

## Stage 2 — Agree expectations first

For each scenario, write what should happen — **before running anything**. Then
get their yes.

This is the step that makes it user acceptance testing rather than observation.
Without an agreed expectation, whatever happens looks like the answer.

Expectations should be specific enough to score without judgement:

- Good: "Writes 3 rows to Amex_Candidates, skips the record with no email, logs
  one warning."
- Bad: "Handles it correctly."

If they disagree with an expectation, that conversation is worth more than the
test. It usually means the workflow was designed against a wrong assumption.

## Stage 3 — Run and score

Run each scenario. Pull the execution with `execution get`. Score against the
agreed expectation: pass, fail, or partial.

Present as a table. Start from `assets/uat-tracker-template.md`.

```markdown
# UAT — <workflow name>
Run: <date> | Version tested: <workflow id / version>

| # | Scenario | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | All fields valid, 5 records | 5 rows written | 5 rows written | PASS |
| 2 | Missing email on record 3 | Skip record 3, write 4, warn | Wrote 5, blank email | FAIL |
| 3 | Empty result set | Exit cleanly, write nothing | Wrote 1 empty row | FAIL |

## Failures

**Scenario 2 — missing email**
What should happen: record skipped and flagged.
What happened: written with a blank email field.
Cause: no check on the email field before the write.
Fix: <exact UI instruction>

## Cleanup
- 10 test rows written to Amex_Candidates — all removed, verified 0 remaining.
```

Rules:

- **Failures get detail, passes get a line.** They read the failures.
- **A partial is a fail.** "Mostly worked" is how bad workflows reach production.
- **Re-run the whole set after a fix**, not just the failed scenario. Fixes break
  things that were passing.

## Stage 4 — Clean up. Not optional.

Their explicit requirement: real tables must not be polluted with test data.

**Track writes as they happen.** Before running, know which tables, sheets,
records or external systems this workflow writes to. Keep a running list of every
identifier created during the test — row IDs, record IDs, message IDs.

**Reverse everything at the end**, including when the run fails partway. A crashed
test leaves the most mess and is the easiest to forget.

```bash
# Example: removing rows a test wrote
n8n-cli data-table rows <id> --format=json   # confirm what is there
n8n-cli data-table delete-rows <id> --file=cleanup.json
```

**Verify, then report.** Do not say "cleaned up" — check that the table is back
to its prior state and report the count. "10 test rows written, 10 removed, table
back to 312 rows" is the correct form.

**If you cannot reverse something, say so immediately and loudly.** An email that
went out, a webhook that fired to a third party, a payment. These cannot be
undone, which is why they must be prevented rather than cleaned.

### Preventing what cannot be cleaned

Before testing, identify every node that touches the outside world — sends mail,
posts to an API, writes to a system that is not theirs. For each, either:

- Point it at a test destination for the duration of the test, or
- Disable it and note in the tracker that it was not exercised.

Never test a workflow that sends real messages by letting it send real messages.
Check their guardrails in the profile — this is exactly what those record.

### Production runs

The only exemption. When they explicitly say this is a real run, no cleanup
happens and no test destinations are substituted. Say clearly that you are
treating it as production before it runs, and get a yes.

## When to run this

- Before a new workflow is trusted with real work.
- After any change to a workflow that already runs — regressions are the common
  case.
- When they say a workflow "sometimes" fails. Intermittent means a data shape
  they have not thought about, and scenarios are how you find it.

Do not run it for a two-node workflow they will watch by hand. That is the ladder
applied to testing: build only what is needed.
