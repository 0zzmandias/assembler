"""Maintain a flat table of Hack symbols and their numeric addresses."""

from hack_assembler.errors import SymbolConflictError, SymbolResolutionError
from hack_assembler.isa import MAX_A_ADDRESS, MIN_A_ADDRESS, PREDEFINED_SYMBOLS


class SymbolTable:
    """Store unique, case-sensitive symbol names for one assembly.

    Existing entries cannot be changed through the public interface.
    Distinct names may refer to the same address. Identifier validation
    and address allocation are responsibilities of other components.
    """

    def __init__(self) -> None:
        """Initialize an independent table with the predefined symbols."""
        self._symbols: dict[str, int] = dict(PREDEFINED_SYMBOLS)

    def add_entry(self, symbol: str, address: int) -> None:
        """Register a new symbol with a representable address.

        Args:
            symbol: Previously validated symbol name.
            address: Integer address representable by a Hack A-instruction.

        Raises:
            SymbolConflictError: If the symbol is already registered.
            SymbolResolutionError: If the address is not an integer or is out of range.
        """
        if symbol in self._symbols:
            raise SymbolConflictError(
                f"symbol '{symbol}' is already defined at address {self._symbols[symbol]}."
            )

        if type(address) is not int:
            raise SymbolResolutionError(
                f"address for symbol '{symbol}' must be an integer."
            )

        if not MIN_A_ADDRESS <= address <= MAX_A_ADDRESS:
            try:
                address_text = str(address)
            except ValueError:
                # Python may limit decimal conversion of very large integers.
                address_text = "(too large to display in decimal)"

            raise SymbolResolutionError(
                f"address {address_text} for symbol '{symbol}' is outside the valid range "
                f"({MIN_A_ADDRESS}-{MAX_A_ADDRESS})."
            )

        self._symbols[symbol] = address

    def contains(self, symbol: str) -> bool:
        """Return whether the symbol is registered, without changing the table."""
        return symbol in self._symbols

    def get_address(self, symbol: str) -> int:
        """Return the registered address without allocating a new entry.

        Args:
            symbol: Symbol name to look up.

        Returns:
            The address associated with the symbol.

        Raises:
            SymbolResolutionError: If the symbol is not registered.
        """
        try:
            return self._symbols[symbol]
        except KeyError as error:
            raise SymbolResolutionError(f"symbol '{symbol}' is not defined.") from error
