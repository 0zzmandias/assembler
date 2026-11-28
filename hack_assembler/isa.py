"""Shared definitions of the Hack instruction set architecture.

This module defines architectural limits and canonical instruction
mnemonics independently of parsing and binary encoding.
"""

from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType
from typing import Final

MIN_A_ADDRESS: Final[int] = 0
MAX_A_ADDRESS: Final[int] = 32767
ROM_CAPACITY: Final[int] = 32768
MIN_VARIABLE_ADDRESS: Final[int] = 16
MAX_VARIABLE_ADDRESS: Final[int] = 16383

# Automatic variable allocation excludes the predefined memory-mapped regions.
PREDEFINED_SYMBOLS: Final[Mapping[str, int]] = MappingProxyType(
    {
        **{f"R{index}": index for index in range(16)},
        "SP": 0,
        "LCL": 1,
        "ARG": 2,
        "THIS": 3,
        "THAT": 4,
        "SCREEN": 16384,
        "KBD": 24576,
    }
)


class Dest(Enum):
    """Canonical destination mnemonics of Hack C-instructions."""

    M = "M"
    D = "D"
    MD = "MD"
    A = "A"
    AM = "AM"
    AD = "AD"
    AMD = "AMD"


class Comp(Enum):
    """Canonical computation mnemonics of Hack C-instructions."""

    ZERO = "0"
    ONE = "1"
    NEG_ONE = "-1"

    D = "D"
    A = "A"
    M = "M"

    NOT_D = "!D"
    NOT_A = "!A"
    NOT_M = "!M"

    NEG_D = "-D"
    NEG_A = "-A"
    NEG_M = "-M"

    D_PLUS_ONE = "D+1"
    A_PLUS_ONE = "A+1"
    M_PLUS_ONE = "M+1"

    D_MINUS_ONE = "D-1"
    A_MINUS_ONE = "A-1"
    M_MINUS_ONE = "M-1"

    D_PLUS_A = "D+A"
    D_PLUS_M = "D+M"

    D_MINUS_A = "D-A"
    D_MINUS_M = "D-M"

    A_MINUS_D = "A-D"
    M_MINUS_D = "M-D"

    D_AND_A = "D&A"
    D_AND_M = "D&M"

    D_OR_A = "D|A"
    D_OR_M = "D|M"


class Jump(Enum):
    """Canonical jump mnemonics of Hack C-instructions."""

    JGT = "JGT"
    JEQ = "JEQ"
    JGE = "JGE"
    JLT = "JLT"
    JNE = "JNE"
    JLE = "JLE"
    JMP = "JMP"


# The assignment explicitly accepts these alternative destination spellings.
# Their binary encodings are identical to those of the canonical destinations.
DESTINATION_ALIASES: Final[Mapping[str, Dest]] = MappingProxyType(
    {
        "DM": Dest.MD,
        "ADM": Dest.AMD,
    }
)
