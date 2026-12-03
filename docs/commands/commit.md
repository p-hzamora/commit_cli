# `commit-cli commit --plan PATH [--yes] [--dry-run] [--verify]`

Purpose: create one commit per group of a plan, from the staged changes. The input is the file
`plan --output` wrote (`schema_version` 1) with the `subject` of every commit filled in, and
`type` / `scope` resolved where the planner left them `null`.

```bash
commit-cli plan --output plan.json      # then edit subjects (and null types)
commit-cli commit --plan plan.json --dry-run
commit-cli commit --plan plan.json --yes --json
```

## Options

| Option | Default | Effect |
|---|---|---|
| `--plan PATH` | required | The plan file. |
| `--yes` | off | Create the commits without asking. |
| `--dry-run` | off | Validate everything, print the commits that would be created, write nothing, never prompt. |
| `--verify` | off | After each commit, read the stored message back and run R1 to R7; stop with `COMMITS_261_STORED_MESSAGE_CHANGED` if a hook changed it. Never amends or resets. |
| `--json` | off | JSON envelope. |

Without `--yes` (and without `--dry-run`): on a terminal the planned commits are shown on stderr
(`COMMIT n: <title>` plus its files) and `typer.confirm` asks; answering no exits 1 with nothing
committed. When stdin is not a terminal, or with `--json` (a prompt would corrupt the JSON on
stdout), it fails with `INTERFACE_032_CONFIRMATION_REQUIRED` (exit 2).

## What it does

1. Reads the plan file (`INTERFACE_030` / `INTERFACE_031`, exit 2).
2. Builds each title: `type(scope): subject`, or `type: subject` when `scope` is `null`. A `null`
   type stays empty so the title rules report it. An optional `body` is appended after
   a blank line (stripped; ignored when blank). Every full message is checked with rules R1 to R7
   (the same as `check`); any violation fails the whole run before anything is written
   (`COMMITS_060_PLAN_TITLES_INVALID`, `metadata.commits` = `[{index, title, message, violations}]`).
   A body must not end with `Key: value` lines: git reads them as trailers and R5 rejects them.
3. Reads the index. The plan's paths must equal the staged paths exactly and each path may appear in
   one group only (`COMMITS_160`, `COMMITS_161`).
4. For each group, in plan order, creates the commit through a temporary index file: `HEAD` is
   copied into it (empty when there is no `HEAD` yet), the group's entries are copied from the real
   index, deleted paths and the old paths of renames are removed, and a plain `git commit -m` runs
   against it. Git hooks (`pre-commit`, `commit-msg`, ...) run; `--no-verify` is never used and
   `git commit -- <paths>` is never used. A partly staged file therefore commits exactly its
   staged content.
5. After each commit the committed paths in the real index are reset to the new `HEAD`. The working
   tree is never touched: unstaged edits and untracked files stay as they were, and later groups
   stay staged.

## Output

```json
{"ok": true, "result": {"dry_run": false, "commits": [
  {"index": 1, "sha": "0123456789abcdef0123456789abcdef01234567", "title": "feat(core): add rule", "files": ["src/rule.py"]}
]}}
```

`sha` is `null` in a dry run. Text output is one line per commit: `<7-char sha> <title>` (a dry run
prints `(dry-run)` instead of the sha). A commit with a body also prints the body lines, indented four spaces. Each JSON commit carries the full `message`.

## Failure cases

| Condition | Code | Exit |
|---|---|---|
| Plan file missing or unreadable | `INTERFACE_030_PLAN_FILE_UNREADABLE` | 2 |
| Not JSON, wrong `schema_version`, or not the plan schema | `INTERFACE_031_PLAN_FILE_INVALID` | 2 |
| No `--yes` and no terminal (or `--json`) | `INTERFACE_032_CONFIRMATION_REQUIRED` | 2 |
| A planned message breaks a rule | `COMMITS_060_PLAN_TITLES_INVALID` | 1 |
| `--verify` and a hook changed a message | `COMMITS_261_STORED_MESSAGE_CHANGED` | 1 |
| Nothing is staged | `COMMITS_130_NOTHING_STAGED` | 1 |
| Plan files differ from the staged files | `COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED` (`metadata.missing`, `metadata.extra`) | 1 |
| A path is listed in more than one group | `COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS` (`metadata.duplicated`) | 1 |
| A git step or a hook failed | `COMMITS_260_COMMIT_FAILED` | 1 |
| git missing, not a repository, git timeout | `COMMITS_201`, `COMMITS_202`, `COMMITS_204` | 1 |

### Partial failure (`COMMITS_260_COMMIT_FAILED`)

Commits are not atomic. When commit `k` fails (usually a hook), the run stops. Commits `1..k-1`
stay in the history, commit `k` and later ones are still staged, and the real index is left
consistent. `error.metadata` has `step` (the git step), `returncode`, `stderr_tail` (last 5 lines of
stderr, stdout when stderr is empty), `committed` (`[{index, sha, title}]`) and `failed_index`.
Fix the cause, then run `plan --output` again for what remains.

```json
{"ok": false, "error": {"code": "COMMITS_260_COMMIT_FAILED", "title": "Commit failed", "message": "git failed at step `commit` with exit code 1.", "metadata": {"step": "commit", "returncode": 1, "stderr_tail": ["hook says no"], "committed": [{"index": 1, "sha": "0123456", "title": "feat(core): add rule"}], "failed_index": 2}, "next_steps": ["The 1 earlier commit(s) were created and stay in the history.", "..."]}}
```

## Limitations

- Paths are exchanged with git as UTF-8 text. A tracked path that is not valid UTF-8 is not
  supported: the plan cannot name it faithfully and the run fails or skips that path.
- `GIT_INDEX_FILE` is set while the commit runs, so hooks must use `git` (which honours it) rather
  than reading `.git/index` directly.
