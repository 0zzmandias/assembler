"""Command-line interface and diagnostics for the Hack assembler."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from hack_assembler.errors import AssemblerError
from hack_assembler.main.assembly import assemble


def main(argv: Sequence[str] | None = None) -> int:
    """Parse command-line arguments and assemble a single source file.

    Args:
        argv: Arguments excluding the executable, or None to use sys.argv.

    Returns:
        Zero on successful assembly, or one on an expected processing failure.

    Raises:
        SystemExit: With code zero for help or two for incorrect usage.
    """
    parser = argparse.ArgumentParser(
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
    location = str(error.path if error.path is not None else source_path)
    if error.line_number is not None:
        location += f":{error.line_number}"

    diagnostic = f"{location}: error: {error.message}"
    if error.source_text is not None:
        diagnostic += f"\n    {error.source_text}"

    return diagnostic
