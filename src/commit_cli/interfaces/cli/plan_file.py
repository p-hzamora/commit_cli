"""Read the file `plan --output` wrote and that `commit --plan` consumes."""

import json
from pathlib import Path

from pydantic import ValidationError

from commit_cli.exceptions import PlanFileInvalidError, PlanFileUnreadableError

from .responses import CommitPlanResponse
from .responses.commit_plan_response import SCHEMA_VERSION

_REPLAN: str = (
    "Create the file with `commit-cli plan --output PLAN.json`, then fill in the subjects."
)


def read_plan_file(path: Path) -> CommitPlanResponse:
    """Load and validate a plan file.

    Args:
        path: The `--plan` value.

    Returns:
        The plan as the response model that wrote it.

    Raises:
        PlanFileUnreadableError: The file is missing or cannot be read.
        PlanFileInvalidError: Not JSON, wrong `schema_version`, or not the plan schema.
    """
    try:
        text: str = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise PlanFileUnreadableError(
            f"Cannot read the plan file {str(path)!r}: {error}",
            {"plan": str(path)},
            next_steps=[_REPLAN],
        ) from error
    try:
        data: object = json.loads(text)
    except ValueError as error:
        raise PlanFileInvalidError(
            f"The plan file {str(path)!r} is not valid JSON: {error}",
            {"plan": str(path)},
            next_steps=[_REPLAN],
        ) from error
    version: object = data.get("schema_version") if isinstance(data, dict) else None
    if version != SCHEMA_VERSION:
        raise PlanFileInvalidError(
            f"The plan file has schema_version {version!r}; this version reads {SCHEMA_VERSION}.",
            {"plan": str(path), "schema_version": version if isinstance(version, int) else None},
            next_steps=[_REPLAN],
        )
    try:
        return CommitPlanResponse.model_validate(data)
    except ValidationError as error:
        raise PlanFileInvalidError(
            f"The plan file {str(path)!r} does not match the plan schema.",
            {
                "plan": str(path),
                "errors": [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()],
            },
            next_steps=[_REPLAN],
        ) from error
