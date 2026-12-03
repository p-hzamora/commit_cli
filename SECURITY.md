# Security policy

## Supported versions

Only the latest release on `main` receives fixes while the project is in early development.

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting:
**Security tab -> Report a vulnerability**.

Include what you found, how to reproduce it, and the impact you see. You can expect an
acknowledgement within a few days. Please give us reasonable time to fix the problem
before disclosing it.

## Scope notes

commit-cli runs `git` (it creates commits and reads the index and history), reads plan
files and commit-message files, writes the agent skill file into
`$CLAUDE_CONFIG_DIR/skills` or `~/.claude/skills`, and is installed by `install.sh`.
Reports about command injection through plan files, paths or commit messages, writes
outside the skills folder (for example through symbolic links), or a tampered install
script are especially welcome.
