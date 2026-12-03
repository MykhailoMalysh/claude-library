---
name: dev-pr-preflight
description: Run the project's CI pipeline checks locally before opening a pull/merge request. Reads the pipeline definition (GitLab CI, Azure Pipelines, GitHub Actions), derives local check-only commands, confirms them with the developer, runs them in parallel, and reports what would fail in CI. Changes nothing in the repository. Use when the developer says "will CI pass", "run the pipeline checks", "verify before PR", "pre-flight", "check my branch before the MR", or invokes /dev-pr-preflight. dev-pr-open runs it automatically before creating a PR.
role: implementation
compatibility:
  required_tools:
    - Bash
    - Read
    - Agent
---

# dev-pr-preflight

Answers one question before a PR exists: **will the pipeline pass?** The pipeline file is the source of truth, so the project doesn't need a special `make verify` target, and nothing in the repository is added or changed.

You are the orchestrator, running in the main thread. Two shared agents do the work:
- `ai-sdlc:preflight-planner` translates the pipeline into local commands.
- `ai-sdlc:preflight-runner` runs one job and summarises failures.

Validate every agent reply. Assign `MALFORMED_OUTPUT` when the `status` block is missing or invalid, the `plan` or `results` payload does not parse, a `status: ok` block has no `evidence`, or a `NEEDS_DECISION` block has no `escalation`. For `NEEDS_DECISION`, put the escalation question, options, and recommendation to the developer. Route other non-OK statuses to `ai-sdlc:error-handler`: one retry per step, then ask the developer. The contract is in `${CLAUDE_PLUGIN_ROOT}/references/agent-contract.md`.

If a profile exists (`python3 ${CLAUDE_PLUGIN_ROOT}/lib/cli_profile.py show`), pass its `forbidden.commands` to the agents. Those commands are never run and are reported as not run.

**Nothing is modified.** Jobs run CI's own script in a throwaway copy of the committed tree under `/tmp`, so setup steps like copying config files never touch the repo. Checks run in check-only mode (`black --check`, never `black`). Nothing is installed; the developer's existing local environment is used. If a check fails, report it. Don't fix it unless the developer asks after seeing the results.

---

## Step 1: Context

Build the standard context block (`repo`, `base_ref`, `head_ref`, `merge_base`, `contract`). Determine the base the same way as `dev-pr-review` Phase 0a: the developer's choice, then `origin/HEAD`, then `origin/develop` / `main` / `master`. Run `git fetch origin <base-branch> -q` first.

Jobs run in a sandbox copy of the **committed** tree, the same code CI will see. If `git status --porcelain` shows uncommitted changes, say that they're **not** checked, and suggest committing first if they belong in the PR.

## Step 2: Get a plan

**Override.** If the process env sets `PRE_PR_VERIFY_CMD` (from `settings.local.json`), treat it as a single-job plan (`name: custom`) and skip to Step 3. It is the developer's escape hatch for pipelines that cannot be reproduced automatically. Never read it from a `.env` file.

**Saved plan.** Confirmed plans are stored outside the repository at `~/.claude/ai-sdlc-data/preflight/<repo-slug>.json`, where `<repo-slug>` is the repo root path with `/` replaced by `_`. If a saved plan exists, recompute the pipeline fingerprint:
```bash
cat <plan.ci_files in order> | shasum -a 256
```
- If it matches the saved `ci_hash`, reuse the plan. Say in one line "Using the saved pre-flight plan (pipeline unchanged)", listing the job names.
- If it differs, the pipeline changed. Say so in one line and re-plan automatically with the planner (no need to ask); the new plan goes through Step 3 as usual.

**New plan.** Dispatch `ai-sdlc:preflight-planner` with the context block. Handle non-OK statuses as described above.

**Reject unusable plans.** Before showing or running any plan, check every command of every job against the pattern `PLACEHOLDER|<[^>]+>|TODO`. A match is not a hard failure, since a legitimate command can match (a redirect like `<file`, `grep TODO`). Send the plan back to the planner once, telling it which command matched; the planner either fixes it or returns `NEEDS_DECISION` rather than a placeholder. If the match remains, show the command to the developer and run it only after they confirm it is intentional.

## Step 3: Confirm the plan

Show the plan compactly, one row per job: name, stage, the local command(s), and notes. Include a separate list of jobs marked `reproducible: false` or `where: ci-only` (for example docker-in-docker jobs, which cannot run locally in any repo) with their reasons. For example:

```
Pre-flight plan from .gitlab-ci.yml (MR → develop):
  check_commit_emails  lint   git log --format='%H %ae' <merge-base>..HEAD | awk ... @epam.com
  flake8               lint   isort --check-only · black --check · flake8 src · flake8 tests  (src/…/.venv)
  mypy                 mypy   mypy src/document_activation_ingestion  (src/…/.venv)
  pytest               test   pytest -vv -x src/tests/unit  (src/…/.venv, PYTHONPATH from CI)
Not checked locally (ci-only): none
Run these? (yes / edit / no)
```

On a new or changed plan, wait for the developer's answer. On `edit`, apply their changes to the plan. On `yes`, save the confirmed plan (with `ci_hash`) to the saved-plan path with a Bash heredoc, not the Write tool, which fails on a file you have not Read first:
```bash
mkdir -p ~/.claude/ai-sdlc-data/preflight && cat > ~/.claude/ai-sdlc-data/preflight/<repo-slug>.json <<'EOF'
{plan JSON}
EOF
```
A reused saved plan runs without asking again, because the developer already approved these exact commands.

## Step 4: Run

**Port pre-check.** Read the ports listed in the profile's "Local testing flow" under "Before integration runs". Match each job against those ports and services (integration or DB tests); for a job that needs one, check it read-only:
```bash
lsof -nP -iTCP:<port> -sTCP:LISTEN
```
If the port is busy, don't run that job. Report it under "Not checked locally" as `needs: free port <N> (held by <process>)`, for example a local DB or an ssh tunnel. Never kill processes or stop services; the developer does that. No listed ports, or none busy: run as planned. If `lsof` is missing or errors, skip the check, run as planned, and note "port check skipped" under "Not checked locally".

Dispatch one `ai-sdlc:preflight-runner` per reproducible, non-ci-only job, **all in one message**, so they run in parallel. Each gets the context block plus its job object from the plan. Route non-OK statuses (run failures, not check failures) through the error handler. A runner's `evidence` carries each command's own exit code; a job passes only if every command exited 0.

## Step 5: Report

```
Pre-flight vs .gitlab-ci.yml — 3 passed · 1 failed · 0 not run
  ✓ check_commit_emails   ✓ flake8   ✓ pytest (212 passed)
  ✗ mypy — 4 type errors in 2 files
      src/.../x.py:42  Argument 1 has incompatible type "str | None"; expected "str"
      ...
Verdict: the pipeline would fail at stage `mypy`.
```

- List failing jobs with up to 10 items each, plus the log path for the rest.
- Report ci-only jobs as "not checked locally", not as failures. Also list jobs that errored or were skipped by the error handler, and state plainly that pre-flight didn't cover them. Never count an unrun job as passed.
- **Suspect the plan before the code.** If a job fails mostly on files the branch didn't change, the translation is probably wrong. Say so, and offer to re-plan instead of presenting a wall of failures as real.
- End with a one-line verdict: "pipeline would pass", "would fail at <stage/job>", or "could not verify <jobs>".

Return the report to the caller. When `dev-pr-open` invoked this skill, it uses the report to decide whether to proceed and to fill the PR's Testing section.

## Why it works this way

- **The pipeline is the source of truth.** Local targets drift from CI. For example, a `make lint` without the formatting checks passes locally and fails in the pipeline. Reading the pipeline avoids that.
- **Run CI's script as written, in a sandbox.** Rewriting commands to avoid side effects (for example, replacing `cp pyproject.toml .` with tool flags) changes tool behaviour in subtle ways. A copy of the committed tree lets the script run unchanged.
- **Confirm once per pipeline version.** Deriving commands from CI YAML involves judgment: environments, working directories, variables. The developer checks that translation once. The fingerprint forces a re-check whenever the pipeline changes.
- **Check-only, no installs.** A verification step that reformats files or changes the environment isn't verification any more, and it would break the "no changes in repo" rule.
