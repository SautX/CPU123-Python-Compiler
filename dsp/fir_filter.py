"""CPU123 DSP FIR filter implementation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .circular_buffer import CircularBuffer
from .mac_unit import MACUnit


class FIRFilterError(RuntimeError):
    """FIR filter execution error."""


@dataclass
class FIRStatistics:
    samples_processed: int = 0
    multiply_accumulates: int = 0


class FIRFilter:
    """Finite Impulse Response digital filter.

    Equation:
        y[n] = b[0]*x[n] + b[1]*x[n-1] + ... + b[N-1]*x[n-N+1]

    The first coefficient operates on the current input sample.
    """

    def __init__(
        self,
        coefficients: Iterable[int | float],
        fixed_point_fractional_bits: int = 0,
        accumulator_bits: int = 64,
        use_mac: bool = True,
    ) -> None:
        self.coefficients = [
            float(value)
            if isinstance(value, float)
            else int(value)
            for value in coefficients
        ]

        if not self.coefficients:
            raise ValueError(
                "FIR filter must have at least one coefficient"
            )

        self.order = len(self.coefficients) - 1
        self.taps = len(self.coefficients)

        self.fixed_point_fractional_bits = (
            fixed_point_fractional_bits
        )

        self.input_buffer = CircularBuffer(
            self.taps,
            default_value=0
        )

        self.mac = MACUnit(
            accumulator_bits=accumulator_bits,
            fractional_bits=fixed_point_fractional_bits,
            saturate=True,
        )

        self.use_mac = use_mac

        self.statistics = FIRStatistics()

    def process_sample(
        self,
        sample: int | float
    ) -> int | float:
        """Process one input sample and return one output sample."""

        self.input_buffer.write(sample)

        accumulator: int | float = 0

        for index, coefficient in enumerate(self.coefficients):
            delayed_sample = self.input_buffer.read_delay(index)

            if self.use_mac:
                product = self.mac.multiply(
                    delayed_sample,
                    coefficient
                )

                accumulator = self.mac.accumulate(
                    accumulator,
                    product
                )

                self.statistics.multiply_accumulates += 1

            else:
                accumulator += (
                    delayed_sample * coefficient
                )

        self.statistics.samples_processed += 1

        return accumulator

    def process(
        self,
        samples: Iterable[int | float]
    ) -> list[int | float]:
        """Process an entire sequence of samples."""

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
        """Reset the FIR input history and statistics."""

        self.input_buffer.reset()
        self.mac.reset()
        self.statistics = FIRStatistics()

    def update_coefficients(
        self,
        coefficients: Iterable[int | float],
        reset_history: bool = True
    ) -> None:
        new_coefficients = list(coefficients)

        if not new_coefficients:
            raise ValueError(
                "FIR filter must have at least one coefficient"
            )

        self.coefficients = new_coefficients

        self.order = len(new_coefficients) - 1
        self.taps = len(new_coefficients)

        if reset_history:
            self.input_buffer = CircularBuffer(
                self.taps,
                default_value=0
            )

    def get_coefficients(self) -> list[int | float]:
        return list(self.coefficients)

    def get_state(self) -> dict:
        return {
            "coefficients": self.get_coefficients(),
            "order": self.order,
            "taps": self.taps,
            "input_history": self.input_buffer.history(),
            "statistics": {
                "samples_processed": self.statistics.samples_processed,
                "multiply_accumulates": self.statistics.multiply_accumulates,
            },
        }


DigitalFIRFilter = FIRFilter