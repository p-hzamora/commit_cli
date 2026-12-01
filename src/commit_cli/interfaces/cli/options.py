"""Reusable Typer option declarations, so every command spells them the same way."""

from typing import Annotated

import typer

from . import output

JsonOption = Annotated[
    bool,
    typer.Option(
        "--json", help="Print a JSON envelope instead of text.", callback=output.remember_json_mode
    ),
]
