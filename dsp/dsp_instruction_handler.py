"""CPU123 DSP instruction handler."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Iterable

from .mac_unit import MACUnit
from .accumulator import Accumulator
from .circular_buffer import CircularBuffer
from .fir_filter import FIRFilter
from .iir_filter import IIRFilter


class DSPInstructionError(RuntimeError):
    """DSP instruction execution error."""


class DSPOpcode(IntEnum):
    """CPU123 DSP extension opcodes.

    Reserved extension range: 0x60 to 0x67.
    """

    MAC = 0x60
    ACC_CLEAR = 0x61
    ACC_READ = 0x62
    FIR = 0x63
    IIR = 0x64
    CIRCULAR_WRITE = 0x65
    CIRCULAR_READ = 0x66
    ACC_LOAD = 0x67


@dataclass
class DSPInstruction:
    """High-level DSP instruction representation."""

    opcode: str | DSPOpcode
    operands: tuple[Any, ...] = ()
    destination: Any = None

    def __post_init__(self) -> None:
        if isinstance(self.opcode, DSPOpcode):
            self.opcode = self.opcode.name
        else:
            self.opcode = str(self.opcode).upper()

        self.operands = tuple(self.operands)


@dataclass
class DSPExecutionResult:
    opcode: str
    result: Any = None
    destination: Any = None
    accumulator: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


class DSPInstructionHandler:
    """Execute CPU123 DSP operations.

    High-level usage:

        dsp.execute("MAC", 2, 3)
        dsp.execute("FIR", "lowpass", 1.0)
        dsp.execute("IIR", "filter1", 1.0)

    Encoded usage:

        dsp.execute_encoded(0x60, operand)

    A physical register file can be supplied to connect the DSP
    instructions to the CPU123 architecture.
    """

    def __init__(
        self,
        registers: Any = None,
        accumulator_bits: int = 64,
        fixed_point_fractional_bits: int = 0,
        saturate: bool = True,
    ) -> None:
        self.registers = registers

        self.mac_unit = MACUnit(
            accumulator_bits=accumulator_bits,
            fractional_bits=fixed_point_fractional_bits,
            saturate=saturate,
        )

        self.accumulator = Accumulator(
            width=accumulator_bits,
            saturate=saturate,
        )

        self.circular_buffers: dict[str | int, CircularBuffer] = {}
        self.fir_filters: dict[str | int, FIRFilter] = {}
        self.iir_filters: dict[str | int, IIRFilter] = {}

        self.instructions_executed = 0

        self.last_result: DSPExecutionResult | None = None

    # ---------------------------------------------------------
    # Register access
    # ---------------------------------------------------------

    def _read_register(self, register: Any) -> Any:
        """Read from RegisterFile, dict, list, or tuple."""

        if self.registers is None:
            raise DSPInstructionError(
                "No CPU123 register file is connected"
            )

        if hasattr(self.registers, "read"):
            return self.registers.read(register)

        if isinstance(self.registers, dict):
            if register in self.registers:
                return self.registers[register]

            if isinstance(register, int):
                name = f"R{register}"

                if name in self.registers:
                    return self.registers[name]

            raise DSPInstructionError(
                f"Register not found: {register}"
            )

        if isinstance(self.registers, (list, tuple)):
            index = self._register_index(register)

            try:
                return self.registers[index]
            except IndexError as exc:
                raise DSPInstructionError(
                    f"Invalid register index: {index}"
                ) from exc

        raise DSPInstructionError(
            "Unsupported register file interface"
        )

    def _write_register(
        self,
        register: Any,
        value: Any
    ) -> None:
        """Write to the connected CPU123 register file."""

        if self.registers is None:
            raise DSPInstructionError(
                "No CPU123 register file is connected"
            )

        if hasattr(self.registers, "write"):
            self.registers.write(register, value)
            return

        if isinstance(self.registers, dict):
            if isinstance(register, int):
                key = f"R{register}"
            else:
                key = register

            self.registers[key] = value
            return

        if isinstance(self.registers, list):
            index = self._register_index(register)

            if not 0 <= index < len(self.registers):
                raise DSPInstructionError(
                    f"Invalid register index: {index}"
                )

            self.registers[index] = value
            return

        raise DSPInstructionError(
            "Unsupported register file interface"
        )

    @staticmethod
    def _register_index(register: Any) -> int:
        if isinstance(register, str):
            name = register.upper()

            if not name.startswith("R"):
                raise DSPInstructionError(
                    f"Invalid register name: {register}"
                )

            if not name[1:].isdigit():
                raise DSPInstructionError(
                    f"Invalid register name: {register}"
                )

            index = int(name[1:])

        else:
            index = int(register)

        if not 0 <= index <= 15:
            raise DSPInstructionError(
                f"Register must be R0..R15, got {index}"
            )

        return index

    def _read_operand(self, operand: Any) -> Any:
        """Resolve register operands and immediate values."""

        if hasattr(operand, "kind"):
            kind = getattr(operand, "kind")
            kind_name = getattr(kind, "name", kind)
            kind_name = str(kind_name).upper()

            value = getattr(operand, "value", None)

            if kind_name in {"REG", "REGISTER"}:
                return self._read_register(value)

            if kind_name in {"IMM", "IMMEDIATE", "CONSTANT"}:
                return value

            if kind_name == "VREG":
                raise DSPInstructionError(
                    "DSP handler cannot directly read a virtual register"
                )

        if isinstance(operand, str):
            name = operand.upper()

            if name.startswith("R") and name[1:].isdigit():
                return self._read_register(name)

        return operand

    def _write_destination(
        self,
        destination: Any,
        value: Any
    ) -> Any:
        if destination is None:
            return value

        self._write_register(destination, value)
        return value

    # ---------------------------------------------------------
    # DSP component configuration
    # ---------------------------------------------------------

    def create_circular_buffer(
        self,
        buffer_id: str | int,
        capacity: int,
        default_value: Any = 0,
    ) -> CircularBuffer:
        if buffer_id in self.circular_buffers:
            raise DSPInstructionError(
                f"Circular buffer already exists: {buffer_id}"
            )

        buffer = CircularBuffer(
            capacity,
            default_value
        )

        self.circular_buffers[buffer_id] = buffer

        return buffer

    def create_fir_filter(
        self,
        filter_id: str | int,
        coefficients: Iterable[int | float],
        **kwargs: Any,
    ) -> FIRFilter:
        if filter_id in self.fir_filters:
            raise DSPInstructionError(
                f"FIR filter already exists: {filter_id}"
            )

        filter_instance = FIRFilter(
            coefficients,
            **kwargs
        )

        self.fir_filters[filter_id] = filter_instance

        return filter_instance

    def create_iir_filter(
        self,
        filter_id: str | int,
        b_coefficients: Iterable[int | float],
        a_coefficients: Iterable[int | float],
    ) -> IIRFilter:
        if filter_id in self.iir_filters:
            raise DSPInstructionError(
                f"IIR filter already exists: {filter_id}"
            )

        filter_instance = IIRFilter(
            b_coefficients,
            a_coefficients
        )

        self.iir_filters[filter_id] = filter_instance

        return filter_instance

    def _get_buffer(
        self,
        buffer_id: str | int
    ) -> CircularBuffer:
        try:
            return self.circular_buffers[buffer_id]
        except KeyError as exc:
            raise DSPInstructionError(
                f"Unknown circular buffer: {buffer_id}"
            ) from exc

    def _get_fir(
        self,
        filter_id: str | int
    ) -> FIRFilter:
        try:
            return self.fir_filters[filter_id]
        except KeyError as exc:
            raise DSPInstructionError(
                f"Unknown FIR filter: {filter_id}"
            ) from exc

    def _get_iir(
        self,
        filter_id: str | int
    ) -> IIRFilter:
        try:
            return self.iir_filters[filter_id]
        except KeyError as exc:
            raise DSPInstructionError(
                f"Unknown IIR filter: {filter_id}"
            ) from exc

    # ---------------------------------------------------------
    # Instruction execution
    # ---------------------------------------------------------

    def execute(
        self,
        opcode: str | DSPOpcode,
        *operands: Any,
        destination: Any = None,
    ) -> DSPExecutionResult:
        """Execute one high-level DSP instruction."""

        if isinstance(opcode, DSPOpcode):
            operation = opcode.name
        else:
            operation = str(opcode).upper()

        operation = operation.replace("-", "_").replace(" ", "_")

        result: Any = None
        metadata: dict[str, Any] = {}

        try:
            if operation == "MAC":
                if len(operands) != 2:
                    raise DSPInstructionError(
                        "MAC requires two operands"
                    )

                a = self._read_operand(operands[0])
                b = self._read_operand(operands[1])

                product = self.mac_unit.multiply(a, b)

                result = self.accumulator.add(product)

                metadata["product"] = product
                metadata["overflow"] = (
                    self.mac_unit.overflow
                    or self.accumulator.overflow
                )

            elif operation == "ACC_CLEAR":
                if operands:
                    raise DSPInstructionError(
                        "ACC_CLEAR does not accept operands"
                    )

                self.accumulator.clear()
                result = self.accumulator.read()

            elif operation == "ACC_READ":
                if operands:
                    raise DSPInstructionError(
                        "ACC_READ does not accept operands"
                    )

                result = self.accumulator.read()

            elif operation == "ACC_LOAD":
                if len(operands) != 1:
                    raise DSPInstructionError(
                        "ACC_LOAD requires one value"
                    )

                result = self.accumulator.load(
                    self._read_operand(operands[0])
                )

            elif operation == "ACC_ADD":
                if len(operands) != 1:
                    raise DSPInstructionError(
                        "ACC_ADD requires one value"
                    )

                result = self.accumulator.add(
                    self._read_operand(operands[0])
                )

            elif operation == "ACC_SUB":
                if len(operands) != 1:
                    raise DSPInstructionError(
                        "ACC_SUB requires one value"
                    )

                result = self.accumulator.subtract(
                    self._read_operand(operands[0])
                )

            elif operation == "FIR":
                if len(operands) != 2:
                    raise DSPInstructionError(
                        "FIR requires a filter ID and sample"
                    )

                filter_id = operands[0]
                sample = self._read_operand(operands[1])

                result = self._get_fir(
                    filter_id
                ).process_sample(sample)

            elif operation == "IIR":
                if len(operands) != 2:
                    raise DSPInstructionError(
                        "IIR requires a filter ID and sample"
                    )

                filter_id = operands[0]
                sample = self._read_operand(operands[1])

                result = self._get_iir(
                    filter_id
                ).process_sample(sample)

            elif operation == "CIRCULAR_WRITE":
                if len(operands) != 2:
                    raise DSPInstructionError(
                        "CIRCULAR_WRITE requires buffer ID and value"
                    )

                buffer_id = operands[0]
                value = self._read_operand(operands[1])

                self._get_buffer(buffer_id).write(value)

                result = value

            elif operation == "CIRCULAR_READ":
                if len(operands) != 2:
                    raise DSPInstructionError(
                        "CIRCULAR_READ requires buffer ID and delay"
                    )

                buffer_id = operands[0]
                delay = int(self._read_operand(operands[1]))

                result = self._get_buffer(
                    buffer_id
                ).read_delay(delay)

            else:
                raise DSPInstructionError(
                    f"Unsupported DSP instruction: {operation}"
                )

            self._write_destination(
                destination,
                result
            )

            self.instructions_executed += 1

            output = DSPExecutionResult(
                opcode=operation,
                result=result,
                destination=destination,
                accumulator=self.accumulator.read(),
                metadata=metadata,
            )

            self.last_result = output

            return output

        except (
            ValueError,
            TypeError,
            IndexError,
        ) as exc:
            if isinstance(exc, DSPInstructionError):
                raise

            raise DSPInstructionError(
                f"Failed to execute DSP operation {operation}: {exc}"
            ) from exc

    def execute_instruction(
        self,
        instruction: DSPInstruction
    ) -> DSPExecutionResult:
        """Execute a DSPInstruction object."""

        if not isinstance(instruction, DSPInstruction):
            raise TypeError(
                "Expected a DSPInstruction object"
            )

        return self.execute(
            instruction.opcode,
            *instruction.operands,
            destination=instruction.destination,
        )

    # ---------------------------------------------------------
    # Encoded extension instruction execution
    # ---------------------------------------------------------

    def execute_encoded(
        self,
        opcode: int | DSPOpcode,
        operand: int,
    ) -> DSPExecutionResult:
        """Execute an encoded DSP extension instruction.

        Operand formats:

        MAC:
            rd[15:12] | rs1[11:8] | rs2[7:4] | unused[3:0]

        ACC_CLEAR:
            operand = 0

        ACC_READ:
            rd[15:12] | unused[11:0]

        ACC_LOAD:
            source[15:12] | unused[11:0]

        FIR / IIR:
            rd[15:12] | rs[11:8] | filter_id[7:0]

        CIRCULAR_WRITE:
            rs[15:12] | buffer_id[11:0]

        CIRCULAR_READ:
            rd[15:12] | buffer_id[11:8] | delay[7:0]
        """

        try:
            operation = DSPOpcode(int(opcode))
        except ValueError as exc:
            raise DSPInstructionError(
                f"Unknown DSP opcode: {opcode}"
            ) from exc

        operand = int(operand)

        if not 0 <= operand <= 0xFFFF:
            raise DSPInstructionError(
                "DSP operand must fit in 16 bits"
            )

        if operation == DSPOpcode.MAC:
            rd = (operand >> 12) & 0xF
            rs1 = (operand >> 8) & 0xF
            rs2 = (operand >> 4) & 0xF

            return self.execute(
                DSPOpcode.MAC,
                self._read_register(rs1),
                self._read_register(rs2),
                destination=rd,
            )

        if operation == DSPOpcode.ACC_CLEAR:
            if operand != 0:
                raise DSPInstructionError(
                    "ACC_CLEAR operand must be zero"
                )

            return self.execute(DSPOpcode.ACC_CLEAR)

        if operation == DSPOpcode.ACC_READ:
            rd = (operand >> 12) & 0xF

            return self.execute(
                DSPOpcode.ACC_READ,
                destination=rd,
            )

        if operation == DSPOpcode.ACC_LOAD:
            source = (operand >> 12) & 0xF

            return self.execute(
                DSPOpcode.ACC_LOAD,
                self._read_register(source),
            )

        if operation in {
            DSPOpcode.FIR,
            DSPOpcode.IIR,
        }:
            rd = (operand >> 12) & 0xF
            rs = (operand >> 8) & 0xF
            filter_id = operand & 0xFF

            if operation == DSPOpcode.FIR:
                name = DSPOpcode.FIR
            else:
                name = DSPOpcode.IIR

            return self.execute(
                name,
                filter_id,
                self._read_register(rs),
                destination=rd,
            )

        if operation == DSPOpcode.CIRCULAR_WRITE:
            source = (operand >> 12) & 0xF
            buffer_id = operand & 0x0FFF

            return self.execute(
                DSPOpcode.CIRCULAR_WRITE,
                buffer_id,
                self._read_register(source),
            )

        if operation == DSPOpcode.CIRCULAR_READ:
            destination_register = (operand >> 12) & 0xF
            buffer_id = (operand >> 8) & 0xF
            delay = operand & 0xFF

            return self.execute(
                DSPOpcode.CIRCULAR_READ,
                buffer_id,
                delay,
                destination=destination_register,
            )

        raise DSPInstructionError(
            f"DSP instruction not implemented: {operation.name}"
        )

    # ---------------------------------------------------------
    # Reset and statistics
    # ---------------------------------------------------------

    def reset(self) -> None:
        self.accumulator.reset()
        self.mac_unit.reset()

        for buffer in self.circular_buffers.values():
            buffer.reset()

        for filter_instance in self.fir_filters.values():
            filter_instance.reset()

        for filter_instance in self.iir_filters.values():
            filter_instance.reset()

        self.instructions_executed = 0
        self.last_result = None

    def get_statistics(self) -> dict[str, Any]:
        return {
            "instructions_executed": self.instructions_executed,
            "mac": self.mac_unit.get_statistics(),
            "accumulator": self.accumulator.snapshot(),
            "circular_buffers": len(self.circular_buffers),
            "fir_filters": len(self.fir_filters),
            "iir_filters": len(self.iir_filters),
        }

    def get_state(self) -> dict[str, Any]:
        return {
            "accumulator": self.accumulator.snapshot(),
            "statistics": self.get_statistics(),
            "circular_buffers": {
                str(key): value.snapshot()
                for key, value in self.circular_buffers.items()
            },
            "fir_filters": {
                str(key): value.get_state()
                for key, value in self.fir_filters.items()
            },
            "iir_filters": {
                str(key): value.get_state()
                for key, value in self.iir_filters.items()
            },
        }


CPU123DSPHandler = DSPInstructionHandler