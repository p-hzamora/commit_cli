# commit-cli: guide for agents

commit-cli validates commit titles against the team's rules and creates commits from staged
changes. This guide matches the installed commit-cli version. Use `commit-cli <command> --help`
for anything not covered here.

## Rules

- Always add `--json`. Parse the envelope: `{"ok": true, "result": ...}` or
  `{"ok": false, "error": {"code", "message", "next_steps"}}`. Branch on `error.code`.
- Exit codes: 0 ok, 1 the operation failed, 2 invalid command line. One exception to "failed
  means an error envelope": `check-range` returns `ok: true` with `violating` above 0 and exits 1,
  as vectra's `sync` does. Read `result`, not only the exit code.
- Error codes start with `COMMITS_` (domain `0xx`, use cases `1xx`, git and files `2xx`) or
  `INTERFACE_` (command line, exit 2). `next_steps` says how to recover. Full list:
  `docs/commands/errors.md`.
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
  Unlike `check`, violations are not an error: the envelope is `ok: true` (see Rules for the exit
  code). An empty range gives `checked` 0 and exit 0. Outside a git
  repository: `COMMITS_202_NOT_A_GIT_REPOSITORY`; git rejects the range:
  `COMMITS_203_INVALID_REVISION_RANGE`; git missing: `COMMITS_201_GIT_NOT_AVAILABLE`; any other
  git failure: `COMMITS_204_GIT_COMMAND_FAILED` (all exit 1).

- `commit-cli plan [--output PATH] --json`: propose how the staged changes split into commits
  (read-only). Details in "plan" below.
- `commit-cli skills list --json` / `commit-cli skills get <name> --json`: the guides this version ships.

## Title rules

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

## plan

```bash
commit-cli plan --json
commit-cli plan --output plan.json --json
```

`plan` reads the git index (`git diff --cached`) and never writes to git. Unstaged and untracked
files are ignored. Stage first with `git add`.

Result (`schema_version` 1):

```json
{"ok": true, "result": {"schema_version": 1, "commits": [
  {"index": 1, "type": "feat", "scope": "handlers", "subject": "",
   "files": [{"path": "app/handlers/rule.py", "status": "added"}], "needs_review": []}
], "staged_count": 1}}
```

- `commits` come in the order to make them: code groups by scope, then test, config, docs.
- `files[].status` is `added`, `modified`, `deleted` or `renamed` (a rename lists the new path).
- `subject` is always `""`. You write it: one imperative sentence ("add rule handler"), no
  trailing period, then compose `type(scope): subject`.
- `type` is `null` when the group has modified, deleted or renamed code files. Choose one of
  `feat`, `fix`, `refactor`, `perf`, `style` from the diff (`git diff --cached -- <files>`).
- `scope` is `null` when no valid scope could be derived. Choose one yourself.
- A scope must be lowercase letters only (`[a-z]`, at least two); the DevOps title regex rejects
  digits, dashes and underscores.
- `needs_review` lists what you must fill in. Exact strings:
  - `type: modified files, choose feat/fix/refactor/perf/style`
  - `scope: no valid scope derived, choose one`
  An empty list means type and scope are final proposals.
- `--output PATH` also writes the bare `result` object (not the envelope) as pretty JSON; stdout
  still prints the result. The parent folder of `PATH` must exist.

Errors (branch on `error.code`): `COMMITS_130_NOTHING_STAGED` (stage files, run again),
`COMMITS_201_GIT_NOT_AVAILABLE`, `COMMITS_202_NOT_A_GIT_REPOSITORY` (run inside a repository),
`COMMITS_204_GIT_COMMAND_FAILED`, `COMMITS_233_UNSUPPORTED_STAGED_CHANGE` (unmerged or unknown
status), `COMMITS_234_OUTPUT_FILE_WRITE_FAILED` (exit 1), `INTERFACE_020_OUTPUT_PATH_INVALID`
(exit 2).
