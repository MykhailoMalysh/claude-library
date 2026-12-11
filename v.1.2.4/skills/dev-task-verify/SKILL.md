---
name: dev-task-verify
description: Walk the developer through a ticket's verification checklist (Success Criteria) one line at a time before the ticket moves to Validation, while they capture and attach evidence to Jira themselves; then prepare one review comment and post it only on confirmation. Reads Jira once. Use when the developer says "verify the ticket", "go through the checklist", "prepare for validation", "attach test evidence", or invokes /dev-task-verify.
role: implementation
compatibility:
  required_tools:
    - Bash
    - Read
---

# dev-task-verify

The developer proves their ticket works before it moves to Validation, and the team checks the evidence on the ticket later. This skill is a guide: it reads the ticket once, queues its checklist lines, and waits while the developer captures and attaches each piece of evidence. It never checks attachments and never moves the ticket, because the team verifies those by looking at the ticket, and extra Jira calls cost requests for nothing. Its only Jira write is the final comment, after confirmation.

## 1. Find the ticket key

Use the key from the argument. Otherwise take the branch name (`git branch --show-current`) and match `<jira_project>-<number>`, with `jira_project` from `python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_profile.py show` when a profile exists, else any `[A-Z][A-Z0-9]+-[0-9]+`. Zero matches or several: ask which ticket. Never guess.

## 2. Read the checklist (the one Jira read)

Credentials come from the process env; never open `.env`.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_jira.py get --key <KEY>
```

In `description`, find a heading `h1.`–`h6.` whose text is "Success Criteria", "Done when", or "Verification checklist" (case-insensitive). Its lines are the `*` and `#` items until the next heading; fold `**` and `##` sub-items into their parent line. A line may end with `— capture: <hint>`.

No such heading or no items: list the headings you did find and ask the developer to paste the checklist here. Never invent lines; for tickets without a checklist, `pm-backfill-checklist` can add one.

## 3. Walk the queue

Show the count ("6 lines"). Start at line 1, or at N when invoked with `--from N`. For each line show:

```
Line 3/6: <result>
Capture: <hint, or "pick what proves it" if none>
Before attaching: crop to the result; mask tokens, Authorization headers, passwords and connection strings.
```

For Databricks Job or pipeline lines, add: "Also attach the input parameters after checking them for credentials."

Then wait for one of:
- `done`: evidence is attached to the ticket.
- `skip <reason>`: not verified now; the reason is required.
- `no visual evidence: <how verified>`: for BE lines with nothing to capture, e.g. the test that covers it.

Record the answer and show the next line. Don't open, list, or check attachments. If the developer stops midway, tell them the line to resume from (`--from N`).

## 4. Prepare the review comment

After the last line, build one Jira wiki-markup comment:

```
h3. Verification
Skipped:
* <line> — <reason>
Verified (evidence attached):
* <line>
No visual evidence:
* <line> — <how verified>
```

Leave out empty groups. Show it and ask whether to post it. On confirmation, write it to a temp file outside the repo (`mktemp`) and run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_jira.py comment --key <KEY> --content-file <tmpfile>
```

Print the comment id. Without confirmation, print the comment for the developer to paste. Then stop; moving the ticket to Validation is the developer's call.
