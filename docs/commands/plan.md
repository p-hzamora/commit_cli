# `commit-cli plan [--output PATH]`

Purpose: propose how the staged changes split into commits. Read-only: it never writes to git.
Unstaged and untracked files are ignored.

```bash
commit-cli plan --json
commit-cli plan --output plan.json
```

## Options

| Option | Default | Effect |
|---|---|---|
| `--output PATH` | none | Also write the plan to `PATH` as pretty JSON (see below). The parent folder must exist and `PATH` must not be a directory. |
| `--json` | off | JSON envelope. |

## Output

```json
{
  "ok": true,
  "result": {
    "schema_version": 1,
    "commits": [
      {
        "index": 1,
        "type": null,
        "scope": "handlers",
        "subject": "",
        "files": [
          {"path": "app/handlers/rule.py", "status": "added"},
          {"path": "app/services/rule_service.py", "status": "modified"}
        ],
        "needs_review": ["type: modified files, choose feat/fix/refactor/perf/style"]
      },
      {
        "index": 2,
        "type": "test",
        "scope": "services",
        "subject": "",
        "files": [{"path": "tests/unit/services/test_rule.py", "status": "added"}],
        "needs_review": []
      }
    ],
    "staged_count": 3
  }
}
```

- `schema_version` is `1`. `staged_count` is the number of staged files the plan covers.
- `index` is the 1-based position; commits are listed in the order to make them.
- `status` is `added`, `modified`, `deleted` or `renamed` (the new path for renames; copies count as `added`, type changes as `modified`).
- `type` is `feat`, `chore`, `docs`, `test`, `update`, or `null` when the agent must choose.
- `scope` is lowercase letters only, or `null` when none could be derived.
- `subject` is always `""`; the agent writes it.
- `needs_review` holds `type: modified files, choose feat/fix/refactor/perf/style` and/or `scope: no valid scope derived, choose one` (type first).

Text output:

```text
COMMIT 1: <type>(handlers): <subject>
    - app/handlers/rule.py
    - app/services/rule_service.py
    needs review: type: modified files, choose feat/fix/refactor/perf/style

COMMIT 2: test(services): <subject>
    - tests/unit/services/test_rule.py
```

## The `--output` file

A contract of its own: the bare result object (the envelope's `result`, without `ok`), pretty
JSON with a trailing newline, `schema_version` 1. It is the input of
[`commit --plan PATH`](commit.md), so fields are never renamed within version 1. The file is written after
the plan succeeds and before stdout is printed; stdout still prints the plan.

## How it runs

1. Validates `--output` (before touching git).
2. Reads `git diff --cached --name-status -M -z` in the current directory.
3. Classifies each path (test, docs, config, code; first match), derives and sanitises scopes,
   groups files, proposes types and orders the commits. All rules are deterministic.
4. Prints the result and, with `--output`, writes the file.

## Failure cases

| Condition | Code | Exit |
|---|---|---|
| Nothing staged (no file written, nothing on stdout) | `COMMITS_130_NOTHING_STAGED` | 1 |
| `git` not installed | `COMMITS_201_GIT_NOT_AVAILABLE` | 1 |
| Not inside a git repository | `COMMITS_202_NOT_A_GIT_REPOSITORY` | 1 |
| `git diff` failed | `COMMITS_204_GIT_COMMAND_FAILED` | 1 |
| Unmerged, unknown or broken entry | `COMMITS_233_UNSUPPORTED_STAGED_CHANGE` | 1 |
| `--output` is a directory or its parent is missing | `INTERFACE_020_OUTPUT_PATH_INVALID` | 2 |
| `--output` could not be written | `COMMITS_234_OUTPUT_FILE_WRITE_FAILED` | 1 |

```json
{"ok": false, "error": {"code": "COMMITS_130_NOTHING_STAGED", "title": "Nothing staged", "message": "Nothing is staged.", "metadata": {}, "next_steps": ["Stage files with `git add`, then run `commit-cli plan` again."]}}
```
