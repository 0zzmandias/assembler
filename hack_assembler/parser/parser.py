"""Eager syntax analysis of Hack assembly source files.

The parser recognizes all three instruction categories and preserves
source information without resolving symbols or producing machine code.
"""

import re
from collections.abc import Iterator
from pathlib import Path
from stat import S_ISREG
from typing import Final

from hack_assembler.errors import AssemblerSyntaxError, FileAccessError
from hack_assembler.isa import (
    DESTINATION_ALIASES,
    MAX_A_ADDRESS,
    MIN_A_ADDRESS,
    Comp,
    Dest,
    Jump,
)
from hack_assembler.parser.instructions import (
    AInstruction,
    CInstruction,
    Instruction,
    LInstruction,
)

_SYMBOL_PATTERN: Final = re.compile(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*")
_DECIMAL_PATTERN: Final = re.compile(r"[0-9]+")
_COMPUTATION_OPERATOR: Final = re.compile(r"([!+\-&|])")


class Parser:
    """Analyze a source file and expose its immutable instructions.

    Parsing is completed during construction. Each iteration produces
    an independent iterator over the same sequence of instructions.
    """

    def __init__(self, path: Path) -> None:
        """Read and parse an assembly source file.

        Args:
            path: Path to the Hack assembly source file.

        Raises:
            AssemblerSyntaxError: If an instruction is malformed.
            FileAccessError: If the path is invalid, the source is not a regular
                file, or the source cannot be read or decoded.
        """
        instructions: list[Instruction] = []

        try:
            _validate_source_path(path)

            with path.open(
                "r",
                encoding="utf-8-sig",
                newline=None,
            ) as source:
                for line_number, raw_line in enumerate(source, start=1):
                    source_text = raw_line.removesuffix("\n")

                    instruction = _parse_line(
                        path,
                        line_number,
                        source_text,
                    )

                    if instruction is not None:
                        instructions.append(instruction)

        except FileNotFoundError as error:
            raise FileAccessError(
                "file not found.",
                path=path,
            ) from error

        except UnicodeDecodeError as error:
            raise FileAccessError(
                "source file is not valid UTF-8.",
                path=path,
            ) from error

        except OSError as error:
            detail = error.strerror or str(error)

            raise FileAccessError(
                f"unable to read file: {detail}.",
                path=path,
            ) from error

        self._instructions: tuple[Instruction, ...] = tuple(instructions)

    def __iter__(self) -> Iterator[Instruction]:
        """Return an independent iterator over the parsed instructions."""
        return iter(self._instructions)


def _validate_source_path(path: Path) -> None:
    """Reject invalid paths and non-regular files before opening the source."""
    try:
        mode = path.stat().st_mode

    except ValueError as error:
        raise FileAccessError("invalid source path.", path=path) from error

    if not S_ISREG(mode):
        raise FileAccessError(
            "unable to read file: source is not a regular file.",
            path=path,
        )


def _parse_line(
    path: Path,
    line_number: int,
    source_text: str,
) -> Instruction | None:
    text = source_text.partition("//")[0].strip(" \t")

    if not text:
        return None

    try:
        if text.startswith("@"):
            operand = _parse_a_operand(text[1:].strip(" \t"))

            return AInstruction(
                line_number=line_number,
                source_text=source_text,
                operand=operand,
            )

        if text.startswith("("):
            label = _parse_label(text)

            return LInstruction(
                line_number=line_number,
                source_text=source_text,
                label=label,
            )

        dest, comp, jump = _parse_c_fields(text)

        return CInstruction(
            line_number=line_number,
            source_text=source_text,
            dest=dest,
            comp=comp,
            jump=jump,
        )

    except AssemblerSyntaxError as error:
        raise AssemblerSyntaxError(
            error.message,
            path=path,
            line_number=line_number,
            source_text=source_text,
        ) from error


def _parse_a_operand(text: str) -> int | str:
    if _DECIMAL_PATTERN.fullmatch(text):
        return _parse_decimal_address(text)

    if _SYMBOL_PATTERN.fullmatch(text):
        return text

    raise AssemblerSyntaxError(f"invalid A-instruction operand '{text}'.")


def _parse_decimal_address(text: str) -> int:
    # Removing leading zeros avoids Python's integer conversion limit
    # for long decimal representations of otherwise valid addresses.
    significant_digits = text.lstrip("0") or "0"

    if len(significant_digits) <= len(str(MAX_A_ADDRESS)):
        address = int(significant_digits)

        if MIN_A_ADDRESS <= address <= MAX_A_ADDRESS:
            return address

    raise AssemblerSyntaxError(
        f"numeric address is outside the valid range ({MIN_A_ADDRESS}-{MAX_A_ADDRESS})."
    )


def _parse_label(text: str) -> str:
    if not text.endswith(")"):
        raise AssemblerSyntaxError("malformed label declaration.")

    label = text[1:-1].strip(" \t")

    if not _SYMBOL_PATTERN.fullmatch(label):
        raise AssemblerSyntaxError(f"invalid label symbol '{label}'.")

    return label


def _parse_c_fields(
    text: str,
) -> tuple[Dest | None, Comp, Jump | None]:
    if text.count("=") > 1 or text.count(";") > 1:
        raise AssemblerSyntaxError("repeated delimiter in C-instruction.")

    before_jump, jump_separator, jump_text = text.partition(";")

    if "=" in jump_text:
        raise AssemblerSyntaxError("destination delimiter must precede jump delimiter.")

    dest_text, dest_separator, comp_text = before_jump.partition("=")

    dest: Dest | None = None
    jump: Jump | None = None

    if dest_separator:
        dest = _parse_dest(dest_text.strip(" \t"))
    else:
        comp_text = dest_text

    comp = _parse_comp(comp_text.strip(" \t"))

    if jump_separator:
        jump = _parse_jump(jump_text.strip(" \t"))

    return dest, comp, jump


def _parse_dest(text: str) -> Dest:
    if not text:
        raise AssemblerSyntaxError("missing destination mnemonic.")

    alias = DESTINATION_ALIASES.get(text)

    if alias is not None:
        return alias

    try:
        return Dest(text)

    except ValueError as error:
        raise AssemblerSyntaxError(f"invalid destination mnemonic '{text}'.") from error


def _parse_comp(text: str) -> Comp:
    if not text:
        raise AssemblerSyntaxError("missing computation mnemonic.")

    # Split on operators and trim fragment boundaries in linear time
    # without joining fragments of indivisible lexical units.
    normalized = "".join(
        part.strip(" \t") for part in _COMPUTATION_OPERATOR.split(text)
    )

    try:
        return Comp(normalized)

    except ValueError as error:
        raise AssemblerSyntaxError(
            f"invalid computation mnemonic '{normalized}'."
        ) from error


def _parse_jump(text: str) -> Jump:
    if not text:
        raise AssemblerSyntaxError("missing jump mnemonic.")

    try:
        return Jump(text)

    except ValueError as error:
        raise AssemblerSyntaxError(f"invalid jump mnemonic '{text}'.") from error
