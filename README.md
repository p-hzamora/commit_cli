# commit-cli

Validate, plan and create commits that follow the team's commit-title rules, so agents and
people stop relying on a skill's prose to remember them.

## Install

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
commit-cli --version
```

The installer needs [uv](https://docs.astral.sh/uv/), which also provides Python 3.14. If uv is
not on your `PATH`, it downloads a private copy first (your `PATH` and shell profile are not
changed). It then installs the agent skill with `commit-cli skills install`. From a checkout,
`./install.sh` installs that checkout. Upgrade (`commit-cli update check` tells you when one is due), uninstall and the pre-commit hook:
[docs/install.md](docs/install.md).

## Usage

```bash
commit-cli check [TITLE] [--file PATH] [--json]       # validate one title
commit-cli check-range <REV-RANGE> [--json]           # validate every title in a range
commit-cli plan [--output PATH] [--json]              # plan commits from staged changes
commit-cli commit --plan PATH [--yes] [--dry-run] [--json]   # create the planned commits
commit-cli skills list|get|install|uninstall
commit-cli update check [--json]                      # is a newer commit-cli published?
commit-cli hook install|uninstall claude-code [--yes] [--settings PATH] [--json]   # guard agents from raw `git commit`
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

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please follow the [Code of Conduct](CODE_OF_CONDUCT.md),
and report security problems privately as described in [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
