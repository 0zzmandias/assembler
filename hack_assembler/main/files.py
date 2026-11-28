"""Publish complete Hack machine code through atomic file replacement."""

import os
from collections.abc import Sequence
from pathlib import Path
from stat import S_ISREG
from tempfile import NamedTemporaryFile

from hack_assembler.errors import FileAccessError


def write_output(source_path: Path, words: Sequence[str]) -> Path:
    """Publish already encoded instructions beside their source file.

    Args:
        source_path: Path to the original assembly source file.
        words: Complete sequence of validated 16-bit binary instructions.

    Returns:
        Path to the published Hack machine code file.

    Raises:
        FileAccessError: If the source path is invalid, the source or an
            existing destination resolves to a non-regular file, source and
            destination refer to the same file, or an expected filesystem
            operation fails.
    """
    output_path = _validate_paths(source_path)

    payload = "".join(f"{word}\n" for word in words).encode("ascii")
    temporary_path: Path | None = None

    try:
        with NamedTemporaryFile(
            mode="wb",
            dir=output_path.parent,
            prefix=".hack-assembler-",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)

            if temporary.write(payload) != len(payload):
                raise OSError("incomplete temporary file write")

        os.replace(temporary_path, output_path)
        temporary_path = None

    except OSError as error:
        detail = error.strerror or str(error)
        raise FileAccessError(
            f"unable to publish output: {detail}.",
            path=output_path,
        ) from error

    finally:
        if temporary_path is not None:
            _remove_temporary(temporary_path)

    return output_path


def _validate_paths(source_path: Path) -> Path:
    try:
        source_stat = source_path.stat()
    except ValueError as error:
        raise FileAccessError("invalid source path.", path=source_path) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileAccessError(
            f"unable to inspect source file: {detail}.",
            path=source_path,
        ) from error

    if not S_ISREG(source_stat.st_mode):
        raise FileAccessError(
            "unable to publish output: source is not a regular file.",
            path=source_path,
        )

    output_path = source_path.with_suffix(".hack")
    try:
        output_stat = output_path.stat()
    except FileNotFoundError:
        return output_path
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileAccessError(
            f"unable to inspect output file: {detail}.",
            path=output_path,
        ) from error

    if os.path.samestat(source_stat, output_stat):
        raise FileAccessError(
            "source and output refer to the same file.",
            path=output_path,
        )

    if not S_ISREG(output_stat.st_mode):
        raise FileAccessError(
            "unable to publish output: destination is not a regular file.",
            path=output_path,
        )

    return output_path


def _remove_temporary(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        # Cleanup must not replace the original publication failure.
        pass
