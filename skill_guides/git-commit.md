# git-commit: guide for agents

The `git-commit` skill drives the `commit-cli` command. commit-cli validates commit titles against
the team's rules and creates commits from staged changes. This guide matches the installed
commit-cli version. Use `commit-cli <command> --help` for anything not covered here.

## Workflow

Pick the path from what the user asked:

- **Commit changes** ("commit this", "commit my changes", "commit and push"):
  1. `git status --porcelain` and `git diff --cached --stat`. If something is staged and the user
     did not name other files, plan what is staged.
  2. If nothing is staged, or the user named files or a topic ("commit the auth fix"), propose
     what to stage: list the paths from `git status` that match the request, leave out unrelated
     edits and anything that looks like a secret (`.env`, keys, credentials). Show the list and
     wait for approval, then `git add -- <paths>`. Never `git add -A` or `git add .` without the
     user's approval of the full list.
  3. Follow "commit" below: `plan`, fill the plan, show the titles, wait for approval, `commit`.
  4. Push only if the user asked ("commit and push"): `git push` after the commits succeed. Never
     force-push.
- **Check or fix a title**: `check "<title>" --json`; on violations, propose a corrected title
  and check it again before giving it to the user.
- **Check a branch**: `check-range <base>..HEAD --json` (default base `origin/main`, or the
  repository's default branch).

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
- `commit-cli commit --plan PATH [--yes] [--dry-run] [--verify] --json`: create the planned commits. Details
  in "commit" below.
- `commit-cli skills list --json` / `commit-cli skills get <name> --json`: the guides this version ships.
- `commit-cli skills install [--dir PATH] --json`: write this version's skill stub to
  `<dir>/git-commit/SKILL.md` (default `$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills`); each
  `result.skills[]` has `status` `created`, `updated` or `unchanged`, and a stub from an older
  version under its old name (`commit-cli`) is `removed`. `skills uninstall` removes them
  (`removed` or `absent`). Both are safe to re-run. A linked skill folder is
  `SKILLS_201_SKILL_PATH_IS_LINK`, a write failure `SKILLS_202_SKILL_WRITE_FAILED` (exit 1).

- `commit-cli hook install|uninstall claude-code [--yes] [--settings PATH] --json`: register or
  remove the guard that denies raw `git commit` in Claude Code (preview without `--yes`). Invalid
  settings JSON is `HOOKS_201_SETTINGS_INVALID`, a write failure `HOOKS_202_SETTINGS_WRITE_FAILED`.
  When the guard is installed, a raw `git commit` (including `--amend`) is denied: never retry it
  or work around it; run `plan`, then `commit --plan`. `commit-cli commit` is not affected.
- `commit-cli update check --json`: is a newer commit-cli published? `result.verdict` is
  `up_to_date`, `behind`, `ahead` or `unknown` (always exit 0). When `behind`, tell the user and
  show `result.next_steps`; do not upgrade on your own.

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
| R7 | No line after the title starts with `Co-Authored-By:`, `Signed-off-by:`, `Reviewed-by:`, `Acked-by:`, `Tested-by:`, `Reported-by:`, `Suggested-by:`, `Helped-by:`, `Closes:`, `Fixes:`, `Resolves:`, `Refs:` or `Change-Id:` (any case, leading spaces allowed) | Remove the line; other `Key: value` lines are fine |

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
  {"index": 1, "type": "feat", "scope": "handlers", "subject": "", "body": null,
   "files": [{"path": "app/handlers/rule.py", "status": "added"}], "needs_review": []}
], "staged_count": 1}}
```

- `commits` come in the order to make them: code groups by scope, then test, config, docs.
- `files[].status` is `added`, `modified`, `deleted` or `renamed` (a rename lists the new path).
- `subject` is always `""`. You write it: one imperative sentence ("add rule handler"), no
  trailing period, then compose `type(scope): subject`.
- `body` is `null`; optionally set it to free text. The commit message becomes the title, a blank
  line and the stripped body. Rules R1 to R7 run on that full message, so a body line starting
  with a banned trailer key breaks R7. A body must not end with `Key: value` lines either: git
  reads a final `Key: value` block as trailers and R5 rejects it. Plan files without `body` still
  load.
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

## commit

```bash
commit-cli plan --output plan.json --json
# edit plan.json: fill every "subject", resolve every null "type" / "scope"
commit-cli commit --plan plan.json --dry-run --json
commit-cli commit --plan plan.json --yes --json
```

Agent loop:

1. `git add` what belongs together, then `plan --output plan.json`.
2. Edit the file: write each `subject` (imperative, no trailing period), set `type` where it is
   `null`, set `scope` (lowercase letters only) where it is `null`. Regroup by moving file objects
   between commits if tests, code and docs should be separate; every staged path must appear in
   exactly one commit. Do not change `schema_version`.
3. Show the user the resulting `type(scope): subject` lines and wait for approval.
4. `commit --plan plan.json --yes --json` (add `--verify` to re-read each stored message
   and stop if a hook changed it). Never skip hooks and never pass `--no-verify` (the tool
   has no such option). Without `--yes` the command fails with `INTERFACE_032_CONFIRMATION_REQUIRED`
   (exit 2) because it must not prompt in automation; `--dry-run` previews and writes nothing.
5. On success `result` is `{dry_run, commits: [{index, sha, title, message, files}]}` (`message` is the full text). Report the shas.

Branch on `error.code`:

- `COMMITS_060_PLAN_TITLES_INVALID` (exit 1, nothing committed): `error.metadata.commits` is
  `[{index, title, message, violations: [{rule, message, hint}]}]`; fix those commits in the file, retry.
- `COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED`: `metadata.missing` (staged, not in the plan) and
  `metadata.extra` (in the plan, not staged). The index changed; run `plan --output` again.
- `COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS`: `metadata.duplicated`; keep each path in one commit.
- `COMMITS_260_COMMIT_FAILED`: usually a hook. `metadata.committed` (`[{index, sha, title}]`)
  stay in the history; `metadata.failed_index` and later commits are still staged;
  `metadata.stderr_tail` shows why. Fix the cause (do not bypass the hook), run `plan --output`
  again for what remains, then `commit`.
- `COMMITS_261_STORED_MESSAGE_CHANGED` (only with `--verify`, exit 1): a hook rewrote the
  stored message so it breaks the rules. `metadata`: `committed` (`[{index, sha, title}]`, earlier
  commits), `failed_index`, `sha` (the commit as stored; nothing is amended or reset),
  `violations`, `remaining` (indexes still staged). Fix the hook, then plan again for what remains.
- `COMMITS_130_NOTHING_STAGED`, `COMMITS_201` / `202` / `204`: git problems, see `next_steps`.
- `INTERFACE_030_PLAN_FILE_UNREADABLE`, `INTERFACE_031_PLAN_FILE_INVALID` (exit 2): regenerate the
  file with `plan --output`.
- `INTERFACE_032_CONFIRMATION_REQUIRED` (exit 2): add `--yes` after the user approved.

Partially staged files commit only the staged content; unstaged edits and untracked files are left
alone. Paths that are not valid UTF-8 are not supported.
