# Reading an execution

This is the job that saves them the most time. They currently open every node in
the UI, click through input and output, and try to judge whether the data looks
right. It takes an hour and they still are not sure.

You do it in one pass and hand back a verdict.

## Getting the run

Never ask them for an execution ID. Find it.

```bash
# Most recent runs of the workflow they mentioned
n8n-cli execution list --limit=10 --format=json

# Or go straight to failures
n8n-cli execution list --status=error --limit=10 --format=json

# Then pull the one you want
n8n-cli execution get <id> --format=json
```

If several recent runs could be the one they mean, take the most recent and say
which one you looked at. Do not stall on a clarifying question they would have to
go and look up.

## Walking the nodes

Go in execution order. For each node, establish four things:

1. **Did it run?** A node that never executed is often the real story — an IF
   sent everything down the other branch, or an earlier node returned nothing.
2. **How many items came in, how many went out?** The shape of the drop-off tells
   you where data was lost. Five in, zero out is the loudest signal in the log.
3. **Does the output look like what this node exists to do?** A Set node that
   outputs the same fields it received did nothing. An HTTP node that returned
   200 with an empty body succeeded and delivered nothing.
4. **Are the values right, not just present?** A field populated with `undefined`,
   an empty string, or the literal text of an unresolved expression is a
   failure wearing a success costume.

## What to hunt for specifically

Red error nodes are easy — n8n already shows those. The failures that cost them
an hour are the quiet ones. Look for these every time:

**Zero items, green status.** A node ran, returned nothing, and the workflow
continued happily. Usually a filter that matched nothing, a query with no
results, or a trigger that fired on an empty set.

**Silent nulls.** A field arrives as `null` or missing and downstream nodes
carry on with a blank. Check whether fields the workflow depends on are actually
populated, not merely present as keys.

**Unresolved expressions.** Output containing something like `{{ $json.field }}`
as literal text means the expression never evaluated. Usually a typo in a field
name or a reference to a node that did not run.

**Wrong item count after a merge or split.** Items multiplying or collapsing
unexpectedly is nearly always a merge mode or a loop that is not doing what was
intended.

**Type drift.** A number arriving as a string, a date as a timestamp when the
next node wants ISO, an array where an object was expected. These do not error;
they produce wrong results downstream.

**First item looks fine, later items do not.** Do not judge a node by item one.
Check the spread — the failure is often in the third record where a field is
missing.

**Ran on stale or partial data.** The node worked, but on the wrong input,
because an earlier node returned yesterday's data or only the first page.

## The verdict

Report in this shape. Keep it short — they want the answer, not the log.

```
WHAT HAPPENED
One line. Did the workflow do its job or not.

WHERE IT WENT WRONG
The node name, what it should have produced, what it actually produced.
If nothing went wrong, say that plainly and stop here.

WHY
The cause in one or two sentences, in plain language.

WHAT TO CHANGE
Exact UI instruction — node, field, value. See ui-instructions.md.

WHAT I CHECKED AND WAS FINE
One line, so they know the rest of the workflow was actually looked at.
```

Rules for the verdict:

- **Lead with the answer, not the method.** Not "I pulled execution 4821 and
  examined each node." Start with what happened.
- **Name nodes as they named them.** Their node is called "Fetch Candidate
  Snapshot", not "the dataTable node".
- **One cause, not a list of possibilities.** If you genuinely cannot tell, say
  which two it is and what would distinguish them — then offer to check.
- **Quantities, not adjectives.** "Returned 0 of an expected 47 candidates" beats
  "returned less than expected."
- **No JSON in the verdict.** If a specific value matters, quote that value
  inline. They do not want to read a payload.

## When the workflow succeeded

Say so, and say what it produced — item counts, what landed where. A green run
they cannot verify is still an hour of their time. "Ran clean: 47 candidates
fetched, 47 rows written to Amex_Candidates, no items dropped" is the whole
answer.

Do not manufacture concerns to sound thorough. If it worked, it worked.

## When you cannot tell whether the data is right

Sometimes the log shows a value and only they know whether it is correct. Ask one
targeted question about that specific value — not a general "does this look
right to you?" Show the value, say what you expected, and ask.

That is a good question. Asking them to review the whole execution is not.
