# 0047. The agent starts docs-audit when the user asks for it

- Status: Accepted
- Date: 2026-12-18
- Source: [Design spec, section 8](../superpowers/specs/2026-10-08-agent-loadout-design.md#8-knowledge-model-and-docs-skills) (docs-audit: "full, expensive, run on request"), [docs-audit skill](../../plugins/loadout/skills/docs-audit/SKILL.md)

## Context

`docs-audit` had `disable-model-invocation: true` in its frontmatter, like `onboard`. Claude Code then refuses to start it through the Skill tool: only a typed `/loadout:docs-audit` runs it. The flag was there to keep an expensive, thorough audit from starting by accident. In practice it got in the way: saying "run a docs audit" made the agent answer that it cannot start the skill and that the user has to type the slash command.

The flag has a second effect: a skill with it is not listed to the model, so its description costs no context. Without it, the description is loaded in every session.

## Decision

- **docs-audit is model-invocable.** The flag is removed from its `SKILL.md`; the rest of the skill is unchanged.
- **The description carries the guard.** It says the skill runs only when the user asks for a docs audit, in words or by name, and never on the agent's own initiative, even when docs look stale; then the agent suggests it instead. `rules/docs-policy.md` says the same. `tests/test_skills.py` checks that the description keeps this rule.
- **onboard stays user-only.** It keeps `disable-model-invocation: true`: it runs once per repo after `loadout init`, and a typed command fits that.

## Alternatives considered

- **Keep the flag:** the user keeps typing the slash command, and the agent keeps refusing a plain request.
- **Remove the flag without a rule in the description:** the agent could start an expensive audit because docs look stale, which the flag used to prevent.
- **Drop the flag from onboard too:** no one asked for it, and its one-time role after `loadout init` does not need it.

## Consequences

- "Run a docs audit" (or any wording that asks for one) starts the skill; a typed `/loadout:docs-audit` still works.
- The guard is an instruction, not a hard block: an agent could in principle start the audit unasked. The audit stays as thorough and expensive as before, so a wrong start costs real tokens; the description's wording is the line of defence.
- docs-audit's description (under 400 characters) is now loaded in every session.

## In the code

- `plugins/loadout/skills/docs-audit/SKILL.md` (frontmatter), `rules/docs-policy.md`, `tests/test_skills.py` (`test_only_onboard_is_user_invoked_only`, `test_docs_audit_runs_only_when_the_user_asks`)
