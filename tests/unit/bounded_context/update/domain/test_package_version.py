"""PackageVersion: parsing and ordering."""

import pytest

from commit_cli.bounded_context.update.domain.value_objects import PackageVersion

pytestmark = pytest.mark.unit


def _v(text: str) -> PackageVersion:
    version = PackageVersion.parse(text)
    assert version is not None
    return version


@pytest.mark.parametrize("text", ["", "abc", "1..2", "1.2.x", "0.0.0+unknown", "1.0-beta", "1.0+"])
def test_parse_rejects_text_outside_the_subset(text: str) -> None:
    assert PackageVersion.parse(text) is None


@pytest.mark.parametrize("text", ["0.2", "v0.2.0", "0.2.0+local.1", " 0.2.0 "])
def test_release_is_zero_padded_and_local_ignored(text: str) -> None:
    assert _v(text) == _v("0.2.0")


@pytest.mark.parametrize(
    ("lower", "higher"),
    [
        ("0.1.9", "0.2.0"),
        ("0.2", "0.10"),
        ("1.0.dev1", "1.0a1"),
        ("1.0a1", "1.0b1"),
        ("1.0b2", "1.0rc1"),
        ("1.0rc1", "1.0"),
        ("1.0", "1.0.post1"),
        ("1.0.dev1", "1.0.dev2"),
        ("1.0a1.dev1", "1.0a1"),
        ("1.0.post1.dev1", "1.0.post1"),
    ],
)
def test_ordering(lower: str, higher: str) -> None:
    assert _v(lower) < _v(higher)
    assert _v(higher) > _v(lower)
    assert _v(lower) != _v(higher)
