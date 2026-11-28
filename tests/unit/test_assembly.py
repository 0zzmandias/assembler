"""Unit tests for assembly coordination and Stage 1 restrictions."""

from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

import pytest

from hack_assembler.errors import AssemblyError, EncodingError, FileAccessError
from hack_assembler.isa import Comp, Dest, Jump
from hack_assembler.main import assembly
from hack_assembler.main.assembly import assemble


@pytest.fixture
def source_file(tmp_path: Path) -> Path:
    return tmp_path / "Program.asm"


def test_encoding_order_and_single_publication(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source_file.write_text("@2\nD=A\n@3\nD=D+A\n", encoding="utf-8")
    events: list[object] = []
    output = source_file.with_suffix(".hack")
    expected_words = (
        "0000000000000010",
        "1110110000010000",
        "0000000000000011",
        "1110000010010000",
    )

    def record_a(address: int) -> str:
        events.append(address)
        return f"{address:016b}"

    def record_c(dest: Dest | None, comp: Comp, jump: Jump | None) -> str:
        events.append((dest, comp, jump))
        return expected_words[1] if comp is Comp.A else expected_words[3]

    def record_publication(path: Path, words: Sequence[str]) -> Path:
        assert path == source_file
        assert tuple(words) == expected_words
        events.append("publish")
        return output

    monkeypatch.setattr(assembly, "encode_a", record_a)
    monkeypatch.setattr(assembly, "encode_c", record_c)
    monkeypatch.setattr(assembly, "write_output", record_publication)

    assert assemble(source_file) == output
    assert events == [
        2,
        (Dest.D, Comp.A, None),
        3,
        (Dest.D, Comp.D_PLUS_A, None),
        "publish",
    ]
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("instruction", "message"),
    [
        ("@counter", "symbolic references"),
        ("@LOOP", "symbolic references"),
        ("@R0", "symbolic references"),
        ("@SCREEN", "symbolic references"),
        ("@KBD", "symbolic references"),
        ("(LOOP)", "label declarations"),
        ("(SCREEN)", "label declarations"),
    ],
)
def test_stage_one_restrictions(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    instruction: str,
    message: str,
) -> None:
    original_line = f"  {instruction} // unsupported"
    source_file.write_text(f"// comment\n@2\n{original_line}\n", encoding="utf-8")

    def unexpected_publication(path: Path, words: Sequence[str]) -> NoReturn:
        pytest.fail("assembly must not publish an unsupported program")

    monkeypatch.setattr(assembly, "write_output", unexpected_publication)

    with pytest.raises(AssemblyError, match=message) as caught:
        assemble(source_file)

    assert caught.value.path == source_file
    assert caught.value.line_number == 3
    assert caught.value.source_text == original_line


@pytest.mark.parametrize(
    ("encoder", "instruction"),
    [("encode_a", "@2"), ("encode_c", "D=A")],
)
def test_encoding_failure_preserves_cause_and_context(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    encoder: str,
    instruction: str,
) -> None:
    original_line = f"  {instruction} // original"
    source_file.write_text(f"\n// comment\n{original_line}\n", encoding="utf-8")
    failure = EncodingError("simulated encoding failure")

    def fail_encoding(*args: object) -> NoReturn:
        raise failure

    def unexpected_publication(path: Path, words: Sequence[str]) -> NoReturn:
        pytest.fail("encoding failure must prevent publication")

    monkeypatch.setattr(assembly, encoder, fail_encoding)
    monkeypatch.setattr(assembly, "write_output", unexpected_publication)

    with pytest.raises(EncodingError, match=failure.message) as caught:
        assemble(source_file)

    assert caught.value is not failure
    assert caught.value.__cause__ is failure
    assert caught.value.path == source_file
    assert caught.value.line_number == 3
    assert caught.value.source_text == original_line


def test_publication_error_is_propagated(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source_file.write_text("@2\n", encoding="utf-8")
    failure = FileAccessError("simulated publication failure", path=source_file)

    def fail_publication(path: Path, words: Sequence[str]) -> NoReturn:
        assert path == source_file
        assert tuple(words) == ("0000000000000010",)
        raise failure

    monkeypatch.setattr(assembly, "write_output", fail_publication)

    with pytest.raises(FileAccessError) as caught:
        assemble(source_file)

    assert caught.value is failure


def test_unexpected_programming_error_is_not_hidden(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source_file.write_text("@2\n", encoding="utf-8")
    failure = RuntimeError("simulated programming error")

    def fail_encoding(address: int) -> NoReturn:
        raise failure

    monkeypatch.setattr(assembly, "encode_a", fail_encoding)

    with pytest.raises(RuntimeError) as caught:
        assemble(source_file)

    assert caught.value is failure
    assert not source_file.with_suffix(".hack").exists()
