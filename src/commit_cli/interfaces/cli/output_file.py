"""The `--output` file: a versioned contract written next to the stdout result."""

from pathlib import Path

from commit_cli.exceptions import OutputFileWriteError, OutputPathInvalidError

from .responses import CommitPlanResponse


def check_output_path(path: Path) -> None:
    """Fail before any work when `path` cannot be a file to write.

    Args:
        path: The `--output` value.

    Raises:
        OutputPathInvalidError: `path` is a directory or its parent folder does not exist.
    """
    if path.is_dir() or not path.parent.is_dir():
        raise OutputPathInvalidError(
            f"Cannot write the plan to {str(path)!r}.",
            {"output": str(path)},
            next_steps=["Give a file path inside an existing folder."],
        )


def write_result_file(response: CommitPlanResponse, path: Path) -> None:
    """Write the bare result object as pretty JSON.

    Args:
        response: The plan.
        path: The `--output` value.

    Raises:
        OutputFileWriteError: The file could not be written.
    """
    try:
        path.write_text(
            response.model_dump_json(indent=2, serialize_as_any=True) + "\n", encoding="utf-8"
        )
    except OSError as error:
        raise OutputFileWriteError(
            f"Cannot write {str(path)!r}: {error}",
            {"output": str(path)},
            next_steps=["Check permissions and free space, or pick another path."],
        ) from error
