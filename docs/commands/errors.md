# Error codes and exit codes

Exit codes (`exceptions/exit_code_enum.py`): `0` ok, `1` the operation failed (rule violations,
domain validation such as `COMMITS_030`, and git problems included), `2` command-line usage
errors and `INTERFACE_*` errors only. `check-range` also exits 1 with a successful envelope when
commits violate the rules; see [check.md](check.md).

Every deliberate error has a stable `code`, a `title`, a `message`, `metadata` and `next_steps`.
With `--json` the envelope goes to stdout:

```json
{"ok": false, "error": {"code": "...", "title": "...", "message": "...", "metadata": {}, "next_steps": []}}
```

Without `--json` a text block goes to stderr:

```text
error [COMMITS_130_NOTHING_STAGED]: Nothing is staged.
  next: Stage files with `git add`, then run `commit-cli plan` again.
```

Branch on `code`, not on the message. Code groups: `COMMITS_0xx` domain rules, `COMMITS_1xx` use
cases, `COMMITS_2xx` external systems (git, files), `SKILLS_2xx` the agent skill files, `HOOKS_2xx` the agent settings file,
`INTERFACE_` bad input at the CLI. Sources:
`exceptions/*.py`.

## Catalogue

| Code | Exit | Meaning | Raised by |
|---|---|---|---|
| `COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED` | 1 | The message breaks at least one of R1 to R7; `metadata.title` and `metadata.violations` (`{rule, message, hint}`). | `check` |
| `COMMITS_030_INVALID_SCOPE` | 1 | A scope is not at least two lowercase letters `a-z`. | internal checks |
| `COMMITS_031_INVALID_STAGED_PATH` | 1 | A staged path is blank. | internal checks |
| `COMMITS_060_PLAN_TITLES_INVALID` | 1 | A planned message (title and body) breaks R1 to R7; `metadata.commits` is `[{index, title, message, violations}]`; nothing was committed. | `commit` |
| `COMMITS_130_NOTHING_STAGED` | 1 | The index holds no change; stage files with `git add`. | `plan`, `commit` |
| `COMMITS_160_PLAN_DOES_NOT_MATCH_STAGED` | 1 | The plan's files differ from the staged files; `metadata.missing` (staged, not planned) and `metadata.extra` (planned, not staged). | `commit` |
| `COMMITS_161_PLAN_PATH_IN_MULTIPLE_GROUPS` | 1 | A path is listed more than once; `metadata.duplicated`. | `commit` |
| `COMMITS_201_GIT_NOT_AVAILABLE` | 1 | The `git` executable could not be started. | `check`, `check-range`, `plan` |
| `COMMITS_202_NOT_A_GIT_REPOSITORY` | 1 | The working directory is not inside a git repository. | `check-range`, `plan` |
| `COMMITS_203_INVALID_REVISION_RANGE` | 1 | Git rejected the revision range; `metadata.git_error` has its message. | `check-range` |
| `COMMITS_204_GIT_COMMAND_FAILED` | 1 | A git command failed or timed out, or its output could not be read; `metadata.command`, `returncode`, `stderr_tail`. | `check`, `check-range`, `plan` |
| `COMMITS_233_UNSUPPORTED_STAGED_CHANGE` | 1 | A staged entry is unmerged (`U`), unknown or malformed; `metadata.status` names it. | `plan` |
| `COMMITS_234_OUTPUT_FILE_WRITE_FAILED` | 1 | The `--output` file could not be written (permissions, disk). | `plan --output` |
| `COMMITS_260_COMMIT_FAILED` | 1 | A git step or a hook failed creating a commit; `metadata` has `step`, `returncode`, `stderr_tail`, `committed` and `failed_index`; earlier commits stay. | `commit` |
| `COMMITS_261_STORED_MESSAGE_CHANGED` | 1 | With `--verify`, a commit's stored message breaks R1 to R7 (a hook changed it); `metadata` has `committed`, `failed_index`, `sha`, `violations` and `remaining`; the commit is kept, nothing is amended or reset. | `commit` |
| `SKILLS_201_SKILL_PATH_IS_LINK` | 1 | The skill folder or its `SKILL.md` is a symbolic link; nothing is written through it. `metadata.path`, `metadata.link_target`. | `skills install`, `skills uninstall` |
| `SKILLS_202_SKILL_WRITE_FAILED` | 1 | The skill stub could not be written or removed (permissions, disk); `metadata.path`. | `skills install`, `skills uninstall` |
| `HOOKS_201_SETTINGS_INVALID` | 1 | The agent settings file is not valid JSON or not a JSON object; it is left untouched; `metadata.path`. | `hook install`, `hook uninstall` |
| `HOOKS_202_SETTINGS_WRITE_FAILED` | 1 | The settings file or its backup could not be written (permissions, disk); `metadata.path`. | `hook install --yes`, `hook uninstall --yes` |
| `INTERFACE_001_SKILL_GUIDE_NOT_FOUND` | 2 | `skills get` named a guide this version does not ship. | `skills get` |
| `INTERFACE_010_CHECK_INPUT_MISSING` | 2 | `check` got neither a TITLE nor `--file`. | `check` |
| `INTERFACE_011_CHECK_INPUT_CONFLICT` | 2 | `check` got both a TITLE and `--file`. | `check` |
| `INTERFACE_012_MESSAGE_FILE_UNREADABLE` | 2 | The `--file` path is missing or unreadable; `metadata.path`, `metadata.reason`. | `check` |
| `INTERFACE_020_OUTPUT_PATH_INVALID` | 2 | `--output` is a directory or its parent folder does not exist. | `plan` |
| `INTERFACE_030_PLAN_FILE_UNREADABLE` | 2 | The `--plan` file is missing or cannot be read. | `commit` |
| `INTERFACE_031_PLAN_FILE_INVALID` | 2 | The plan file is not JSON, has a `schema_version` other than 1, or does not match the plan schema. | `commit` |
| `INTERFACE_032_CONFIRMATION_REQUIRED` | 2 | No `--yes`, and no terminal to ask on (or `--json`). | `commit` |

## Usage errors

Mistakes Typer catches (missing argument, unknown option, bad option value) exit 2 with Typer's
usage text on stderr.
