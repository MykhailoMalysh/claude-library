---
name: pm-create-epic
description: Create a Jira epic in the team's epic template (purpose and scope, design reference, architecture and data ownership, business rules, contract, roles and access, acceptance scenarios, delivery map, references), grounded in the code of the workspace repos, in Jira wiki markup. Shows the draft and creates only on approval. Use when the user wants to create or draft an epic, initiative, or feature-level ticket — "create an epic", "draft the epic for X", "plan this feature as an epic" — or invokes /pm-create-epic.
role: team
compatibility:
  required_tools:
    - Bash
    - Read
    - AskUserQuestion
---

# pm-create-epic

An epic here is the source of truth for a feature until business documentation exists. Tickets created under it with `pm-create-ticket` read its description to write their Success Criteria, so its business rules must be plain, testable sentences ("Reject duplicate enrollment of the same source version"), not aims ("ensure data quality"). The reference example is `${CLAUDE_PLUGIN_ROOT}/references/epic-example.md` (trimmed from EPMPMVISDA-133); read it before drafting.

## 1. Load configuration

Same as `pm-create-ticket` step 1: `python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_profile.py show`, using `mode`, `repos`, `settings.jira_project`, `settings.base_branch` and the profile sections. Credentials come from the process env; never open `.env`.

## 2. Understand the feature

From the conversation, establish: what is built and for whom, what is in this release and what is explicitly out, who may do what, and any design link or UX story. Ask for what's missing in one message; don't draft an epic around an unclear purpose.

## 3. Read the code

As in `pm-create-ticket` step 3: pick the repos from `repos` by `owns`, read `origin/<base_branch>` with `git -C <abs_path> grep/show`, and name real components, tables, endpoints, and jobs. What the code can't confirm goes to "Open questions".

## 4. Draft in Jira wiki markup

Wiki-markup rules from `pm-create-ticket` step 5 apply (no Markdown bold or `#` headings; code and identifiers with `_`, `*`, `{` in `{code}` or `{{...}}`). Leave out sections with nothing real to say.

```
h2. Purpose and scope
{2-3 sentences: what is built, for whom, why now}
In scope: {this release}
Out of scope: {explicitly excluded; follow-on work}

h2. Design reference
{Figma link; UX story key}

h2. Architecture and data ownership
||Component||Responsibility||
|{real component}|{what it owns}|

h2. Business rules
* {one testable rule per line: what is allowed, rejected, preserved, or required}

h2. Contract
{API endpoints and status codes, or UI behavior other teams rely on}

h2. Roles and access
* {role}: {what it can and cannot do}

h2. Acceptance scenarios
# {end-to-end flow a person can walk through and see the outcome; 3-6 scenarios}

h2. Delivery map
||Issue||Deliverable||Prerequisites||Scope||
|{key or "new"}|{[BE]/[FE]/[Infra] deliverable}|{keys}|{V1 / follow-on}|

h2. References
{external docs}

h2. Open questions
* {what the code or the conversation couldn't settle, with who can answer}
```

Rules are not numbered and tickets don't reference them; both the epic and the tickets' checklists change through team discussion. Acceptance scenarios are what QA walks through at the end of the epic. In the delivery map, "new" rows are stories to create afterwards with `pm-create-ticket`.

## 5. Show the draft and wait

Show the summary (the epic name) and the full description, plus one line on what was checked in code. Ask for approval or edits. Create nothing until the developer approves the exact text.

## 6. Create

Write the description to a temp file outside the repo (`mktemp`) and run:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_jira.py create --project "<jira_project>" --type Epic \
  --summary "<epic name>" --epic-name "<epic name>" --description-file <tmpfile>
```

`--epic-name` fills the Epic Name field that Jira Server/DC requires for epics; it is skipped when the instance has none. Print `ISSUE_KEY` with the link (`$JIRA_URL/browse/<KEY>`). On failure, show stderr and the draft so the developer can create it by hand. Offer to create the "new" stories from the delivery map with `pm-create-ticket`, one at a time.
