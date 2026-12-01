"""Does a plan cover exactly the staged files, each once?"""

from collections import Counter
from collections.abc import Sequence

from ..value_objects import PlanCoverage, StagedFile


class PlanCoveragePolicy:
    """Compares the paths of a plan's groups with the staged paths."""

    def evaluate(
        self, groups: Sequence[Sequence[str]], staged: Sequence[StagedFile]
    ) -> PlanCoverage:
        """Find missing, extra and duplicated paths.

        Args:
            groups: The paths of each planned commit.
            staged: What the index holds.

        Returns:
            The differences, each sorted; all empty when the plan matches the index.
        """
        counts: Counter[str] = Counter(path for group in groups for path in group)
        staged_paths: set[str] = {file.path for file in staged}
        return PlanCoverage(
            missing=tuple(sorted(staged_paths - counts.keys())),
            extra=tuple(sorted(counts.keys() - staged_paths)),
            duplicated=tuple(sorted(path for path, count in counts.items() if count > 1)),
        )
