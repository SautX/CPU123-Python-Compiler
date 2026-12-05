"""CPU123 Digital Signal Processing package."""

from .mac_unit import (
    MACUnit,
    MACError,
    MACStatistics,
    CPU123MAC,
)

from .accumulator import (
    Accumulator,
    AccumulatorError,
    DSPAccumulator,
)

from .circular_buffer import (
    CircularBuffer,
    CircularBufferError,
    DSPCircularBuffer,
)

from .fir_filter import (
    FIRFilter,
    FIRFilterError,
    FIRStatistics,
    DigitalFIRFilter,
)

from .iir_filter import (
    IIRFilter,
    IIRFilterError,
    IIRStatistics,
    DigitalIIRFilter,
)

from .dsp_instruction_handler import (
    DSPOpcode,
    DSPInstruction,
    DSPExecutionResult,
    DSPInstructionError,
    DSPInstructionHandler,
    CPU123DSPHandler,
)

__all__ = [
    "MACUnit",
    "MACError",
    "MACStatistics",
    "CPU123MAC",

    "Accumulator",
    "AccumulatorError",
    "DSPAccumulator",

    "CircularBuffer",
    "CircularBufferError",
    "DSPCircularBuffer",

    "FIRFilter",
    "FIRFilterError",
    "FIRStatistics",
    "DigitalFIRFilter",

    "IIRFilter",
    "IIRFilterError",
    "IIRStatistics",
    "DigitalIIRFilter",

    "DSPOpcode",
    "DSPInstruction",
    "DSPExecutionResult",
    "DSPInstructionError",
    "DSPInstructionHandler",
    "CPU123DSPHandler",
]