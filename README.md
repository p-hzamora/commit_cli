# commit-cli

Validate, plan and create commits that follow the team's commit-title rules, so agents and
people stop relying on a skill's prose to remember them.

Status: skeleton. The interface layer and tooling are in place; the commit rules and the
planner are still to be designed.

## Develop

```bash
make init          # uv sync
make run ARGS="--help"
make check         # lint, format, mypy --strict, import contracts, tests with coverage
```

Check messages with `commit-cli check "feat: add x"` or, in CI, `commit-cli check-range origin/main..HEAD`.

Every command accepts `--json` and `--help`. Exit codes: 0 ok, 1 the operation failed,
2 invalid command line.
