"""Coordinate symbol-free Hack assembly and atomic output publication."""

from pathlib import Path

from hack_assembler.code import encode_a, encode_c
from hack_assembler.errors import AssemblyError, EncodingError
from hack_assembler.isa import ROM_CAPACITY
from hack_assembler.main.files import write_output
from hack_assembler.parser import AInstruction, LInstruction, Parser


def assemble(source_path: Path) -> Path:
    """Assemble a source file without resolving symbols or labels.

    Args:
        source_path: Path to a Hack assembly source file.

    Returns:
        Path to the published machine code file.

    Raises:
        AssemblerSyntaxError: If the source contains malformed instructions.
        AssemblyError: If symbols, labels, or excess ROM usage are found.
        EncodingError: If instruction encoding fails.
        FileAccessError: If reading or publishing the file fails.
    """
    parser = Parser(source_path)
    words: list[str] = []

    for instruction in parser:
        if isinstance(instruction, LInstruction):
            raise AssemblyError(
                "label declarations are not supported in Stage 1.",
                path=source_path,
                line_number=instruction.line_number,
                source_text=instruction.source_text,
            )

        if len(words) >= ROM_CAPACITY:
            raise AssemblyError(
                f"program exceeds ROM capacity ({ROM_CAPACITY} instructions).",
                path=source_path,
                line_number=instruction.line_number,
                source_text=instruction.source_text,
            )

        try:
            if isinstance(instruction, AInstruction):
                if isinstance(instruction.operand, str):
                    raise AssemblyError(
                        "symbolic references are not supported in Stage 1.",
                        path=source_path,
                        line_number=instruction.line_number,
                        source_text=instruction.source_text,
                    )
                word = encode_a(instruction.operand)
            else:
                word = encode_c(instruction.dest, instruction.comp, instruction.jump)
        except EncodingError as error:
            raise EncodingError(
                error.message,
                path=source_path,
                line_number=instruction.line_number,
                source_text=instruction.source_text,
            ) from error

        words.append(word)

    return write_output(source_path, words)
