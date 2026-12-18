import re

from loadout import paths

SKILLS = paths.kit_root() / "plugins/loadout/skills"
FRONTMATTER = re.compile(r"---\r?\nname: (.+?)\r?\ndescription: (.+?)\r?\n((?:[a-z-]+: .+\r?\n)*)---\r?\n")


def _frontmatter(name):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    m = FRONTMATTER.match(text)
    assert m, name
    extra = dict(line.split(": ", 1) for line in m.group(3).splitlines())
    return m.group(1), m.group(2), extra, text


def test_skills_have_frontmatter_and_short_descriptions():
    for name in ("onboard", "docs-sync", "docs-audit", "configure", "execution-advisor", "usage", "release"):
        got, description, extra, _ = _frontmatter(name)
        assert got == name
        assert len(description) <= 400, f"{name} description too long (loaded every session)"
        assert set(extra) <= {"disable-model-invocation"}, name


def test_only_onboard_is_user_invoked_only():
    assert _frontmatter("onboard")[2].get("disable-model-invocation") == "true"
    for name in ("docs-audit", "docs-sync", "configure", "execution-advisor", "usage", "release"):
        assert "disable-model-invocation" not in _frontmatter(name)[2], name


def test_docs_audit_runs_only_when_the_user_asks():
    _, description, _, _ = _frontmatter("docs-audit")  # ADR 0047: the agent may start it, but only on request
    assert "only when the user asks" in description
    assert "never on your own initiative" in description


def test_usage_skill_reads_the_json_and_never_the_transcripts():
    _, description, _, text = _frontmatter("usage")
    assert "loadout usage" in description
    assert "loadout usage --json" in text and "--days" in text
    for key in ("hint_sessions", "symbol_searches", "families", "subagent"):
        assert key in text, key
    assert "0026" in text  # the reference measurement lives in the ADR, not in the skill
    assert "Never open" in text and "transcript" in text  # counts only, like the command
    assert "`claude.skipped_lines`" in text  # per agent, as usage.render reads it
    assert "7 days" in text and "not a denominator" in text  # hint state is kept a week, for both agents
    assert "capped at about 7 days" in text and "whatever `--days` says" not in text  # --days 1 counts one day
    assert "before the hints" not in text  # a low count does not date the plugin
    assert "only `claude.main`" in text and "no reference for Codex" in text  # ADR 0026 measured Claude Code


def test_usage_eval_stub_puts_skipped_lines_under_the_agent(tmp_path):
    import json, subprocess, os
    if os.name == "nt":
        return
    stub = paths.kit_root() / "plugins/loadout/evals/bin/loadout"
    out = subprocess.run(["bash", str(stub), "usage", "--json"], capture_output=True, text=True,
                         cwd=tmp_path, check=True).stdout  # the stub logs every call to ./.loadout-calls.log
    data = json.loads(out)
    assert "skipped_lines" in data["claude"] and "skipped_lines" not in data
    assert (tmp_path / ".loadout-calls.log").read_text() == "usage --json\n"


def test_onboard_new_project_does_not_hand_off_to_brainstorming():
    text = _frontmatter("onboard")[3]
    new_project = text.split("## 2a. New project", 1)[1].split("## 2b.", 1)[0]
    assert "Invoke `superpowers:brainstorming`" not in new_project
    for topic in ("purpose", "users", "stack", "constraints"):
        assert topic in new_project.lower(), topic
    assert "one at a time" in new_project
    assert "docs/adr/0001" in new_project and "AGENTS.md" in new_project and "docs/README.md" in new_project
    assert "superpowers:brainstorming" in new_project.split("Stop")[-1]  # suggested at the end, for the first feature


def test_execution_advisor_covers_the_rubric_and_one_execution_driver():
    _, description, _, text = _frontmatter("execution-advisor")
    assert "SDD or inline" in description  # also fires on the user's question, not only the hook
    for criterion in ("Plan completeness", "interface coupling", "Risk", "User interaction", "Size and count",
                      "session context", "parallelisable", "Cost"):
        assert criterion in text, criterion
    for column in ("| Task | Mode | Model | Review | Why |", "per-task", "final-review-only", "(Recommended)",
                   "Cost:", "Review policy:", "supersedes"):
        assert column in text, column
    assert "loadout advisor-mark" in text
    assert "| SDD |" not in text and "final-only" not in text  # rows SDD cannot run are "Delegated"
    run = text.split("## 6. Running the chosen option", 1)[1]
    assert "one driver, superpowers:executing-plans" in run
    for needle in ("progress.md", "implementer-prompt.md", "task-reviewer-prompt.md", "Task <N>: complete",
                   "top-tier whole-branch review", "model set explicitly"):
        assert needle in run, needle
    assert "checkboxes" not in run and "todo list" not in run  # the ledger is progress.md


def test_workflow_rule_points_to_the_advisor():
    rule = (paths.kit_root() / "rules/workflow.md").read_text(encoding="utf-8")
    assert ("After writing an implementation plan, do not ask the planner's own execution question: run "
            "/loadout:execution-advisor in the same turn and ask only its question. If an execution question "
            "was already shown, state that the advisor's Recommended option supersedes it.") in rule


def test_release_skill_asks_before_releasing_and_never_edits_the_changelog():
    _, description, _, text = _frontmatter("release")
    assert "release" in description and "release notes" in description
    for part in ("--draft-notes", "gh pr view N --json title,body", "--notes <file> --yes",
                 "Release vX.Y.Z with these notes? (yes/no)", "explicit yes", "Never edit `CHANGELOG.md`",
                 "$loadout:release", "Never suggest a major"):
        assert part in text, part
