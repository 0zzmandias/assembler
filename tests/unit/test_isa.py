"""Unit tests for the shared Hack architecture definitions."""

from enum import Enum
from types import MappingProxyType
from typing import cast

import pytest

from hack_assembler.isa import (
    DESTINATION_ALIASES,
    MAX_A_ADDRESS,
    MAX_VARIABLE_ADDRESS,
    MIN_A_ADDRESS,
    MIN_VARIABLE_ADDRESS,
    PREDEFINED_SYMBOLS,
    ROM_CAPACITY,
    Comp,
    Dest,
    Jump,
)


def test_a_instruction_address_limits() -> None:
    assert MIN_A_ADDRESS == 0
    assert MAX_A_ADDRESS == 32767
    assert MAX_A_ADDRESS == (1 << 15) - 1


def test_rom_capacity() -> None:
    assert ROM_CAPACITY == 32768
    assert ROM_CAPACITY == 1 << 15


def test_rom_capacity_matches_address_space() -> None:
    assert ROM_CAPACITY == MAX_A_ADDRESS - MIN_A_ADDRESS + 1


@pytest.mark.parametrize(
    ("enum_type", "expected_mnemonics"),
    [
        (
            Dest,
            {
                "M",
                "D",
                "MD",
                "A",
                "AM",
                "AD",
                "AMD",
            },
        ),
        (
            Comp,
            {
                "0",
                "1",
                "-1",
                "D",
                "A",
                "M",
                "!D",
                "!A",
                "!M",
                "-D",
                "-A",
                "-M",
                "D+1",
                "A+1",
                "M+1",
                "D-1",
                "A-1",
                "M-1",
                "D+A",
                "D+M",
                "D-A",
                "D-M",
                "A-D",
                "M-D",
                "D&A",
                "D&M",
                "D|A",
                "D|M",
            },
        ),
        (
            Jump,
            {
                "JGT",
                "JEQ",
                "JGE",
                "JLT",
                "JNE",
                "JLE",
                "JMP",
            },
        ),
    ],
)
def test_canonical_mnemonics(
    enum_type: type[Enum],
    expected_mnemonics: set[str],
) -> None:
    actual_mnemonics = {member.value for member in enum_type}

    assert actual_mnemonics == expected_mnemonics


@pytest.mark.parametrize(
    ("enum_type", "expected_count"),
    [
        (Dest, 7),
        (Comp, 28),
        (Jump, 7),
    ],
)
def test_mnemonic_counts(
    enum_type: type[Enum],
    expected_count: int,
) -> None:
    assert len(enum_type) == expected_count
    assert len(enum_type.__members__) == expected_count


@pytest.mark.parametrize(
    ("mnemonic", "expected"),
    [
        ("M", Dest.M),
        ("D", Dest.D),
        ("MD", Dest.MD),
        ("A", Dest.A),
        ("AM", Dest.AM),
        ("AD", Dest.AD),
        ("AMD", Dest.AMD),
    ],
)
def test_destination_lookup(
    mnemonic: str,
    expected: Dest,
) -> None:
    assert Dest(mnemonic) is expected


@pytest.mark.parametrize(
    ("mnemonic", "expected"),
    [
        ("0", Comp.ZERO),
        ("1", Comp.ONE),
        ("-1", Comp.NEG_ONE),
        ("D+A", Comp.D_PLUS_A),
        ("M-D", Comp.M_MINUS_D),
        ("D&M", Comp.D_AND_M),
        ("D|M", Comp.D_OR_M),
    ],
)
def test_computation_lookup(
    mnemonic: str,
    expected: Comp,
) -> None:
    assert Comp(mnemonic) is expected


@pytest.mark.parametrize(
    ("mnemonic", "expected"),
    [
        ("JGT", Jump.JGT),
        ("JEQ", Jump.JEQ),
        ("JGE", Jump.JGE),
        ("JLT", Jump.JLT),
        ("JNE", Jump.JNE),
        ("JLE", Jump.JLE),
        ("JMP", Jump.JMP),
    ],
)
def test_jump_lookup(
    mnemonic: str,
    expected: Jump,
) -> None:
    assert Jump(mnemonic) is expected


def test_destination_aliases() -> None:
    assert dict(DESTINATION_ALIASES) == {
        "DM": Dest.MD,
        "ADM": Dest.AMD,
    }


def test_destination_aliases_are_read_only() -> None:
    assert isinstance(DESTINATION_ALIASES, MappingProxyType)


@pytest.mark.parametrize(
    "mnemonic",
    [
        "DM",
        "ADM",
        "DA",
        "MA",
        "DMA",
        "MAD",
        "MDA",
        "DAM",
    ],
)
def test_noncanonical_destinations_are_not_enum_members(
    mnemonic: str,
) -> None:
    with pytest.raises(ValueError):
        Dest(mnemonic)


@pytest.mark.parametrize(
    "mnemonic",
    [
        "DA",
        "MA",
        "DMA",
        "MAD",
        "MDA",
        "DAM",
        "md",
        "amd",
        "",
    ],
)
def test_unsupported_destination_aliases(
    mnemonic: str,
) -> None:
    assert mnemonic not in DESTINATION_ALIASES


@pytest.mark.parametrize(
    "enum_type",
    [
        Dest,
        Comp,
        Jump,
    ],
)
def test_optional_fields_are_not_enum_members(
    enum_type: type[Enum],
) -> None:
    with pytest.raises(ValueError):
        enum_type("")

    with pytest.raises(ValueError):
        enum_type(None)


@pytest.mark.parametrize(
    ("enum_type", "mnemonic"),
    [
        (Dest, "md"),
        (Dest, "DMD"),
        (Comp, "M+D"),
        (Comp, "A+D"),
        (Comp, "M+2"),
        (Comp, "D*D"),
        (Comp, "d"),
        (Jump, "jmp"),
        (Jump, "JNZ"),
    ],
)
def test_invalid_mnemonics(
    enum_type: type[Enum],
    mnemonic: str,
) -> None:
    with pytest.raises(ValueError):
        enum_type(mnemonic)


def test_mnemonic_types_are_independent() -> None:
    assert not isinstance(Dest.D, Comp)
    assert not isinstance(Comp.D, Dest)
    assert not isinstance(Jump.JMP, Comp)
    assert not isinstance(Dest.D, str)


def test_predefined_symbols() -> None:
    assert dict(PREDEFINED_SYMBOLS) == {
        "R0": 0,
        "R1": 1,
        "R2": 2,
        "R3": 3,
        "R4": 4,
        "R5": 5,
        "R6": 6,
        "R7": 7,
        "R8": 8,
        "R9": 9,
        "R10": 10,
        "R11": 11,
        "R12": 12,
        "R13": 13,
        "R14": 14,
        "R15": 15,
        "SP": 0,
        "LCL": 1,
        "ARG": 2,
        "THIS": 3,
        "THAT": 4,
        "SCREEN": 16384,
        "KBD": 24576,
    }
    assert len(PREDEFINED_SYMBOLS) == 23


def test_predefined_symbols_are_read_only() -> None:
    assert isinstance(PREDEFINED_SYMBOLS, MappingProxyType)
    original = dict(PREDEFINED_SYMBOLS)
    # Deliberately bypass the static read-only contract to test runtime protection.
    symbols = cast(dict[str, int], PREDEFINED_SYMBOLS)

    with pytest.raises(TypeError):
        symbols["R0"] = 99

    with pytest.raises(TypeError):
        symbols["NEW"] = 16

    with pytest.raises(TypeError):
        del symbols["SCREEN"]

    assert dict(PREDEFINED_SYMBOLS) == original


def test_variable_address_limits() -> None:
    assert MIN_VARIABLE_ADDRESS == 16
    assert MAX_VARIABLE_ADDRESS == 16383
    assert MAX_VARIABLE_ADDRESS - MIN_VARIABLE_ADDRESS + 1 == 16368
    assert MIN_A_ADDRESS <= MIN_VARIABLE_ADDRESS
    assert MIN_VARIABLE_ADDRESS <= MAX_VARIABLE_ADDRESS
    assert MAX_VARIABLE_ADDRESS <= MAX_A_ADDRESS
    assert MIN_VARIABLE_ADDRESS == PREDEFINED_SYMBOLS["R15"] + 1
    assert MAX_VARIABLE_ADDRESS == PREDEFINED_SYMBOLS["SCREEN"] - 1


def test_predefined_addresses_are_outside_variable_allocation_region() -> None:
    for address in PREDEFINED_SYMBOLS.values():
        assert MIN_A_ADDRESS <= address <= MAX_A_ADDRESS
        assert not MIN_VARIABLE_ADDRESS <= address <= MAX_VARIABLE_ADDRESS
