"""Compare Hack binaries with the official reference and equivalent programs."""

import argparse
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn
from unicodedata import category

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_PROGRAMS = (
    Path("add/Add.asm"),
    Path("max/MaxL.asm"),
    Path("rect/RectL.asm"),
    Path("pong/PongL.asm"),
    Path("max/Max.asm"),
    Path("rect/Rect.asm"),
    Path("pong/Pong.asm"),
)
_EQUIVALENT_PAIRS = (
    (Path("max/Max.asm"), Path("max/MaxL.asm")),
    (Path("rect/Rect.asm"), Path("rect/RectL.asm")),
    (Path("pong/Pong.asm"), Path("pong/PongL.asm")),
)


class VerificationError(Exception):
    """Report an expected failure of official verification."""


def _escape_diagnostic(text: str) -> str:
    """Render control, format, surrogate and line-separator characters visibly."""
    return "".join(
        ascii(character)[1:-1]
        if category(character) in {"Cc", "Cf", "Cs", "Zl", "Zp"}
        else character
        for character in text
    )


class _ArgumentParser(argparse.ArgumentParser):
    """Escape external text in command-line usage errors."""

    def error(self, message: str) -> NoReturn:
        super().error(_escape_diagnostic(message))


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


def _compare_equivalent(first: Path, second: Path, work_dir: Path) -> int:
    """Compare two outputs produced by our assembler, not the reference."""
    actual = _read_output(work_dir / "ours" / first.name, "assembler")
    expected = _read_output(work_dir / "ours" / second.name, "assembler")
    if actual != expected:
        raise VerificationError(
            f"binary mismatch: {first.with_suffix('.hack').name}={len(actual)} bytes, "
            f"{second.with_suffix('.hack').name}={len(expected)} bytes"
        )
    return len(actual)


def main(argv: Sequence[str] | None = None) -> int:
    """Compare all official programs and equivalent pairs in a new directory.

    Args:
        argv: Arguments excluding the script name, or None to use sys.argv.

    Returns:
        Zero if all comparisons pass, or one if verification fails.
    """
    parser = _ArgumentParser(
        prog="verify_official.py", description=__doc__, allow_abbrev=False
    )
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
        print(f"error: {_escape_diagnostic(str(error))}", file=sys.stderr)
        return 1

    verified: set[Path] = set()
    for relative in _PROGRAMS:
        try:
            size = _compare_program(programs / relative, tool, work_dir)
        except (OSError, VerificationError) as error:
            print(
                f"[FAIL] {relative.name}: {_escape_diagnostic(str(error))}",
                file=sys.stderr,
            )
        else:
            print(f"[PASS] {relative.name}: {size} bytes identical")
            verified.add(relative)

    equivalent = 0
    for first, second in _EQUIVALENT_PAIRS:
        pair = f"{first.stem}.hack == {second.stem}.hack"
        if first not in verified or second not in verified:
            print(
                f"[SKIP] {pair}: reference comparison not passed",
                file=sys.stderr,
            )
            continue
        try:
            size = _compare_equivalent(first, second, work_dir)
        except (OSError, VerificationError) as error:
            print(f"[FAIL] {pair}: {_escape_diagnostic(str(error))}", file=sys.stderr)
        else:
            print(f"[PASS] {pair}: {size} bytes identical")
            equivalent += 1

    print(f"{len(verified)}/{len(_PROGRAMS)} comparisons passed")
    print(f"{equivalent}/{len(_EQUIVALENT_PAIRS)} equivalences passed")
    print(f"Results: {_escape_diagnostic(str(work_dir))}")
    if len(verified) == len(_PROGRAMS) and equivalent == len(_EQUIVALENT_PAIRS):
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
