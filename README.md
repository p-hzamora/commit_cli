# commit-cli

Validate, plan and create commits that follow the team's commit-title rules, so agents and
people stop relying on a skill's prose to remember them.

## Install

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
commit-cli --version
```

Uses `uv`, else `pipx`, else a private venv (Python 3.14+). From a checkout, `./install.sh`
installs that checkout. Upgrade, uninstall, the agent skill and the pre-commit hook:
[docs/install.md](docs/install.md).

## Usage

```bash
commit-cli check [TITLE] [--file PATH] [--json]       # validate one title
commit-cli check-range <REV-RANGE> [--json]           # validate every title in a range
commit-cli plan [--output PATH] [--json]              # plan commits from staged changes
commit-cli commit --plan PATH [--yes] [--dry-run] [--json]   # create the planned commits
commit-cli skills list|get
```

Per-command pages: [docs/commands](docs/commands/README.md).

## Develop

```bash
make init          # uv sync
make run ARGS="--help"
make check         # lint, format, mypy --strict, import contracts, tests with coverage
```

Check messages with `commit-cli check "feat: add x"` or, in CI, `commit-cli check-range origin/main..HEAD`.

Every command accepts `--json` and `--help`. Exit codes: 0 ok, 1 the operation failed,
2 invalid command line.
