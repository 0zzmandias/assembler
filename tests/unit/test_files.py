"""Unit tests for atomic publication of Hack machine code."""

import errno
import os
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal, NoReturn

import pytest

from hack_assembler.errors import FileAccessError
from hack_assembler.main import files
from hack_assembler.main.files import write_output

_WORDS = ("0000000000000010", "1110110000010000")
_EXPECTED_BYTES = b"0000000000000010\n1110110000010000\n"
_SOURCE_BYTES = b"\xef\xbb\xbf@2\r\nD=A // comment\r\n"
_OLD_OUTPUT = b"0000000000000001\n"


@pytest.fixture
def source_file(tmp_path: Path) -> Path:
    source = tmp_path / "Program.asm"
    source.write_bytes(_SOURCE_BYTES)
    return source


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        ((), b""),
        (("0000000000000000",), b"0000000000000000\n"),
        (_WORDS, _EXPECTED_BYTES),
    ],
)
@pytest.mark.parametrize("existing_output", [False, True])
def test_publish_exact_bytes(
    source_file: Path,
    words: tuple[str, ...],
    expected: bytes,
    existing_output: bool,
) -> None:
    output = source_file.with_suffix(".hack")
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    assert write_output(source_file, words) == output
    assert output.read_bytes() == expected
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output}


@pytest.mark.parametrize("relative", [False, True])
def test_paths_with_spaces_and_multiple_dots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    relative: bool,
) -> None:
    directory = tmp_path / "some.dir with spaces"
    directory.mkdir()
    source = directory / "Program.version 1.asm"
    source.write_bytes(_SOURCE_BYTES)
    monkeypatch.chdir(tmp_path)

    input_path = source.relative_to(tmp_path) if relative else source
    expected_path = input_path.with_name("Program.version 1.hack")

    assert write_output(input_path, _WORDS) == expected_path
    assert expected_path.read_bytes() == _EXPECTED_BYTES
    assert source.read_bytes() == _SOURCE_BYTES
    assert set(directory.iterdir()) == {source, source.with_suffix(".hack")}


def test_repeated_publication_is_deterministic(source_file: Path) -> None:
    first = write_output(source_file, _WORDS)
    original = first.read_bytes()
    second = write_output(source_file, _WORDS)

    assert first == second
    assert second.read_bytes() == original == _EXPECTED_BYTES
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, first}


def test_missing_source_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "Missing.asm"

    with pytest.raises(FileAccessError, match="unable to inspect source") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert isinstance(caught.value.__cause__, FileNotFoundError)
    assert not list(tmp_path.iterdir())


def test_regular_source_symlink_is_accepted(source_file: Path) -> None:
    source = source_file.with_name("Linked.asm")
    source.symlink_to(source_file.name)
    output = source.with_suffix(".hack")

    assert write_output(source, _WORDS) == output
    assert source.is_symlink()
    assert source.samefile(source_file)
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert output.read_bytes() == _EXPECTED_BYTES
    assert set(source.parent.iterdir()) == {source, source_file, output}


def test_dangling_source_symlink_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "Program.asm"
    target = tmp_path / "Missing.asm"
    source.symlink_to(target.name)
    output = source.with_suffix(".hack")
    output.write_bytes(_OLD_OUTPUT)

    with pytest.raises(FileAccessError, match="unable to inspect source") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert isinstance(caught.value.__cause__, FileNotFoundError)
    assert source.is_symlink()
    assert source.readlink() == Path(target.name)
    assert not target.exists()
    assert output.read_bytes() == _OLD_OUTPUT
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("kind", ["directory", "fifo", "socket"])
@pytest.mark.parametrize("via_symlink", [False, True])
def test_non_regular_source_is_rejected_before_publication(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    via_symlink: bool,
) -> None:
    source = tmp_path / "Program.asm"
    output = source.with_suffix(".hack")
    target = source.with_name("Special") if via_symlink else source
    if kind == "directory":
        target.mkdir()
        (target / "Keep.txt").write_bytes(b"keep")
    elif kind == "fifo":
        os.mkfifo(target)
    else:
        monkeypatch.chdir(tmp_path)
        with socket.socket(socket.AF_UNIX) as endpoint:
            endpoint.bind(target.name)

    if via_symlink:
        source.symlink_to(target.name)
    output.write_bytes(_OLD_OUTPUT)
    original_stat = target.stat()

    def unexpected_temporary(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("a temporary file must not be created for a non-regular source")

    monkeypatch.setattr(files, "NamedTemporaryFile", unexpected_temporary)

    with pytest.raises(FileAccessError, match="source is not a regular file") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert caught.value.__cause__ is None
    assert source.is_symlink() == via_symlink
    assert os.path.samestat(target.stat(), original_stat)
    assert target.stat().st_mode == original_stat.st_mode
    if kind == "directory":
        assert (target / "Keep.txt").read_bytes() == b"keep"
    assert output.read_bytes() == _OLD_OUTPUT
    assert set(tmp_path.iterdir()) == {source, output, target}


@pytest.mark.parametrize("name", [".", "/"])
def test_source_without_filename_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    source = Path(name)

    with pytest.raises(FileAccessError, match="source is not a regular file") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert caught.value.__cause__ is None
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    ("name", "error_type"),
    [
        pytest.param("Invalid\x00.asm", ValueError, id="nul"),
        pytest.param("Invalid\ud800.asm", UnicodeEncodeError, id="surrogate"),
    ],
)
def test_invalid_source_path_is_rejected(
    tmp_path: Path,
    name: str,
    error_type: type[ValueError],
) -> None:
    source = tmp_path / name

    with pytest.raises(FileAccessError, match="invalid source path") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert isinstance(caught.value.__cause__, error_type)
    assert not list(tmp_path.iterdir())


def test_same_path_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "Program.hack"
    source.write_bytes(_SOURCE_BYTES)

    with pytest.raises(FileAccessError, match="refer to the same file") as caught:
        write_output(source, _WORDS)

    assert caught.value.path == source
    assert source.read_bytes() == _SOURCE_BYTES
    assert set(tmp_path.iterdir()) == {source}


@pytest.mark.parametrize("alias_kind", ["hardlink", "output_symlink", "source_symlink"])
def test_filesystem_aliases_to_source_are_rejected(
    source_file: Path,
    alias_kind: str,
) -> None:
    output = source_file.with_suffix(".hack")

    if alias_kind == "hardlink":
        os.link(source_file, output)
    elif alias_kind == "output_symlink":
        output.symlink_to(source_file.name)
    else:
        source_file.rename(output)
        source_file.symlink_to(output.name)

    with pytest.raises(FileAccessError, match="refer to the same file") as caught:
        write_output(source_file, _WORDS)

    assert caught.value.path == output
    assert source_file.samefile(output)
    assert source_file.read_bytes() == output.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output}


def test_output_symlink_to_unrelated_file_is_replaced(source_file: Path) -> None:
    output = source_file.with_suffix(".hack")
    unrelated = source_file.parent / "Unrelated.txt"
    unrelated.write_bytes(_OLD_OUTPUT)
    output.symlink_to(unrelated.name)

    assert write_output(source_file, _WORDS) == output
    assert not output.is_symlink()
    assert output.read_bytes() == _EXPECTED_BYTES
    assert unrelated.read_bytes() == _OLD_OUTPUT
    assert source_file.read_bytes() == _SOURCE_BYTES


def test_dangling_output_symlink_is_replaced(source_file: Path) -> None:
    output = source_file.with_suffix(".hack")
    target = source_file.with_name("Missing.hack")
    output.symlink_to(target.name)

    assert write_output(source_file, _WORDS) == output
    assert not output.is_symlink()
    assert output.read_bytes() == _EXPECTED_BYTES
    assert not target.exists()
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output}


@pytest.mark.parametrize("via_symlink", [False, True])
def test_output_directory_is_preserved(
    source_file: Path,
    via_symlink: bool,
) -> None:
    output = source_file.with_suffix(".hack")
    target = output.with_name("Directory") if via_symlink else output
    target.mkdir()
    child = target / "Keep.txt"
    child.write_bytes(b"keep")
    if via_symlink:
        output.symlink_to(target.name)

    with pytest.raises(
        FileAccessError, match="destination is not a regular file"
    ) as caught:
        write_output(source_file, _WORDS)

    assert caught.value.path == output
    assert caught.value.__cause__ is None
    assert output.is_symlink() == via_symlink
    assert target.is_dir()
    assert child.read_bytes() == b"keep"
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output, target}


@pytest.mark.parametrize("kind", ["fifo", "socket"])
@pytest.mark.parametrize("via_symlink", [False, True])
def test_special_output_is_preserved_before_publication(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    kind: str,
    via_symlink: bool,
) -> None:
    output = source_file.with_suffix(".hack")
    target = output.with_name("Special") if via_symlink else output
    if kind == "fifo":
        os.mkfifo(target)
    else:
        # Relative socket paths avoid the Unix-domain socket path-length limit.
        monkeypatch.chdir(target.parent)
        with socket.socket(socket.AF_UNIX) as endpoint:
            endpoint.bind(target.name)

    if via_symlink:
        output.symlink_to(target.name)

    original_stat = target.stat()

    def unexpected_temporary(*args: object, **kwargs: object) -> NoReturn:
        pytest.fail("a temporary file must not be created for a special destination")

    monkeypatch.setattr(files, "NamedTemporaryFile", unexpected_temporary)

    with pytest.raises(
        FileAccessError, match="destination is not a regular file"
    ) as caught:
        write_output(source_file, _WORDS)

    assert caught.value.path == output
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert caught.value.__cause__ is None
    assert output.is_symlink() == via_symlink
    assert os.path.samestat(target.stat(), original_stat)
    assert target.stat().st_mode == original_stat.st_mode
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output, target}


@pytest.mark.parametrize("target", ["source", "output"])
def test_inspection_failure(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: str,
) -> None:
    output = source_file.with_suffix(".hack")
    output.write_bytes(_OLD_OUTPUT)
    failed_path = source_file if target == "source" else output
    original_stat = Path.stat
    failure = PermissionError("simulated inspection failure")

    def fail_stat(self: Path, *, follow_symlinks: bool = True) -> os.stat_result:
        if self == failed_path:
            raise failure
        return original_stat(self, follow_symlinks=follow_symlinks)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", fail_stat)
        with pytest.raises(
            FileAccessError, match=f"unable to inspect {target}"
        ) as caught:
            write_output(source_file, _WORDS)

    assert caught.value.path == failed_path
    assert caught.value.__cause__ is failure
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert output.read_bytes() == _OLD_OUTPUT
    assert set(source_file.parent.iterdir()) == {source_file, output}


def test_temporary_is_complete_and_closed_before_replace(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = source_file.with_suffix(".hack")
    output.write_bytes(_OLD_OUTPUT)
    original_replace = os.replace
    closed = False
    replaced = False

    @contextmanager
    def track_temporary(
        *,
        mode: Literal["wb"],
        dir: Path,
        prefix: str,
        suffix: str,
        delete: bool,
    ) -> Iterator[object]:
        nonlocal closed
        with NamedTemporaryFile(
            mode=mode, dir=dir, prefix=prefix, suffix=suffix, delete=delete
        ) as temporary:
            assert not temporary.closed
            yield temporary
        closed = temporary.closed

    def check_replace(temporary: Path, destination: Path) -> None:
        nonlocal replaced
        assert closed
        assert temporary.parent == destination.parent == source_file.parent
        assert temporary != destination
        assert temporary.read_bytes() == _EXPECTED_BYTES
        assert destination.read_bytes() == _OLD_OUTPUT
        original_replace(temporary, destination)
        replaced = True

    monkeypatch.setattr(files, "NamedTemporaryFile", track_temporary)
    monkeypatch.setattr(os, "replace", check_replace)

    assert write_output(source_file, _WORDS) == output
    assert replaced
    assert output.read_bytes() == _EXPECTED_BYTES
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert set(source_file.parent.iterdir()) == {source_file, output}


@pytest.mark.parametrize("existing_output", [False, True])
@pytest.mark.parametrize(
    "operation", ["create", "write", "short_write", "close", "replace"]
)
def test_publication_failure_preserves_files(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    existing_output: bool,
    operation: str,
) -> None:
    output = source_file.with_suffix(".hack")
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    failure = OSError(errno.EIO, f"simulated {operation} failure")

    @contextmanager
    def failing_temporary(
        *,
        mode: Literal["wb"],
        dir: Path,
        prefix: str,
        suffix: str,
        delete: bool,
    ) -> Iterator[object]:
        if operation == "create":
            raise failure

        with NamedTemporaryFile(
            mode=mode, dir=dir, prefix=prefix, suffix=suffix, delete=delete
        ) as temporary:
            original_write = temporary.write

            def fail_write(payload: bytes) -> int:
                partial: int = original_write(payload[:4])
                if operation == "short_write":
                    return partial
                raise failure

            if operation in {"write", "short_write"}:
                monkeypatch.setattr(temporary, "write", fail_write)
            yield temporary

        if operation == "close":
            # Simulate a close-time error after the real handle is closed.
            raise failure

    def fail_replace(temporary: Path, destination: Path) -> NoReturn:
        assert temporary.read_bytes() == _EXPECTED_BYTES
        assert destination == output
        raise failure

    def unexpected_replace(temporary: Path, destination: Path) -> NoReturn:
        pytest.fail("output replacement must not be attempted")

    monkeypatch.setattr(files, "NamedTemporaryFile", failing_temporary)
    monkeypatch.setattr(
        os,
        "replace",
        fail_replace if operation == "replace" else unexpected_replace,
    )

    with pytest.raises(FileAccessError, match="unable to publish output") as caught:
        write_output(source_file, _WORDS)

    assert caught.value.path == output
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    if operation == "short_write":
        assert "incomplete temporary file write" in caught.value.message
        assert isinstance(caught.value.__cause__, OSError)
    else:
        assert caught.value.__cause__ is failure
        assert f"simulated {operation} failure" in caught.value.message

    assert source_file.read_bytes() == _SOURCE_BYTES
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(source_file.parent.iterdir()) == {source_file, output}
    else:
        assert not output.exists()
        assert set(source_file.parent.iterdir()) == {source_file}


def test_cleanup_failure_preserves_original_error(
    source_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = source_file.with_suffix(".hack")
    output.write_bytes(_OLD_OUTPUT)
    failure = OSError("simulated replacement failure")
    original_unlink = Path.unlink

    def fail_replace(temporary: Path, destination: Path) -> NoReturn:
        raise failure

    def fail_unlink(self: Path, missing_ok: bool = False) -> None:
        if self.suffix == ".tmp":
            raise PermissionError("simulated cleanup failure")
        original_unlink(self, missing_ok=missing_ok)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fail_replace)
        patch.setattr(Path, "unlink", fail_unlink)
        with pytest.raises(
            FileAccessError, match="simulated replacement failure"
        ) as caught:
            write_output(source_file, _WORDS)

    assert caught.value.__cause__ is failure
    assert caught.value.path == output
    assert source_file.read_bytes() == _SOURCE_BYTES
    assert output.read_bytes() == _OLD_OUTPUT
    remaining = list(source_file.parent.glob(".hack-assembler-*.tmp"))
    assert len(remaining) == 1
    remaining[0].unlink()
    assert set(source_file.parent.iterdir()) == {source_file, output}
