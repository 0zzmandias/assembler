"""Integration tests for the executable Hack assembler interface."""

import os
import runpy
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import cast
from unittest.mock import Mock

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

_MAX_EXPECTED = (
    b"0000000000000000\n1111110000010000\n0000000000000000\n1110101010000111\n"
)
_RECT_EXPECTED = b"0100000000000000\n1110111010001000\n"
_PONG_EXPECTED = (
    b"0000000000010000\n1110111111001000\n0000000000010000\n1111110000010000\n"
)
# Small independent fixtures, not copies of the official programs.
_OFFICIAL_CASES = {
    "add/Add.asm": (_ADD_SOURCE, _ADD_EXPECTED),
    "max/MaxL.asm": (b"@0\nD=M\n@0\n0;JMP\n", _MAX_EXPECTED),
    "rect/RectL.asm": (b"@16384\nM=-1\n", _RECT_EXPECTED),
    "pong/PongL.asm": (b"@16\nM=1\n@16\nD=M\n", _PONG_EXPECTED),
    "max/Max.asm": (b"(START)\n@R0\nD=M\n@START\n0;JMP\n", _MAX_EXPECTED),
    "rect/Rect.asm": (b"@SCREEN\nM=-1\n", _RECT_EXPECTED),
    "pong/Pong.asm": (b"@counter\nM=1\n@counter\nD=M\n", _PONG_EXPECTED),
}
_EQUIVALENT_PAIRS = (
    ("Max.hack", "MaxL.hack"),
    ("Rect.hack", "RectL.hack"),
    ("Pong.hack", "PongL.hack"),
)
_VERIFY_SCRIPT = _PROJECT_ROOT / "scripts" / "verify_official.py"
_UNSAFE_TEXT = "ação\n\x1b[31m\t\u202e\u2028\u2029fim"
_ESCAPED_TEXT = r"ação\n\x1b[31m\t\u202e\u2028\u2029fim"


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
        ("(SCREEN)", "symbol 'SCREEN' is already defined at address 16384."),
        ("(R0)", "symbol 'R0' is already defined at address 0."),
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


@pytest.mark.parametrize("existing_output", [False, True])
def test_symbolic_execution(
    tmp_path: Path, execution_env: dict[str, str], existing_output: bool
) -> None:
    source = tmp_path / "Symbols.asm"
    output = source.with_suffix(".hack")
    original = b"@END\n0;JMP\n@counter\n(END)\n@counter\n@SCREEN\n"
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    result = _run([source.name], tmp_path, execution_env)

    assert result.returncode == 0
    assert result.stdout == result.stderr == ""
    assert output.read_bytes() == (
        b"0000000000000011\n1110101010000111\n0000000000010000\n"
        b"0000000000010000\n0100000000000000\n"
    )
    assert source.read_bytes() == original
    assert set(tmp_path.iterdir()) == {source, output}


@pytest.mark.parametrize("existing_output", [False, True])
def test_variable_exhaustion_diagnostic(
    tmp_path: Path, execution_env: dict[str, str], existing_output: bool
) -> None:
    source = tmp_path / "Exhaustion.asm"
    output = source.with_suffix(".hack")
    original = "".join(f"@var{index}\n" for index in range(16368)).encode("ascii")
    original += b"  @extra // exhausted\n"
    source.write_bytes(original)
    if existing_output:
        output.write_bytes(_OLD_OUTPUT)

    result = _run([source.name], tmp_path, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        "Exhaustion.asm:16369: error: cannot allocate variable 'extra': "
        "variable address space exhausted (16-16383).\n"
        "      @extra // exhausted\n"
    )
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


@pytest.fixture
def official_fixture(tmp_path: Path) -> Path:
    root = tmp_path / "fake installation"
    tools = root / "tools"
    tools.mkdir(parents=True)
    tool = tools / "Assembler.sh"
    # A deterministic stand-in, not the official reference implementation.
    tool.write_bytes(
        b'name=${1##*/}\ncp -- "${0%/*}/expected/${name%.asm}.hack" "${1%.asm}.hack"\n'
    )
    expected_dir = tools / "expected"
    expected_dir.mkdir()
    for relative, (original, expected) in _OFFICIAL_CASES.items():
        source = root / "projects" / "6" / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(original)
        source.with_suffix(".hack").write_bytes(_OLD_OUTPUT)
        (expected_dir / source.with_suffix(".hack").name).write_bytes(expected)
    return root


def _run_verification(
    root: Path,
    work_dir: Path,
    env: dict[str, str],
    *extra: str,
) -> subprocess.CompletedProcess[str]:
    return _run(
        [
            str(_VERIFY_SCRIPT),
            "--nand2tetris-root",
            str(root),
            "--work-dir",
            str(work_dir),
            *extra,
        ],
        root.parent,
        env,
        executable=sys.executable,
    )


def _assert_official_inputs_unchanged(programs: Path) -> None:
    for relative, (original, _) in _OFFICIAL_CASES.items():
        source = programs / relative
        assert source.read_bytes() == original
        assert source.with_suffix(".hack").read_bytes() == _OLD_OUTPUT


@pytest.mark.parametrize("custom_programs", [False, True])
def test_official_verification_success(
    official_fixture: Path,
    execution_env: dict[str, str],
    custom_programs: bool,
) -> None:
    root = official_fixture
    programs = root / "projects" / "6"
    extra: list[str] = []
    if custom_programs:
        custom = root.parent / "custom programs"
        programs.rename(custom)
        programs = custom
        extra = ["--programs-dir", str(programs)]
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env, *extra)

    assert result.returncode == 0
    assert result.stderr == ""
    assert "7/7 comparisons passed" in result.stdout
    assert "3/3 equivalences passed" in result.stdout
    assert result.stdout.count("[PASS]") == 10
    for relative, (original, expected) in _OFFICIAL_CASES.items():
        name = Path(relative).name
        assert f"[PASS] {name}" in result.stdout
        for directory in ("ours", "reference"):
            source = work_dir / directory / name
            assert source.read_bytes() == original
            assert source.with_suffix(".hack").read_bytes() == expected
    for first, second in _EQUIVALENT_PAIRS:
        assert f"[PASS] {first} == {second}" in result.stdout
        left = (work_dir / "ours" / first).read_bytes()
        right = (work_dir / "ours" / second).read_bytes()
        assert left == right
    _assert_official_inputs_unchanged(programs)


@pytest.mark.parametrize("problem", ["tool", "program", "existing", "inside"])
def test_official_verification_invalid_paths(
    official_fixture: Path,
    execution_env: dict[str, str],
    problem: str,
) -> None:
    root = official_fixture
    work_dir = root.parent / "results"
    if problem == "tool":
        (root / "tools" / "Assembler.sh").unlink()
        message = "missing official assembler"
    elif problem == "program":
        (root / "projects" / "6" / "pong/Pong.asm").unlink()
        message = "missing official program"
    elif problem == "existing":
        work_dir.mkdir()
        (work_dir / "Keep.txt").write_bytes(b"keep")
        message = "File exists"
    else:
        work_dir = root / "results"
        message = "work directory must be outside"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert message in result.stderr
    assert "[PASS]" not in result.stdout
    if problem == "existing":
        assert (work_dir / "Keep.txt").read_bytes() == b"keep"
        assert set(work_dir.iterdir()) == {work_dir / "Keep.txt"}
    else:
        assert not work_dir.exists()


@pytest.mark.parametrize(
    ("script", "message"),
    [
        (
            b'echo "reference failed" >&2\nexit 7\n',
            "official assembler exited with 7",
        ),
        (b"exit 0\n", "did not generate"),
        (b': > "${1%.asm}.hack"\n', "generated an empty output"),
        (
            b'printf "0000000000000000\\n" > "${1%.asm}.hack"\n',
            "binary mismatch",
        ),
    ],
)
def test_official_verification_reference_failure(
    official_fixture: Path,
    execution_env: dict[str, str],
    script: bytes,
    message: str,
) -> None:
    root = official_fixture
    (root / "tools" / "Assembler.sh").write_bytes(script)
    result = _run_verification(root, root.parent / "results", execution_env)

    assert result.returncode == 1
    assert result.stderr.count("[FAIL]") == 7
    assert result.stderr.count("[SKIP]") == 3
    assert message in result.stderr
    assert "0/7 comparisons passed" in result.stdout
    assert "0/3 equivalences passed" in result.stdout
    _assert_official_inputs_unchanged(root / "projects" / "6")


@pytest.mark.parametrize(
    ("relative", "equivalences"), [("add/Add.asm", 3), ("max/Max.asm", 2)]
)
def test_official_verification_assembler_failure(
    official_fixture: Path,
    execution_env: dict[str, str],
    relative: str,
    equivalences: int,
) -> None:
    root = official_fixture
    invalid = root / "projects" / "6" / relative
    invalid.write_bytes(b"D=M+2\n")
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert f"[FAIL] {invalid.name}: assembler exited with 1" in result.stderr
    assert "6/7 comparisons passed" in result.stdout
    assert f"{equivalences}/3 equivalences passed" in result.stdout
    assert result.stderr.count("[SKIP]") == 3 - equivalences
    output_name = invalid.with_suffix(".hack").name
    assert not (work_dir / "ours" / output_name).exists()
    assert not (work_dir / "reference" / output_name).exists()
    assert invalid.read_bytes() == b"D=M+2\n"
    assert invalid.with_suffix(".hack").read_bytes() == _OLD_OUTPUT


@pytest.mark.parametrize(
    ("relative", "symbolic_name"),
    [
        ("max/MaxL.asm", "Max.hack"),
        ("rect/RectL.asm", "Rect.hack"),
        ("pong/PongL.asm", "Pong.hack"),
    ],
)
def test_official_verification_equivalence_failure(
    official_fixture: Path,
    execution_env: dict[str, str],
    relative: str,
    symbolic_name: str,
) -> None:
    root = official_fixture
    source = root / "projects" / "6" / relative
    original, expected = _OFFICIAL_CASES[relative]
    # Both versions still match their own reference, but no longer each other.
    modified = b"@32767\n" + original.split(b"\n", 1)[1]
    modified_expected = b"0111111111111111\n" + expected.split(b"\n", 1)[1]
    output_name = source.with_suffix(".hack").name
    source.write_bytes(modified)
    (root / "tools" / "expected" / output_name).write_bytes(modified_expected)
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert "7/7 comparisons passed" in result.stdout
    assert "2/3 equivalences passed" in result.stdout
    assert result.stderr.count("[FAIL]") == 1
    assert f"[FAIL] {symbolic_name} == {output_name}: binary mismatch" in result.stderr
    assert "[SKIP]" not in result.stderr
    actual = (work_dir / "ours" / output_name).read_bytes()
    symbolic = (work_dir / "ours" / symbolic_name).read_bytes()
    assert actual == modified_expected
    assert symbolic == expected
    assert len(actual) == len(symbolic)
    assert actual != symbolic
    assert source.read_bytes() == modified
    assert source.with_suffix(".hack").read_bytes() == _OLD_OUTPUT


def test_official_verification_skips_unverified_pair(
    official_fixture: Path,
    execution_env: dict[str, str],
) -> None:
    root = official_fixture
    (root / "tools" / "expected" / "Max.hack").write_bytes(_OLD_OUTPUT)
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert "6/7 comparisons passed" in result.stdout
    assert "2/3 equivalences passed" in result.stdout
    assert "[FAIL] Max.asm: binary mismatch" in result.stderr
    assert "[SKIP] Max.hack == MaxL.hack" in result.stderr
    assert "[PASS] Max.hack == MaxL.hack" not in result.stdout
    assert (work_dir / "ours" / "Max.hack").read_bytes() == _MAX_EXPECTED
    assert (work_dir / "ours" / "MaxL.hack").read_bytes() == _MAX_EXPECTED
    _assert_official_inputs_unchanged(root / "projects" / "6")


def test_official_verification_timeout(
    official_fixture: Path,
    execution_env: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = official_fixture
    work_dir = root.parent / "results"
    namespace = runpy.run_path(str(_VERIFY_SCRIPT))
    main = cast(Callable[[list[str]], int], namespace["main"])
    monkeypatch.setenv("PATH", execution_env["PATH"])
    runner = Mock(side_effect=subprocess.TimeoutExpired("assembler", 120))
    monkeypatch.setattr(subprocess, "run", runner)

    assert main(["--nand2tetris-root", str(root), "--work-dir", str(work_dir)]) == 1

    captured = capsys.readouterr()
    assert runner.call_count == 7
    assert all(call.kwargs["timeout"] == 120 for call in runner.call_args_list)
    assert "0/7 comparisons passed" in captured.out
    assert "0/3 equivalences passed" in captured.out
    assert "[PASS]" not in captured.out
    assert captured.err.count("[FAIL]") == 7
    assert captured.err.count("[SKIP]") == 3
    for relative in _OFFICIAL_CASES:
        name = Path(relative).name
        assert f"[FAIL] {name}: assembler timed out\n" in captured.err
    assert not list(work_dir.rglob("*.hack"))
    _assert_official_inputs_unchanged(root / "projects" / "6")


@pytest.mark.parametrize("modified_source", ["ours", "reference", "original"])
def test_official_verification_detects_source_changes(
    official_fixture: Path,
    execution_env: dict[str, str],
    modified_source: str,
) -> None:
    root = official_fixture
    tool = root / "tools" / "Assembler.sh"
    targets = {
        "ours": '"${1%/*}/../ours/$name"',
        "reference": '"$1"',
        "original": '"${0%/*}/../projects/6/max/Max.asm"',
    }
    target = targets[modified_source]
    tool.write_bytes(
        tool.read_bytes()
        + (
            'if [ "$name" = Max.asm ]; then\n'
            f'    printf "// modified\\n" >> {target}\nfi\n'
        ).encode("ascii")
    )
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert "6/7 comparisons passed" in result.stdout
    assert "2/3 equivalences passed" in result.stdout
    assert "[FAIL] Max.asm: source bytes changed during verification\n" in result.stderr
    assert "[SKIP] Max.hack == MaxL.hack" in result.stderr
    assert "[PASS] Max.asm:" not in result.stdout
    assert "[PASS] Max.hack == MaxL.hack" not in result.stdout
    assert result.stderr.count("[FAIL]") == 1
    assert result.stderr.count("[SKIP]") == 1
    original, expected = _OFFICIAL_CASES["max/Max.asm"]
    for directory in ("ours", "reference"):
        source = work_dir / directory / "Max.asm"
        suffix = b"// modified\n" if directory == modified_source else b""
        assert source.read_bytes() == original + suffix
        assert source.with_suffix(".hack").read_bytes() == expected
    for relative, (source_bytes, _) in _OFFICIAL_CASES.items():
        source = root / "projects" / "6" / relative
        if relative == "max/Max.asm" and modified_source == "original":
            source_bytes += b"// modified\n"
        assert source.read_bytes() == source_bytes
        assert source.with_suffix(".hack").read_bytes() == _OLD_OUTPUT


def test_official_verification_without_bash(
    official_fixture: Path,
    execution_env: dict[str, str],
) -> None:
    root = official_fixture
    empty_path = root.parent / "empty path"
    empty_path.mkdir()
    execution_env["PATH"] = str(empty_path)
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "error: bash is not available on PATH\n"
    assert not work_dir.exists()
    assert not list(empty_path.iterdir())
    _assert_official_inputs_unchanged(root / "projects" / "6")


def test_official_verification_rejects_work_dir_inside_custom_programs(
    official_fixture: Path,
    execution_env: dict[str, str],
) -> None:
    root = official_fixture
    programs = root.parent / "custom programs"
    (root / "projects" / "6").rename(programs)
    work_dir = programs / "results"

    result = _run_verification(
        root, work_dir, execution_env, "--programs-dir", str(programs)
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        "error: work directory must be outside the official installation and programs\n"
    )
    assert not work_dir.exists()
    _assert_official_inputs_unchanged(programs)


def test_official_verification_escapes_invalid_path(
    tmp_path: Path,
    execution_env: dict[str, str],
) -> None:
    root = tmp_path / _UNSAFE_TEXT
    work_dir = tmp_path / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert result.stdout == ""
    escaped_tool = tmp_path / _ESCAPED_TEXT / "tools" / "Assembler.sh"
    assert result.stderr == f"error: missing official assembler: {escaped_tool}\n"
    assert not list(tmp_path.iterdir())


def test_official_verification_escapes_usage_error(
    official_fixture: Path,
    execution_env: dict[str, str],
) -> None:
    root = official_fixture
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env, f"--{_UNSAFE_TEXT}")

    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.startswith("usage: verify_official.py")
    assert result.stderr.splitlines()[-1] == (
        f"verify_official.py: error: unrecognized arguments: --{_ESCAPED_TEXT}"
    )
    assert not work_dir.exists()
    _assert_official_inputs_unchanged(root / "projects" / "6")


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_official_verification_escapes_reference_diagnostics(
    official_fixture: Path,
    execution_env: dict[str, str],
    stream: str,
) -> None:
    root = official_fixture
    tool = root / "tools" / "Assembler.sh"
    redirect = " >&2" if stream == "stderr" else ""
    tool.write_text(
        f"printf '%s\\n' '{_UNSAFE_TEXT}'{redirect}\nexit 7\n",
        encoding="utf-8",
    )
    work_dir = root.parent / "results"

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 1
    assert "0/7 comparisons passed" in result.stdout
    assert "0/3 equivalences passed" in result.stdout
    assert "[PASS]" not in result.stdout
    failures = [
        f"[FAIL] {Path(relative).name}: official assembler exited with 7: "
        f"{_ESCAPED_TEXT}\n"
        for relative in _OFFICIAL_CASES
    ]
    skips = [
        f"[SKIP] {first} == {second}: reference comparison not passed\n"
        for first, second in _EQUIVALENT_PAIRS
    ]
    assert result.stderr == "".join(failures + skips)
    _assert_official_inputs_unchanged(root / "projects" / "6")


def test_official_verification_escapes_results_path(
    official_fixture: Path,
    execution_env: dict[str, str],
) -> None:
    root = official_fixture
    work_dir = root.parent / _UNSAFE_TEXT

    result = _run_verification(root, work_dir, execution_env)

    assert result.returncode == 0
    assert result.stderr == ""
    assert "7/7 comparisons passed" in result.stdout
    assert "3/3 equivalences passed" in result.stdout
    assert result.stdout.count("[PASS]") == 10
    assert result.stdout.splitlines()[-1] == f"Results: {root.parent / _ESCAPED_TEXT}"
    assert work_dir.is_dir()
    for relative, (original, expected) in _OFFICIAL_CASES.items():
        for directory in ("ours", "reference"):
            source = work_dir / directory / Path(relative).name
            assert source.read_bytes() == original
            assert source.with_suffix(".hack").read_bytes() == expected
    _assert_official_inputs_unchanged(root / "projects" / "6")
