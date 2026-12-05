"""CPU123 processor status flags."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntFlag
from typing import Any


class Flag(IntFlag):
    ZERO = 1 << 0
    NEGATIVE = 1 << 1
    CARRY = 1 << 2
    OVERFLOW = 1 << 3


@dataclass
class FlagsRegister:
    """CPU123 status register."""

    zero: bool = False
    negative: bool = False
    carry: bool = False
    overflow: bool = False

    @property
    def value(self) -> int:
        result = 0

        if self.zero:
            result |= int(Flag.ZERO)

        if self.negative:
            result |= int(Flag.NEGATIVE)

        if self.carry:
            result |= int(Flag.CARRY)

        if self.overflow:
            result |= int(Flag.OVERFLOW)

        return result

    @value.setter
    def value(self, raw: int) -> None:
        raw = int(raw)

        self.zero = bool(raw & int(Flag.ZERO))
        self.negative = bool(raw & int(Flag.NEGATIVE))
        self.carry = bool(raw & int(Flag.CARRY))
        self.overflow = bool(raw & int(Flag.OVERFLOW))

    def set_flag(
        self,
        flag: Flag,
        state: bool
    ) -> None:
        state = bool(state)

        if flag == Flag.ZERO:
            self.zero = state

        elif flag == Flag.NEGATIVE:
            self.negative = state

        elif flag == Flag.CARRY:
            self.carry = state

        elif flag == Flag.OVERFLOW:
            self.overflow = state

        else:
            raise ValueError(
                f"Unsupported CPU123 flag: {flag}"
            )

    def get_flag(self, flag: Flag) -> bool:
        if flag == Flag.ZERO:
            return self.zero

        if flag == Flag.NEGATIVE:
            return self.negative

        if flag == Flag.CARRY:
            return self.carry

        if flag == Flag.OVERFLOW:
            return self.overflow

        raise ValueError(
            f"Unsupported CPU123 flag: {flag}"
        )

    def update_result(
        self,
        result: Any,
        carry: bool | None = None,
        overflow: bool | None = None,
    ) -> None:
        """Update zero and negative flags after an ALU operation."""

        if isinstance(result, bool):
            numeric = int(result)
        else:
            numeric = result

        try:
            self.zero = numeric == 0
            self.negative = numeric < 0

        except (TypeError, ValueError):
            self.zero = not bool(result)
            self.negative = False

        if carry is not None:
            self.carry = bool(carry)

        if overflow is not None:
            self.overflow = bool(overflow)

    def clear(self) -> None:
        self.zero = False
        self.negative = False
        self.carry = False
        self.overflow = False

    def reset(self) -> None:
        self.clear()

    def snapshot(self) -> dict[str, bool]:
        return {
            "ZERO": self.zero,
            "NEGATIVE": self.negative,
            "CARRY": self.carry,
            "OVERFLOW": self.overflow,
        }

    def __str__(self) -> str:
        return (
            f"Z={int(self.zero)} "
            f"N={int(self.negative)} "
            f"C={int(self.carry)} "
            f"V={int(self.overflow)} "
            f"(0x{self.value:02X})"
        )


# Backward-friendly alias.
CPUFlags = FlagsRegister