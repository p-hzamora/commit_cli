"""UpdateAssessmentPolicy: the verdict table."""

import pytest

from commit_cli.bounded_context.update.domain.policies import UpdateAssessmentPolicy
from commit_cli.bounded_context.update.domain.value_objects import UpdateVerdict

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("installed", "published", "verdict"),
    [
        ("0.1.1", "0.2.0", UpdateVerdict.BEHIND),
        ("0.2.0", "0.2", UpdateVerdict.UP_TO_DATE),
        ("0.3.0", "0.2.0", UpdateVerdict.AHEAD),
        ("1.0rc1", "1.0", UpdateVerdict.BEHIND),
        ("0.2.0+local", "0.2.0", UpdateVerdict.UP_TO_DATE),
    ],
)
def test_assess_compares_versions(installed: str, published: str, verdict: UpdateVerdict) -> None:
    assessment = UpdateAssessmentPolicy().assess(installed, published)

    assert assessment.verdict is verdict
    assert assessment.reason == ""


def test_unparseable_installed_is_unknown_and_named() -> None:
    assessment = UpdateAssessmentPolicy().assess("0.0.0+unknown", "0.2.0")

    assert assessment.verdict is UpdateVerdict.UNKNOWN
    assert "0.0.0+unknown" in assessment.reason


def test_unparseable_published_is_unknown_and_named() -> None:
    assessment = UpdateAssessmentPolicy().assess("0.2.0", "weird")

    assert assessment.verdict is UpdateVerdict.UNKNOWN
    assert "weird" in assessment.reason
