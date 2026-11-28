"""Unit tests for command-line arguments, delegation and diagnostics."""

import sys
from pathlib import Path
from typing import NoReturn

import pytest

from hack_assembler.errors import (
    AssemblerError,
    AssemblerSyntaxError,
    AssemblyError,
    EncodingError,
    FileAccessError,
    SymbolConflictError,
    SymbolResolutionError,
)
from hack_assembler.main import cli
from hack_assembler.main.cli import main


@pytest.mark.parametrize("argument", ["Program.asm", "some.dir/My Program.asm"])
def test_successful_delegation(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argument: str,
) -> None:
    calls: list[Path] = []

    def record_assembly(path: Path) -> Path:
        calls.append(path)
        return path.with_suffix(".hack")

    monkeypatch.setattr(cli, "assemble", record_assembly)

    assert main([argument]) == 0
    assert calls == [Path(argument)]
    assert capsys.readouterr() == ("", "")


def test_default_arguments_from_sys_argv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[Path] = []

    def record_assembly(path: Path) -> Path:
        calls.append(path)
        return path.with_suffix(".hack")

    monkeypatch.setattr(sys, "argv", ["assembler", "Program.asm"])
    monkeypatch.setattr(cli, "assemble", record_assembly)

    assert main() == 0
    assert calls == [Path("Program.asm")]


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    flag: str,
) -> None:
    def unexpected_assembly(path: Path) -> NoReturn:
        pytest.fail("help must not invoke assembly")

    monkeypatch.setattr(cli, "assemble", unexpected_assembly)

    with pytest.raises(SystemExit) as caught:
        main([flag])

    assert caught.value.code == 0
    captured = capsys.readouterr()
    assert "usage: assembler" in captured.out
    assert "SOURCE.asm" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ([], "required"),
        (["One.asm", "Two.asm"], "unrecognized arguments"),
        (["--unknown", "Program.asm"], "unrecognized arguments"),
        (["--he", "Program.asm"], "unrecognized arguments"),
        (["Program.txt"], "must have the .asm extension"),
        (["Program"], "must have the .asm extension"),
        (["Program.ASM"], "must have the .asm extension"),
        (["Program.asm.txt"], "must have the .asm extension"),
    ],
)
def test_incorrect_usage(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: list[str],
    message: str,
) -> None:
    def unexpected_assembly(path: Path) -> NoReturn:
        pytest.fail("incorrect usage must not invoke assembly")

    monkeypatch.setattr(cli, "assemble", unexpected_assembly)

    with pytest.raises(SystemExit) as caught:
        main(arguments)

    assert caught.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "usage: assembler" in captured.err
    assert message in captured.err


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            AssemblerSyntaxError(
                "invalid computation.",
                path=Path("Program.asm"),
                line_number=3,
                source_text="  D=M+2 // invalid",
            ),
            "Program.asm:3: error: invalid computation.\n      D=M+2 // invalid\n",
        ),
        (
            AssemblyError("program exceeds ROM capacity.", line_number=1),
            "Program.asm:1: error: program exceeds ROM capacity.\n",
        ),
        (
            SymbolConflictError(
                "symbol 'SP' is already defined at address 0.",
                line_number=3,
                source_text="(SP)",
            ),
            "Program.asm:3: error: symbol 'SP' is already defined at address 0.\n"
            "    (SP)\n",
        ),
        (
            SymbolResolutionError("variable address space exhausted.", line_number=4),
            "Program.asm:4: error: variable address space exhausted.\n",
        ),
        (
            EncodingError("invalid encoding.", line_number=2),
            "Program.asm:2: error: invalid encoding.\n",
        ),
        (
            FileAccessError("unable to publish.", path=Path("Program.hack")),
            "Program.hack: error: unable to publish.\n",
        ),
        (
            AssemblerError("expected failure."),
            "Program.asm: error: expected failure.\n",
        ),
        (
            AssemblerSyntaxError("empty source context.", source_text=""),
            "Program.asm: error: empty source context.\n    \n",
        ),
    ],
)
def test_expected_processing_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: AssemblerError,
    expected: str,
) -> None:
    def fail_assembly(path: Path) -> NoReturn:
        assert path == Path("Program.asm")
        raise error

    monkeypatch.setattr(cli, "assemble", fail_assembly)

    assert main(["Program.asm"]) == 1
    assert capsys.readouterr() == ("", expected)


@pytest.mark.parametrize(
    ("unsafe", "escaped"),
    [
        ("\x00", r"\x00"),
        ("\x07", r"\x07"),
        ("\x08", r"\x08"),
        ("\n", r"\n"),
        ("\r", r"\r"),
        ("\x1b[31m", r"\x1b[31m"),
        ("\x7f", r"\x7f"),
        ("\x9b", r"\x9b"),
        ("\u202e", r"\u202e"),
        ("\u2066", r"\u2066"),
        ("\udcff", r"\udcff"),
        ("\u2028", r"\u2028"),
        ("\u2029", r"\u2029"),
    ],
)
@pytest.mark.parametrize("explicit_path", [False, True])
def test_unsafe_diagnostic_characters_are_escaped(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    unsafe: str,
    escaped: str,
    explicit_path: bool,
) -> None:
    source = Path(f"Input{unsafe}.asm")
    error_path = Path(f"Output{unsafe}.hack") if explicit_path else None
    message = f"invalid {unsafe} mnemonic."
    source_text = f"\tD={unsafe} // comentário"
    error = AssemblerSyntaxError(
        message, path=error_path, line_number=3, source_text=source_text
    )

    def fail_assembly(path: Path) -> NoReturn:
        assert path == source
        raise error

    monkeypatch.setattr(cli, "assemble", fail_assembly)

    assert main([str(source)]) == 1
    location = f"Output{escaped}.hack" if explicit_path else f"Input{escaped}.asm"
    assert capsys.readouterr() == (
        "",
        f"{location}:3: error: invalid {escaped} mnemonic.\n"
        f"    \tD={escaped} // comentário\n",
    )
    assert error.path == error_path
    assert error.message == message
    assert error.line_number == 3
    assert error.source_text == source_text
    assert str(error) == message


def test_diagnostic_preserves_unicode_and_literal_escapes(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = Path("Análise 漢字.asm")
    message = r"símbolo inválido β 😀 \x1b"
    source_text = "\t  D=β // ação 😀\u00a0"
    error = AssemblerSyntaxError(message, path=path, source_text=source_text)

    def fail_assembly(source: Path) -> NoReturn:
        raise error

    monkeypatch.setattr(cli, "assemble", fail_assembly)

    assert main([str(path)]) == 1
    assert capsys.readouterr() == (
        "",
        f"{path}: error: {message}\n    {source_text}\n",
    )


def test_tabs_are_escaped_outside_source_context(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    error = AssemblerError("invalid\tmessage", path=Path("Tab\t.asm"))

    def fail_assembly(path: Path) -> NoReturn:
        raise error

    monkeypatch.setattr(cli, "assemble", fail_assembly)

    assert main(["Program.asm"]) == 1
    assert capsys.readouterr() == ("", "Tab\\t.asm: error: invalid\\tmessage\n")


def test_usage_error_escapes_external_arguments(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def unexpected_assembly(path: Path) -> NoReturn:
        pytest.fail("incorrect usage must not invoke assembly")

    monkeypatch.setattr(cli, "assemble", unexpected_assembly)

    with pytest.raises(SystemExit) as caught:
        main(["Program.asm", "extra\x1b[31m\n\u202e"])

    assert caught.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "usage: assembler [-h] SOURCE.asm\n"
        "assembler: error: unrecognized arguments: extra\\x1b[31m\\n\\u202e\n"
    )


def test_unexpected_error_is_not_hidden(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    failure = RuntimeError("simulated internal defect")

    def fail_assembly(path: Path) -> NoReturn:
        raise failure

    monkeypatch.setattr(cli, "assemble", fail_assembly)

    with pytest.raises(RuntimeError) as caught:
        main(["Program.asm"])

    assert caught.value is failure
    assert capsys.readouterr() == ("", "")
