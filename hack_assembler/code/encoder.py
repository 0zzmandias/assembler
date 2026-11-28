"""Encode validated Hack instruction fields as 16-bit binary strings."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from hack_assembler.errors import EncodingError
from hack_assembler.isa import MAX_A_ADDRESS, MIN_A_ADDRESS, Comp, Dest, Jump

_COMP_BITS: Final[Mapping[Comp, str]] = MappingProxyType(
    {
        Comp.ZERO: "0101010",
        Comp.ONE: "0111111",
        Comp.NEG_ONE: "0111010",
        Comp.D: "0001100",
        Comp.A: "0110000",
        Comp.M: "1110000",
        Comp.NOT_D: "0001101",
        Comp.NOT_A: "0110001",
        Comp.NOT_M: "1110001",
        Comp.NEG_D: "0001111",
        Comp.NEG_A: "0110011",
        Comp.NEG_M: "1110011",
        Comp.D_PLUS_ONE: "0011111",
        Comp.A_PLUS_ONE: "0110111",
        Comp.M_PLUS_ONE: "1110111",
        Comp.D_MINUS_ONE: "0001110",
        Comp.A_MINUS_ONE: "0110010",
        Comp.M_MINUS_ONE: "1110010",
        Comp.D_PLUS_A: "0000010",
        Comp.D_PLUS_M: "1000010",
        Comp.D_MINUS_A: "0010011",
        Comp.D_MINUS_M: "1010011",
        Comp.A_MINUS_D: "0000111",
        Comp.M_MINUS_D: "1000111",
        Comp.D_AND_A: "0000000",
        Comp.D_AND_M: "1000000",
        Comp.D_OR_A: "0010101",
        Comp.D_OR_M: "1010101",
    }
)

_DEST_BITS: Final[Mapping[Dest | None, str]] = MappingProxyType(
    {
        None: "000",
        Dest.M: "001",
        Dest.D: "010",
        Dest.MD: "011",
        Dest.A: "100",
        Dest.AM: "101",
        Dest.AD: "110",
        Dest.AMD: "111",
    }
)

_JUMP_BITS: Final[Mapping[Jump | None, str]] = MappingProxyType(
    {
        None: "000",
        Jump.JGT: "001",
        Jump.JEQ: "010",
        Jump.JGE: "011",
        Jump.JLT: "100",
        Jump.JNE: "101",
        Jump.JLE: "110",
        Jump.JMP: "111",
    }
)


def encode_a(address: int) -> str:
    """Encode an A-instruction with an already resolved numeric address.

    Args:
        address: Integer address representable by a Hack A-instruction.

    Returns:
        A 16-character binary string with a leading zero.

    Raises:
        EncodingError: If the address is not an integer or is out of range.
    """
    if type(address) is not int:
        raise EncodingError("A-instruction address must be an integer.")

    if not MIN_A_ADDRESS <= address <= MAX_A_ADDRESS:
        raise EncodingError(
            f"numeric address is outside the valid range ({MIN_A_ADDRESS}-{MAX_A_ADDRESS})."
        )

    return f"0{address:015b}"


def encode_c(
    dest: Dest | None,
    comp: Comp,
    jump: Jump | None,
) -> str:
    """Encode the canonical fields of a Hack C-instruction.

    Args:
        dest: Canonical destination, or None if omitted.
        comp: Required canonical computation.
        jump: Canonical jump condition, or None if omitted.

    Returns:
        A 16-character binary string with prefix 111.

    Raises:
        EncodingError: If any field is incompatible with its expected type.
    """
    if dest is not None and not isinstance(dest, Dest):
        raise EncodingError("invalid destination field.")

    if not isinstance(comp, Comp):
        raise EncodingError("invalid computation field.")

    if jump is not None and not isinstance(jump, Jump):
        raise EncodingError("invalid jump field.")

    return f"111{_COMP_BITS[comp]}{_DEST_BITS[dest]}{_JUMP_BITS[jump]}"
