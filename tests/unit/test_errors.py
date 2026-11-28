"""Unit tests for the shared assembler exception hierarchy."""

from pathlib import Path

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


@pytest.mark.parametrize(
    "error_type",
    [
        AssemblerError,
        AssemblerSyntaxError,
        EncodingError,
        AssemblyError,
        FileAccessError,
        SymbolConflictError,
        SymbolResolutionError,
    ],
)
def test_error_without_source_context(
    error_type: type[AssemblerError],
) -> None:
    error = error_type("example failure")

    assert error.message == "example failure"
    assert str(error) == "example failure"
    assert error.args == ("example failure",)
    assert error.path is None
    assert error.line_number is None
    assert error.source_text is None


@pytest.mark.parametrize(
    "error_type",
    [
        AssemblerError,
        AssemblerSyntaxError,
        EncodingError,
        AssemblyError,
        FileAccessError,
        SymbolConflictError,
        SymbolResolutionError,
    ],
)
def test_error_with_complete_source_context(
    error_type: type[AssemblerError],
) -> None:
    path = Path("programs/Example.asm")
    source_text = "    D = M + 2  // invalid computation"

    error = error_type(
        "invalid instruction",
        path=path,
        line_number=17,
        source_text=source_text,
    )

    assert error.message == "invalid instruction"
    assert str(error) == "invalid instruction"
    assert error.path == path
    assert error.line_number == 17
    assert error.source_text == source_text


def test_error_with_file_context_only() -> None:
    path = Path("Missing.asm")

    error = FileAccessError(
        "file not found",
        path=path,
    )

    assert error.path == path
    assert error.line_number is None
    assert error.source_text is None


def test_error_with_line_context_without_path() -> None:
    error = AssemblerSyntaxError(
        "invalid computation",
        line_number=1,
        source_text="D=M+2",
    )

    assert error.path is None
    assert error.line_number == 1
    assert error.source_text == "D=M+2"


def test_empty_source_text_is_preserved() -> None:
    error = AssemblerSyntaxError(
        "example failure",
        line_number=1,
        source_text="",
    )

    assert error.source_text == ""


@pytest.mark.parametrize(
    "error_type",
    [
        AssemblerSyntaxError,
        EncodingError,
        AssemblyError,
        FileAccessError,
        SymbolConflictError,
        SymbolResolutionError,
    ],
)
def test_specialized_errors_can_be_caught_by_base_type(
    error_type: type[AssemblerError],
) -> None:
    with pytest.raises(AssemblerError) as caught:
        raise error_type("example failure")

    assert type(caught.value) is error_type
    assert caught.value.message == "example failure"


def test_base_error_inherits_from_exception() -> None:
    assert issubclass(AssemblerError, Exception)


def test_specialized_errors_are_distinct() -> None:
    error_types = {
        AssemblerSyntaxError,
        EncodingError,
        AssemblyError,
        FileAccessError,
        SymbolConflictError,
        SymbolResolutionError,
    }

    assert len(error_types) == 6

    for error_type in error_types:
        assert error_type is not AssemblerError
        assert issubclass(error_type, AssemblerError)


def test_error_preserves_explicit_exception_cause() -> None:
    original_error = OSError("permission denied")

    with pytest.raises(FileAccessError) as caught:
        raise FileAccessError(
            "unable to access file",
            path=Path("Example.asm"),
        ) from original_error

    assert caught.value.__cause__ is original_error
    assert caught.value.path == Path("Example.asm")


@pytest.mark.parametrize(
    "error_type",
    [SymbolConflictError, SymbolResolutionError],
)
def test_symbol_errors_specialize_assembly_error(
    error_type: type[AssemblyError],
) -> None:
    with pytest.raises(AssemblyError) as caught:
        raise error_type("symbol failure")

    assert type(caught.value) is error_type


@pytest.mark.parametrize(
    "error_type",
    [SymbolConflictError, SymbolResolutionError],
)
def test_symbol_errors_preserve_context_and_cause(
    error_type: type[AssemblyError],
) -> None:
    original = error_type("symbol failure")
    path = Path("Example.asm")

    with pytest.raises(AssemblyError) as caught:
        raise error_type(
            original.message,
            path=path,
            line_number=3,
            source_text="@counter",
        ) from original

    assert type(caught.value) is error_type
    assert caught.value.message == original.message
    assert caught.value.path == path
    assert caught.value.line_number == 3
    assert caught.value.source_text == "@counter"
    assert caught.value.__cause__ is original
    assert original.path is None
