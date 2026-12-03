---
name: commit-cli
description: Validate commit titles against the team's commit rules and create commits from staged changes with the `commit-cli` CLI.
when_to_use: Use when the user asks to commit staged changes (plan the commits, then create them), check or fix a commit title, or check the commit titles of a branch or range.
argument-hint: "[plan | commit --plan PATH | check | check-range | skills get commit-cli]"
---

# commit-cli

This stub finds the CLI and loads the guide that matches the installed version.

## 1. Resolve the CLI

Run `commit-cli --version`. If it fails with "command not found", tell the user commit-cli is
not installed (`curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh`)
and stop. Do not try other executables and do not guess commands.

## 2. Load the version-matched guide before running any other commit-cli command

```text
commit-cli skills get commit-cli
```

Follow that guide. Prefer `--json`; use `commit-cli <command> --help` for anything it does not
cover. If `skills get` is unknown, the installed commit-cli is too old: say so and use `--help`
for read-only discovery only.
