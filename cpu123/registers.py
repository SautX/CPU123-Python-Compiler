"""CPU123 general-purpose register file."""

from __future__ import annotations

from typing import Any


class RegisterError(RuntimeError):
    pass


class RegisterFile:
    """Sixteen 32-bit logical general-purpose registers.

    Python values are retained internally so the VM can represent
    integers, floating-point values and booleans.
    """

    REGISTER_COUNT = 16
    REGISTER_WIDTH = 32

    def __init__(self) -> None:
        self._registers: list[Any] = [
            0 for _ in range(self.REGISTER_COUNT)
        ]

    @staticmethod
    def _index(register: int | str) -> int:
        if isinstance(register, str):
            text = register.upper().strip()

            if not text.startswith("R"):
                raise RegisterError(
                    f"Invalid register name: {register}"
                )

            suffix = text[1:]

            if not suffix.isdigit():
                raise RegisterError(
                    f"Invalid register name: {register}"
                )

            index = int(suffix)

        else:
            index = int(register)

        if not 0 <= index < RegisterFile.REGISTER_COUNT:
            raise RegisterError(
                f"Register index must be between 0 and 15: {index}"
            )

        return index

    def read(self, register: int | str) -> Any:
        index = self._index(register)
        return self._registers[index]

    def write(
        self,
        register: int | str,
        value: Any
    ) -> None:
        index = self._index(register)
        self._registers[index] = value

    def clear(self) -> None:
        self._registers = [
            0 for _ in range(self.REGISTER_COUNT)
        ]

    def reset(self) -> None:
        self.clear()

    def copy(
        self,
        destination: int | str,
        source: int | str,
    ) -> None:
        self.write(
            destination,
            self.read(source)
        )

    def increment(
        self,
        register: int | str,
        amount: int = 1
    ) -> Any:
        value = self.read(register) + amount
        self.write(register, value)
        return value

    def snapshot(self) -> dict[str, Any]:
        return {
            f"R{index}": value
            for index, value in enumerate(self._registers)
        }

    def load_snapshot(
        self,
        snapshot: dict[str, Any]
    ) -> None:
        for name, value in snapshot.items():
            self.write(name, value)

    def as_list(self) -> list[Any]:
        return list(self._registers)

    def __getitem__(self, register: int | str) -> Any:
        return self.read(register)

    def __setitem__(
        self,
        register: int | str,
        value: Any
    ) -> None:
        self.write(register, value)

    def __len__(self) -> int:
        return len(self._registers)

    def __str__(self) -> str:
        return "\n".join(
            f"R{index:<2} = {value!r}"
            for index, value in enumerate(self._registers)
        )


# Backward-friendly alias.
Registers = RegisterFile