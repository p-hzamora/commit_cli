"""commit-cli: validate, plan and create commits that follow the team's commit-title rules."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__: str = version("commit-cli")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "0.0.0+unknown"
