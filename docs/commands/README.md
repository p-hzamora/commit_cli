# commit-cli commands

One page per command. Every command accepts `--json` and `--help`.

- [check](check.md): `commit-cli check [TITLE] [--file PATH] [--json]` and
  `commit-cli check-range <REV-RANGE> [--json]`.
- [plan](plan.md): `commit-cli plan [--output PATH] [--json]`.
- [commit](commit.md): `commit-cli commit --plan PATH [--yes] [--dry-run] [--verify] [--json]`.
- [hook](hook.md): `commit-cli hook install|uninstall claude-code [--yes] [--settings PATH] [--json]`
  and the `commit-cli hook claude-code` guard Claude Code runs.
- [update](update.md): `commit-cli update check [--json]`, whether a newer commit-cli is published.
- [errors](errors.md): every error code and exit code.

`commit-cli skills list|get` prints the agent guide; `commit-cli skills install|uninstall [--dir PATH]`
writes or removes the agent skill stub. See [../install.md](../install.md).
