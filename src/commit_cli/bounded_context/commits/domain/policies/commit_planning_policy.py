"""Groups staged files into commits and proposes their type, scope and order."""

from collections import Counter
from collections.abc import Sequence
from pathlib import PurePosixPath

from commit_cli.bounded_context.commits.domain.policies.file_classification_policy import (
    FileClassificationPolicy,
)
from commit_cli.bounded_context.commits.domain.policies.scope_policy import ScopePolicy
from commit_cli.bounded_context.commits.domain.value_objects import (
    CommitPlan,
    CommitType,
    FileKind,
    FileStatus,
    ProposedCommit,
    Scope,
    StagedFile,
)

NO_SCOPE_REASON: str = "scope: no valid scope derived, choose one"
NO_TYPE_REASON: str = "type: modified files, choose feat/fix/refactor/perf/style"
DEPENDENCIES_SCOPE: str = "dependencies"
_INIT: str = "__init__.py"


def _token(path: str) -> str:
    stem: str = PurePosixPath(path).stem
    return stem.lstrip("_").split("_")[0].lower() or stem.lower()


class CommitPlanningPolicy:
    """Deterministic plan: code clusters first, then tests, config and docs."""

    def __init__(
        self,
        *,
        classification: FileClassificationPolicy | None = None,
        scopes: ScopePolicy | None = None,
    ) -> None:
        self._classification: FileClassificationPolicy = (
            classification or FileClassificationPolicy()
        )
        self._scopes: ScopePolicy = scopes or ScopePolicy()

    def plan(self, files: Sequence[StagedFile]) -> CommitPlan:
        """Propose the commits for `files`."""
        by_kind: dict[FileKind, list[StagedFile]] = {kind: [] for kind in FileKind}
        for file in sorted(files, key=lambda item: item.path):
            by_kind[self._classification.classify(file.path)].append(file)
        code: list[ProposedCommit] = [
            self._code_commit(group) for group in self._code_groups(by_kind[FileKind.CODE])
        ]
        code.sort(
            key=lambda commit: (
                commit.scope is None,
                commit.scope.value if commit.scope else "",
                commit.files[0].path,
            )
        )
        commits: list[ProposedCommit] = code
        if by_kind[FileKind.TEST]:
            commits.append(
                self._simple_commit(by_kind[FileKind.TEST], FileKind.TEST, CommitType.TEST)
            )
        if by_kind[FileKind.CONFIG]:
            commits.append(self._config_commit(by_kind[FileKind.CONFIG]))
        if by_kind[FileKind.DOCS]:
            commits.append(
                self._simple_commit(by_kind[FileKind.DOCS], FileKind.DOCS, CommitType.DOCS)
            )
        return CommitPlan(commits=tuple(commits))

    def _code_groups(self, files: list[StagedFile]) -> list[list[StagedFile]]:
        clusters: dict[str, list[StagedFile]] = {}
        inits: list[StagedFile] = []
        for file in files:
            if PurePosixPath(file.path).name == _INIT:
                inits.append(file)
            else:
                clusters.setdefault(_token(file.path), []).append(file)
        sizes: dict[str, int] = {token: len(members) for token, members in clusters.items()}
        orphans: list[list[StagedFile]] = []
        for init in inits:
            folder: PurePosixPath = PurePosixPath(init.path).parent
            joinable: list[str] = [
                token
                for token, members in clusters.items()
                if any(PurePosixPath(member.path).parent == folder for member in members)
            ]
            if joinable:
                clusters[min(joinable, key=lambda token: (-sizes[token], token))].append(init)
            else:
                orphans.append([init])
        return [*clusters.values(), *orphans]

    def _group_scope(self, files: list[StagedFile], kind: FileKind) -> Scope | None:
        counts: Counter[str] = Counter()
        for file in files:
            scope: Scope | None = self._scopes.derive(file.path, kind)
            if scope is not None:
                counts[scope.value] += 1
        if not counts:
            return None
        best: str = min(counts, key=lambda value: (-counts[value], value))
        return Scope(value=best)

    def _code_commit(self, files: list[StagedFile]) -> ProposedCommit:
        ordered: list[StagedFile] = sorted(files, key=lambda item: item.path)
        scope: Scope | None = self._group_scope(ordered, FileKind.CODE)
        reasons: list[str] = []
        commit_type: CommitType | None = None
        if all(file.status is FileStatus.ADDED for file in ordered):
            commit_type = CommitType.FEAT
        else:
            reasons.append(NO_TYPE_REASON)
        if scope is None:
            reasons.append(NO_SCOPE_REASON)
        return ProposedCommit(
            type=commit_type, scope=scope, files=tuple(ordered), needs_review=tuple(reasons)
        )

    def _simple_commit(
        self, files: list[StagedFile], kind: FileKind, commit_type: CommitType
    ) -> ProposedCommit:
        scope: Scope | None = self._group_scope(files, kind)
        reasons: tuple[str, ...] = (NO_SCOPE_REASON,) if scope is None else ()
        return ProposedCommit(
            type=commit_type, scope=scope, files=tuple(files), needs_review=reasons
        )

    def _config_commit(self, files: list[StagedFile]) -> ProposedCommit:
        if all(self._classification.is_lockfile_or_requirements(file.path) for file in files):
            return ProposedCommit(
                type=CommitType.UPDATE,
                scope=Scope(value=DEPENDENCIES_SCOPE),
                files=tuple(files),
                needs_review=(),
            )
        return self._simple_commit(files, FileKind.CONFIG, CommitType.CHORE)
