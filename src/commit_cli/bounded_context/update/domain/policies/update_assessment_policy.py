"""Compare the installed version with the published one."""

from commit_cli.bounded_context.update.domain.value_objects import (
    PackageVersion,
    UpdateAssessment,
    UpdateVerdict,
)


class UpdateAssessmentPolicy:
    """Pure rule: behind, up to date, ahead, or unknown when a side is not a version."""

    def assess(self, installed: str, published: str) -> UpdateAssessment:
        """Compare two version texts.

        Args:
            installed: Version of the running commit-cli.
            published: Version published upstream.

        Returns:
            The verdict; `unknown` with a reason naming the unparseable value.
        """
        installed_version: PackageVersion | None = PackageVersion.parse(installed)
        if installed_version is None:
            return UpdateAssessment(
                verdict=UpdateVerdict.UNKNOWN,
                reason=f"installed version {installed!r} is not a recognised version",
            )
        published_version: PackageVersion | None = PackageVersion.parse(published)
        if published_version is None:
            return UpdateAssessment(
                verdict=UpdateVerdict.UNKNOWN,
                reason=f"published version {published!r} is not a recognised version",
            )
        if installed_version < published_version:
            return UpdateAssessment(verdict=UpdateVerdict.BEHIND)
        if installed_version > published_version:
            return UpdateAssessment(verdict=UpdateVerdict.AHEAD)
        return UpdateAssessment(verdict=UpdateVerdict.UP_TO_DATE)
