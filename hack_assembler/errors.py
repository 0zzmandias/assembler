"""Shared exception hierarchy for the Hack assembler."""

from pathlib import Path


class AssemblerError(Exception):
    """Base exception for expected assembler failures.

    An error may carry source information when that context is available.
    Formatting and displaying diagnostics are responsibilities of the CLI.

    Attributes:
        message: Human-readable description of the failure.
        path: Path associated with the failure, if available.
        line_number: One-based physical source line, if available.
        source_text: Original source line without its line terminator,
            if available.
    """

    def __init__(
        self,
        message: str,
        *,
        path: Path | None = None,
        line_number: int | None = None,
        source_text: str | None = None,
    ) -> None:
        """Initialize an error with optional source context.

        Args:
            message: Description of the failure.
            path: Associated file path.
            line_number: One-based physical source line.
            source_text: Original source line.
        """
        super().__init__(message)

        self.message = message
        self.path = path
        self.line_number = line_number
        self.source_text = source_text


class AssemblerSyntaxError(AssemblerError):
    """Indicate malformed or invalid Hack assembly syntax."""


class EncodingError(AssemblerError):
    """Indicate an invalid instruction encoding request."""


class AssemblyError(AssemblerError):
    """Indicate a failure while assembling parsed instructions."""


class SymbolConflictError(AssemblyError):
    """Indicate an attempt to register an already defined symbol."""


class SymbolResolutionError(AssemblyError):
    """Indicate a missing symbol, invalid symbol address, or allocation failure."""


class FileAccessError(AssemblerError):
    """Indicate a failure while accessing or publishing a file."""
