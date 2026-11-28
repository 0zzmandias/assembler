"""Integration tests for complete symbol-free assembly through the Python API."""

import os
from pathlib import Path
from typing import NoReturn

import pytest

from hack_assembler.errors import (
    AssemblerError,
    AssemblerSyntaxError,
    AssemblyError,
    FileAccessError,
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


@pytest.mark.parametrize("original", [b"", b"\n // comment\r\n\t\n", b"\xef\xbb\xbf"])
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
        ("@counter", AssemblyError, "symbolic references"),
        ("(LOOP)", AssemblyError, "label declarations"),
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


def test_eager_syntax_analysis_precedes_stage_restrictions(tmp_path: Path) -> None:
    source = tmp_path / "Invalid.asm"
    source.write_text("@counter\nD=M+2\n", encoding="utf-8")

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
