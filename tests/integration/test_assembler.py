"""Integration tests for complete two-pass assembly through the Python API."""

import os
from pathlib import Path
from typing import NoReturn

import pytest

from hack_assembler.errors import (
    AssemblerError,
    AssemblerSyntaxError,
    AssemblyError,
    FileAccessError,
    SymbolConflictError,
    SymbolResolutionError,
)
from hack_assembler.main.assembly import assemble

_ADD_SOURCE = "@2\nD=A\n@3\nD=D+A\n@0\nM=D\n"
_ADD_EXPECTED = (
    b"0000000000000010\n"
    b"1110110000010000\n"
    b"0000000000000011\n"
    b"1110000010010000\n"
    b"0000000000000000\n"
    b"1110001100001000\n"
)
_OLD_OUTPUT = b"0000000000000001\n"

# Independent reference values from the Hack C-instruction specification.
_EXPECTED_COMP_BITS = {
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


@pytest.mark.parametrize("line_ending", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("bom", [False, True])
def test_add_program_exact_bytes(
    tmp_path: Path,
    line_ending: str,
    bom: bool,
) -> None:
    source = tmp_path / "Add.asm"
    original = _ADD_SOURCE.replace("\n", line_ending).encode(
        "utf-8-sig" if bom else "utf-8"
    )
    source.write_bytes(original)
    output = assemble(source)

    assert output == tmp_path / "Add.hack"
    assert output.read_bytes() == _ADD_EXPECTED
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("relative", [False, True])
def test_mixed_program_with_aliases_and_numeric_limits(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    relative: bool,
) -> None:
    directory = tmp_path / "some.dir with spaces"
    directory.mkdir()
    source = directory / "Mixed.version 1.asm"
    original = (
        "// comentário\n\n"
        " @00000\n"
        "\t@ 32767 // maximum\n"
        "DM = M + 1\n"
        "ADM = D - 1 ; JNE\n"
        "D;JGT\n"
        "0\n"
        "0;JMP"
    ).encode()
    source.write_bytes(original)
    monkeypatch.chdir(tmp_path)
    input_path = source.relative_to(tmp_path) if relative else source
    output = assemble(input_path)

    assert output == input_path.with_suffix(".hack")
    assert output.read_bytes() == (
        b"0000000000000000\n"
        b"0111111111111111\n"
        b"1111110111011000\n"
        b"1110001110111101\n"
        b"1110001100000001\n"
        b"1110101010000000\n"
        b"1110101010000111\n"
    )
    assert source.read_bytes() == original
    assert set(directory.iterdir()) == {source, source.with_suffix(".hack")}


@pytest.mark.parametrize(
    "original",
    [b"", b"\n // comment\r\n\t\n", b"\xef\xbb\xbf", b"(START)\n(END)\n"],
)
@pytest.mark.parametrize("existing_output", [False, True])
def test_empty_program(
    tmp_path: Path,
    original: bytes,
    existing_output: bool,
) -> None:
    source = tmp_path / "Empty.asm"
    output = source.with_suffix(".hack")
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    assert assemble(source) == output
    assert output.read_bytes() == b""
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_rom_capacity_is_accepted(tmp_path: Path) -> None:
    source = tmp_path / "Full.asm"
    original = b"// comment\n\n" + b"@0\nD=A\n" * 16384
    source.write_bytes(original)

    output = assemble(source)

    assert output.read_bytes() == b"0000000000000000\n1110110000010000\n" * 16384
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_all_numeric_a_instructions(tmp_path: Path) -> None:
    source = tmp_path / "AllA.asm"
    original = "".join(f"@{address}\n" for address in range(32768)).encode("ascii")
    expected = "".join(f"{address:016b}\n" for address in range(32768)).encode("ascii")
    source.write_bytes(original)

    output = assemble(source)

    assert output == source.with_suffix(".hack")
    assert output.read_bytes() == expected
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_all_canonical_c_instructions(tmp_path: Path) -> None:
    source = tmp_path / "AllC.asm"
    instructions: list[str] = []
    words: list[str] = []

    for comp, comp_bits in _EXPECTED_COMP_BITS.items():
        for dest_bits, dest in enumerate(_DEST_MNEMONICS):
            for jump_bits, jump in enumerate(_JUMP_MNEMONICS):
                prefix = f"{dest}=" if dest is not None else ""
                suffix = f";{jump}" if jump is not None else ""
                instructions.append(f"{prefix}{comp}{suffix}\n")

                word = (0b111 << 13) | (comp_bits << 6) | (dest_bits << 3) | jump_bits
                words.append(f"{word:016b}\n")

    assert len(instructions) == len(set(instructions)) == 1792
    assert len(words) == len(set(words)) == 1792
    original = "".join(instructions).encode("ascii")
    expected = "".join(words).encode("ascii")
    source.write_bytes(original)

    output = assemble(source)

    assert output == source.with_suffix(".hack")
    assert output.read_bytes() == expected
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_rom_capacity_with_labels_is_accepted(tmp_path: Path) -> None:
    source = tmp_path / "Full.asm"
    original = b"(START)\n" + b"@0\n" * 32767 + b"(LAST)\n@LAST\n"
    source.write_bytes(original)

    output = assemble(source)

    assert output.read_bytes() == (
        b"0000000000000000\n" * 32767 + b"0111111111111111\n"
    )
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("last_instruction", [b"@0", b"0;JMP"])
@pytest.mark.parametrize("existing_output", [False, True])
def test_rom_overflow_preserves_files(
    tmp_path: Path,
    last_instruction: bytes,
    existing_output: bool,
) -> None:
    source = tmp_path / "Overflow.asm"
    output = source.with_suffix(".hack")
    original = b"// comment\n\n" + b"@0\nD=A\n" * 16384 + last_instruction
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(AssemblyError, match="exceeds ROM capacity") as caught:
        assemble(source)

    assert caught.value.path == source
    assert caught.value.line_number == 32771
    assert caught.value.source_text == last_instruction.decode("ascii")
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


@pytest.mark.parametrize(
    ("instruction", "error_type", "message"),
    [
        ("@32768", AssemblerSyntaxError, "outside the valid range"),
        ("D=M+2", AssemblerSyntaxError, "invalid computation"),
        ("(SCREEN)", SymbolConflictError, "already defined"),
        ("(R0)", SymbolConflictError, "already defined"),
    ],
)
@pytest.mark.parametrize("existing_output", [False, True])
def test_invalid_program_preserves_files(
    tmp_path: Path,
    instruction: str,
    error_type: type[AssemblerError],
    message: str,
    existing_output: bool,
) -> None:
    source = tmp_path / "Invalid.asm"
    output = source.with_suffix(".hack")
    original_line = f"  {instruction} // invalid"
    original = f"@2\nD=A\n{original_line}\n".encode()
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(error_type, match=message) as caught:
        assemble(source)

    assert caught.value.path == source
    assert caught.value.line_number == 3
    assert caught.value.source_text == original_line
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


def test_eager_syntax_analysis_precedes_label_registration(tmp_path: Path) -> None:
    source = tmp_path / "Invalid.asm"
    source.write_text("(SCREEN)\nD=M+2\n", encoding="utf-8")

    with pytest.raises(AssemblerSyntaxError, match="invalid computation") as caught:
        assemble(source)

    assert caught.value.line_number == 2
    assert not source.with_suffix(".hack").exists()


def test_missing_source_does_not_publish(tmp_path: Path) -> None:
    source = tmp_path / "Missing.asm"
    output = source.with_suffix(".hack")
    output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(FileAccessError, match="file not found") as caught:
        assemble(source)

    assert caught.value.path == source
    assert output.read_bytes() == _OLD_OUTPUT
    assert set(tmp_path.iterdir()) == {output}


def test_invalid_utf8_preserves_previous_output(tmp_path: Path) -> None:
    source = tmp_path / "Invalid.asm"
    output = source.with_suffix(".hack")
    original = b"@2\n\xff"
    source.write_bytes(original)
    output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(FileAccessError, match="not valid UTF-8"):
        assemble(source)

    assert source.read_bytes() == original
    assert output.read_bytes() == _OLD_OUTPUT
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("existing_output", [False, True])
def test_publication_failure_preserves_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    existing_output: bool,
) -> None:
    source = tmp_path / "Add.asm"
    output = source.with_suffix(".hack")
    original = _ADD_SOURCE.encode("ascii")
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)
    failure = OSError("simulated replacement failure")

    def fail_replace(temporary: Path, destination: Path) -> NoReturn:
        assert temporary.read_bytes() == _ADD_EXPECTED
        assert destination == output
        raise failure

    monkeypatch.setattr(os, "replace", fail_replace)

    with pytest.raises(
        FileAccessError, match="simulated replacement failure"
    ) as caught:
        assemble(source)

    assert caught.value.path == output
    assert caught.value.__cause__ is failure
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


def test_output_alias_to_source_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "Add.asm"
    output = source.with_suffix(".hack")
    original = _ADD_SOURCE.encode("ascii")
    source.write_bytes(original)
    output.symlink_to(source.name)

    with pytest.raises(FileAccessError, match="refer to the same file"):
        assemble(source)

    assert output.is_symlink()
    assert source.read_bytes() == output.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_repeated_and_independent_assemblies(tmp_path: Path) -> None:
    first = tmp_path / "Add.asm"
    second = tmp_path / "Single.asm"
    first.write_text(_ADD_SOURCE, encoding="ascii")
    second.write_text("@32767\n", encoding="ascii")
    first_output = assemble(first)
    second_output = assemble(second)

    assert assemble(first) == first_output
    assert first_output.read_bytes() == _ADD_EXPECTED
    assert second_output.read_bytes() == b"0111111111111111\n"
    assert first.read_text(encoding="ascii") == _ADD_SOURCE
    assert second.read_text(encoding="ascii") == "@32767\n"
    assert set(tmp_path.iterdir()) == {first, second, first_output, second_output}


@pytest.mark.parametrize("existing_output", [False, True])
def test_label_beyond_rom_preserves_files(
    tmp_path: Path, existing_output: bool
) -> None:
    source = tmp_path / "Full.asm"
    output = source.with_suffix(".hack")
    original = b"@0\n" * 32768 + b"  (END) // beyond ROM\n"
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(SymbolResolutionError, match="address 32768") as caught:
        assemble(source)

    assert caught.value.path == source
    assert caught.value.line_number == 32769
    assert caught.value.source_text == "  (END) // beyond ROM"
    assert isinstance(caught.value.__cause__, SymbolResolutionError)
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


def test_labels_and_forward_references(tmp_path: Path) -> None:
    source = tmp_path / "Labels.asm"
    original = (
        b"(START)\n@START\n// ignored\n\n"
        b"@END\n(LOOP)\n(ALIAS)\n@LOOP\n@ALIAS\n"
        b"(UNUSED)\n@variable\n(END)\n"
    )
    source.write_bytes(original)

    output = assemble(source)

    assert output.read_bytes() == (
        b"0000000000000000\n"
        b"0000000000000101\n"
        b"0000000000000010\n"
        b"0000000000000010\n"
        b"0000000000010000\n"
    )
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_complete_symbolic_program(tmp_path: Path) -> None:
    source = tmp_path / "Symbols.asm"
    original = (
        b"@counter\nM=1\n@END\n0;JMP\n(LOOP)\n"
        b"@counter\nM=M+1\n(END)\n@LOOP\n0;JMP\n"
        b"@SCREEN\n@KBD\n@SP\n"
    )
    source.write_bytes(original)

    output = assemble(source)
    expected = (
        b"0000000000010000\n"
        b"1110111111001000\n"
        b"0000000000000110\n"
        b"1110101010000111\n"
        b"0000000000010000\n"
        b"1111110111001000\n"
        b"0000000000000100\n"
        b"1110101010000111\n"
        b"0100000000000000\n"
        b"0110000000000000\n"
        b"0000000000000000\n"
    )
    assert output.read_bytes() == expected
    assert assemble(source) == output
    assert output.read_bytes() == expected
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


def test_predefined_references_and_variable_order(tmp_path: Path) -> None:
    source = tmp_path / "Variables.asm"
    original = (
        "".join(f"@R{index}\n" for index in range(16))
        + "@SP\n@LCL\n@ARG\n@THIS\n@THAT\n@SCREEN\n@KBD\n"
        + "@first\n@16\n@16384\n@24576\n@32767\n@second\n"
        + "@first\n@First\n@second\n@screen\n"
    ).encode("ascii")
    source.write_bytes(original)
    expected_addresses = (
        list(range(16))
        + [0, 1, 2, 3, 4, 16384, 24576]
        + [16, 16, 16384, 24576, 32767, 17, 16, 18, 17, 19]
    )

    output = assemble(source)

    expected = "".join(f"{address:016b}\n" for address in expected_addresses)
    assert output.read_bytes() == expected.encode("ascii")
    assert source.read_bytes() == original


@pytest.mark.parametrize("prefix", [b"(LOOP)\n", b"(LOOP)\n@0\n"])
@pytest.mark.parametrize("existing_output", [False, True])
def test_duplicate_label_preserves_files(
    tmp_path: Path, prefix: bytes, existing_output: bool
) -> None:
    source = tmp_path / "Duplicate.asm"
    output = source.with_suffix(".hack")
    original = prefix + b"  (LOOP) // duplicate\n"
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(SymbolConflictError, match="already defined") as caught:
        assemble(source)

    assert caught.value.path == source
    assert caught.value.line_number == prefix.count(b"\n") + 1
    assert caught.value.source_text == "  (LOOP) // duplicate"
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


@pytest.mark.parametrize("extra_references", [False, True])
def test_real_variable_capacity(tmp_path: Path, extra_references: bool) -> None:
    source = tmp_path / "Capacity.asm"
    original = b"(START)\n" + "".join(
        f"@var{index}\n" for index in range(16368)
    ).encode("ascii")
    expected = "".join(f"{address:016b}\n" for address in range(16, 16384)).encode(
        "ascii"
    )
    if extra_references:
        original += b"@var0\n@var16367\n@START\n@SCREEN\n@KBD\n@32767\n"
        expected += (
            b"0000000000010000\n0011111111111111\n0000000000000000\n"
            b"0100000000000000\n0110000000000000\n0111111111111111\n"
        )
    source.write_bytes(original)

    output = assemble(source)

    assert output.read_bytes() == expected
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("existing_output", [False, True])
def test_variable_exhaustion_preserves_files(
    tmp_path: Path, existing_output: bool
) -> None:
    source = tmp_path / "Exhaustion.asm"
    output = source.with_suffix(".hack")
    original = "".join(f"@var{index}\n" for index in range(16368)).encode("ascii")
    original += b"  @extra // exhausted\n"
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(
        SymbolResolutionError, match="variable address space exhausted"
    ) as caught:
        assemble(source)

    assert caught.value.message == (
        "cannot allocate variable 'extra': variable address space exhausted (16-16383)."
    )
    assert caught.value.path == source
    assert caught.value.line_number == 16369
    assert caught.value.source_text == "  @extra // exhausted"
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


def test_symbolic_assemblies_are_independent(tmp_path: Path) -> None:
    first = tmp_path / "First.asm"
    second = tmp_path / "Second.asm"
    first_source = b"(LOOP)\n@counter\n@other\n@LOOP\n"
    second_source = b"@other\n@counter\n@LOOP\n(loop)\n@loop\n"
    first.write_bytes(first_source)
    second.write_bytes(second_source)
    first_expected = b"0000000000010000\n0000000000010001\n0000000000000000\n"
    second_expected = (
        b"0000000000010000\n0000000000010001\n0000000000010010\n0000000000000011\n"
    )

    first_output = assemble(first)
    second_output = assemble(second)

    assert first_output.read_bytes() == first_expected
    assert second_output.read_bytes() == second_expected
    assert assemble(first).read_bytes() == first_expected
    assert first.read_bytes() == first_source
    assert second.read_bytes() == second_source
    assert set(tmp_path.iterdir()) == {first, second, first_output, second_output}
