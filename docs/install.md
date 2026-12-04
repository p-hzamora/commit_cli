# Installing commit-cli

commit-cli comes in four parts. `install.sh` installs the first two:

1. **The `commit-cli` command**, a Python 3.14+ package.
2. **The agent skill** (`skills/git-commit/SKILL.md`, invoked as `/git-commit`), which tells coding agents how to use it.
3. **The agent guard** (optional), which blocks raw `git commit` from Claude Code.
4. **The pre-commit hook** (optional), to check titles in other repos.

## 1. The command and the agent skill

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
```

**uv is needed.** `install.sh` installs commit-cli with [uv](https://docs.astral.sh/uv/)
(`uv tool install`), and uv downloads Python 3.14 if the system has none. You do not have to set
uv up yourself:

| Situation | What `install.sh` does |
|---|---|
| `uv` is on your `PATH` | uses it |
| no `uv` | says so, then downloads a private copy into `~/.local/share/commit-cli/uv` with uv's official installer (`UV_UNMANAGED_INSTALL`); your `PATH` and shell profile are not changed |

`commit-cli` goes to uv's tool bin dir (usually `~/.local/bin`). Then the script runs
`commit-cli skills install`, which writes the agent skill (part 2). Git is needed to install from
the repository; `curl` or `wget` to download uv. Run from a checkout (`./install.sh`), it
installs that checkout.

| Variable | Default | Meaning |
|---|---|---|
| `COMMIT_CLI_SOURCE` | this checkout, else `https://github.com/p-hzamora/commit_cli` | git URL or local path |
| `COMMIT_CLI_REF` | `main` | branch, tag or commit, for a git source |
| `COMMIT_CLI_HOME` | `~/.local/share/commit-cli` | where the private uv goes |

Check it:

```bash
commit-cli --version
commit-cli skills get git-commit
```

### Upgrade

Run `commit-cli update check` to see whether a newer version is published. To upgrade, run the
installer again; it replaces the command and refreshes the skill.

### Uninstall

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh -s -- --uninstall
```

It removes the skill (`commit-cli skills uninstall`), the command, and the private uv if the
installer downloaded one. Pythons uv downloaded stay in uv's cache (`uv python dir`).

## 2. The agent skill

The skill is a small stub (`skills/git-commit/SKILL.md`, shipped inside the package). It finds
the command and loads the guide that matches the installed version
(`commit-cli skills get git-commit`). `install.sh` installs it; to manage it yourself:

```bash
commit-cli skills install                        # ~/.claude/skills (or $CLAUDE_CONFIG_DIR/skills)
commit-cli skills install --dir .claude/skills   # this project only, or another agent's folder
commit-cli skills uninstall [--dir PATH]
```

Both are safe to re-run and report `created`, `updated`, `unchanged`, `removed` or `absent`.
Re-run `skills install` after upgrading so the stub matches the command. They refuse a skill
folder that is a symbolic link (for example one made by `npx skills add`); remove the link first.

## 3. The agent guard (optional)

An agent that commits with plain `git commit` skips the commit rules. The guard is a Claude Code
`PreToolUse` hook that denies every raw `git commit` (`--amend` included) and points the agent
to the `git-commit` skill. It never touches commits made by hand in a terminal.

```bash
commit-cli hook install claude-code              # preview: shows what would change
commit-cli hook install claude-code --yes        # write ~/.claude/settings.json (or $CLAUDE_CONFIG_DIR)
commit-cli hook install claude-code --settings .claude/settings.json --yes   # this project only
commit-cli hook uninstall claude-code --yes      # remove only commit-cli's handler
```

The install is idempotent, keeps every other setting and hook, and writes a
`settings.json.bak-<timestamp>` copy only when the file changes. See [hook](commands/hook.md).

## 4. The pre-commit hook

Add to the consumer repo's `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/p-hzamora/commit_cli
    rev: v0.1.1
    hooks:
      - id: commit-cli
```

Then install the commit-msg hook (the default install only sets up `pre-commit`):

```bash
pre-commit install --hook-type commit-msg
```

The hook runs `commit-cli check --file <message-file>` on every commit.
