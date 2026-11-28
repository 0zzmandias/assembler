"""Unit tests for eager parsing of Hack assembly source files."""

import os
from collections.abc import Iterator
from pathlib import Path
from typing import NoReturn

import pytest

from hack_assembler.errors import AssemblerSyntaxError, FileAccessError
from hack_assembler.isa import Comp, Dest, Jump
from hack_assembler.parser import (
    AInstruction,
    CInstruction,
    Instruction,
    LInstruction,
    Parser,
)


@pytest.fixture
def source_file(tmp_path: Path) -> Path:
    return tmp_path / "Program.asm"


@pytest.mark.parametrize(
    "source",
    [
        "",
        "\n",
        "\n\n\n",
        "   \t   ",
        "// comment",
        "// comment\n// another comment\n",
        " \t // comment\n\n\t\n",
        "\ufeff",
    ],
)
def test_empty_and_comment_only_sources(
    source_file: Path,
    source: str,
) -> None:
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == ()


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("@0", 0),
        ("@1", 1),
        ("@21", 21),
        ("@16384", 16384),
        ("@24576", 24576),
        ("@32767", 32767),
        ("@00000", 0),
        ("@00021", 21),
        ("@00032767", 32767),
        ("@ 21", 21),
        ("@\t21", 21),
        ("  @21  ", 21),
        ("@21//comment", 21),
    ],
)
def test_numeric_a_instructions(
    source_file: Path,
    source: str,
    expected: int,
) -> None:
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (AInstruction(1, source, expected),)


@pytest.mark.parametrize(
    "symbol",
    [
        "LOOP",
        "loop",
        "counter",
        "R0",
        "R15",
        "SCREEN",
        "KBD",
        "variable123",
        "_name",
        ".name",
        "$name",
        ":name",
        "_",
        ".",
        "$",
        ":",
        "Module.function$LOOP:0",
    ],
)
def test_symbolic_a_instructions(
    source_file: Path,
    symbol: str,
) -> None:
    source = f"@{symbol}"
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (AInstruction(1, source, symbol),)


def test_symbolic_a_instruction_with_whitespace(
    source_file: Path,
) -> None:
    source = "\t@ \t counter \t // comment"
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (AInstruction(1, source, "counter"),)


@pytest.mark.parametrize(
    ("source", "label"),
    [
        ("(LOOP)", "LOOP"),
        ("(loop)", "loop"),
        ("(END)", "END"),
        ("( LOOP )", "LOOP"),
        ("(\tLOOP\t)", "LOOP"),
        ("(R0)", "R0"),
        ("(SCREEN)", "SCREEN"),
        ("(_name)", "_name"),
        ("(.name)", ".name"),
        ("($name)", "$name"),
        ("(:name)", ":name"),
        ("(Module.function$LOOP:0)", "Module.function$LOOP:0"),
        ("  (LOOP) // comment", "LOOP"),
    ],
)
def test_label_declarations(
    source_file: Path,
    source: str,
    label: str,
) -> None:
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (LInstruction(1, source, label),)


@pytest.mark.parametrize(
    "comp",
    list(Comp),
)
def test_all_canonical_computations(
    source_file: Path,
    comp: Comp,
) -> None:
    source = f"D={comp.value}"
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (CInstruction(1, source, Dest.D, comp, None),)


@pytest.mark.parametrize(
    "dest",
    list(Dest),
)
def test_all_canonical_destinations(
    source_file: Path,
    dest: Dest,
) -> None:
    source = f"{dest.value}=0"
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (
        CInstruction(1, source, dest, Comp.ZERO, None),
    )


@pytest.mark.parametrize(
    "jump",
    list(Jump),
)
def test_all_canonical_jumps(
    source_file: Path,
    jump: Jump,
) -> None:
    source = f"D;{jump.value}"
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (CInstruction(1, source, None, Comp.D, jump),)


@pytest.mark.parametrize(
    ("source", "dest", "comp", "jump"),
    [
        ("0", None, Comp.ZERO, None),
        ("D=M", Dest.D, Comp.M, None),
        ("D;JGT", None, Comp.D, Jump.JGT),
        ("AMD=D+1;JNE", Dest.AMD, Comp.D_PLUS_ONE, Jump.JNE),
        ("DM=M+1", Dest.MD, Comp.M_PLUS_ONE, None),
        ("ADM=D-1", Dest.AMD, Comp.D_MINUS_ONE, None),
        ("D = M + 1", Dest.D, Comp.M_PLUS_ONE, None),
        (
            "\tDM \t= \tM \t+ \t1 ; \tJGT\t",
            Dest.MD,
            Comp.M_PLUS_ONE,
            Jump.JGT,
        ),
        ("D = ! M", Dest.D, Comp.NOT_M, None),
        ("D = - M", Dest.D, Comp.NEG_M, None),
        ("D = - 1", Dest.D, Comp.NEG_ONE, None),
        ("D = M - D", Dest.D, Comp.M_MINUS_D, None),
        ("D = D & A", Dest.D, Comp.D_AND_A, None),
        ("D = D | M", Dest.D, Comp.D_OR_M, None),
        ("0 ; JMP // jump", None, Comp.ZERO, Jump.JMP),
        ("D=M// comment", Dest.D, Comp.M, None),
    ],
)
def test_c_instruction_structures(
    source_file: Path,
    source: str,
    dest: Dest | None,
    comp: Comp,
    jump: Jump | None,
) -> None:
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (CInstruction(1, source, dest, comp, jump),)


def test_destination_aliases_produce_canonical_fields(
    source_file: Path,
) -> None:
    source_file.write_text(
        "MD=M+1\nDM=M+1\nAMD=D-1\nADM=D-1\n",
        encoding="utf-8",
    )

    instructions = tuple(Parser(source_file))

    assert instructions == (
        CInstruction(1, "MD=M+1", Dest.MD, Comp.M_PLUS_ONE, None),
        CInstruction(2, "DM=M+1", Dest.MD, Comp.M_PLUS_ONE, None),
        CInstruction(3, "AMD=D-1", Dest.AMD, Comp.D_MINUS_ONE, None),
        CInstruction(4, "ADM=D-1", Dest.AMD, Comp.D_MINUS_ONE, None),
    )


def test_mixed_instruction_sequence_and_source_context(
    source_file: Path,
) -> None:
    source = (
        "// example program\n"
        "\n"
        "    @00021\n"
        "\tDM = M + 1   // increment  \n"
        "\n"
        "    ( LOOP )\n"
        "    @LOOP\n"
        "    0;JMP"
    )

    source_file.write_text(source, encoding="utf-8")

    expected: tuple[Instruction, ...] = (
        AInstruction(3, "    @00021", 21),
        CInstruction(
            4,
            "\tDM = M + 1   // increment  ",
            Dest.MD,
            Comp.M_PLUS_ONE,
            None,
        ),
        LInstruction(6, "    ( LOOP )", "LOOP"),
        AInstruction(7, "    @LOOP", "LOOP"),
        CInstruction(8, "    0;JMP", None, Comp.ZERO, Jump.JMP),
    )

    assert tuple(Parser(source_file)) == expected


@pytest.mark.parametrize(
    ("source", "expected_message"),
    [
        ("@", "invalid A-instruction operand"),
        ("@-1", "invalid A-instruction operand"),
        ("@+1", "invalid A-instruction operand"),
        ("@0x10", "invalid A-instruction operand"),
        ("@0b10", "invalid A-instruction operand"),
        ("@1.5", "invalid A-instruction operand"),
        ("@1_000", "invalid A-instruction operand"),
        ("@2 1", "invalid A-instruction operand"),
        ("@LO OP", "invalid A-instruction operand"),
        ("@2LOOP", "invalid A-instruction operand"),
        ("@@2", "invalid A-instruction operand"),
        ("@name-1", "invalid A-instruction operand"),
        ("@name/name", "invalid A-instruction operand"),
        ("@2;JMP", "invalid A-instruction operand"),
        ("@2extra", "invalid A-instruction operand"),
        ("@café", "invalid A-instruction operand"),
        ("@１２", "invalid A-instruction operand"),
        ("@١٢", "invalid A-instruction operand"),
        ("@32768", "outside the valid range"),
        ("@65535", "outside the valid range"),
        ("@100000", "outside the valid range"),
        ("@00032768", "outside the valid range"),
        ("(", "malformed label declaration"),
        ("(LOOP", "malformed label declaration"),
        ("(LOOP) extra", "malformed label declaration"),
        ("()", "invalid label symbol"),
        ("( )", "invalid label symbol"),
        ("(123)", "invalid label symbol"),
        ("(2LOOP)", "invalid label symbol"),
        ("(LO OP)", "invalid label symbol"),
        ("((LOOP))", "invalid label symbol"),
        ("(LOOP)(END)", "invalid label symbol"),
        ("(LOOP))", "invalid label symbol"),
        ("(LOOP-NEXT)", "invalid label symbol"),
        ("(café)", "invalid label symbol"),
        ("=D", "missing destination mnemonic"),
        ("D=", "missing computation mnemonic"),
        (";JMP", "missing computation mnemonic"),
        ("D;", "missing jump mnemonic"),
        ("D=;JMP", "missing computation mnemonic"),
        ("D=M;", "missing jump mnemonic"),
        ("D==M", "repeated delimiter"),
        ("D=M;;JMP", "repeated delimiter"),
        ("D=M=A", "repeated delimiter"),
        ("D;JMP;JNE", "repeated delimiter"),
        ("D;JMP=M", "destination delimiter must precede"),
        ("D M=M+1", "invalid destination mnemonic"),
        ("DA=0", "invalid destination mnemonic"),
        ("MA=0", "invalid destination mnemonic"),
        ("DMA=0", "invalid destination mnemonic"),
        ("MAD=0", "invalid destination mnemonic"),
        ("MDA=0", "invalid destination mnemonic"),
        ("DAM=0", "invalid destination mnemonic"),
        ("md=0", "invalid destination mnemonic"),
        ("X=D", "invalid destination mnemonic"),
        ("D=M+2", "invalid computation mnemonic"),
        ("D=M+D", "invalid computation mnemonic"),
        ("D=A+D", "invalid computation mnemonic"),
        ("D=D*D", "invalid computation mnemonic"),
        ("D=D / M", "invalid computation mnemonic"),
        ("D=1 0", "invalid computation mnemonic"),
        ("D=D M", "invalid computation mnemonic"),
        ("D=D++1", "invalid computation mnemonic"),
        ("D=- -1", "invalid computation mnemonic"),
        ("D=0x1", "invalid computation mnemonic"),
        ("D=m", "invalid computation mnemonic"),
        ("D=２", "invalid computation mnemonic"),
        ("D=M extra", "invalid computation mnemonic"),
        ("0; J M P", "invalid jump mnemonic"),
        ("D;JNZ", "invalid jump mnemonic"),
        ("D;jmp", "invalid jump mnemonic"),
        ("D;JMP extra", "invalid jump mnemonic"),
    ],
)
def test_malformed_instructions(
    source_file: Path,
    source: str,
    expected_message: str,
) -> None:
    original_line = f"    {source} // invalid instruction"

    source_file.write_text(
        f"// first line\n\n{original_line}\n",
        encoding="utf-8",
    )

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    error = caught.value

    assert expected_message in error.message
    assert error.path == source_file
    assert error.line_number == 3
    assert error.source_text == original_line


@pytest.mark.parametrize(
    ("significant_digits", "expected"),
    [
        ("0", 0),
        ("21", 21),
        ("32767", 32767),
    ],
)
def test_long_decimal_addresses_with_leading_zeros(
    source_file: Path,
    significant_digits: str,
    expected: int,
) -> None:
    source = "@" + "0" * 10000 + significant_digits
    source_file.write_text(source, encoding="utf-8")

    assert tuple(Parser(source_file)) == (AInstruction(1, source, expected),)


def test_excessively_long_out_of_range_address(
    source_file: Path,
) -> None:
    source = "@" + "9" * 10000
    source_file.write_text(source, encoding="utf-8")

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    assert "outside the valid range" in caught.value.message
    assert caught.value.path == source_file
    assert caught.value.line_number == 1
    assert caught.value.source_text == source


def test_long_zero_padded_out_of_range_address(
    source_file: Path,
) -> None:
    source = "@" + "0" * 10000 + "32768"
    source_file.write_text(source, encoding="utf-8")

    with pytest.raises(
        AssemblerSyntaxError,
        match="outside the valid range",
    ):
        Parser(source_file)


@pytest.mark.parametrize(
    "line_ending",
    [
        "\n",
        "\r\n",
        "\r",
    ],
    ids=["LF", "CRLF", "CR"],
)
@pytest.mark.parametrize(
    "final_terminator",
    [False, True],
)
def test_source_line_endings(
    source_file: Path,
    line_ending: str,
    final_terminator: bool,
) -> None:
    source = line_ending.join(["@2", "D=A", "(END)", "0;JMP"])

    if final_terminator:
        source += line_ending

    source_file.write_bytes(source.encode("utf-8"))

    assert tuple(Parser(source_file)) == (
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
        LInstruction(3, "(END)", "END"),
        CInstruction(4, "0;JMP", None, Comp.ZERO, Jump.JMP),
    )


def test_mixed_line_endings(
    source_file: Path,
) -> None:
    source_file.write_bytes(b"@2\r\nD=A\r(END)\n0;JMP")

    assert tuple(Parser(source_file)) == (
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
        LInstruction(3, "(END)", "END"),
        CInstruction(4, "0;JMP", None, Comp.ZERO, Jump.JMP),
    )


def test_utf8_bom_and_unicode_comments(
    source_file: Path,
) -> None:
    source = "@2 // comentário\nD=A"
    source_file.write_bytes(source.encode("utf-8-sig"))

    assert tuple(Parser(source_file)) == (
        AInstruction(1, "@2 // comentário", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
    )


def test_embedded_bom_is_not_a_valid_symbol(
    source_file: Path,
) -> None:
    source_file.write_text(
        "@2\n@\ufeffLOOP",
        encoding="utf-8",
    )

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    assert caught.value.line_number == 2
    assert caught.value.source_text == "@\ufeffLOOP"


def test_missing_source_file(
    source_file: Path,
) -> None:
    with pytest.raises(FileAccessError) as caught:
        Parser(source_file)

    assert caught.value.message == "file not found."
    assert caught.value.path == source_file
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert isinstance(caught.value.__cause__, FileNotFoundError)


def test_directory_cannot_be_parsed_as_file(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileAccessError) as caught:
        Parser(tmp_path)

    assert caught.value.message == "unable to read file: source is not a regular file."
    assert caught.value.path == tmp_path
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert caught.value.__cause__ is None


@pytest.mark.parametrize("via_symlink", [False, True])
def test_fifo_is_rejected_before_opening(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    via_symlink: bool,
) -> None:
    fifo = source_file.with_name("Pipe.asm") if via_symlink else source_file
    os.mkfifo(fifo)
    if via_symlink:
        source_file.symlink_to(fifo.name)

    def fail_open(
        self: Path,
        *args: object,
        **kwargs: object,
    ) -> NoReturn:
        pytest.fail("non-regular source must not be opened")

    monkeypatch.setattr(Path, "open", fail_open)

    with pytest.raises(FileAccessError, match="source is not a regular file") as caught:
        Parser(source_file)

    assert caught.value.path == source_file
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert fifo.is_fifo()
    assert source_file.is_symlink() == via_symlink


def test_symlink_to_regular_source(source_file: Path) -> None:
    target = source_file.with_name("Target.asm")
    original = b"@2\nD=A\n"
    target.write_bytes(original)
    source_file.symlink_to(target.name)

    assert tuple(Parser(source_file)) == (
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
    )
    assert source_file.is_symlink()
    assert target.read_bytes() == original


def test_dangling_source_symlink(source_file: Path) -> None:
    source_file.symlink_to("Missing.asm")

    with pytest.raises(FileAccessError, match="file not found") as caught:
        Parser(source_file)

    assert caught.value.path == source_file
    assert isinstance(caught.value.__cause__, FileNotFoundError)
    assert source_file.is_symlink()


@pytest.mark.parametrize("invalid_name", ["Invalid\x00.asm", "Invalid\ud800.asm"])
def test_invalid_source_path(tmp_path: Path, invalid_name: str) -> None:
    source = tmp_path / invalid_name

    with pytest.raises(FileAccessError, match="invalid source path") as caught:
        Parser(source)

    assert caught.value.path == source
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert isinstance(caught.value.__cause__, ValueError)
    assert not list(tmp_path.iterdir())


def test_invalid_utf8_source(
    source_file: Path,
) -> None:
    source_file.write_bytes(b"@2\nD=A\n\xff")

    with pytest.raises(FileAccessError) as caught:
        Parser(source_file)

    assert caught.value.message == "source file is not valid UTF-8."
    assert caught.value.path == source_file
    assert isinstance(caught.value.__cause__, UnicodeDecodeError)


@pytest.mark.parametrize("operation", ["stat", "open"])
def test_read_failure_without_strerror(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    source_file.write_text("@2", encoding="utf-8")

    def fail_access(
        self: Path,
        *args: object,
        **kwargs: object,
    ) -> NoReturn:
        raise OSError("simulated read failure")

    monkeypatch.setattr(Path, operation, fail_access)

    with pytest.raises(FileAccessError) as caught:
        Parser(source_file)

    assert "simulated read failure" in caught.value.message
    assert caught.value.path == source_file
    assert isinstance(caught.value.__cause__, OSError)


def test_parser_does_not_modify_source(
    source_file: Path,
) -> None:
    original_bytes = b"\xef\xbb\xbf@0002\r\nD=A // comment\r\n"
    source_file.write_bytes(original_bytes)

    tuple(Parser(source_file))

    assert source_file.read_bytes() == original_bytes


def test_parsing_is_eager(
    source_file: Path,
) -> None:
    source_file.write_text(
        "@2\nD=A\nD=M+2\n",
        encoding="utf-8",
    )

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    assert caught.value.line_number == 3


def test_first_identified_syntax_error_is_reported(
    source_file: Path,
) -> None:
    source_file.write_text(
        "@2\nD=M+2\n@32768\n",
        encoding="utf-8",
    )

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    assert caught.value.line_number == 2
    assert caught.value.source_text == "D=M+2"
    assert "invalid computation mnemonic" in caught.value.message


def test_parser_recognizes_symbols_without_resolving_them(
    source_file: Path,
) -> None:
    source_file.write_text(
        "@counter\n(LOOP)\n@LOOP\n@R0\n(LOOP)\n(SCREEN)\n",
        encoding="utf-8",
    )

    assert tuple(Parser(source_file)) == (
        AInstruction(1, "@counter", "counter"),
        LInstruction(2, "(LOOP)", "LOOP"),
        AInstruction(3, "@LOOP", "LOOP"),
        AInstruction(4, "@R0", "R0"),
        LInstruction(5, "(LOOP)", "LOOP"),
        LInstruction(6, "(SCREEN)", "SCREEN"),
    )


def test_parser_supports_independent_iterators(
    source_file: Path,
) -> None:
    source_file.write_text("@2\nD=A\n", encoding="utf-8")

    parser = Parser(source_file)

    first = iter(parser)
    second = iter(parser)

    assert first is not second

    expected_first = AInstruction(1, "@2", 2)
    expected_second = CInstruction(2, "D=A", Dest.D, Comp.A, None)

    assert next(first) == expected_first
    assert next(first) == expected_second
    assert next(second) == expected_first

    with pytest.raises(StopIteration):
        next(first)

    assert next(second) == expected_second

    with pytest.raises(StopIteration):
        next(second)

    assert tuple(parser) == (expected_first, expected_second)


def test_parser_reuses_parsed_instruction_objects(
    source_file: Path,
) -> None:
    source_file.write_text("@2\nD=A\n", encoding="utf-8")

    parser = Parser(source_file)

    first_pass = tuple(parser)
    second_pass = tuple(parser)

    assert first_pass == second_pass

    for first, second in zip(first_pass, second_pass, strict=True):
        assert first is second


def test_parser_does_not_reread_source(
    source_file: Path,
) -> None:
    source_file.write_text("@2\nD=A\n", encoding="utf-8")

    parser = Parser(source_file)

    source_file.unlink()

    assert tuple(parser) == (
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
    )

    assert tuple(parser) == (
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=A", Dest.D, Comp.A, None),
    )


def test_parser_instances_are_independent(
    tmp_path: Path,
) -> None:
    first_path = tmp_path / "First.asm"
    second_path = tmp_path / "Second.asm"

    first_path.write_text("@2", encoding="utf-8")
    second_path.write_text("@LOOP\n(LOOP)", encoding="utf-8")

    first_parser = Parser(first_path)
    second_parser = Parser(second_path)

    assert tuple(first_parser) == (AInstruction(1, "@2", 2),)

    assert tuple(second_parser) == (
        AInstruction(1, "@LOOP", "LOOP"),
        LInstruction(2, "(LOOP)", "LOOP"),
    )


def test_parser_is_not_its_own_iterator(
    source_file: Path,
) -> None:
    source_file.write_text("@2", encoding="utf-8")

    parser = Parser(source_file)

    assert isinstance(iter(parser), Iterator)
    assert not isinstance(parser, Iterator)
    assert not hasattr(parser, "__next__")
    assert not hasattr(parser, "advance")
    assert not hasattr(parser, "hasMoreInstructions")


@pytest.mark.parametrize(
    "gap",
    [" " * 16000, "\t" * 16000, " \t" * 8000],
    ids=["spaces", "tabs", "mixed"],
)
@pytest.mark.parametrize(
    ("template", "comp"),
    [
        ("!{gap}M", Comp.NOT_M),
        ("-{gap}M", Comp.NEG_M),
        ("D{gap}+{gap}M", Comp.D_PLUS_M),
        ("M{gap}-{gap}D", Comp.M_MINUS_D),
        ("D{gap}&{gap}A", Comp.D_AND_A),
        ("D{gap}|{gap}M", Comp.D_OR_M),
    ],
)
def test_long_computation_whitespace_is_normalized(
    source_file: Path,
    gap: str,
    template: str,
    comp: Comp,
) -> None:
    expression = template.format(gap=gap)
    source = f"\tD = {expression} ; JNE // valid computation"
    source_file.write_text(f"// first line\n\n{source}\n", encoding="utf-8")

    assert tuple(Parser(source_file)) == (
        CInstruction(3, source, Dest.D, comp, Jump.JNE),
    )


@pytest.mark.parametrize(
    "gap",
    [" " * 16000, "\t" * 16000, " \t" * 8000],
    ids=["spaces", "tabs", "mixed"],
)
@pytest.mark.parametrize(
    ("template", "normalized_template"),
    [
        ("D{gap}M", "D{gap}M"),
        ("1{gap}0", "1{gap}0"),
        ("D{gap}M + 1", "D{gap}M+1"),
        ("D +{gap}+ 1", "D++1"),
    ],
)
def test_long_invalid_computations_preserve_diagnostics(
    source_file: Path,
    gap: str,
    template: str,
    normalized_template: str,
) -> None:
    expression = template.format(gap=gap)
    normalized = normalized_template.format(gap=gap)
    source = f"\tD = {expression} ; JNE // invalid computation"
    source_file.write_text(f"// first line\n\n{source}\n", encoding="utf-8")

    with pytest.raises(AssemblerSyntaxError) as caught:
        Parser(source_file)

    error = caught.value

    assert error.message == f"invalid computation mnemonic '{normalized}'."
    assert error.path == source_file
    assert error.line_number == 3
    assert error.source_text == source
    assert isinstance(error.__cause__, AssemblerSyntaxError)
