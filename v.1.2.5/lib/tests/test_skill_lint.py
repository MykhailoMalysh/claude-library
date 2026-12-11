"""Style and contract lint for skills, agents, and shared references.

Per-file style tests run over MIGRATED, the set of skills, agents, and
references rewritten to the v1.2.0 style. Repo-wide checks run over every
file.
"""
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MIGRATED = {
    "agents/preflight-planner.md",
    "agents/preflight-runner.md",
    "skills/dev-pr-preflight/SKILL.md",
    "agents/verifier.md",
    "agents/error-handler.md",
    "agents/griller.md",
    "agents/review-business-logic.md",
    "agents/review-conventions.md",
    "agents/review-correctness.md",
    "agents/review-cross-file.md",
    "agents/review-removed-behavior.md",
    "agents/review-security.md",
    "agents/review-simplification.md",
    "skills/dev-pr-review/SKILL.md",
    "references/agent-contract.md",
    "references/conventions.md",
    "references/prompt-style.md",
    "skills/dev-pr-address-comments/SKILL.md",
    "skills/dev-pr-open/SKILL.md",
    "skills/dev-implement/SKILL.md",
    "skills/dev-profile-init/SKILL.md",
    "skills/dev-task-start/SKILL.md",
    "skills/dev-task-summary/SKILL.md",
    "skills/dev-impl-plan/SKILL.md",
    "skills/pm-create-ticket/SKILL.md",
    "references/general-rules.md",
    "skills/pm-backfill-checklist/SKILL.md",
    "skills/dev-task-verify/SKILL.md",
    "skills/pm-create-epic/SKILL.md",
    "skills/dev-grill-me/SKILL.md",
    "skills/dev-wayfinder/SKILL.md",
    "skills/dev-prototype/SKILL.md",
}

SHOUTING = re.compile(r"\b(CRITICAL|IMPORTANT|MUST)\b")
ENV_READS = re.compile(
    r"source\s+(\./)?\.env\b|cat\s+(\./)?\.env\b|load_dotenv|(^|[\s;&|])\.\s+(\./)?\.env\b"
)
DEV_BUG_FIX = "dev-bug-fix"
ORCHESTRATORS = ["dev-pr-review", "dev-pr-preflight", "dev-implement"]
PLACEHOLDER_PATTERN = "PLACEHOLDER|<[^>]+>|TODO"


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def skill_files():
    skills = os.path.join(ROOT, "skills")
    return sorted(
        f"skills/{d}/SKILL.md"
        for d in os.listdir(skills)
        if os.path.isfile(os.path.join(skills, d, "SKILL.md"))
    )


def agent_files():
    return sorted(
        f"agents/{f}" for f in os.listdir(os.path.join(ROOT, "agents")) if f.endswith(".md")
    )


def reference_files():
    return sorted(
        f"references/{f}"
        for f in os.listdir(os.path.join(ROOT, "references"))
        if f.endswith(".md")
    )


def _migrated(predicate=lambda p: True):
    return sorted(p for p in MIGRATED if predicate(p))


def _frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""


# --- helpers sanity ----------------------------------------------------------

def test_migrated_files_exist():
    for rel in MIGRATED:
        assert os.path.isfile(os.path.join(ROOT, rel)), rel


def test_helpers_find_files():
    assert skill_files() and agent_files() and reference_files()


# --- per-file style (MIGRATED only) -----------------------------------------

_MIGRATED_SKILLS = _migrated(lambda p: p.startswith("skills/") and p.endswith("/SKILL.md"))


@pytest.mark.skipif(not _MIGRATED_SKILLS, reason="no migrated skills yet")
@pytest.mark.parametrize("rel", _MIGRATED_SKILLS or ["-"])
def test_every_skill_has_role(rel):
    fm = _frontmatter(_read(rel))
    assert re.search(r"^role:\s*(planning|implementation|team)\s*$", fm, re.M), rel


@pytest.mark.parametrize("rel", _migrated())
def test_no_shouting(rel):
    bad = [
        line
        for line in _read(rel).splitlines()
        if SHOUTING.search(line) and "severity" not in line and "| CRITICAL |" not in line
    ]
    assert not bad, f"{rel}: {bad}"


@pytest.mark.parametrize("rel", _migrated())
def test_no_env_file_reads(rel):
    bad = [line for line in _read(rel).splitlines() if ENV_READS.search(line)]
    assert not bad, f"{rel}: {bad}"


@pytest.mark.parametrize("rel", _migrated(lambda p: p != "README.md"))
def test_migrated_file_has_no_dev_bug_fix_refs(rel):
    assert DEV_BUG_FIX not in _read(rel), rel


def test_env_read_pattern():
    for s in ["source .env", "cat .env", "load_dotenv()", ". ./.env", "x && . .env"]:
        assert ENV_READS.search(s), s
    for s in ["Never open `.env`.", "agents never read .env files", "settings.local.json"]:
        assert not ENV_READS.search(s), s


# --- repo-wide checks owned by later tasks ----------------------------------

def test_no_dev_bug_fix_refs():
    files = skill_files() + agent_files() + reference_files()
    bad = [rel for rel in files if DEV_BUG_FIX in _read(rel)]
    assert not os.path.isdir(os.path.join(ROOT, "skills", DEV_BUG_FIX))
    assert not bad, bad


@pytest.mark.parametrize(
    "name",
    [
        "dev-pr-preflight",
        "dev-implement",
        "dev-pr-review",
    ],
)
def test_orchestrators_reject_unevidenced_ok(name):
    text = _read(f"skills/{name}/SKILL.md")
    assert "MALFORMED_OUTPUT" in text and "evidence" in text, name


def test_preflight_rejects_placeholders():
    skill = _read("skills/dev-pr-preflight/SKILL.md")
    assert re.search(r"reject[\s\S]{0,300}pattern `" + re.escape(PLACEHOLDER_PATTERN) + "`", skill, re.I)
    assert "NEEDS_DECISION" in skill
    planner = _read("agents/preflight-planner.md")
    assert re.search(r"Never emit placeholders", planner)
    assert re.search(r"`blocked` \+ `NEEDS_DECISION`", planner)


# --- contract ---------------------------------------------------------------

def test_contract_defines_v2_fields():
    text = _read("references/agent-contract.md")
    for token in ["`evidence`", "`escalation`", "`NEEDS_DECISION`", "`implementation`"]:
        assert token in text, token
    for field in ["files_changed", "tests_run", "local_test_steps", "recommendation"]:
        assert field in text, field


def test_conventions_configuration_section():
    text = _read("references/conventions.md")
    assert not re.search(r"^#+ .*\.env.? schema", text, re.M)
    assert re.search(r"^## Configuration", text, re.M)
    assert "settings.local.json" in text


# --- pm-create-ticket: Jira wiki markup -------------------------------------

def test_pm_create_ticket_uses_wiki_markup():
    text = _read("skills/pm-create-ticket/SKILL.md")
    assert "**" not in text, "Markdown bold renders literally in Jira Server/DC"
    for header in ["h3. Problem", "h3. Steps to reproduce", "h3. Goal", "h3. Done when"]:
        assert header in text, header
    assert "cli_jira.py epics" in text and "--epic" in text


@pytest.mark.parametrize("name", ["dev-task-start", "dev-pr-open"])
def test_dev_skills_read_live_statuses(name):
    assert "cli_jira.py statuses" in _read(f"skills/{name}/SKILL.md"), name


# --- dev-impl-plan: current state and risky decisions -----------------------

def test_impl_plan_checks_current_state_and_challenges_risky_decisions():
    text = _read("skills/dev-impl-plan/SKILL.md")
    assert "Current state" in text and "cli_gitlab.py check" in text
    assert "git log origin/" in text, "needs a local-git fallback without credentials"
    assert "ai-sdlc:griller" in text


# --- dev-implement: runnable test steps, config checklist, migrations -------

def test_implement_labels_unrunnable_steps_and_forbids_editing_migrations():
    text = _read("skills/dev-implement/SKILL.md")
    assert "needs dev / integration tests" in text
    assert "never edit a migration" in text.lower()
    assert "NEEDS_DECISION" in text
    migrations = next(l for l in text.splitlines() if l.startswith("**Migrations.**"))
    assert "NEEDS_DECISION" in migrations


def test_profile_template_has_before_integration_runs():
    assert "Before integration runs" in _read("references/profile-template.md")
    assert "Before integration runs" in _read("skills/dev-profile-init/SKILL.md")
    assert "Never edit a migration" in _read("skills/dev-profile-init/SKILL.md")
    template = _read("references/profile-template.md")
    line = next(l for l in template.splitlines() if "Before integration runs" in l)
    assert line.startswith("<!--") and line.endswith("-->")


# --- review: the profile is never silently skipped ---------------------------

def test_review_never_silently_skips_the_profile():
    finder = _read("agents/review-business-logic.md")
    assert "CONTEXT_INSUFFICIENT" in finder
    assert "profile sections missing from context" in finder
    assert "profile: none" in finder
    assert "(empty)" in finder
    for name in ("review-business-logic", "review-conventions", "review-simplification"):
        assert "profile: none (" in _read(f"agents/{name}.md"), name
    assert "profile: none (" in _read("references/agent-contract.md")
    review = _read("skills/dev-pr-review/SKILL.md")
    assert "profile sections missing from context" in review
    assert "re-dispatch" in review.lower()
    assert "profile: none" in review
    assert "profile: none (sections empty)" in review
    assert "profile not applied" in review and "Not checked locally" in review
    contract = _read("references/agent-contract.md")
    assert "profile: none" in contract
    assert "profile present but not passed" in contract


# --- hub prompts -------------------------------------------------------------

def test_hub_prompts_have_their_key_phrases():
    impl = _read("references/hub-prompts/implementation-hub.md")
    for phrase in ("Current state", "NEEDS_DECISION", "behavior one", "outward action"):
        assert phrase in impl, phrase
    rev = _read("references/hub-prompts/review-hub.md")
    for phrase in ("State check", "behavior one"):
        assert phrase in rev, phrase


# --- preflight: venv on PATH, port pre-check ---------------------------------

def test_preflight_runner_prepends_venv_bin_and_leaves_path_without_venv():
    text = _read("agents/preflight-runner.md")
    assert ".venv/bin" in text and "PATH" in text and "prepend" in text.lower()
    assert "PATH unchanged" in text
    assert "only when that directory exists" in text
    assert "<repo>/.venv/bin" in text and "the real checkout" in text
    assert '[ -d "$V" ]' in text
    assert "never create" in text.lower()


def test_preflight_skill_prechecks_ports_read_only():
    text = _read("skills/dev-pr-preflight/SKILL.md")
    assert "lsof -nP -iTCP:" in text and "-sTCP:LISTEN" in text
    assert "Before integration runs" in text
    assert "needs: free port" in text and "Not checked locally" in text
    assert "never kill" in text.lower()
    assert "`lsof` is missing" in text and "port check skipped" in text


# --- verification checklist (v1.2.4) ------------------------------------------

def test_pm_create_ticket_success_criteria_checklist():
    text = _read("skills/pm-create-ticket/SKILL.md")
    assert "— capture:" in text
    assert "references/general-rules.md" in text
    assert "no visual evidence" in text
    assert "h3. Test With" not in text
    assert "cli_jira.py get --key" in text


def test_general_rules_is_reference_only():
    assert "not a list of questions" in _read("references/general-rules.md")


def test_backfill_is_transitional_and_writes_after_approval():
    text = _read("skills/pm-backfill-checklist/SKILL.md")
    assert "Transitional" in text
    assert "cli_jira.py update" in text
    assert "approv" in text


def test_dev_task_verify_single_read_and_confirmed_comment():
    text = _read("skills/dev-task-verify/SKILL.md")
    assert "cli_jira.py get" in text and "cli_jira.py comment" in text
    assert "--from" in text and "mask" in text
    assert "cli_jira.py transition" not in text
    assert "cli_jira.py update" not in text


def test_backfill_splices_and_diffs_before_writing():
    text = _read("skills/pm-backfill-checklist/SKILL.md")
    assert "diff" in text and "splice" in text
    assert "renamed to `h3. Success Criteria`" in text
    assert "(assumed)" in text and "remove" in text.lower()


def test_pm_create_ticket_strips_assumed_markers():
    assert "Remove the \"(assumed)\" markers" in _read("skills/pm-create-ticket/SKILL.md")


def test_pm_create_epic_template_and_approval():
    text = _read("skills/pm-create-epic/SKILL.md")
    for h in ["h2. Purpose and scope", "h2. Business rules", "h2. Acceptance scenarios", "h2. Delivery map"]:
        assert h in text, h
    assert "references/epic-example.md" in text
    assert "--epic-name" in text and "approv" in text
    assert "**" not in text
