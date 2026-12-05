"""CPU123 DSP accumulator register."""

from __future__ import annotations

from typing import Union


Number = Union[int, float]


class AccumulatorError(RuntimeError):
    """Accumulator execution error."""


class Accumulator:
    """Configurable signed DSP accumulator."""

    def __init__(
        self,
        width: int = 64,
        saturate: bool = True,
        initial_value: Number = 0,
    ) -> None:
        if not 2 <= width <= 128:
            raise ValueError(
                "Accumulator width must be between 2 and 128 bits"
            )

        self.width = width
        self.saturate = saturate

        self.minimum = -(1 << (width - 1))
        self.maximum = (1 << (width - 1)) - 1

        self.value: Number = 0
        self.overflow = False
        self.operations = 0

        self.load(initial_value)

    def _normalize(self, value: Number) -> Number:
        """Apply signed fixed-width limits to integer results."""

        if isinstance(value, float):
            return float(value)

        integer = int(value)

        if self.minimum <= integer <= self.maximum:
            return integer

        self.overflow = True

        if self.saturate:
            return max(
                self.minimum,
                min(self.maximum, integer)
            )

        mask = (1 << self.width) - 1
        integer &= mask

        sign_bit = 1 << (self.width - 1)

        if integer & sign_bit:
            integer -= 1 << self.width

        return integer

    def load(self, value: Number) -> Number:
        """Load a new accumulator value."""

        self.overflow = False
        self.value = self._normalize(value)

        self.operations += 1

        return self.value

    def read(self) -> Number:
        """Read the accumulator."""

        return self.value

    def add(self, value: Number) -> Number:
        """Add a value to the accumulator."""

        self.overflow = False

        self.value = self._normalize(
            self.value + value
        )

        self.operations += 1

        return self.value

    def subtract(self, value: Number) -> Number:
        """Subtract a value from the accumulator."""

        self.overflow = False

        self.value = self._normalize(
            self.value - value
        )

        self.operations += 1

        return self.value

    def multiply_accumulate(
        self,
        a: Number,
        b: Number
    ) -> Number:
        """Add the product of two values to the accumulator."""

        return self.add(a * b)

    def clear(self) -> None:
        """Clear the accumulator register."""

        self.value = 0
        self.overflow = False

    def reset(self) -> None:
        self.clear()
        self.operations = 0

    def is_zero(self) -> bool:
        return self.value == 0

    def snapshot(self) -> dict[str, Number | bool | int]:
        return {
            "value": self.value,
            "overflow": self.overflow,
            "width": self.width,
            "operations": self.operations,
        }

    def __int__(self) -> int:
        return int(self.value)

    def __float__(self) -> float:
        return float(self.value)

    def __repr__(self) -> str:
        return (
            f"Accumulator(value={self.value}, "
            f"width={self.width}, "
            f"overflow={self.overflow})"
        )


DSPAccumulator = Accumulator