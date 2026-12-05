"""CPU123 DSP Multiply-Accumulate (MAC) unit."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union


Number = Union[int, float]


class MACError(RuntimeError):
    """MAC unit execution error."""


@dataclass
class MACStatistics:
    multiplications: int = 0
    accumulations: int = 0
    overflows: int = 0


class MACUnit:
    """Multiply-Accumulate hardware model.

    Supports:
    - Integer multiplication
    - Floating-point multiplication
    - Fixed-point multiplication
    - Optional saturation to signed accumulator width

    For fixed-point multiplication, fractional_bits specifies how many
    low-order fractional bits are discarded from the integer product.
    """

    def __init__(
        self,
        accumulator_bits: int = 64,
        fractional_bits: int = 0,
        saturate: bool = True,
    ) -> None:
        if not 2 <= accumulator_bits <= 128:
            raise ValueError(
                "Accumulator width must be between 2 and 128 bits"
            )

        if not 0 <= fractional_bits < accumulator_bits:
            raise ValueError(
                "Invalid fixed-point fractional bit count"
            )

        self.accumulator_bits = accumulator_bits
        self.fractional_bits = fractional_bits
        self.saturate = saturate

        self.minimum = -(1 << (accumulator_bits - 1))
        self.maximum = (1 << (accumulator_bits - 1)) - 1

        self.statistics = MACStatistics()
        self.overflow = False

    def _limit(self, value: int) -> int:
        """Clamp an integer to the configured accumulator width."""

        if self.minimum <= value <= self.maximum:
            return value

        self.overflow = True
        self.statistics.overflows += 1

        if self.saturate:
            return max(
                self.minimum,
                min(self.maximum, value)
            )

        mask = (1 << self.accumulator_bits) - 1
        value &= mask

        sign_bit = 1 << (self.accumulator_bits - 1)

        if value & sign_bit:
            value -= 1 << self.accumulator_bits

        return value

    def multiply(
        self,
        a: Number,
        b: Number
    ) -> Number:
        """Multiply two inputs."""

        self.statistics.multiplications += 1

        if isinstance(a, float) or isinstance(b, float):
            return float(a) * float(b)

        product = int(a) * int(b)

        if self.fractional_bits:
            product >>= self.fractional_bits

        return self._limit(product)

    def accumulate(
        self,
        accumulator: Number,
        product: Number
    ) -> Number:
        """Add a product to an existing accumulator."""

        self.statistics.accumulations += 1

        if isinstance(accumulator, float) or isinstance(product, float):
            return float(accumulator) + float(product)

        result = int(accumulator) + int(product)

        return self._limit(result)

    def mac(
        self,
        a: Number,
        b: Number,
        accumulator: Number = 0,
    ) -> Number:
        """Calculate accumulator + (a * b)."""

        self.overflow = False

        product = self.multiply(a, b)

        return self.accumulate(
            accumulator,
            product
        )

    def multiply_only(
        self,
        a: Number,
        b: Number
    ) -> Number:
        return self.multiply(a, b)

    def reset_statistics(self) -> None:
        self.statistics = MACStatistics()

    def reset(self) -> None:
        self.reset_statistics()
        self.overflow = False

    def get_statistics(self) -> dict[str, int]:
        return {
            "multiplications": self.statistics.multiplications,
            "accumulations": self.statistics.accumulations,
            "overflows": self.statistics.overflows,
        }


CPU123MAC = MACUnit