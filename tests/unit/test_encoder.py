"""Unit tests for Hack binary encoding against independent expectations."""

from pathlib import Path
from typing import cast

import pytest

from hack_assembler.code import encode_a, encode_c
from hack_assembler.errors import EncodingError
from hack_assembler.isa import Comp, Dest, Jump
from hack_assembler.parser import CInstruction, Parser

# Reference values from the assignment's C-instruction tables (pp. 11-12).
# Keep these independent of the encoder's internal mappings.
_EXPECTED_COMP = {
    "0": 0b0101010,
    "1": 0b0111111,
    "-1": 0b0111010,
    "D": 0b0001100,
    "A": 0b0110000,
    "!D": 0b0001101,
    "!A": 0b0110001,
    "-D": 0b0001111,
    "-A": 0b0110011,
    "D+1": 0b0011111,
    "A+1": 0b0110111,
    "D-1": 0b0001110,
    "A-1": 0b0110010,
    "D+A": 0b0000010,
    "D-A": 0b0010011,
    "A-D": 0b0000111,
    "D&A": 0b0000000,
    "D|A": 0b0010101,
    "M": 0b1110000,
    "!M": 0b1110001,
    "-M": 0b1110011,
    "M+1": 0b1110111,
    "M-1": 0b1110010,
    "D+M": 0b1000010,
    "D-M": 0b1010011,
    "M-D": 0b1000111,
    "D&M": 0b1000000,
    "D|M": 0b1010101,
}

# Each tuple index is the expected numeric value of the three-bit field.
_DEST_MNEMONICS: tuple[str | None, ...] = (
    None,
    "M",
    "D",
    "MD",
    "A",
    "AM",
    "AD",
    "AMD",
)

_JUMP_MNEMONICS: tuple[str | None, ...] = (
    None,
    "JGT",
    "JEQ",
    "JGE",
    "JLT",
    "JNE",
    "JLE",
    "JMP",
)


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        (0, "0000000000000000"),
        (1, "0000000000000001"),
        (21, "0000000000010101"),
        (255, "0000000011111111"),
        (256, "0000000100000000"),
        (16383, "0011111111111111"),
        (16384, "0100000000000000"),
        (24576, "0110000000000000"),
        (32767, "0111111111111111"),
    ],
)
def test_encode_a_known_addresses(address: int, expected: str) -> None:
    assert encode_a(address) == expected


def test_encode_a_all_representable_addresses() -> None:
    for address in range(32768):
        encoded = encode_a(address)

        assert len(encoded) == 16
        assert set(encoded) <= {"0", "1"}
        assert encoded[0] == "0"
        assert int(encoded, 2) == address


@pytest.mark.parametrize("address", [-1, -32768, 32768, 65535, 10**100])
def test_encode_a_rejects_out_of_range_addresses(address: int) -> None:
    with pytest.raises(EncodingError, match="outside the valid range"):
        encode_a(address)


@pytest.mark.parametrize(
    "address",
    [True, False, 21.0, "21", "LOOP", None, b"21", [], {}],
)
def test_encode_a_rejects_invalid_types(address: object) -> None:
    with pytest.raises(EncodingError, match="must be an integer"):
        encode_a(cast(int, address))


def test_reference_tables_cover_all_canonical_fields() -> None:
    assert set(_EXPECTED_COMP) == {member.value for member in Comp}
    assert len(_EXPECTED_COMP) == 28
    assert len(set(_EXPECTED_COMP.values())) == 28

    assert set(_DEST_MNEMONICS) == {None, *(member.value for member in Dest)}
    assert len(_DEST_MNEMONICS) == 8

    assert set(_JUMP_MNEMONICS) == {None, *(member.value for member in Jump)}
    assert len(_JUMP_MNEMONICS) == 8


@pytest.mark.parametrize(("comp_text", "comp_bits"), _EXPECTED_COMP.items())
@pytest.mark.parametrize("dest_bits", range(8))
@pytest.mark.parametrize("jump_bits", range(8))
def test_encode_c_all_canonical_combinations(
    comp_text: str,
    comp_bits: int,
    dest_bits: int,
    jump_bits: int,
) -> None:
    dest_text = _DEST_MNEMONICS[dest_bits]
    jump_text = _JUMP_MNEMONICS[jump_bits]

    dest = Dest(dest_text) if dest_text is not None else None
    comp = Comp(comp_text)
    jump = Jump(jump_text) if jump_text is not None else None

    # Construct the reference word with bitwise operations rather than
    # concatenating the strings used by the implementation.
    expected_word = (0b111 << 13) | (comp_bits << 6) | (dest_bits << 3) | jump_bits
    encoded = encode_c(dest, comp, jump)

    assert encoded == f"{expected_word:016b}"
    assert len(encoded) == 16
    assert set(encoded) <= {"0", "1"}
    assert encoded[:3] == "111"
    assert int(encoded[3:10], 2) == comp_bits
    assert int(encoded[10:13], 2) == dest_bits
    assert int(encoded[13:16], 2) == jump_bits


@pytest.mark.parametrize(
    ("dest", "comp", "jump", "expected"),
    [
        (None, Comp.ZERO, None, "1110101010000000"),
        (Dest.D, Comp.A, None, "1110110000010000"),
        (None, Comp.ZERO, Jump.JMP, "1110101010000111"),
        (Dest.MD, Comp.M_PLUS_ONE, None, "1111110111011000"),
        (Dest.AMD, Comp.D_PLUS_ONE, Jump.JNE, "1110011111111101"),
    ],
)
def test_encode_c_known_instructions(
    dest: Dest | None,
    comp: Comp,
    jump: Jump | None,
    expected: str,
) -> None:
    assert encode_c(dest, comp, jump) == expected


@pytest.mark.parametrize(
    "dest",
    ["D", "DM", "ADM", "", 0, False, Comp.D, Jump.JMP, [], {}],
)
def test_encode_c_rejects_invalid_destinations(dest: object) -> None:
    with pytest.raises(EncodingError, match="invalid destination field"):
        encode_c(cast(Dest, dest), Comp.ZERO, None)


@pytest.mark.parametrize(
    "comp",
    [None, "0", "D", "M+2", 0, True, Dest.D, Jump.JMP, [], {}],
)
def test_encode_c_rejects_invalid_computations(comp: object) -> None:
    with pytest.raises(EncodingError, match="invalid computation field"):
        encode_c(None, cast(Comp, comp), None)


@pytest.mark.parametrize(
    "jump",
    ["JMP", "JNZ", "", 0, False, Dest.D, Comp.D, [], {}],
)
def test_encode_c_rejects_invalid_jumps(jump: object) -> None:
    with pytest.raises(EncodingError, match="invalid jump field"):
        encode_c(None, Comp.ZERO, cast(Jump, jump))


@pytest.mark.parametrize(
    ("canonical", "alias", "expected"),
    [
        ("MD=M+1", "DM=M+1", "1111110111011000"),
        ("AMD=D-1", "ADM=D-1", "1110001110111000"),
        ("MD=D;JGT", "DM=D;JGT", "1110001100011001"),
        ("AMD=0;JMP", "ADM=0;JMP", "1110101010111111"),
    ],
)
def test_destination_aliases_encode_identically(
    tmp_path: Path,
    canonical: str,
    alias: str,
    expected: str,
) -> None:
    source = tmp_path / "Aliases.asm"
    source.write_text(f"{canonical}\n{alias}\n", encoding="utf-8")

    first, second = tuple(Parser(source))

    assert isinstance(first, CInstruction)
    assert isinstance(second, CInstruction)
    assert first.dest is second.dest
    assert encode_c(first.dest, first.comp, first.jump) == expected
    assert encode_c(second.dest, second.comp, second.jump) == expected
