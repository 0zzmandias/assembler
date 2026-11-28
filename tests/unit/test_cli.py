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
