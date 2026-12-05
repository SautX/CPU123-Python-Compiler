
"""
CPU123 Compiler - Symbol Table

Maintains:
    Variable names
    Data types
    Scope information
    Initialization status
    Register allocation information
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional


class SymbolTableError(Exception):
    """Symbol table error."""


@dataclass
class Symbol:
    """Represents a declared variable."""

    name: str
    data_type: str = "unknown"
    value: Any = None
    initialized: bool = False
    scope: str = "global"
    register: Optional[str] = None
    memory_address: Optional[int] = None

    def __repr__(self):
        return (
            f"Symbol(name={self.name!r}, "
            f"type={self.data_type!r}, "
            f"initialized={self.initialized}, "
            f"scope={self.scope!r})"
        )


class SymbolTable:
    """Hierarchical symbol table."""

    def __init__(self):
        self.scopes = [
            {
                "name": "global",
                "symbols": {}
            }
        ]

    @property
    def current_scope(self):
        return self.scopes[-1]["name"]

    def enter_scope(self, scope_name: str):
        """Create and enter a new scope."""

        self.scopes.append({
            "name": scope_name,
            "symbols": {}
        })

    def exit_scope(self):
        """Exit the current scope."""

        if len(self.scopes) == 1:
            raise SymbolTableError(
                "Cannot exit the global scope."
            )

        return self.scopes.pop()

    def define(
        self,
        name: str,
        data_type: str = "unknown",
        value: Any = None,
        initialized: bool = False
    ) -> Symbol:
        """Declare a symbol in the current scope."""

        current_symbols = self.scopes[-1]["symbols"]

        if name in current_symbols:
            raise SymbolTableError(
                f"Symbol '{name}' already declared "
                f"in scope '{self.current_scope}'."
            )

        symbol = Symbol(
            name=name,
            data_type=data_type,
            value=value,
            initialized=initialized,
            scope=self.current_scope
        )

        current_symbols[name] = symbol

        return symbol

    def lookup(
        self,
        name: str,
        current_only: bool = False
    ) -> Optional[Symbol]:
        """Search for a symbol from inner to outer scope."""

        scopes = (
            [self.scopes[-1]]
            if current_only
            else reversed(self.scopes)
        )

        for scope in scopes:
            if name in scope["symbols"]:
                return scope["symbols"][name]

        return None

    def update(
        self,
        name: str,
        value: Any = None,
        data_type: Optional[str] = None,
        initialized: bool = True
    ) -> Symbol:
        """Update an existing symbol."""

        symbol = self.lookup(name)

        if symbol is None:
            raise SymbolTableError(
                f"Undefined symbol: {name}"
            )

        symbol.value = value
        symbol.initialized = initialized

        if data_type is not None:
            symbol.data_type = data_type

        return symbol

    def assign_register(
        self,
        name: str,
        register: str
    ):
        """Associate a variable with a CPU register."""

        symbol = self.lookup(name)

        if symbol is None:
            raise SymbolTableError(
                f"Undefined symbol: {name}"
            )

        symbol.register = register

    def assign_memory(
        self,
        name: str,
        address: int
    ):
        """Associate a variable with a memory address."""

        symbol = self.lookup(name)

        if symbol is None:
            raise SymbolTableError(
                f"Undefined symbol: {name}"
            )

        if address < 0:
            raise ValueError(
                "Memory address cannot be negative."
            )

        symbol.memory_address = address

    def get_all_symbols(self):
        """Return symbols from all active scopes."""

        result = {}

        for scope in self.scopes:
            result[scope["name"]] = dict(
                scope["symbols"]
            )

        return result

    def display(self):
        """Display symbol table contents."""

        print("\nCPU123 SYMBOL TABLE")
        print("=" * 75)

        print(
            f"{'Name':<15}"
            f"{'Type':<15}"
            f"{'Scope':<15}"
            f"{'Initialized':<15}"
            f"{'Register':<10}"
        )

        print("-" * 75)

        for scope in self.scopes:
            for symbol in scope["symbols"].values():

                print(
                    f"{symbol.name:<15}"
                    f"{symbol.data_type:<15}"
                    f"{symbol.scope:<15}"
                    f"{str(symbol.initialized):<15}"
                    f"{str(symbol.register):<10}"
                )

        print("=" * 75)


if __name__ == "__main__":

    table = SymbolTable()

    table.define(
        "a",
        data_type="int",
        value=10,
        initialized=True
    )

    table.define(
        "b",
        data_type="float",
        value=20.5,
        initialized=True
    )

    table.assign_register("a", "R1")
    table.assign_register("b", "R2")

    table.enter_scope("function_main")

    table.define(
        "result",
        data_type="int",
        initialized=False
    )

    table.display()

    table.exit_scope()
