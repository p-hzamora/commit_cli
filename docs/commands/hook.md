# `commit-cli hook`

Purpose: stop coding agents from running a raw `git commit` and send them to `commit-cli plan`
and `commit-cli commit --plan` instead. Only agents are affected; commits you make in a terminal
are not. Claude Code is the supported agent.

```bash
commit-cli hook install claude-code [--yes] [--settings PATH] [--json]
commit-cli hook uninstall claude-code [--yes] [--settings PATH] [--json]
commit-cli hook claude-code            # what Claude Code runs; reads stdin
```

## `hook install claude-code`

Registers a `PreToolUse` hook on the `Bash` tool in Claude Code's settings.

| Option | Default | Effect |
|---|---|---|
| `--yes` | off | Write the change. Without it the command only previews and exits 0. |
| `--settings PATH` | `$CLAUDE_CONFIG_DIR/settings.json`, else `~/.claude/settings.json` | Settings file to change. |
| `--json` | off | JSON envelope. |

The registered command is `<commit-cli on PATH> hook claude-code`, shell-quoted; when
`commit-cli` is not on `PATH` it is `<python> -m commit_cli hook claude-code`.

Behavior:

- Idempotent: running it again reports `unchanged` and writes nothing.
- Keeps every other setting and hook, and the key order. Duplicate commit-cli handlers collapse
  into one; an older commit-cli command is updated in place (`updated`).
- Follows a symbolic link and replaces the real file atomically.
- Writes `<file>.bak-<timestamp>` next to the file, only when the content changes and the file
  existed.
- Refuses a file that is not a JSON object (`HOOKS_201_SETTINGS_INVALID`) and never overwrites it.

Result (`--json`):

```json
{"ok": true, "result": {"agent": "claude-code", "action": "install", "status": "created",
 "settings_path": "/home/me/.claude/settings.json",
 "command": "/home/me/.local/bin/commit-cli hook claude-code",
 "preview": true, "backup_path": null}}
```

`status` is `created`, `updated` or `unchanged`. `preview` is `true` when `--yes` was absent and
nothing was written.

## `hook uninstall claude-code`

Same options and result, with `action: "uninstall"` and `status` `removed` or `absent`. It
removes only commit-cli's own handlers and prunes only the containers that removal emptied.

## `hook claude-code`

The guard. It reads Claude Code's `PreToolUse` JSON on stdin and:

- denies any command that runs `git commit` (`--amend` included, no bypass flag). A `VAR=value`
  prefix inside the command, such as `COMMIT_CLI_HOOK=1 git commit`, is looked through and still
  denied. The reply on stdout is:

  ```json
  {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
   "permissionDecisionReason": "Raw `git commit` is blocked: ..."}}
  ```

- prints nothing and exits 0 for everything else: other commands, other tools or events, and
  malformed input. Text that only mentions the command (`echo "git commit"`,
  `grep 'git commit' f`, `git log --grep="git commit"`), `git commit-tree`,
  `commit-cli commit ...` and unparseable input are allowed.
- returns at once when `COMMIT_CLI_HOOK=1` is set in the hook process's own environment.
- never fails: any exception is appended to `$XDG_STATE_HOME/commit-cli/hook-errors.log`
  (default `~/.local/state/commit-cli/hook-errors.log`) and the command is allowed.

Known gaps (the guard is advisory, not a security boundary): command substitution (`$(...)`),
aliases, scripts, `xargs` and more than one level of `sh -c` nesting are not inspected.
