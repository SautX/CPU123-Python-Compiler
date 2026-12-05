"""CPU123 memory subsystem."""

from __future__ import annotations

from typing import Any


class MemoryErrorCPU123(RuntimeError):
    pass


class Memory:
    """Memory system for the CPU123 virtual machine.

    Memory contains:
    - General data cells
    - Named variables
    - Register allocator spill slots
    """

    DEFAULT_SIZE = 4096

    def __init__(
        self,
        size: int = DEFAULT_SIZE
    ) -> None:
        size = int(size)

        if size <= 0:
            raise ValueError(
                "Memory size must be positive"
            )

        self.size = size
        self.data: list[Any] = [
            0 for _ in range(size)
        ]

        self.variables: dict[str, Any] = {}
        self.stack: dict[int, Any] = {}

    def _validate_address(self, address: int) -> int:
        address = int(address)

        if not 0 <= address < self.size:
            raise MemoryErrorCPU123(
                f"Memory address out of range: {address}"
            )

        return address

    def read(self, address: int) -> Any:
        address = self._validate_address(address)
        return self.data[address]

    def write(
        self,
        address: int,
        value: Any
    ) -> None:
        address = self._validate_address(address)
        self.data[address] = value

    def read_variable(self, name: str) -> Any:
        key = str(name)

        if key not in self.variables:
            # Uninitialized variables behave like zero in this VM.
            return 0

        return self.variables[key]

    def write_variable(
        self,
        name: str,
        value: Any
    ) -> None:
        self.variables[str(name)] = value

    def delete_variable(self, name: str) -> None:
        self.variables.pop(str(name), None)

    def read_stack(self, slot: int) -> Any:
        slot = int(slot)

        if not 0 <= slot <= 0x0FFF:
            raise MemoryErrorCPU123(
                f"Invalid stack slot: {slot}"
            )

        return self.stack.get(slot, 0)

    def write_stack(
        self,
        slot: int,
        value: Any
    ) -> None:
        slot = int(slot)

        if not 0 <= slot <= 0x0FFF:
            raise MemoryErrorCPU123(
                f"Invalid stack slot: {slot}"
            )

        self.stack[slot] = value

    def clear_stack(self) -> None:
        self.stack.clear()

    def clear(self) -> None:
        self.data = [
            0 for _ in range(self.size)
        ]

        self.variables.clear()
        self.stack.clear()

    def reset(self) -> None:
        self.clear()

    def dump_variables(self) -> dict[str, Any]:
        return dict(self.variables)

    def dump_stack(self) -> dict[int, Any]:
        return dict(self.stack)

    def dump_data(
        self,
        start: int = 0,
        count: int = 16
    ) -> list[Any]:
        start = int(start)
        count = int(count)

        if count < 0:
            raise ValueError(
                "Count cannot be negative"
            )

        if start < 0 or start > self.size:
            raise MemoryErrorCPU123(
                "Invalid memory dump starting address"
            )

        end = min(start + count, self.size)

        return list(self.data[start:end])


# Backward-friendly alias.
CPU123Memory = Memory