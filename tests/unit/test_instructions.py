"""Unit tests for the immutable Hack instruction models."""

from dataclasses import FrozenInstanceError, fields

import pytest

from hack_assembler.isa import Comp, Dest, Jump
from hack_assembler.parser.instructions import (
    AInstruction,
    CInstruction,
    Instruction,
    LInstruction,
)


def test_numeric_a_instruction() -> None:
    instruction = AInstruction(
        line_number=3,
        source_text="    @00021 // numeric address",
        operand=21,
    )

    assert instruction.line_number == 3
    assert instruction.source_text == "    @00021 // numeric address"
    assert instruction.operand == 21
    assert type(instruction.operand) is int


def test_symbolic_a_instruction() -> None:
    instruction = AInstruction(
        line_number=4,
        source_text="@counter",
        operand="counter",
    )

    assert instruction.line_number == 4
    assert instruction.source_text == "@counter"
    assert instruction.operand == "counter"
    assert type(instruction.operand) is str


def test_complete_c_instruction() -> None:
    instruction = CInstruction(
        line_number=5,
        source_text="DM = M + 1; JGT",
        dest=Dest.MD,
        comp=Comp.M_PLUS_ONE,
        jump=Jump.JGT,
    )

    assert instruction.line_number == 5
    assert instruction.source_text == "DM = M + 1; JGT"
    assert instruction.dest is Dest.MD
    assert instruction.comp is Comp.M_PLUS_ONE
    assert instruction.jump is Jump.JGT


@pytest.mark.parametrize(
    ("dest", "jump"),
    [
        (None, None),
        (Dest.D, None),
        (None, Jump.JMP),
        (Dest.D, Jump.JMP),
    ],
)
def test_optional_c_instruction_fields(
    dest: Dest | None,
    jump: Jump | None,
) -> None:
    instruction = CInstruction(
        line_number=1,
        source_text="0",
        dest=dest,
        comp=Comp.ZERO,
        jump=jump,
    )

    assert instruction.dest is dest
    assert instruction.comp is Comp.ZERO
    assert instruction.jump is jump


def test_l_instruction() -> None:
    instruction = LInstruction(
        line_number=7,
        source_text="    ( LOOP ) // label declaration",
        label="LOOP",
    )

    assert instruction.line_number == 7
    assert instruction.source_text == "    ( LOOP ) // label declaration"
    assert instruction.label == "LOOP"


@pytest.mark.parametrize(
    ("instruction", "expected_fields"),
    [
        (
            AInstruction(1, "@2", 2),
            {"line_number", "source_text", "operand"},
        ),
        (
            CInstruction(2, "D=M", Dest.D, Comp.M, None),
            {"line_number", "source_text", "dest", "comp", "jump"},
        ),
        (
            LInstruction(3, "(LOOP)", "LOOP"),
            {"line_number", "source_text", "label"},
        ),
    ],
)
def test_instruction_field_contracts(
    instruction: Instruction,
    expected_fields: set[str],
) -> None:
    assert {field.name for field in fields(instruction)} == expected_fields


@pytest.mark.parametrize(
    ("instruction", "attribute", "replacement"),
    [
        (AInstruction(1, "@2", 2), "line_number", 10),
        (AInstruction(1, "@2", 2), "source_text", "@3"),
        (AInstruction(1, "@2", 2), "operand", 3),
        (AInstruction(1, "@LOOP", "LOOP"), "operand", "END"),
        (
            CInstruction(1, "D=M", Dest.D, Comp.M, None),
            "line_number",
            10,
        ),
        (
            CInstruction(1, "D=M", Dest.D, Comp.M, None),
            "source_text",
            "D=A",
        ),
        (
            CInstruction(1, "D=M", Dest.D, Comp.M, None),
            "dest",
            Dest.A,
        ),
        (
            CInstruction(1, "D=M", Dest.D, Comp.M, None),
            "comp",
            Comp.A,
        ),
        (
            CInstruction(1, "D=M", Dest.D, Comp.M, None),
            "jump",
            Jump.JMP,
        ),
        (LInstruction(1, "(LOOP)", "LOOP"), "line_number", 10),
        (LInstruction(1, "(LOOP)", "LOOP"), "source_text", "(END)"),
        (LInstruction(1, "(LOOP)", "LOOP"), "label", "END"),
    ],
)
def test_instruction_fields_are_immutable(
    instruction: Instruction,
    attribute: str,
    replacement: object,
) -> None:
    original_value = getattr(instruction, attribute)

    with pytest.raises(FrozenInstanceError):
        setattr(instruction, attribute, replacement)

    assert getattr(instruction, attribute) == original_value


@pytest.mark.parametrize(
    "instruction",
    [
        AInstruction(1, "@2", 2),
        CInstruction(2, "D=M", Dest.D, Comp.M, None),
        LInstruction(3, "(LOOP)", "LOOP"),
    ],
)
def test_instructions_use_slots(
    instruction: Instruction,
) -> None:
    assert not hasattr(instruction, "__dict__")
    assert set(type(instruction).__slots__) == {
        field.name for field in fields(instruction)
    }


def test_instruction_types_are_independent() -> None:
    a_instruction = AInstruction(1, "@2", 2)
    c_instruction = CInstruction(2, "D=M", Dest.D, Comp.M, None)
    l_instruction = LInstruction(3, "(LOOP)", "LOOP")

    assert not isinstance(a_instruction, (CInstruction, LInstruction))
    assert not isinstance(c_instruction, (AInstruction, LInstruction))
    assert not isinstance(l_instruction, (AInstruction, CInstruction))


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (
            AInstruction(1, "@2", 2),
            AInstruction(1, "@2", 2),
        ),
        (
            CInstruction(2, "D=M", Dest.D, Comp.M, None),
            CInstruction(2, "D=M", Dest.D, Comp.M, None),
        ),
        (
            LInstruction(3, "(LOOP)", "LOOP"),
            LInstruction(3, "(LOOP)", "LOOP"),
        ),
    ],
)
def test_instruction_value_equality(
    first: Instruction,
    second: Instruction,
) -> None:
    assert first is not second
    assert first == second
    assert hash(first) == hash(second)


def test_source_information_participates_in_equality() -> None:
    original = AInstruction(1, "@2", 2)
    different_line = AInstruction(2, "@2", 2)
    different_source = AInstruction(1, "@02", 2)

    assert original != different_line
    assert original != different_source
