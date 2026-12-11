---
name: pm-backfill-checklist
description: Transitional (remove when pre-1.2.4 tickets are done). Add a Success Criteria verification checklist to an existing Jira ticket that was created without one, drafted from its description, its epic, and the general rules, and written to the ticket only after approval. Use when the developer says "add a checklist to TICKET-123", "backfill success criteria", "this ticket has no checklist", or invokes /pm-backfill-checklist.
role: team
compatibility:
  required_tools:
    - Bash
    - Read
---

# pm-backfill-checklist

Transitional. Tickets created before ai-sdlc 1.2.4 have no verification checklist, so `dev-task-verify` has nothing to walk through. This skill gives such a ticket a Success Criteria section in the same form `pm-create-ticket` writes now. Remove it once the pre-1.2.4 tickets are done.

## 1. Read the ticket

Credentials come from the process env (`JIRA_URL`, `JIRA_USERNAME`, `JIRA_API_TOKEN`); never open `.env`. For each key the developer gives:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_jira.py get --key <KEY>
```

If the description names an epic key, or the developer does, read the epic the same way as input.

## 2. Draft the section

Write 2–5 lines in the form `* <one verifiable result> — capture: <what proves it>`, following the capture-hint rules in `${CLAUDE_PLUGIN_ROOT}/skills/pm-create-ticket/SKILL.md` (UI screen; Databricks Job or pipeline: success screenshot plus input parameters; BE: request + response, query result, or `no visual evidence: <how verified>`). Base each line on what the ticket already says (Goal, Problem, Approach, existing Success Criteria, Done when, Test With). Use `${CLAUDE_PLUGIN_ROOT}/references/general-rules.md` only to spot a missing line that clearly applies, not as a list to cover. Mark lines the ticket doesn't support directly as "(assumed)" in the draft. No rule numbers, no epic references.

Placement: if the description has a "Success Criteria" or "Done when" heading (any `h1.`–`h6.`), that section is replaced and its heading is renamed to `h3. Success Criteria`. If it has only a "Test With" heading, that section is replaced the same way. If it has both Success Criteria (or Done when) and Test With, replace the first and leave Test With in place; mention it to the developer. Otherwise insert `h3. Success Criteria` before "Open questions" if present, else at the end. Every other section stays exactly as it is.

## 3. Show and wait

Show only the new section, which heading it replaces or where it goes, and the line "All other sections stay unchanged." Ask for approval or edits. Write nothing until the developer approves the exact text.

## 4. Write

On approval, remove the "(assumed)" markers from the approved lines. Build the new description by mechanical splice of the original text, never by retyping it: everything before the replaced heading (or insertion point), the new section, then everything from the next heading on. Write the original and the new text to two temp files outside the repo (`mktemp`) and run `diff <original> <new>`. If any changed line falls outside the Success Criteria section, stop and show the diff; don't write. Otherwise run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_jira.py update --key <KEY> --description-file <tmpfile>
```

Print `UPDATED=<KEY>` with the ticket link (`$JIRA_URL/browse/<KEY>`). On failure, show stderr and the drafted description so the developer can paste it by hand.
