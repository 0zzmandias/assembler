"""Immutable representations of parsed Hack assembly instructions."""

from dataclasses import dataclass
from typing import TypeAlias

from hack_assembler.isa import Comp, Dest, Jump


@dataclass(frozen=True, slots=True)
class AInstruction:
    """Represent a parsed Hack A-instruction.

    Attributes:
        line_number: One-based physical source line.
        source_text: Original source line without its line terminator.
        operand: Numeric address or unresolved symbolic reference.
    """

    line_number: int
    source_text: str
    operand: int | str


@dataclass(frozen=True, slots=True)
class CInstruction:
    """Represent a parsed Hack C-instruction.

    Attributes:
        line_number: One-based physical source line.
        source_text: Original source line without its line terminator.
        dest: Canonical destination, or None if omitted.
        comp: Required canonical computation.
        jump: Canonical jump condition, or None if omitted.
    """

    line_number: int
    source_text: str
    dest: Dest | None
    comp: Comp
    jump: Jump | None


@dataclass(frozen=True, slots=True)
class LInstruction:
    """Represent a parsed Hack label declaration.

    Attributes:
        line_number: One-based physical source line.
        source_text: Original source line without its line terminator.
        label: Declared symbolic name.
    """

    line_number: int
    source_text: str
    label: str


Instruction: TypeAlias = AInstruction | CInstruction | LInstruction
