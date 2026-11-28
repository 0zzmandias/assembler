"""Unit tests for Hack symbol storage and lookup."""

import sys
from typing import Final, cast

import pytest

from hack_assembler.errors import SymbolConflictError, SymbolResolutionError
from hack_assembler.isa import PREDEFINED_SYMBOLS
from hack_assembler.symbol_table import SymbolTable

_EXPECTED_PREDEFINED: Final[dict[str, int]] = {
    "R0": 0,
    "R1": 1,
    "R2": 2,
    "R3": 3,
    "R4": 4,
    "R5": 5,
    "R6": 6,
    "R7": 7,
    "R8": 8,
    "R9": 9,
    "R10": 10,
    "R11": 11,
    "R12": 12,
    "R13": 13,
    "R14": 14,
    "R15": 15,
    "SP": 0,
    "LCL": 1,
    "ARG": 2,
    "THIS": 3,
    "THAT": 4,
    "SCREEN": 16384,
    "KBD": 24576,
}


def test_initial_table_has_exactly_predefined_symbols() -> None:
    table = SymbolTable()

    # Inspect the internal collection only to verify the exact initial contents.
    assert table._symbols == _EXPECTED_PREDEFINED
    assert len(table._symbols) == 23


@pytest.mark.parametrize(("symbol", "address"), _EXPECTED_PREDEFINED.items())
def test_predefined_symbol_lookup(symbol: str, address: int) -> None:
    table = SymbolTable()

    assert table.contains(symbol) is True
    assert table.get_address(symbol) == address


def test_add_entry_registers_new_symbol() -> None:
    table = SymbolTable()

    table.add_entry("counter", 16)

    assert table.contains("counter") is True
    assert table.get_address("counter") == 16


def test_contains_does_not_insert_missing_symbol() -> None:
    table = SymbolTable()

    assert table.contains("LOOP") is False
    assert table.contains("LOOP") is False

    table.add_entry("LOOP", 7)

    assert table.get_address("LOOP") == 7


def test_missing_symbol_lookup_does_not_insert_entry() -> None:
    table = SymbolTable()

    with pytest.raises(SymbolResolutionError) as caught:
        table.get_address("missing")

    assert caught.value.message == "symbol 'missing' is not defined."
    assert isinstance(caught.value.__cause__, KeyError)
    assert caught.value.path is None
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert table.contains("missing") is False

    table.add_entry("missing", 42)

    assert table.get_address("missing") == 42


@pytest.mark.parametrize(
    "address",
    [
        16,
        17,
        pytest.param(10**5000, id="oversized-positive"),
        pytest.param(-(10**5000), id="oversized-negative"),
    ],
)
def test_duplicate_entry_preserves_existing_address(address: int) -> None:
    table = SymbolTable()
    table.add_entry("counter", 16)
    table.add_entry("other", 18)

    with pytest.raises(SymbolConflictError) as caught:
        table.add_entry("counter", address)

    assert caught.value.message == "symbol 'counter' is already defined at address 16."
    assert table.get_address("counter") == 16
    assert table.get_address("other") == 18


@pytest.mark.parametrize(("symbol", "address"), _EXPECTED_PREDEFINED.items())
@pytest.mark.parametrize("offset", [0, 1])
def test_predefined_entries_cannot_be_redefined(
    symbol: str,
    address: int,
    offset: int,
) -> None:
    table = SymbolTable()

    with pytest.raises(SymbolConflictError) as caught:
        table.add_entry(symbol, address + offset)

    assert caught.value.message == (
        f"symbol '{symbol}' is already defined at address {address}."
    )
    assert table.get_address(symbol) == address
    assert dict(PREDEFINED_SYMBOLS) == _EXPECTED_PREDEFINED


def test_distinct_names_can_share_an_address() -> None:
    table = SymbolTable()
    table.add_entry("START", 0)
    table.add_entry("LOOP", 7)
    table.add_entry("END", 7)

    assert table.get_address("START") == table.get_address("SP") == 0
    assert table.get_address("R0") == 0
    assert table.get_address("LOOP") == table.get_address("END") == 7


@pytest.mark.parametrize("address", [0, 16384, 24576, 32767])
def test_representable_addresses_are_accepted(address: int) -> None:
    table = SymbolTable()

    table.add_entry("LABEL", address)

    assert table.get_address("LABEL") == address


@pytest.mark.parametrize("address", [-1, -32768, 32768, 65536])
def test_out_of_range_address_does_not_change_table(address: int) -> None:
    table = SymbolTable()
    table.add_entry("existing", 42)

    with pytest.raises(SymbolResolutionError) as caught:
        table.add_entry("invalid", address)

    assert caught.value.message == (
        f"address {address} for symbol 'invalid' is outside the valid range (0-32767)."
    )
    assert table.contains("invalid") is False
    assert table.get_address("existing") == 42
    assert table.get_address("SCREEN") == 16384

    table.add_entry("invalid", 17)

    assert table.get_address("invalid") == 17


@pytest.mark.parametrize("sign", [1, -1], ids=["positive", "negative"])
def test_oversized_address_does_not_change_table(sign: int) -> None:
    table = SymbolTable()
    table.add_entry("existing", 42)
    address = sign * 10**5000
    previous_limit = sys.get_int_max_str_digits()
    test_limit = sys.int_info.str_digits_check_threshold

    try:
        sys.set_int_max_str_digits(test_limit)

        with pytest.raises(ValueError):
            str(address)

        with pytest.raises(SymbolResolutionError) as caught:
            table.add_entry("invalid", address)

        assert sys.get_int_max_str_digits() == test_limit
    finally:
        sys.set_int_max_str_digits(previous_limit)

    assert caught.value.message == (
        "address (too large to display in decimal) for symbol 'invalid' "
        "is outside the valid range (0-32767)."
    )
    assert caught.value.path is None
    assert caught.value.line_number is None
    assert caught.value.source_text is None
    assert not table.contains("invalid")
    assert table.get_address("existing") == 42
    assert table.get_address("SCREEN") == 16384
    assert table._symbols == {**_EXPECTED_PREDEFINED, "existing": 42}

    table.add_entry("invalid", 17)

    assert table.get_address("invalid") == 17


@pytest.mark.parametrize(
    "address",
    [True, False, 21.0, "21", "LOOP", None, b"21", [], {}],
)
def test_non_integer_address_does_not_change_table(address: object) -> None:
    table = SymbolTable()
    table.add_entry("existing", 42)

    with pytest.raises(SymbolResolutionError) as caught:
        table.add_entry("invalid", cast(int, address))

    assert caught.value.message == "address for symbol 'invalid' must be an integer."
    assert table.contains("invalid") is False
    assert table.get_address("existing") == 42
    assert table.get_address("R0") == 0

    table.add_entry("invalid", 21)

    assert table.get_address("invalid") == 21


def test_symbol_names_are_case_sensitive() -> None:
    table = SymbolTable()
    table.add_entry("loop", 7)
    table.add_entry("LOOP", 12)
    table.add_entry("screen", 19)

    assert table.get_address("loop") == 7
    assert table.get_address("LOOP") == 12
    assert table.contains("Loop") is False
    assert table.get_address("screen") == 19
    assert table.get_address("SCREEN") == 16384


def test_instances_are_independent() -> None:
    first = SymbolTable()
    second = SymbolTable()

    first.add_entry("counter", 16)

    assert second.contains("counter") is False

    second.add_entry("counter", 32)
    third = SymbolTable()

    assert first.get_address("counter") == 16
    assert second.get_address("counter") == 32
    assert third.contains("counter") is False
    assert dict(PREDEFINED_SYMBOLS) == _EXPECTED_PREDEFINED
