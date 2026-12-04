# `commit-cli update`

Purpose: tell you (or an agent) whether a newer commit-cli is published. Read-only: it never
installs anything.

```bash
commit-cli update check [--json]
```

## `update check`

Compares the installed version with `project.version` in the `pyproject.toml` on the `main`
branch (fetched over https, 3 second timeout). It compares versions, not git checkouts.

| Verdict | Meaning |
|---|---|
| `up_to_date` | Installed equals published. |
| `behind` | A newer version is published; `next_steps` says how to upgrade. |
| `ahead` | Installed is newer than published (a development build). |
| `unknown` | The check could not be made; `reason` says why (offline, timeout, unreadable response, or a source tree without a version). |

It always exits 0, even when offline: a failed lookup is `unknown`, not an error, and no error
codes are added.

JSON result fields: `installed`, `published` (`null` when unknown), `verdict`, `reason`,
`next_steps` (non-empty only when `behind`), `source`.

```json
{"ok": true, "result": {"installed": "0.1.1", "published": "0.2.0", "verdict": "behind",
 "reason": "", "next_steps": ["curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh",
 "commit-cli skills install"], "source": "https://raw.githubusercontent.com/p-hzamora/commit_cli/main/pyproject.toml"}}
```

Agents report a `behind` verdict to the user and do not upgrade on their own.
