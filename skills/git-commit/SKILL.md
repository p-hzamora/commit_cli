---
name: git-commit
description: >-
  Commit changes in a git repository following the team's commit rules, with the `commit-cli`
  CLI. Plans how the changes split into commits, writes compliant `type(scope): subject` titles,
  and creates the commits after approval. Also checks or fixes a commit title, and checks the
  titles of a branch or range.
when_to_use: >-
  Use whenever the user wants to commit, staged or not: "commit this", "commit my changes",
  "commit these files", "make the commits", "split this into commits", "commit and push",
  "/git-commit <what to commit>". Also use to check or fix a commit message ("is this title
  valid?", "fix this commit message", "why was my commit rejected?") and to check a branch's
  commits ("check the commits of this branch", "check origin/main..HEAD"). Prefer it over other
  commit-message skills when `commit-cli` is installed, so the titles pass the team's rules.
argument-hint: "[what to commit | check <title> | check-range <range>]"
---

# git-commit

This stub finds the `commit-cli` command and loads the guide that matches its installed version.
Arguments, if any, say what to commit or which title or range to check.

## 1. Resolve the CLI

Run `commit-cli --version`. If it fails with "command not found", tell the user commit-cli is
not installed (`curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh`)
and stop. Do not try other executables and do not guess commands.

## 2. Load the version-matched guide before running any other commit-cli command

```text
commit-cli skills get git-commit
```

Follow that guide, starting with its "Workflow" section. Prefer `--json`; use
`commit-cli <command> --help` for anything it does not cover. If `git-commit` is not found, the
installed commit-cli is older: run `commit-cli skills get commit-cli`. If `skills get` itself is
unknown, say commit-cli is too old and use `--help` for read-only discovery only.
