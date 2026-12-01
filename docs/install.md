# Installing commit-cli

commit-cli comes in three parts, installed separately:

1. **The `commit-cli` command**, a Python 3.14+ package.
2. **The agent skill** (`skills/commit-cli/SKILL.md`), which tells coding agents how to use it.
3. **The pre-commit hook** (optional), to check titles in other repos.

## 1. The command

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
```

`install.sh` uses the first installer it finds:

| Installer | When | Where `commit-cli` goes |
|---|---|---|
| `uv tool install` | `uv` is on your `PATH` | uv's tool bin dir (usually `~/.local/bin`). uv downloads Python 3.14 if needed. |
| `pipx install` | no `uv`, but `pipx` and Python 3.14+ are | pipx's bin dir |
| a private venv | neither, but Python 3.14+ is | `~/.local/share/commit-cli/venv`, launcher symlinked into `~/.local/bin` |

Git is needed to install from the repository. Run from a checkout (`./install.sh`), it
installs that checkout.

| Variable | Default | Meaning |
|---|---|---|
| `COMMIT_CLI_SOURCE` | this checkout, else `https://github.com/p-hzamora/commit_cli` | git URL or local path |
| `COMMIT_CLI_REF` | `main` | branch, tag or commit, for a git source |
| `COMMIT_CLI_INSTALLER` | auto | force `uv`, `pipx` or `venv` |
| `COMMIT_CLI_HOME` | `~/.local/share/commit-cli` | venv installer only |
| `COMMIT_CLI_BIN_DIR` | `~/.local/bin` | venv installer only |

Check it:

```bash
commit-cli --version
commit-cli skills get commit-cli
```

### Upgrade

Run the installer again; it replaces the existing install.

### Uninstall

```bash
curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh -s -- --uninstall
```

### Manual install

```bash
uv tool install git+https://github.com/p-hzamora/commit_cli
pipx install --python python3.14 git+https://github.com/p-hzamora/commit_cli
```

## 2. The agent skill

The skill is a small stub. It finds the command and loads the guide that matches the
installed version (`commit-cli skills get commit-cli`). Copy it for Claude Code:

```bash
mkdir -p ~/.claude/skills/commit-cli
cp skills/commit-cli/SKILL.md ~/.claude/skills/commit-cli/SKILL.md
```

## 3. The pre-commit hook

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
