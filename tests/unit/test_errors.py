"""Unit tests for the shared assembler exception hierarchy."""

from pathlib import Path

import pytest

from hack_assembler.errors import (
    AssemblerError,
    AssemblerSyntaxError,
    AssemblyError,
    EncodingError,
    FileAccessError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        AssemblerError,
        AssemblerSyntaxError,
        EncodingError,
        AssemblyError,
        FileAccessError,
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
    }

    assert len(error_types) == 4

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
