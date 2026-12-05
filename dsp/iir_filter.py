"""CPU123 DSP IIR filter implementation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .circular_buffer import CircularBuffer


class IIRFilterError(RuntimeError):
    """IIR filter execution error."""


@dataclass
class IIRStatistics:
    samples_processed: int = 0
    multiplications: int = 0
    additions: int = 0


class IIRFilter:
    """Infinite Impulse Response filter.

    Uses the Direct Form I difference equation:

        y[n] = (
            b[0]*x[n] + ... + b[M]*x[n-M]
            - a[1]*y[n-1] - ... - a[N]*y[n-N]
        ) / a[0]

    Coefficient convention:
        b = feedforward coefficients
        a = feedback coefficients

    a[0] must be non-zero.
    """

    def __init__(
        self,
        b_coefficients: Iterable[int | float],
        a_coefficients: Iterable[int | float],
    ) -> None:
        self.b = list(b_coefficients)
        self.a = list(a_coefficients)

        if not self.b:
            raise ValueError(
                "IIR filter requires feedforward coefficients"
            )

        if not self.a:
            raise ValueError(
                "IIR filter requires feedback coefficients"
            )

        if self.a[0] == 0:
            raise ValueError(
                "IIR coefficient a[0] cannot be zero"
            )

        # Normalize coefficients so a[0] = 1.
        a0 = self.a[0]

        self.b = [
            value / a0
            for value in self.b
        ]

        self.a = [
            value / a0
            for value in self.a
        ]

        self.feedforward_order = len(self.b) - 1
        self.feedback_order = len(self.a) - 1

        self.input_buffer = CircularBuffer(
            len(self.b),
            default_value=0
        )

        # At least one position is allocated even for an order-zero
        # feedback polynomial.
        self.output_buffer = CircularBuffer(
            max(1, len(self.a) - 1),
            default_value=0
        )

        self.statistics = IIRStatistics()

    @staticmethod
    def _is_float(value: object) -> bool:
        return isinstance(value, float)

    def process_sample(
        self,
        sample: int | float
    ) -> int | float:
        """Process one input sample."""

        self.input_buffer.write(sample)

        # Feedforward path.
        result: int | float = 0

        for index, coefficient in enumerate(self.b):
            previous_input = self.input_buffer.read_delay(index)

            result += (
                coefficient * previous_input
            )

            self.statistics.multiplications += 1
            self.statistics.additions += 1

        # Feedback path.
        for index in range(1, len(self.a)):
            previous_output = (
                self.output_buffer.read_delay(index - 1)
            )

            result -= (
                self.a[index] * previous_output
            )

            self.statistics.multiplications += 1
            self.statistics.additions += 1

        # a[0] is normalized to one.
        output = result

        self.output_buffer.write(output)

        self.statistics.samples_processed += 1

        return output

    def process(
        self,
        samples: Iterable[int | float]
    ) -> list[int | float]:
        """Process a complete sample sequence."""

        return [
            self.process_sample(sample)
            for sample in samples
        ]

    def filter(
        self,
        samples: Iterable[int | float]
    ) -> list[int | float]:
        return self.process(samples)

    def reset(self) -> None:
        """Clear input/output history."""

        self.input_buffer.reset()
        self.output_buffer.reset()

        self.statistics = IIRStatistics()

    def update_coefficients(
        self,
        b_coefficients: Iterable[int | float],
        a_coefficients: Iterable[int | float],
        reset_history: bool = True,
    ) -> None:
        new_b = list(b_coefficients)
        new_a = list(a_coefficients)

        if not new_b or not new_a:
            raise ValueError(
                "IIR requires both b and a coefficients"
            )

        if new_a[0] == 0:
            raise ValueError(
                "a[0] cannot be zero"
            )

        a0 = new_a[0]

        self.b = [value / a0 for value in new_b]
        self.a = [value / a0 for value in new_a]

        self.feedforward_order = len(self.b) - 1
        self.feedback_order = len(self.a) - 1

        if reset_history:
            self.input_buffer = CircularBuffer(
                len(self.b),
                default_value=0
            )

            self.output_buffer = CircularBuffer(
                max(1, len(self.a) - 1),
                default_value=0
            )

    def get_coefficients(self) -> dict[str, list]:
        return {
            "b": list(self.b),
            "a": list(self.a),
        }

    def get_state(self) -> dict:
        return {
            "b_coefficients": list(self.b),
            "a_coefficients": list(self.a),
            "feedforward_order": self.feedforward_order,
            "feedback_order": self.feedback_order,
            "input_history": self.input_buffer.history(),
            "output_history": self.output_buffer.history(),
            "statistics": {
                "samples_processed": self.statistics.samples_processed,
                "multiplications": self.statistics.multiplications,
                "additions": self.statistics.additions,
            },
        }


DigitalIIRFilter = IIRFilter