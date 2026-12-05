"""CPU123 analog instruction handler.

Provides high-level analog operations and encoded analog extension
instructions for the CPU123 processor.

Analog extension opcodes:
    0x70 - ADC_READ
    0x71 - ADC_READ_VOLTAGE
    0x72 - DAC_WRITE
    0x73 - DAC_READ
    0x74 - ADC_COMPARE
    0x75 - SET_THRESHOLD
    0x76 - SET_MODE
    0x77 - DAC_WRITE_VOLTAGE

Encoded operand conventions:
    Register:     bits 15-12
    Channel:      bits 11-0

For SET_MODE:
    Mode:         bits 15-12
    Channel:      bits 11-0

Mode values:
    0 = INPUT
    1 = OUTPUT
    2 = BIDIRECTIONAL
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any

from .analog_control import (
    AnalogControl,
    AnalogMode,
    AnalogError,
)


class AnalogInstructionError(RuntimeError):
    """Raised when analog instruction execution fails."""


class AnalogOpcode(IntEnum):
    ADC_READ = 0x70
    ADC_READ_VOLTAGE = 0x71
    DAC_WRITE = 0x72
    DAC_READ = 0x73
    ADC_COMPARE = 0x74
    SET_THRESHOLD = 0x75
    SET_MODE = 0x76
    DAC_WRITE_VOLTAGE = 0x77


@dataclass
class AnalogInstruction:
    """High-level analog instruction."""

    opcode: str | AnalogOpcode
    operands: tuple[Any, ...] = ()
    destination: Any = None

    def __post_init__(self) -> None:
        if isinstance(self.opcode, AnalogOpcode):
            self.opcode = self.opcode.name
        else:
            self.opcode = str(self.opcode).upper()

        self.operands = tuple(self.operands)


@dataclass
class AnalogExecutionResult:
    """Result of one analog instruction."""

    opcode: str
    result: Any = None
    destination: Any = None
    channel: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class AnalogInstructionHandler:
    """CPU123 analog instruction execution engine."""

    MODE_ENCODING = {
        0: AnalogMode.INPUT,
        1: AnalogMode.OUTPUT,
        2: AnalogMode.BIDIRECTIONAL,
    }

    MODE_TO_ENCODING = {
        AnalogMode.INPUT: 0,
        AnalogMode.OUTPUT: 1,
        AnalogMode.BIDIRECTIONAL: 2,
    }

    ALIASES = {
        "READ_ADC": "ADC_READ",
        "ANALOG_READ": "ADC_READ",
        "READ_ADC_VOLTAGE": "ADC_READ_VOLTAGE",
        "ADC_VOLTAGE": "ADC_READ_VOLTAGE",
        "WRITE_DAC": "DAC_WRITE",
        "ANALOG_WRITE": "DAC_WRITE",
        "READ_DAC": "DAC_READ",
        "DAC_VOLTAGE": "DAC_READ_VOLTAGE",
        "SET_ANALOG_MODE": "SET_MODE",
        "ANALOG_COMPARE": "ADC_COMPARE",
        "COMPARE_ADC": "ADC_COMPARE",
        "SET_ADC_THRESHOLD": "SET_THRESHOLD",
    }

    def __init__(
        self,
        registers: Any = None,
        analog_control: AnalogControl | None = None,
        channel_count: int = 8,
    ) -> None:

        self.registers = registers

        self.analog_control = (
            analog_control
            if analog_control is not None
            else AnalogControl(channel_count=channel_count)
        )

        self.instructions_executed = 0
        self.last_result: AnalogExecutionResult | None = None

    # ---------------------------------------------------------
    # Register access
    # ---------------------------------------------------------

    @staticmethod
    def _register_index(register: Any) -> int:

        if isinstance(register, str):
            name = register.strip().upper()

            if not name.startswith("R"):
                raise AnalogInstructionError(
                    f"Invalid register name: {register}"
                )

            if not name[1:].isdigit():
                raise AnalogInstructionError(
                    f"Invalid register name: {register}"
                )

            index = int(name[1:])

        else:
            index = int(register)

        if not 0 <= index <= 15:
            raise AnalogInstructionError(
                f"Register index must be 0..15: {index}"
            )

        return index

    def _read_register(self, register: Any) -> Any:

        if self.registers is None:
            raise AnalogInstructionError(
                "CPU123 register file is not connected"
            )

        if hasattr(self.registers, "read"):
            return self.registers.read(register)

        index = self._register_index(register)

        if isinstance(self.registers, dict):
            for key in (f"R{index}", index):
                if key in self.registers:
                    return self.registers[key]

            raise AnalogInstructionError(
                f"Register R{index} does not exist"
            )

        if isinstance(self.registers, (list, tuple)):
            try:
                return self.registers[index]
            except IndexError as exc:
                raise AnalogInstructionError(
                    f"Register R{index} is unavailable"
                ) from exc

        raise AnalogInstructionError(
            "Unsupported CPU123 register file"
        )

    def _write_register(
        self,
        register: Any,
        value: Any
    ) -> None:

        if self.registers is None:
            raise AnalogInstructionError(
                "CPU123 register file is not connected"
            )

        if hasattr(self.registers, "write"):
            self.registers.write(register, value)
            return

        index = self._register_index(register)

        if isinstance(self.registers, dict):
            self.registers[f"R{index}"] = value
            return

        if isinstance(self.registers, list):
            if index >= len(self.registers):
                raise AnalogInstructionError(
                    f"Register R{index} is unavailable"
                )

            self.registers[index] = value
            return

        raise AnalogInstructionError(
            "Unsupported CPU123 register file"
        )

    def _resolve_value(self, value: Any) -> Any:
        """Resolve register operands or immediate values."""

        if hasattr(value, "kind"):
            kind = getattr(value, "kind")
            kind = getattr(kind, "name", kind)
            kind = str(kind).upper()

            raw = getattr(value, "value", None)

            if kind in {"REG", "REGISTER"}:
                return self._read_register(raw)

            if kind in {"IMM", "IMMEDIATE", "CONSTANT"}:
                return raw

            if kind == "VREG":
                raise AnalogInstructionError(
                    "Virtual registers must be allocated before analog execution"
                )

        if isinstance(value, str):
            name = value.strip().upper()

            if name.startswith("R") and name[1:].isdigit():
                return self._read_register(name)

        return value

    def _write_destination(
        self,
        destination: Any,
        value: Any
    ) -> Any:

        if destination is None:
            return value

        self._write_register(
            destination,
            value
        )

        return value

    @staticmethod
    def _validate_channel(channel: Any) -> int:

        try:
            result = int(channel)
        except (ValueError, TypeError) as exc:
            raise AnalogInstructionError(
                f"Invalid analog channel: {channel}"
            ) from exc

        if not 0 <= result <= 0x0FFF:
            raise AnalogInstructionError(
                f"Analog channel must fit in 12 bits: {result}"
            )

        return result

    def _make_result(
        self,
        opcode: str,
        value: Any,
        destination: Any,
        channel: int | None,
        metadata: dict[str, Any] | None = None,
    ) -> AnalogExecutionResult:

        self._write_destination(
            destination,
            value
        )

        self.instructions_executed += 1

        result = AnalogExecutionResult(
            opcode=opcode,
            result=value,
            destination=destination,
            channel=channel,
            metadata=metadata or {},
        )

        self.last_result = result

        return result

    # ---------------------------------------------------------
    # High-level analog instruction execution
    # ---------------------------------------------------------

    def execute(
        self,
        opcode: str | AnalogOpcode,
        *operands: Any,
        destination: Any = None,
    ) -> AnalogExecutionResult:

        if isinstance(opcode, AnalogOpcode):
            operation = opcode.name
        else:
            operation = str(opcode).upper()

        operation = self.ALIASES.get(
            operation,
            operation
        )

        try:

            # ADC digital reading
            if operation == "ADC_READ":

                if len(operands) != 1:
                    raise AnalogInstructionError(
                        "ADC_READ requires a channel"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                value = self.analog_control.read_adc(channel)

                metadata = {
                    "voltage": self.analog_control.read_adc_voltage(
                        channel
                    ),
                    "resolution_bits": (
                        self.analog_control
                        .get_channel(channel).adc_bits
                    ),
                }

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    metadata,
                )

            # ADC voltage reading
            if operation == "ADC_READ_VOLTAGE":

                if len(operands) != 1:
                    raise AnalogInstructionError(
                        "ADC_READ_VOLTAGE requires a channel"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                value = self.analog_control.read_adc_voltage(
                    channel
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "adc_code": (
                            self.analog_control.read_adc(channel)
                        )
                    },
                )

            # DAC digital write
            if operation == "DAC_WRITE":

                if len(operands) != 2:
                    raise AnalogInstructionError(
                        "DAC_WRITE requires channel and digital code"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                code = self._resolve_value(operands[1])

                value = self.analog_control.write_dac(
                    channel,
                    code,
                    as_voltage=False,
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "output_voltage": (
                            self.analog_control.read_dac_voltage(
                                channel
                            )
                        )
                    },
                )

            # DAC voltage write
            if operation == "DAC_WRITE_VOLTAGE":

                if len(operands) != 2:
                    raise AnalogInstructionError(
                        "DAC_WRITE_VOLTAGE requires channel and voltage"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                voltage = self._resolve_value(operands[1])

                value = self.analog_control.write_dac_voltage(
                    channel,
                    voltage,
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "dac_code": (
                            self.analog_control.read_dac(channel)
                        )
                    },
                )

            # DAC digital reading
            if operation == "DAC_READ":

                if len(operands) != 1:
                    raise AnalogInstructionError(
                        "DAC_READ requires a channel"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                value = self.analog_control.read_dac(channel)

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "voltage": (
                            self.analog_control.read_dac_voltage(
                                channel
                            )
                        )
                    },
                )

            # DAC voltage reading
            if operation == "DAC_READ_VOLTAGE":

                if len(operands) != 1:
                    raise AnalogInstructionError(
                        "DAC_READ_VOLTAGE requires a channel"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                value = self.analog_control.read_dac_voltage(
                    channel
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "dac_code": (
                            self.analog_control.read_dac(channel)
                        )
                    },
                )

            # Threshold configuration
            if operation == "SET_THRESHOLD":

                if len(operands) != 2:
                    raise AnalogInstructionError(
                        "SET_THRESHOLD requires channel and threshold voltage"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                threshold = self._resolve_value(operands[1])

                self.analog_control.set_threshold(
                    channel,
                    threshold,
                )

                return self._make_result(
                    operation,
                    threshold,
                    destination,
                    channel,
                )

            # Threshold comparison
            if operation == "ADC_COMPARE":

                if len(operands) not in (1, 2):
                    raise AnalogInstructionError(
                        "ADC_COMPARE requires channel and optional operator"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                operator = (
                    str(operands[1])
                    if len(operands) == 2
                    else ">="
                )

                value = self.analog_control.compare_threshold(
                    channel,
                    operator,
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                    {
                        "input_voltage": (
                            self.analog_control.read_adc_voltage(
                                channel
                            )
                        ),
                        "threshold_voltage": (
                            self.analog_control
                            .get_channel(channel)
                            .threshold_voltage
                        ),
                        "operator": operator,
                    },
                )

            # Channel mode configuration
            if operation == "SET_MODE":

                if len(operands) != 2:
                    raise AnalogInstructionError(
                        "SET_MODE requires channel and mode"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                mode_value = self._resolve_value(operands[1])

                self.analog_control.set_mode(
                    channel,
                    mode_value,
                )

                return self._make_result(
                    operation,
                    self.analog_control
                    .get_channel(channel)
                    .mode.value,
                    destination,
                    channel,
                )

            # ADC input injection (simulated external signal)
            if operation == "SET_INPUT_VOLTAGE":

                if len(operands) != 2:
                    raise AnalogInstructionError(
                        "SET_INPUT_VOLTAGE requires channel and voltage"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                voltage = self._resolve_value(operands[1])

                value = self.analog_control.set_input_voltage(
                    channel,
                    voltage,
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                )

            # Read channel status
            if operation == "CHANNEL_STATUS":

                if len(operands) != 1:
                    raise AnalogInstructionError(
                        "CHANNEL_STATUS requires a channel"
                    )

                channel = self._validate_channel(
                    self._resolve_value(operands[0])
                )

                value = self.analog_control.channel_status(
                    channel
                )

                return self._make_result(
                    operation,
                    value,
                    destination,
                    channel,
                )

            raise AnalogInstructionError(
                f"Unsupported analog instruction: {operation}"
            )

        except AnalogError as exc:
            raise AnalogInstructionError(
                f"{operation} failed: {exc}"
            ) from exc

    def execute_instruction(
        self,
        instruction: AnalogInstruction
    ) -> AnalogExecutionResult:

        if not isinstance(instruction, AnalogInstruction):
            raise TypeError(
                "Expected an AnalogInstruction object"
            )

        return self.execute(
            instruction.opcode,
            *instruction.operands,
            destination=instruction.destination,
        )

    # ---------------------------------------------------------
    # Encoded instruction support
    # ---------------------------------------------------------

    def execute_encoded(
        self,
        opcode: int | AnalogOpcode,
        operand: int,
    ) -> AnalogExecutionResult:
        """Execute one 16-bit operand analog extension instruction."""

        try:
            operation = AnalogOpcode(int(opcode))
        except ValueError as exc:
            raise AnalogInstructionError(
                f"Unknown analog opcode: {opcode}"
            ) from exc

        operand = int(operand)

        if not 0 <= operand <= 0xFFFF:
            raise AnalogInstructionError(
                "Analog instruction operand must fit in 16 bits"
            )

        register = (operand >> 12) & 0xF
        channel = operand & 0x0FFF

        # ADC_READ: destination register + channel.
        if operation == AnalogOpcode.ADC_READ:

            return self.execute(
                "ADC_READ",
                channel,
                destination=register,
            )

        # ADC_READ_VOLTAGE: destination register + channel.
        if operation == AnalogOpcode.ADC_READ_VOLTAGE:

            return self.execute(
                "ADC_READ_VOLTAGE",
                channel,
                destination=register,
            )

        # DAC_WRITE: source register + channel.
        if operation == AnalogOpcode.DAC_WRITE:

            value = self._read_register(register)

            return self.execute(
                "DAC_WRITE",
                channel,
                value,
            )

        # DAC_READ: destination register + channel.
        if operation == AnalogOpcode.DAC_READ:

            return self.execute(
                "DAC_READ",
                channel,
                destination=register,
            )

        # ADC_COMPARE: destination register + channel.
        if operation == AnalogOpcode.ADC_COMPARE:

            return self.execute(
                "ADC_COMPARE",
                channel,
                destination=register,
            )

        # SET_THRESHOLD: threshold source register + channel.
        if operation == AnalogOpcode.SET_THRESHOLD:

            threshold = self._read_register(register)

            return self.execute(
                "SET_THRESHOLD",
                channel,
                threshold,
            )

        # SET_MODE: mode number + channel.
        if operation == AnalogOpcode.SET_MODE:

            mode_number = register

            if mode_number not in self.MODE_ENCODING:
                raise AnalogInstructionError(
                    f"Invalid analog mode encoding: {mode_number}"
                )

            mode = self.MODE_ENCODING[mode_number]

            return self.execute(
                "SET_MODE",
                channel,
                mode,
            )

        # DAC_WRITE_VOLTAGE: source register + channel.
        if operation == AnalogOpcode.DAC_WRITE_VOLTAGE:

            voltage = self._read_register(register)

            return self.execute(
                "DAC_WRITE_VOLTAGE",
                channel,
                voltage,
            )

        raise AnalogInstructionError(
            f"Analog opcode not implemented: {operation.name}"
        )

    # ---------------------------------------------------------
    # State and statistics
    # ---------------------------------------------------------

    def reset(self) -> None:

        self.analog_control.reset()

        self.instructions_executed = 0
        self.last_result = None

    def get_statistics(self) -> dict[str, Any]:

        return {
            "instructions_executed": self.instructions_executed,
            "analog_control": (
                self.analog_control.get_statistics()
            ),
        }

    def get_state(self) -> dict[str, Any]:

        return {
            "statistics": self.get_statistics(),
            "channels": {
                str(channel_id): (
                    self.analog_control.channel_status(channel_id)
                )
                for channel_id in self.analog_control.channels
            },
            "last_result": (
                None
                if self.last_result is None
                else {
                    "opcode": self.last_result.opcode,
                    "result": self.last_result.result,
                    "channel": self.last_result.channel,
                    "metadata": self.last_result.metadata,
                }
            ),
        }


CPU123AnalogHandler = AnalogInstructionHandler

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
