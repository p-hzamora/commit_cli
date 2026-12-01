# commit-cli: guide for agents

commit-cli validates commit titles against the team's rules and creates commits from staged
changes. This guide matches the installed commit-cli version. Use `commit-cli <command> --help`
for anything not covered here.

## Rules

- Always add `--json`. Parse the envelope: `{"ok": true, "result": ...}` or
  `{"ok": false, "error": {"code", "message", "next_steps"}}`. Branch on `error.code`.
- Exit codes: 0 ok, 1 the operation failed, 2 invalid command line.
- Error codes start with `COMMITS_` (rules and git: `COMMITS_001`, `COMMITS_201`..`204`) or
  `INTERFACE_` (command line, exit 2: `INTERFACE_001`, `INTERFACE_010`..`012`). `next_steps` says
  how to recover. Full list: `docs/commands/errors.md`.
- Never guess commands or flags. If something is not in this guide, run `--help`.

## Commands

- `commit-cli check [<title>] [--file <path>] --json`: validate one commit message. Give exactly
  one of `<title>` or `--file <path>` (a commit-msg hook file: `#` comment lines and everything
  from the scissors line on are ignored, CRLF is fine). Neither is `INTERFACE_010_CHECK_INPUT_MISSING`,
  both is `INTERFACE_011_CHECK_INPUT_CONFLICT`, an unreadable file is
  `INTERFACE_012_MESSAGE_FILE_UNREADABLE` (all exit 2).
  - Compliant: exit 0, `result` is `{"title", "violations": []}`.
  - Any violation: exit 1 with `error.code` `COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED`;
    `error.metadata.title` is the checked title and `error.metadata.violations` is a list of
    `{rule, message, hint}`. Without `--json` each violation is one line on stderr
    (`  R1: <message> (hint: <hint>)`).
- `commit-cli check-range <rev-range> --json` (for CI, e.g. `origin/main..HEAD`): check every
  non-merge commit of the range with the same rules, trailers included. Merge commits are
  skipped and not counted. `result` is `{range, commits: [{sha, title, violations}], checked, violating}`.
  Unlike `check`, violations are not an error: the envelope is `ok: true` and the exit code is 1
  when `violating` is above 0, else 0. An empty range gives `checked` 0 and exit 0. Outside a git
  repository: `COMMITS_202_NOT_A_GIT_REPOSITORY`; git rejects the range:
  `COMMITS_203_INVALID_REVISION_RANGE`; git missing: `COMMITS_201_GIT_NOT_AVAILABLE`; any other
  git failure: `COMMITS_204_GIT_COMMAND_FAILED` (all exit 1).

### Rules

All rules run on every message and every violation is reported, in this order.

| ID | Rule | Fix |
|---|---|---|
| R1 | Title matches `type(scope): subject` (the DevOps regex) | Rewrite the title in that shape |
| R2 | Subject after `: ` is not empty | Add a description |
| R3 | Scope, when present, is lowercase letters (`auth`) or a ticket key (`EVA-123`) | Fix the scope |
| R4 | Title is one line: if there is a line 2, it is empty | Blank line before the body |
| R5 | No trailers (`Co-Authored-By`, `Signed-off-by`, `Closes`, ...), as `git interpret-trailers` sees them | Remove them |
| R6 | Type is one of `build chore docs feat fix perf refactor style test update` | Use an allowed type |

Before the rules the message is normalised: CRLF becomes LF, everything from the scissors line
`# ------------------------ >8 ------------------------` on is dropped, lines starting with `#`
are dropped, trailing blank lines are stripped. The title is line 1 of what remains. An unknown
type reports R6 and R1 together.

- `commit-cli skills list --json` / `commit-cli skills get <name> --json`: the guides this version ships.
