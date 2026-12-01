#!/bin/sh
# Install the `commit-cli` command.
#
#   curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
#   ./install.sh                 # from a checkout: installs that checkout
#   ./install.sh --uninstall
#
# It uses the first installer it finds: uv, then pipx, then a private virtual environment
# built with Python 3.14+. Environment variables:
#   COMMIT_CLI_SOURCE    what to install: a git URL or a local path (default: this checkout
#                        when run from one, else the GitHub repository)
#   COMMIT_CLI_REF       git branch, tag or commit for a git source (default: main)
#   COMMIT_CLI_INSTALLER force one of: uv, pipx, venv
#   COMMIT_CLI_HOME      venv installer only: where the venv lives (default: ~/.local/share/commit-cli)
#   COMMIT_CLI_BIN_DIR   venv installer only: where the launcher goes (default: ~/.local/bin)
set -eu

REPO_URL="https://github.com/p-hzamora/commit_cli"
COMMIT_CLI_REF="${COMMIT_CLI_REF:-main}"
COMMIT_CLI_HOME="${COMMIT_CLI_HOME:-$HOME/.local/share/commit-cli}"
COMMIT_CLI_BIN_DIR="${COMMIT_CLI_BIN_DIR:-$HOME/.local/bin}"

say() { printf 'commit-cli-install: %s\n' "$*"; }
die() { printf 'commit-cli-install: error: %s\n' "$*" >&2; exit 1; }
has() { command -v "$1" >/dev/null 2>&1; }

# Default source: the checkout this script sits in, otherwise the repository at COMMIT_CLI_REF.
script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" 2>/dev/null && pwd) || script_dir=""
if [ -z "${COMMIT_CLI_SOURCE:-}" ]; then
    if [ -n "$script_dir" ] && grep -qs '^name = "commit-cli"' "$script_dir/pyproject.toml"; then
        COMMIT_CLI_SOURCE="$script_dir"
    else
        COMMIT_CLI_SOURCE="$REPO_URL"
    fi
fi

case "$COMMIT_CLI_SOURCE" in
    http://* | https://* | git@* | ssh://*) spec="git+${COMMIT_CLI_SOURCE}@${COMMIT_CLI_REF}" ;;
    *) [ -f "$COMMIT_CLI_SOURCE/pyproject.toml" ] || die "no pyproject.toml in $COMMIT_CLI_SOURCE"
       spec="$COMMIT_CLI_SOURCE" ;;
esac

find_python() {
    for candidate in python3.14 python3 python; do
        if has "$candidate" && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 14))' 2>/dev/null; then
            command -v "$candidate"
            return 0
        fi
    done
    return 1
}

pick_installer() {
    if [ -n "${COMMIT_CLI_INSTALLER:-}" ]; then
        echo "$COMMIT_CLI_INSTALLER"
    elif has uv; then
        echo uv
    elif has pipx && find_python >/dev/null; then
        echo pipx
    else
        echo venv
    fi
}

uninstall() {
    removed=0
    want="${COMMIT_CLI_INSTALLER:-}"
    if [ -z "$want" -o "$want" = uv ] && has uv && uv tool list 2>/dev/null | grep -q '^commit-cli '; then
        uv tool uninstall commit-cli && removed=1
    fi
    if [ -z "$want" -o "$want" = pipx ] && has pipx && pipx list --short 2>/dev/null | grep -q '^commit-cli '; then
        pipx uninstall commit-cli && removed=1
    fi
    if [ -z "$want" -o "$want" = venv ] && [ -d "$COMMIT_CLI_HOME/venv" ]; then
        rm -rf "$COMMIT_CLI_HOME/venv"
        [ -L "$COMMIT_CLI_BIN_DIR/commit-cli" ] && rm -f "$COMMIT_CLI_BIN_DIR/commit-cli"
        removed=1
    fi
    [ "$removed" = 1 ] && say "commit-cli removed" \
        || say "commit-cli is not installed"
}

install() {
    has git || case "$spec" in git+*) die "git is required to install from $COMMIT_CLI_SOURCE" ;; esac
    installer=$(pick_installer)
    say "installing $spec with $installer"
    case "$installer" in
        uv)
            # uv downloads Python 3.14 itself when the system has none.
            uv tool install --force --python '>=3.14' "$spec"
            ;;
        pipx)
            python=$(find_python) || die "pipx needs Python 3.14+; install it or use uv"
            pipx install --force --python "$python" "$spec"
            ;;
        venv)
            python=$(find_python) || die "Python 3.14+ not found. Install it, or install uv: https://docs.astral.sh/uv/"
            mkdir -p "$COMMIT_CLI_HOME" "$COMMIT_CLI_BIN_DIR"
            rm -rf "$COMMIT_CLI_HOME/venv"
            "$python" -m venv "$COMMIT_CLI_HOME/venv"
            "$COMMIT_CLI_HOME/venv/bin/python" -m pip install --quiet --upgrade pip
            "$COMMIT_CLI_HOME/venv/bin/python" -m pip install --quiet "$spec"
            ln -sf "$COMMIT_CLI_HOME/venv/bin/commit-cli" "$COMMIT_CLI_BIN_DIR/commit-cli"
            ;;
        *) die "unknown installer '$installer' (use uv, pipx or venv)" ;;
    esac

    if [ "$installer" = venv ]; then
        say "installed $("$COMMIT_CLI_BIN_DIR/commit-cli" --version)"
    fi
    if ! has commit-cli; then
        say "installed, but 'commit-cli' is not on your PATH. Add this to your shell profile:"
        say "  export PATH=\"\$HOME/.local/bin:\$PATH\"   (or the bin dir your installer printed)"
    fi
    say "next: commit-cli --version && commit-cli skills get commit-cli"
}

case "${1:-}" in
    --uninstall) uninstall ;;
    "") install ;;
    -h | --help) sed -n '2,16p' "$0" 2>/dev/null || say "see $REPO_URL" ;;
    *) die "unknown option '$1' (use --uninstall or --help)" ;;
esac
