"""Integration tests for the executable Hack assembler interface."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_EXECUTABLE = _PROJECT_ROOT / "assembler"
_ADD_SOURCE = b"@2\nD=A\n@3\nD=D+A\n@0\nM=D\n"
_ADD_EXPECTED = (
    b"0000000000000010\n"
    b"1110110000010000\n"
    b"0000000000000011\n"
    b"1110000010010000\n"
    b"0000000000000000\n"
    b"1110001100001000\n"
)
_OLD_OUTPUT = b"0000000000000001\n"


@pytest.fixture
def execution_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join((str(Path(sys.executable).parent), os.defpath))
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    env["LC_ALL"] = "C"
    return env


def _run(
    args: list[str],
    cwd: Path,
    env: dict[str, str],
    *,
    executable: str = str(_EXECUTABLE),
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [executable, *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=30,
    )


def test_executable_permissions_and_interpreter(
    tmp_path: Path,
    execution_env: dict[str, str],
) -> None:
    assert _EXECUTABLE.is_file()
    assert os.access(_EXECUTABLE, os.X_OK)
    assert _EXECUTABLE.read_bytes().startswith(b"#!/usr/bin/env python3\n")
    result = subprocess.run(
        ["python3", "-c", "import sys; print(sys.prefix); print(sys.version)"],
        cwd=tmp_path,
        env=execution_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=30,
    )
    assert result.stdout == f"{sys.prefix}\n{sys.version}\n"
    assert result.stderr == ""


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help(
    tmp_path: Path,
    execution_env: dict[str, str],
    flag: str,
) -> None:
    result = _run([flag], tmp_path, execution_env)

    assert result.returncode == 0
    assert "usage: assembler" in result.stdout
    assert "SOURCE.asm" in result.stdout
    assert result.stderr == ""
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("relative", [False, True])
@pytest.mark.parametrize("existing_output", [False, True])
def test_successful_execution(
    tmp_path: Path,
    execution_env: dict[str, str],
    relative: bool,
    existing_output: bool,
) -> None:
    directory = tmp_path / "some.dir with spaces"
    directory.mkdir()
    source = directory / "Add.version 1.asm"
    output = source.with_suffix(".hack")
    source.write_bytes(_ADD_SOURCE)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)
    argument = source.relative_to(tmp_path) if relative else source

    result = _run([str(argument)], tmp_path, execution_env)

    assert result.returncode == 0
    assert result.stdout == result.stderr == ""
    assert output.read_bytes() == _ADD_EXPECTED
    assert source.read_bytes() == _ADD_SOURCE
    assert set(directory.iterdir()) == {source, output}


def test_direct_invocation_from_project_root(
    tmp_path: Path,
    execution_env: dict[str, str],
) -> None:
    source = tmp_path / "Add.asm"
    source.write_bytes(_ADD_SOURCE)
    result = _run(
        [os.path.relpath(source, _PROJECT_ROOT)],
        _PROJECT_ROOT,
        execution_env,
        executable="./assembler",
    )

    assert result.returncode == 0
    assert result.stdout == result.stderr == ""
    assert source.with_suffix(".hack").read_bytes() == _ADD_EXPECTED
    assert source.read_bytes() == _ADD_SOURCE


@pytest.mark.parametrize("arguments", [[], ["One.asm", "Two.asm"], ["--unknown"]])
def test_invalid_arguments(
    tmp_path: Path,
    execution_env: dict[str, str],
    arguments: list[str],
) -> None:
    result = _run(arguments, tmp_path, execution_env)

    assert result.returncode == 2
    assert result.stdout == ""
    assert "usage: assembler" in result.stderr
    assert "error:" in result.stderr
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("filename", ["Program.txt", "Program.ASM", "Program"])
def test_invalid_extension(
    tmp_path: Path,
    execution_env: dict[str, str],
    filename: str,
) -> None:
    source = tmp_path / filename
    source.write_bytes(_ADD_SOURCE)
    result = _run([filename], tmp_path, execution_env)

    assert result.returncode == 2
    assert result.stdout == ""
    assert "must have the .asm extension" in result.stderr
    assert source.read_bytes() == _ADD_SOURCE
    assert set(tmp_path.iterdir()) == {source}


def test_missing_source(tmp_path: Path, execution_env: dict[str, str]) -> None:
    result = _run(["Missing.asm"], tmp_path, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "Missing.asm: error: file not found.\n"
    assert not list(tmp_path.iterdir())


def test_directory_input(tmp_path: Path, execution_env: dict[str, str]) -> None:
    source = tmp_path / "Directory.asm"
    source.mkdir()
    result = _run([source.name], tmp_path, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Directory.asm: error: unable to read file:" in result.stderr
    assert set(tmp_path.iterdir()) == {source}


@pytest.mark.parametrize(
    ("instruction", "message"),
    [
        ("D=M+2", "invalid computation mnemonic 'M+2'."),
        ("@32768", "numeric address is outside the valid range (0-32767)."),
        ("@counter", "symbolic references are not supported in Stage 1."),
        ("(LOOP)", "label declarations are not supported in Stage 1."),
    ],
)
@pytest.mark.parametrize("existing_output", [False, True])
def test_processing_failure_preserves_files(
    tmp_path: Path,
    execution_env: dict[str, str],
    instruction: str,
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

    result = _run([source.name], tmp_path, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == f"Invalid.asm:3: error: {message}\n    {original_line}\n"
    assert source.read_bytes() == original
    if existing_output:
        assert output.read_bytes() == _OLD_OUTPUT
        assert set(tmp_path.iterdir()) == {source, output}
    else:
        assert set(tmp_path.iterdir()) == {source}


def test_publication_failure(tmp_path: Path, execution_env: dict[str, str]) -> None:
    source = tmp_path / "Add.asm"
    source.write_bytes(_ADD_SOURCE)
    output = source.with_suffix(".hack")
    output.mkdir()
    child = output / "Keep.txt"
    child.write_bytes(b"keep")
    result = _run([source.name], tmp_path, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Add.hack: error: unable to publish output:" in result.stderr
    assert source.read_bytes() == _ADD_SOURCE
    assert child.read_bytes() == b"keep"
    assert set(tmp_path.iterdir()) == {source, output}
