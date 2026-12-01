# Changelog

All notable changes to commit-cli are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/) (before 1.0, a minor bump may include breaking
changes).

Add every user-visible change under `Unreleased` as you make it. To release: rename
`Unreleased` to the new version and date, bump `version` in `pyproject.toml`, run `uv lock`,
commit, and tag `vX.Y.Z`.

## [Unreleased]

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
