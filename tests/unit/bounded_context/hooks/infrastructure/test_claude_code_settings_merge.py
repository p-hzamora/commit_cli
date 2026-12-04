"""Pure settings merge: install, update, duplicates, preservation, uninstall."""

import copy

import pytest

from commit_cli.bounded_context.hooks.infrastructure.outbound.agent_settings import (
    has_own_handler,
    is_own_command,
    merge_install,
    merge_uninstall,
)

pytestmark = pytest.mark.unit

CMD = "/bin/commit-cli hook claude-code"
OWN = {"type": "command", "command": CMD}
FOREIGN = {"type": "command", "command": "other.sh"}


@pytest.mark.parametrize(
    ("command", "own"),
    [
        ("commit-cli hook claude-code", True),
        ("/a/b/commit-cli hook claude-code", True),
        ("'/a b/commit-cli' hook claude-code", True),
        ("/py -m commit_cli hook claude-code", True),
        ("other hook claude-code", False),
        ("commit-cli hook install", False),
        ("hook claude-code", False),
        ("'unbalanced", False),
        (None, False),
        (3, False),
    ],
)
def test_is_own_command(command: object, own: bool) -> None:
    assert is_own_command(command) is own


def test_install_into_empty_settings() -> None:
    assert merge_install({}, CMD) == {
        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [OWN]}]}
    }


def test_install_is_idempotent_and_does_not_mutate_input() -> None:
    once = merge_install({}, CMD)
    snapshot = copy.deepcopy(once)

    assert merge_install(once, CMD) == once
    assert once == snapshot


def test_install_preserves_foreign_content_and_key_order() -> None:
    settings = {
        "theme": "dark",
        "hooks": {
            "Stop": [{"hooks": [FOREIGN]}],
            "PreToolUse": [{"matcher": "Edit", "hooks": [FOREIGN]}],
        },
        "env": {"A": "1"},
    }

    merged = merge_install(settings, CMD)

    assert list(merged) == ["theme", "hooks", "env"]
    assert list(merged["hooks"]) == ["Stop", "PreToolUse"]
    assert merged["hooks"]["Stop"] == settings["hooks"]["Stop"]
    assert merged["hooks"]["PreToolUse"][0] == settings["hooks"]["PreToolUse"][0]
    assert merged["hooks"]["PreToolUse"][1] == {"matcher": "Bash", "hooks": [OWN]}


def test_install_joins_an_existing_bash_group() -> None:
    settings = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [FOREIGN]}]}}

    merged = merge_install(settings, CMD)

    assert merged["hooks"]["PreToolUse"] == [{"matcher": "Bash", "hooks": [FOREIGN, OWN]}]


def test_install_updates_the_command_in_place_keeping_other_keys() -> None:
    old = {"type": "command", "command": "commit-cli hook claude-code", "timeout": 5}
    settings = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [FOREIGN, old]}]}}

    merged = merge_install(settings, CMD)

    assert merged["hooks"]["PreToolUse"][0]["hooks"] == [FOREIGN, {**old, "command": CMD}]


def test_install_collapses_duplicates_and_prunes_emptied_groups() -> None:
    settings = {
        "hooks": {
            "PreToolUse": [
                {"matcher": "Bash", "hooks": [OWN, FOREIGN, OWN]},
                {"matcher": "Bash", "hooks": [OWN]},
            ]
        }
    }

    merged = merge_install(settings, CMD)

    assert merged["hooks"]["PreToolUse"] == [{"matcher": "Bash", "hooks": [OWN, FOREIGN]}]


def test_install_replaces_non_object_hooks_shape() -> None:
    merged = merge_install({"hooks": []}, CMD)

    assert merged["hooks"]["PreToolUse"][0]["hooks"] == [OWN]


def test_uninstall_removes_only_own_handlers() -> None:
    settings = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [FOREIGN, OWN]}], "Stop": []}}

    merged = merge_uninstall(settings)

    assert merged == {
        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [FOREIGN]}], "Stop": []}
    }
    assert has_own_handler(settings) is True
    assert has_own_handler(merged) is False


def test_uninstall_prunes_containers_it_emptied() -> None:
    assert merge_uninstall({"theme": "x", **merge_install({}, CMD)}) == {"theme": "x"}


def test_uninstall_keeps_other_events() -> None:
    settings = merge_install({"hooks": {"Stop": [{"hooks": [FOREIGN]}]}}, CMD)

    assert merge_uninstall(settings) == {"hooks": {"Stop": [{"hooks": [FOREIGN]}]}}


def test_uninstall_without_own_handler_changes_nothing() -> None:
    settings = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [FOREIGN]}], "X": []}}

    assert merge_uninstall(settings) == settings
    assert merge_uninstall({}) == {}
    assert merge_uninstall({"hooks": {"PreToolUse": "weird"}}) == {"hooks": {"PreToolUse": "weird"}}
