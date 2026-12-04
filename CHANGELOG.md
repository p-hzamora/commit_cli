# Changelog

All notable changes to commit-cli are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/) (before 1.0, a minor bump may include breaking
changes).

Add every user-visible change under `Unreleased` as you make it. To release: rename
`Unreleased` to the new version and date, bump `version` in `pyproject.toml`, run `uv lock`,
commit, and tag `vX.Y.Z`.

## [0.2.0] - 2026-12-04

### Added

- `update check [--json]` compares the installed version with `project.version` in main's
  `pyproject.toml` and reports `up_to_date`, `behind`, `ahead` or `unknown` (with a `reason` when
  the lookup fails; 3 second timeout). When `behind`, `next_steps` lists the installer and
  `skills install`. It never fails: always exit 0, no new error codes.
- `commit --plan` accepts an optional `body` per commit (`plan` writes `"body": null`); the full
  message is checked and committed, and `commit` output lists it as `message`. Old plan files
  still load.
- Rule R7: no line after the title may start with a trailer key (`Co-Authored-By:`, `Signed-off-by:`,
  `Closes:`, ...). `check`, `check --file` and `check-range` apply it.
- `commit --verify` re-checks each stored message and stops with
  `COMMITS_261_STORED_MESSAGE_CHANGED` if a hook changed it.
- `skills install [--dir PATH]` writes the agent skill stub (default
  `$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills`) and `skills uninstall` removes it, so the
  skill installs without a checkout, Node.js or uv. The stub now ships in the wheel.

- `hook install|uninstall claude-code [--yes] [--settings PATH]` registers or removes a Claude Code
  `PreToolUse` guard (preview by default; `--yes` writes, with a `.bak-<timestamp>` backup when
  the file changes). `hook claude-code` is the guard itself: it denies every raw `git commit`
  (`--amend` included) with a pointer to the `git-commit` skill, prints nothing otherwise, and
  always exits 0. New error codes `HOOKS_201_SETTINGS_INVALID` and `HOOKS_202_SETTINGS_WRITE_FAILED`.

- Community files: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `LICENSE`, and issue
  and pull request templates.

### Changed

- `install.sh` installs with uv only. When uv is not on `PATH` it says so and downloads a private
  copy into `~/.local/share/commit-cli/uv` (no `PATH` or profile change); `--uninstall` removes it.
  It also runs `skills install`, and `--uninstall` runs `skills uninstall`. The pipx and venv
  installers and `COMMIT_CLI_INSTALLER` / `COMMIT_CLI_BIN_DIR` are gone.
- The skill stub tells agents to install with `install.sh` instead of `uv tool install`.
- The agent skill is now `git-commit` (`/git-commit`); the `commit-cli` command keeps its name.
  `skills get git-commit` serves the guide. `skills install` and `skills uninstall` remove the
  old `commit-cli` stub (reported as `removed`) when its front matter says it is ours.
- The skill triggers on plain requests such as "commit my changes" or "commit and push", and its
  guide gains a "Workflow" section: when nothing is staged the agent proposes what to stage and
  waits for approval, and it pushes only when asked.

## [0.1.1] - 2026-12-01

### Fixed

- The test suite now passes on GitHub Actions: help output was colored because Typer forces a
  terminal when `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` is set. No CLI behaviour change.

## [0.1.0] - 2026-12-01

### Added

- CLI skeleton: Typer app, `--json` envelope, exit codes, `skills list|get` and the agent
  skill stub.
- Validation: `check` and `check-range` enforce the DevOps commit-title regex.
- Planner: `plan` groups staged changes into commit proposals.
- Commit: `commit --plan PATH [--yes] [--dry-run]` creates one commit per plan group through a
  temporary index (hooks run, partial staging and unstaged files are preserved).
- Distribution: `install.sh` (uv, pipx or venv; `--uninstall`), a `pre-commit` hook
  (`.pre-commit-hooks.yaml`) and install docs.
- CI: GitHub Actions workflow running `make check` and `check-range`, with actions pinned to
  SHAs.

[Unreleased]: https://github.com/p-hzamora/commit_cli/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/p-hzamora/commit_cli/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/p-hzamora/commit_cli/releases/tag/v0.1.0
