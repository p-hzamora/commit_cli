# commit-cli: guide for agents

commit-cli validates commit titles against the team's rules and creates commits from staged
changes. This guide matches the installed commit-cli version. Use `commit-cli <command> --help`
for anything not covered here.

## Rules

- Always add `--json`. Parse the envelope: `{"ok": true, "result": ...}` or
  `{"ok": false, "error": {"code", "message", "next_steps"}}`. Branch on `error.code`.
- Exit codes: 0 ok, 1 the operation failed, 2 invalid command line.
- Never guess commands or flags. If something is not in this guide, run `--help`.

## Commands

- `commit-cli skills list --json` / `commit-cli skills get <name> --json`: the guides this version ships.
