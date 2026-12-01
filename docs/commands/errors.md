# Error codes and exit codes

Exit codes (`exceptions/exit_code_enum.py`): `0` ok, `1` the operation failed (rule violations
and git problems included), `2` command-line usage errors and `INTERFACE_*` errors only.
`check-range` also exits 1 with a successful envelope when commits violate the rules; see
[check.md](check.md).

Every deliberate error has a stable `code`, a `title`, a `message`, `metadata` and `next_steps`.
With `--json` the envelope goes to stdout:

```json
{"ok": false, "error": {"code": "...", "title": "...", "message": "...", "metadata": {}, "next_steps": []}}
```

Without `--json` a text block goes to stderr. Branch on `code`, not on the message. Code
groups: `COMMITS_0xx` domain rules, `COMMITS_2xx` external systems (git), `INTERFACE_` bad input
at the CLI. Sources: `exceptions/*.py`.

## Catalogue

| Code | Exit | Meaning | Raised by |
|---|---|---|---|
| `COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED` | 1 | The message breaks at least one of R1 to R6; `metadata.title` and `metadata.violations` (`{rule, message, hint}`). | `check` |
| `COMMITS_201_GIT_NOT_AVAILABLE` | 1 | The `git` executable could not be started. | `check`, `check-range` |
| `COMMITS_202_NOT_A_GIT_REPOSITORY` | 1 | The working directory is not inside a git repository. | `check-range` |
| `COMMITS_203_INVALID_REVISION_RANGE` | 1 | Git rejected the revision range; `metadata.git_error` has its message. | `check-range` |
| `COMMITS_204_GIT_COMMAND_FAILED` | 1 | A git command failed or timed out, or its output could not be read. | `check`, `check-range` |
| `INTERFACE_001_SKILL_GUIDE_NOT_FOUND` | 2 | `skills get` named a guide this version does not ship. | `skills get` |
| `INTERFACE_010_CHECK_INPUT_MISSING` | 2 | `check` got neither a TITLE nor `--file`. | `check` |
| `INTERFACE_011_CHECK_INPUT_CONFLICT` | 2 | `check` got both a TITLE and `--file`. | `check` |
| `INTERFACE_012_MESSAGE_FILE_UNREADABLE` | 2 | The `--file` path is missing or unreadable; `metadata.path`, `metadata.reason`. | `check` |
