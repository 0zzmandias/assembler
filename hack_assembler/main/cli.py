"""Command-line interface and diagnostics for the Hack assembler."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn
from unicodedata import category

from hack_assembler.errors import AssemblerError
from hack_assembler.main.assembly import assemble


class _ArgumentParser(argparse.ArgumentParser):
    """Escape external text in command-line usage errors."""

    def error(self, message: str) -> NoReturn:
        super().error(_escape_diagnostic(message))


def main(argv: Sequence[str] | None = None) -> int:
    """Parse command-line arguments and assemble a single source file.

    Args:
        argv: Arguments excluding the executable, or None to use sys.argv.

    Returns:
        Zero on successful assembly, or one on an expected processing failure.

    Raises:
        SystemExit: With code zero for help or two for incorrect usage.
    """
    parser = _ArgumentParser(
        prog="assembler",
        description="Assemble a Hack .asm file into a .hack file.",
        allow_abbrev=False,
    )
    parser.add_argument("source", type=Path, metavar="SOURCE.asm", help="source file")
    arguments = parser.parse_args(argv)
    source_path: Path = arguments.source

    if source_path.suffix != ".asm":
        parser.error("source file must have the .asm extension")

    try:
        assemble(source_path)
    except AssemblerError as error:
        print(_format_error(error, source_path), file=sys.stderr)
        return 1

    return 0


def _format_error(error: AssemblerError, source_path: Path) -> str:
    location = _escape_diagnostic(
        str(error.path if error.path is not None else source_path)
    )
    if error.line_number is not None:
        location += f":{error.line_number}"

    diagnostic = f"{location}: error: {_escape_diagnostic(error.message)}"
    if error.source_text is not None:
        diagnostic += "\n    " + _escape_diagnostic(
            error.source_text, preserve_tabs=True
        )

    return diagnostic


def _escape_diagnostic(text: str, *, preserve_tabs: bool = False) -> str:
    """Render control, format, surrogate and line-separator characters visibly."""
    parts: list[str] = []
    for character in text:
        if character == "\t" and preserve_tabs:
            parts.append(character)
        elif category(character) in {"Cc", "Cf", "Cs", "Zl", "Zp"}:
            parts.append(ascii(character)[1:-1])
        else:
            parts.append(character)
    return "".join(parts)
