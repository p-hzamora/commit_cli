# commit-cli docs

commit-cli validates commit titles against the team's DevOps commit rule, plans commits from
staged changes, and creates them. Every command can print a JSON envelope (`--json`), so
agents and scripts can use it.

- [install.md](install.md): the install script, upgrade, uninstall, the agent skill, the
  pre-commit hook.
- [commands/](commands/README.md): one page per command, and the error codes.
  - [check](commands/check.md), [plan](commands/plan.md), [commit](commands/commit.md),
    [update](commands/update.md), [errors](commands/errors.md).

The agent-facing command reference is `skill_guides/git-commit.md` (served by
`commit-cli skills get git-commit`); the discovery stub is `skills/git-commit/SKILL.md`.
