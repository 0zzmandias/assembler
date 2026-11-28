"""Compare assembler output with the official Nand2Tetris reference."""

import argparse
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_PROGRAMS = (
    Path("add/Add.asm"),
    Path("max/MaxL.asm"),
    Path("rect/RectL.asm"),
    Path("pong/PongL.asm"),
)


class VerificationError(Exception):
    """Report an expected failure of official verification."""


def _run(command: list[str], cwd: Path, name: str) -> None:
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
    except subprocess.TimeoutExpired as error:
        raise VerificationError(f"{name} timed out") from error

    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "no diagnostic"
        raise VerificationError(f"{name} exited with {result.returncode}: {detail}")


def _read_output(source: Path, name: str) -> bytes:
    output = source.with_suffix(".hack")
    if not output.is_file():
        raise VerificationError(f"{name} did not generate {output.name}")
    content = output.read_bytes()
    if not content:
        raise VerificationError(f"{name} generated an empty output")
    return content


def _compare_program(source: Path, tool: Path, work_dir: Path) -> int:
    ours = work_dir / "ours" / source.name
    reference = work_dir / "reference" / source.name
    ours.parent.mkdir(exist_ok=True)
    reference.parent.mkdir(exist_ok=True)
    original = source.read_bytes()
    ours.write_bytes(original)
    reference.write_bytes(original)

    _run(
        [sys.executable, str(_PROJECT_ROOT / "assembler"), str(ours)],
        ours.parent,
        "assembler",
    )
    actual = _read_output(ours, "assembler")
    _run(["bash", str(tool), str(reference)], tool.parent, "official assembler")
    expected = _read_output(reference, "official assembler")

    if (
        source.read_bytes() != original
        or ours.read_bytes() != original
        or reference.read_bytes() != original
    ):
        raise VerificationError("source bytes changed during verification")
    if actual != expected:
        raise VerificationError(
            f"binary mismatch: assembler={len(actual)} bytes, "
            f"reference={len(expected)} bytes"
        )
    return len(actual)


def main(argv: Sequence[str] | None = None) -> int:
    """Compare all Stage 1 official programs in an isolated, new directory.

    Args:
        argv: Arguments excluding the script name, or None to use sys.argv.

    Returns:
        Zero if all comparisons pass, or one if verification fails.
    """
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--nand2tetris-root", type=Path, required=True)
    parser.add_argument("--programs-dir", type=Path)
    parser.add_argument(
        "--work-dir", type=Path, required=True, help="new directory for results"
    )
    args = parser.parse_args(argv)
    root: Path = args.nand2tetris_root
    programs: Path = args.programs_dir or root / "projects" / "6"
    work_dir: Path = args.work_dir

    try:
        root = root.resolve()
        programs = programs.resolve()
        work_dir = work_dir.resolve()
        tool = root / "tools" / "Assembler.sh"
        if not tool.is_file():
            raise VerificationError(f"missing official assembler: {tool}")
        if shutil.which("bash") is None:
            raise VerificationError("bash is not available on PATH")
        for relative in _PROGRAMS:
            if not (programs / relative).is_file():
                raise VerificationError(
                    f"missing official program: {programs / relative}"
                )
        if work_dir.is_relative_to(root) or work_dir.is_relative_to(programs):
            raise VerificationError(
                "work directory must be outside the official installation and programs"
            )
        work_dir.mkdir()
    except (OSError, RuntimeError, VerificationError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    passed = 0
    for relative in _PROGRAMS:
        try:
            size = _compare_program(programs / relative, tool, work_dir)
        except (OSError, VerificationError) as error:
            print(f"[FAIL] {relative.name}: {error}", file=sys.stderr)
        else:
            print(f"[PASS] {relative.name}: {size} bytes identical")
            passed += 1

    print(f"{passed}/{len(_PROGRAMS)} comparisons passed")
    print(f"Results: {work_dir}")
    return 0 if passed == len(_PROGRAMS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
