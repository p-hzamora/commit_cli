#!/bin/sh
# Install the `commit-cli` command and its agent skill.
#
#   curl -LsSf https://raw.githubusercontent.com/p-hzamora/commit_cli/main/install.sh | sh
#   ./install.sh                 # from a checkout: installs that checkout
#   ./install.sh --uninstall
#
# commit-cli is installed with uv (https://docs.astral.sh/uv/), which also downloads Python 3.14
# when the system has none. If uv is not on your PATH, this script first downloads a private copy
# into $COMMIT_CLI_HOME/uv; your PATH and shell profile are not changed. Then it runs
# `commit-cli skills install`, which writes the agent skill to ~/.claude/skills/git-commit.
# Environment variables:
#   COMMIT_CLI_SOURCE    what to install: a git URL or a local path (default: this checkout
#                        when run from one, else the GitHub repository)
#   COMMIT_CLI_REF       git branch, tag or commit for a git source (default: main)
#   COMMIT_CLI_HOME      where the private uv goes (default: ~/.local/share/commit-cli)
set -eu

REPO_URL="https://github.com/p-hzamora/commit_cli"
UV_INSTALLER_URL="https://astral.sh/uv/install.sh"
COMMIT_CLI_REF="${COMMIT_CLI_REF:-main}"
COMMIT_CLI_HOME="${COMMIT_CLI_HOME:-$HOME/.local/share/commit-cli}"
PRIVATE_UV_DIR="$COMMIT_CLI_HOME/uv"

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

# The uv to use: the one on PATH, else the private copy, else nothing.
find_uv() {
    if has uv; then
        command -v uv
    elif [ -x "$PRIVATE_UV_DIR/uv" ]; then
        echo "$PRIVATE_UV_DIR/uv"
    else
        return 1
    fi
}

bootstrap_uv() {
    say "uv is not on your PATH; downloading a private copy into $PRIVATE_UV_DIR"
    say "(from $UV_INSTALLER_URL; your PATH and shell profile are not changed)"
    if has curl; then
        curl -LsSf "$UV_INSTALLER_URL" | env UV_UNMANAGED_INSTALL="$PRIVATE_UV_DIR" sh
    elif has wget; then
        wget -qO- "$UV_INSTALLER_URL" | env UV_UNMANAGED_INSTALL="$PRIVATE_UV_DIR" sh
    else
        die "curl or wget is needed to download uv; or install uv yourself: https://docs.astral.sh/uv/"
    fi
    [ -x "$PRIVATE_UV_DIR/uv" ] || die "uv was not installed into $PRIVATE_UV_DIR"
}

uninstall() {
    uv=$(find_uv) || { say "commit-cli is not installed (no uv found)"; return 0; }
    bin_dir=$("$uv" tool dir --bin)
    if [ -x "$bin_dir/commit-cli" ]; then
        "$bin_dir/commit-cli" skills uninstall
    fi
    if "$uv" tool list 2>/dev/null | grep -q '^commit-cli '; then
        "$uv" tool uninstall commit-cli
        say "commit-cli removed"
    else
        say "commit-cli is not installed"
    fi
    if [ -d "$PRIVATE_UV_DIR" ]; then
        rm -rf "$PRIVATE_UV_DIR"
        say "private uv removed from $PRIVATE_UV_DIR"
        rmdir "$(dirname "$PRIVATE_UV_DIR")" 2>/dev/null || true
    fi
}

install() {
    has git || case "$spec" in git+*) die "git is required to install from $COMMIT_CLI_SOURCE" ;; esac
    say "commit-cli is installed with uv, which also provides Python 3.14 if needed"
    uv=$(find_uv) || { bootstrap_uv; uv="$PRIVATE_UV_DIR/uv"; }
    say "installing $spec with $uv"
    "$uv" tool install --force --python 3.14 "$spec"

    bin_dir=$("$uv" tool dir --bin)
    say "installed $("$bin_dir/commit-cli" --version)"
    "$bin_dir/commit-cli" skills install
    if ! has commit-cli; then
        say "'commit-cli' is not on your PATH. Add this to your shell profile:"
        say "  export PATH=\"$bin_dir:\$PATH\""
    fi
    say "next: ask your agent to commit, or type /git-commit"
}

case "${1:-}" in
    --uninstall) uninstall ;;
    "") install ;;
    -h | --help) sed -n '2,17p' "$0" 2>/dev/null || say "see $REPO_URL" ;;
    *) die "unknown option '$1' (use --uninstall or --help)" ;;
esac
