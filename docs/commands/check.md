# `commit-cli check` and `commit-cli check-range`

Purpose: validate commit messages against the team's title rules (R1 to R6). `check` validates
one message, for a person, an agent or a `commit-msg` hook. `check-range` validates every
non-merge commit of a revision range, for CI.

## `commit-cli check [TITLE] [--file PATH] [--json]`

```bash
commit-cli check "feat(commits): add title rules" --json
commit-cli check --file .git/COMMIT_EDITMSG
```

Give exactly one of `TITLE` or `--file`. Neither exits 2 (`INTERFACE_010`), both exits 2
(`INTERFACE_011`), a missing or unreadable file exits 2 (`INTERFACE_012`).

| Option | Effect |
|---|---|
| `--file PATH` | Read the message from a commit-msg hook file. Comment lines and the scissors section are ignored. |
| `--json` | JSON envelope. |

Compliant message, exit 0:

```json
{"ok": true, "result": {"title": "feat(commits): add title rules", "violations": []}}
```

Violations, exit 1: a `COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED` error. `metadata.title` is the
checked title; `metadata.violations` lists `{rule, message, hint}` in the order R1 to R6.

```json
{"ok": false, "error": {"code": "COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED", "title": "Commit message rules violated", "message": "Commit message breaks 2 rule(s): R1, R6.", "metadata": {"title": "foo: x", "violations": [{"rule": "R1", "message": "...", "hint": "..."}, {"rule": "R6", "message": "...", "hint": "..."}]}, "next_steps": ["..."]}}
```

Without `--json` the violations go to stderr, one per line:

```text
error [COMMITS_001_COMMIT_MESSAGE_RULES_VIOLATED]: Commit message breaks 2 rule(s): R1, R6.
  title: foo: x
  R1: Title does not match the DevOps format: 'foo: x'. (hint: Write the title as `type(scope): subject`.)
  R6: Type 'foo' is not allowed. (hint: Use one of: build, chore, ...)
```

A `commit-msg` hook: `commit-cli check --file "$1"`.

## `commit-cli check-range REV-RANGE [--json]`

```bash
commit-cli check-range origin/main..HEAD --json
```

Reads the range with `git log --no-merges`, so **merge commits are skipped** and are not counted
in `checked`. Each message goes through the same rules as `check`, trailers included.

Result fields:

| Field | Meaning |
|---|---|
| `range` | The range as given. |
| `commits` | `[{sha, title, violations}]`, one per checked commit; `violations` is `[{rule, message, hint}]`. |
| `checked` | Number of commits checked. |
| `violating` | Number of commits with at least one violation. |

Exit codes: **`check-range` reports violations as a result, not as an error.** The envelope is
`ok: true` and the exit code is 1 when `violating` is above 0, 0 otherwise (an empty range has
`checked` 0 and exits 0). `check` is different: a violation is the `COMMITS_001` error, exit 1.
Git problems are errors: `COMMITS_201` to `COMMITS_204` (see [errors.md](errors.md)).

## Rules

All rules run; every violation is reported, in this order.

| ID | Rule |
|---|---|
| R1 | Title matches `(build\|chore\|docs\|feat\|fix\|perf\|refactor\|style\|test\|update)(\(scope\))?: .*` (the DevOps regex, full match). |
| R2 | The subject after the first `: ` has a non-whitespace character. |
| R3 | A scope is lowercase letters (`^[a-z]+$`) or a ticket key (`^[A-Z][A-Z]{1,32}-\d+$`). |
| R4 | The title is one line: line 2, if present, is empty. |
| R5 | No trailers (`Co-Authored-By`, `Signed-off-by`, `Closes`, ...), found with `git interpret-trailers --parse`. |
| R6 | The type is one of `build chore docs feat fix perf refactor style test update`. |

An unknown type fails R6 and R1 together. Normalisation comes first: CRLF becomes LF; the scissors
line `# ------------------------ >8 ------------------------` and everything after it is dropped;
lines starting with `#` are dropped; trailing blank lines are stripped. The title is line 1 of
what remains.
