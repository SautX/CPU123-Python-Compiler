"""CPU123 Analog Processing and Control package."""

from .analog_control import (
    AnalogControl,
    AnalogChannel,
    AnalogMode,
    AnalogError,
    AnalogChannelError,
    AnalogConfigurationError,
    CPU123AnalogControl,
)

from .analog_instruction_handler import (
    AnalogOpcode,
    AnalogInstruction,
    AnalogExecutionResult,
    AnalogInstructionHandler,
    AnalogInstructionError,
    CPU123AnalogHandler,
)

__all__ = [
    "AnalogControl",
    "AnalogChannel",
    "AnalogMode",
    "AnalogError",
    "AnalogChannelError",
    "AnalogConfigurationError",
    "CPU123AnalogControl",
    "AnalogOpcode",
    "AnalogInstruction",
    "AnalogExecutionResult",
    "AnalogInstructionHandler",
    "AnalogInstructionError",
    "CPU123AnalogHandler",
]