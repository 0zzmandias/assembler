"""Coordinate two-pass Hack assembly and atomic output publication."""

from pathlib import Path

from hack_assembler.code import encode_a, encode_c
from hack_assembler.errors import (
    AssemblyError,
    EncodingError,
    SymbolConflictError,
    SymbolResolutionError,
)
from hack_assembler.isa import MAX_VARIABLE_ADDRESS, MIN_VARIABLE_ADDRESS, ROM_CAPACITY
from hack_assembler.main.files import write_output
from hack_assembler.parser import AInstruction, LInstruction, Parser
from hack_assembler.symbol_table import SymbolTable


def assemble(source_path: Path) -> Path:
    """Assemble a source file using two passes over parsed instructions.

    Args:
        source_path: Path to a Hack assembly source file.

    Returns:
        Path to the published machine code file.

    Raises:
        AssemblerSyntaxError: If the source contains malformed instructions.
        AssemblyError: If ROM capacity is exceeded or symbol resolution fails.
        EncodingError: If instruction encoding fails.
        FileAccessError: If reading or publishing the file fails.
    """
    parser = Parser(source_path)
    symbols = SymbolTable()
    _register_labels(parser, symbols, source_path)
    words = _encode_instructions(parser, symbols, source_path)

    return write_output(source_path, words)


def _register_labels(parser: Parser, symbols: SymbolTable, source_path: Path) -> None:
    """Register label addresses and verify ROM capacity without emitting code."""
    rom_address = 0

    for instruction in parser:
        if isinstance(instruction, LInstruction):
            try:
                symbols.add_entry(instruction.label, rom_address)
            except (SymbolConflictError, SymbolResolutionError) as error:
                raise type(error)(
                    error.message,
                    path=source_path,
                    line_number=instruction.line_number,
                    source_text=instruction.source_text,
                ) from error
            continue

        if rom_address >= ROM_CAPACITY:
            raise AssemblyError(
                f"program exceeds ROM capacity ({ROM_CAPACITY} instructions).",
                path=source_path,
                line_number=instruction.line_number,
                source_text=instruction.source_text,
            )

        rom_address += 1


def _encode_instructions(
    parser: Parser,
    symbols: SymbolTable,
    source_path: Path,
) -> list[str]:
    """Resolve A-operands, allocate variables, and encode executable instructions."""
    next_variable = MIN_VARIABLE_ADDRESS
    words: list[str] = []

    for instruction in parser:
        if isinstance(instruction, LInstruction):
            continue

        try:
            if isinstance(instruction, AInstruction):
                operand = instruction.operand
                if isinstance(operand, int):
                    address = operand
                elif symbols.contains(operand):
                    address = symbols.get_address(operand)
                else:
                    if next_variable > MAX_VARIABLE_ADDRESS:
                        raise SymbolResolutionError(
                            f"cannot allocate variable '{operand}': "
                            "variable address space exhausted "
                            f"({MIN_VARIABLE_ADDRESS}-{MAX_VARIABLE_ADDRESS})."
                        )
                    address = next_variable
                    symbols.add_entry(operand, address)
                    next_variable += 1

                word = encode_a(address)
            else:
                word = encode_c(instruction.dest, instruction.comp, instruction.jump)
        except (EncodingError, SymbolConflictError, SymbolResolutionError) as error:
            raise type(error)(
                error.message,
                path=source_path,
                line_number=instruction.line_number,
                source_text=instruction.source_text,
            ) from error

        words.append(word)

    return words
