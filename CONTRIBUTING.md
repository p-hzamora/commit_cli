# Contributing to commit-cli

Thanks for helping. This guide gets you from a fresh clone to a pull request.

## Before you start

- Read `README.md` for what commit-cli does, `docs/commands/` for every command, and
  `docs/commands/errors.md` for the error codes.
- For anything bigger than a small fix, open an issue first so we can agree on the
  approach before you spend time on it.
- Be kind. This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Set up

Requirements: Python 3.14+, [uv](https://docs.astral.sh/uv/), and git.

```bash
git clone https://github.com/p-hzamora/commit_cli.git
cd commit_cli
make init        # uv sync: venv + dev dependencies
make check       # everything CI runs
```

`make` alone lists every target. Useful ones:

| Target | What it does |
|--------|--------------|
| `make check` | lint, format check, mypy --strict, import-linter, tests with the coverage gate |
| `make test` | tests only |
| `make format-fix` | apply ruff format and safe fixes |
| `make run ARGS="check 'feat(cli): add x' --json"` | run the CLI from the source tree |
| `make install` | put an editable `commit-cli` on your PATH |

## Architecture rules

commit-cli uses DDD, CQRS and hexagonal architecture. The layer rules are enforced by
import-linter (`make imports`), so a violation fails CI.

- Bounded contexts (`commits`, `skills`) never import each other; they share only
  `shared_kernel/`.
- Dependencies point inward: infrastructure -> application -> domain.
- Application code does no I/O. Ports live in `application/ports/`, adapters in
  `infrastructure/`. Only the git adapter package runs `subprocess`.
- Interface layers stay thin and swappable: `interfaces/cli` only parses argv, calls a
  handler from `bootstrap.py`, and renders the response. Anything a second interface
  (HTTP, gRPC) would also need belongs in the application layer, never in a command.
- The JSON envelope, error codes and exit codes are a public contract. Change them
  additively; document every new code in `docs/commands/errors.md`.

## Code style

- Python 3.14, full type hints, `mypy --strict` clean.
- `ruff` for lint and format, line length 100. Run `make format-fix` before committing.
- Imports go through package barrels (`from commit_cli.exceptions import ...`).
- Tests mirror the source tree under `tests/unit` and `tests/integration`. New behavior
  needs a test; a bug fix needs a test that fails without the fix.
- When a command, flag or error changes, update `skill_guides/git-commit.md` too: it is
  the guide agents load at run time.

## Commits and pull requests

This repo follows its own rules, and CI checks every commit title of a pull request
with `commit-cli check-range`.

- Titles are `type(scope): subject` with types `build`, `chore`, `docs`, `feat`, `fix`,
  `perf`, `refactor`, `style`, `test`, `update`. The scope is lowercase letters or a
  ticket key. Example: `fix(commits): keep partially staged files out of the plan`.
- No trailers anywhere in the message: no `Co-Authored-By`, `Signed-off-by`, `Closes`
  and so on (rules R5 and R7). Link issues in the pull request description instead.
- Check a title before you commit: `commit-cli check "<title>"`, or plan and create the
  commits with `commit-cli plan` and `commit-cli commit --plan`.
- Keep a commit to one concern. Tests go in their own commit or next to the code they cover.
- Branch from `main`, keep your branch rebased on it, and open the PR against `main`.
- Fill in the pull request template. CI (`make check` and the title check) must pass.
- Keep PRs small and focused; unrelated cleanups belong in their own PR.
- Add a line to the `Unreleased` section of `CHANGELOG.md` for any user-visible change.

## Reporting bugs and ideas

Use the issue templates. For a bug, include `commit-cli --version`, the command you ran
with `--json`, its output, what you expected, and what happened. Remove secrets and
private repository content first.

Security problems: do not open a public issue. See [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
