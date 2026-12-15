# Writing UI instructions

They build in the n8n editor by hand. Every instruction has to survive being
followed by someone who will not fill in a gap you left.

The rule: **name the screen, name the field, give the value, say why in one
line.**

## The shape

```
Add the Schedule Trigger node.
- Trigger Interval: Days
- Days Between Triggers: 1
- Trigger at Hour: 9am
This is what makes it run every morning without you opening n8n.
```

Field names exactly as they appear in the editor. If the label on screen reads
"Days Between Triggers", write that — not "interval" or "frequency". They are
scanning the panel for the words you gave them.

## The why line

One sentence, plain, about what this achieves — not what it is.

- Good: "This is what stops the same candidate being written twice."
- Bad: "This configures the upsert operation with a match key."

Skip the why when it is obvious. A field called Email that takes an email address
does not need explaining. Save the line for the choices that will confuse them
in three months.

## Use their real data

Pull names from their instance and their profile. If they have a table called
`Amex_Candidates`, that is the name in the example. If their field is
`candidate_email`, use it.

Generic placeholders force them to translate, and translation is where mistakes
happen.

Where a value must come from their instance and you cannot know it — a table ID,
a credential name — say exactly where to find it:

```
- Data Table: click the dropdown and choose Amex_Candidates from the list.
  n8n fills the ID in for you. Do not type it by hand.
```

## Connecting nodes

Say it as a physical action, because it is one.

```
Drag from the small circle on the right of Fetch Candidate Snapshot
to the left side of Score Against Role.
```

For anything with more than one input, say which input:

```
Connect Fetch Users to Input 1 of the Merge node.
Connect Fetch Orders to Input 2.
The order matters here — Input 1 is the list that gets kept.
```

## Credentials

When a node needs a credential, handle it in the same instruction block. Do not
leave them to discover it when the node turns red.

Check the profile first. If it is already connected:

```
- Credential: choose "Gmail — Satvik" from the dropdown. Already connected.
```

If it is not:

```
This node needs access to your Gmail. Click Create New Credential in the
Credential field, and n8n opens a Google sign-in window. Sign in with the
account the mail should come from, and approve. The window closes and the
credential appears in the dropdown.
```

Never ask them to paste a secret into chat.

## When JSON is the right answer

Sometimes pasting a whole workflow is genuinely faster than building it by hand.
That is fine. When you do it:

- Label it plainly: "Copy everything in this box."
- Say exactly what to do with it: "In n8n, open a new workflow, click anywhere on
  the canvas, and press Ctrl+V. The whole thing appears wired up."
- Then list what they still have to set by hand — credentials to attach, tables
  to pick from a dropdown, the workflow to activate. Those never survive a paste.
- Do not explain the JSON. It is a thing to paste, not a thing to read.

Everything they must still do after the paste is where the workflow silently
fails to work, so that list is the important part of the message.

## Order and length

Follow the order they will actually work in: add the node, set the fields,
connect it, then the next node. Not all nodes then all connections.

Number steps only when the order genuinely matters. Otherwise the numbers imply a
sequence that does not exist and they worry about getting it wrong.

Keep each block to one node. A wall covering six nodes is where people lose their
place.

## Things that break the instructions

- **Naming a field that does not exist on their version.** Check against the node
  before writing it. A field they cannot find stops them completely.
- **"Configure the node as needed."** This is the whole thing they cannot do.
- **Assuming a default.** If a field matters, state the value even when it is
  already the default — defaults change between versions.
- **Three options.** Pick one. If a genuine trade-off exists, one sentence, then
  pick one.
- **Explaining the node type.** They do not need to know what a resource locator
  is. They need to know which dropdown to click.

## Checking afterwards

End a build with how they know it worked — something they can see.

```
Click Execute Workflow. You should see a green tick on each node, and
Fetch Candidate Snapshot should show 47 items on its output. If it shows 0,
tell me and I will look at the run.
```

That last clause matters. It puts the next failure back on you rather than
sending them into the nodes one by one, which is the thing this whole skill
exists to prevent.
