"""CPU123 virtual machine."""

from __future__ import annotations

from dataclasses import dataclass, field
import opcode
from typing import Any, Callable

from .instruction_set import Opcode
from .instruction_decoder import (
    DecodedInstruction,
    ExecutableImage,
    InstructionDecoder,
    InstructionDecoderError,
)
from .opcode_table import get_opcode_spec
from .registers import RegisterFile
from .memory import Memory
from .flags import FlagsRegister
from .alu import ALU, ALUError
from .control_unit import ControlUnit, ControlUnitError


class CPU123Error(RuntimeError):
    pass


class CPU123RuntimeError(CPU123Error):
    pass


@dataclass
class ExecutionResult:
    halted: bool
    return_value: Any = None
    output: list[str] = field(default_factory=list)
    cycles: int = 0
    instructions_executed: int = 0
    registers: dict[str, Any] = field(default_factory=dict)
    flags: dict[str, bool] = field(default_factory=dict)
    variables: dict[str, Any] = field(default_factory=dict)
    stack: dict[int, Any] = field(default_factory=dict)

    @property
    def output_text(self) -> str:
        return "\n".join(self.output)


class CPU123VirtualMachine:
    """Execute CPU123 machine instructions.

    It supports both:
    - Raw 3-byte instruction streams with separately supplied pools.
    - Complete CPU3 executable images created by BytecodeProgram.to_bytes().
    """

    def __init__(
        self,
        memory_size: int = 4096,
        integer_width: int = 32,
        max_cycles: int = 1_000_000,
        output_callback: Callable[[str], None] | None = None,
    ) -> None:
        self.registers = RegisterFile()
        self.memory = Memory(memory_size)
        self.flags = FlagsRegister()

        self.alu = ALU(
            integer_width=integer_width,
            flags=self.flags
        )

        self.control = ControlUnit()

        self.decoder = InstructionDecoder()

        self.max_cycles = int(max_cycles)

        if self.max_cycles <= 0:
            raise ValueError(
                "max_cycles must be positive"
            )

        self.output_callback = output_callback

        self.instructions: list[DecodedInstruction] = []
        self.constants: list[tuple[str, Any]] = []
        self.symbols: list[str] = []

        self.output: list[str] = []

        self.instructions_executed = 0
        self._loaded = False

    @property
    def pc(self) -> int:
        return self.control.pc

    @property
    def halted(self) -> bool:
        return self.control.halted

    def load(
        self,
        program: bytes | bytearray | ExecutableImage | list[DecodedInstruction],
        constants: list[Any] | None = None,
        symbols: list[str] | None = None,
    ) -> None:
        """Load a complete executable, raw byte stream, or decoded instructions."""

        try:
            if isinstance(program, ExecutableImage):
                image = program

            elif isinstance(program, (bytes, bytearray)):
                decoded = self.decoder.decode(bytes(program))

                if isinstance(decoded, ExecutableImage):
                    image = decoded
                else:
                    image = ExecutableImage(
                        version=1,
                        instructions=decoded,
                        constants=self._normalize_constants(
                            constants or []
                        ),
                        symbols=list(symbols or []),
                    )

            elif isinstance(program, list):
                if not all(
                    isinstance(item, DecodedInstruction)
                    for item in program
                ):
                    raise CPU123Error(
                        "Instruction list must contain DecodedInstruction objects"
                    )

                image = ExecutableImage(
                    version=1,
                    instructions=list(program),
                    constants=self._normalize_constants(
                        constants or []
                    ),
                    symbols=list(symbols or []),
                )

            else:
                raise TypeError(
                    "Unsupported program type"
                )

            self.instructions = list(image.instructions)
            self.constants = self._normalize_constants(
                image.constants
            )
            self.symbols = list(image.symbols)

            self.control.set_program_length(
                len(self.instructions)
            )

            self.control.reset()

            self.output.clear()
            self.instructions_executed = 0

            self._loaded = True

        except (
            InstructionDecoderError,
            TypeError,
            ValueError
        ) as exc:
            raise CPU123Error(
                f"Could not load CPU123 program: {exc}"
            ) from exc

    @staticmethod
    def _normalize_constants(
        constants: list[Any]
    ) -> list[tuple[str, Any]]:
        result: list[tuple[str, Any]] = []

        for item in constants:
            if (
                isinstance(item, tuple)
                and len(item) == 2
            ):
                kind, value = item
                result.append(
                    (str(kind).upper(), value)
                )

            else:
                value = item

                if isinstance(value, bool):
                    kind = "BOOL"
                elif isinstance(value, float):
                    kind = "FLOAT"
                elif isinstance(value, str):
                    kind = "STRING"
                else:
                    kind = "INT"

                result.append((kind, value))

        return result

    def reset(self) -> None:
        self.registers.reset()
        self.memory.reset()
        self.flags.reset()
        self.alu.reset_statistics()
        self.control.reset()

        self.output.clear()
        self.instructions_executed = 0

    def _register(self, index: int) -> Any:
        return self.registers.read(index)

    def _write_register(
        self,
        index: int,
        value: Any
    ) -> None:
        self.registers.write(index, value)

    def _read_constant(self, index: int) -> Any:
        if not 0 <= index < len(self.constants):
            raise CPU123RuntimeError(
                f"Constant pool index out of range: {index}"
            )

        return self.constants[index][1]

    def _read_symbol(self, index: int) -> str:
        if not 0 <= index < len(self.symbols):
            raise CPU123RuntimeError(
                f"Symbol table index out of range: {index}"
            )

        return self.symbols[index]

    @staticmethod
    def _decode_three(
        operand: int
    ) -> tuple[int, int, int]:
        return (
            (operand >> 12) & 0xF,
            (operand >> 8) & 0xF,
            (operand >> 4) & 0xF,
        )

    @staticmethod
    def _decode_two(
        operand: int
    ) -> tuple[int, int]:
        return (
            (operand >> 12) & 0xF,
            (operand >> 8) & 0xF,
        )

    @staticmethod
    def _decode_register_index(
        operand: int
    ) -> tuple[int, int]:
        return (
            (operand >> 12) & 0xF,
            operand & 0x0FFF,
        )

    def _print_value(
        self,
        value: Any
    ) -> None:
        text = str(value)

        self.output.append(text)

        if self.output_callback is not None:
            self.output_callback(text)

    def _execute_alu_three(
        self,
        opcode: Opcode,
        operand: int
    ) -> None:
        rd, rs1, rs2 = self._decode_three(operand)

        left = self._register(rs1)
        right = self._register(rs2)

        result = self.alu.execute(
            opcode,
            left,
            right
        )

        self._write_register(rd, result)

    def _execute_alu_two(
        self,
        opcode: Opcode,
        operand: int
    ) -> None:
        rd, rs = self._decode_two(operand)

        value = self._register(rs)

        result = self.alu.execute(
            opcode,
            value
        )

        self._write_register(rd, result)

    def _execute_instruction(
        self,
        instruction: DecodedInstruction
    ) -> None:
        try:
            opcode = Opcode(instruction.opcode)

        except ValueError as exc:
            raise CPU123RuntimeError(
                f"Unknown opcode 0x{instruction.opcode:02X}"
            ) from exc

        operand = instruction.operand

        # Validate that the opcode is registered.
        get_opcode_spec(opcode)

        # System instructions
        if opcode == Opcode.NOP:
            return

        if opcode == Opcode.HALT:
            self.control.halt()
            return
        if opcode == Opcode.RAISE_RANGE_STEP_ZERO:
            raise ValueError(
                "range() arg 3 must not be zero"
            )

        # Constants and variables
        if opcode == Opcode.LOAD_CONST:
            rd, constant_index = self._decode_register_index(
                operand
            )

            self._write_register(
                rd,
                self._read_constant(constant_index)
            )

            return

        if opcode == Opcode.LOAD_VAR:
            rd, symbol_index = self._decode_register_index(
                operand
            )

            variable = self._read_symbol(symbol_index)

            self._write_register(
                rd,
                self.memory.read_variable(variable)
            )

            return

        if opcode == Opcode.STORE_VAR:
            register, symbol_index = self._decode_register_index(
                operand
            )

            variable = self._read_symbol(symbol_index)

            self.memory.write_variable(
                variable,
                self._register(register)
            )

            return

        # Register movement
        if opcode == Opcode.MOV:
            rd, rs = self._decode_two(operand)

            self._write_register(
                rd,
                self._register(rs)
            )

            return

        # Stack spill management
        if opcode == Opcode.LOAD_SPILL:
            register, slot = self._decode_register_index(
                operand
            )

            self._write_register(
                register,
                self.memory.read_stack(slot)
            )

            return

        if opcode == Opcode.STORE_SPILL:
            register, slot = self._decode_register_index(
                operand
            )

            self.memory.write_stack(
                slot,
                self._register(register)
            )

            return

        # Integer and floating-point three-register instructions
        three_register_ops = {
            Opcode.ADD_I,
            Opcode.SUB_I,
            Opcode.MUL_I,
            Opcode.DIV_I,
            Opcode.FLOOR_DIV_I,
            Opcode.MOD_I,
            Opcode.POW_I,
            Opcode.ADD_F,
            Opcode.SUB_F,
            Opcode.MUL_F,
            Opcode.DIV_F,
            Opcode.POW_F,
            Opcode.CMP_EQ,
            Opcode.CMP_NE,
            Opcode.CMP_LT,
            Opcode.CMP_LE,
            Opcode.CMP_GT,
            Opcode.CMP_GE,
            Opcode.AND,
            Opcode.OR,
            Opcode.BIT_AND,
            Opcode.BIT_OR,
            Opcode.BIT_XOR,
            Opcode.SHL,
            Opcode.SHR,
        }

        if opcode in three_register_ops:
            self._execute_alu_three(opcode, operand)
            return

        # Unary operations and conversions
        two_register_ops = {
            Opcode.NEG_I,
            Opcode.POS_I,
            Opcode.NEG_F,
            Opcode.POS_F,
            Opcode.NOT,
            Opcode.BIT_NOT,
            Opcode.INT_TO_FLOAT,
            Opcode.FLOAT_TO_INT,
        }

        if opcode in two_register_ops:
            self._execute_alu_two(opcode, operand)
            return

        # Control flow
        if opcode == Opcode.JUMP:
            self.control.jump(operand)
            return

        if opcode == Opcode.JUMP_IF_FALSE:
            register = (operand >> 12) & 0xF
            target = operand & 0x0FFF

            if not bool(self._register(register)):
                self.control.jump(target)

            return

        if opcode == Opcode.JUMP_IF_TRUE:
            register = (operand >> 12) & 0xF
            target = operand & 0x0FFF

            if bool(self._register(register)):
                self.control.jump(target)

            return

        # Output instructions
        if opcode in {
            Opcode.PRINT_INT,
            Opcode.PRINT_FLOAT,
            Opcode.PRINT_BOOL,
            Opcode.PRINT_ANY,
        }:
            register = (operand >> 12) & 0xF
            value = self._register(register)

            if opcode == Opcode.PRINT_INT:
                value = int(value)

            elif opcode == Opcode.PRINT_FLOAT:
                value = float(value)

            elif opcode == Opcode.PRINT_BOOL:
                value = bool(value)

            self._print_value(value)
            return

        # Function return
        if opcode == Opcode.RETURN:
            register = (operand >> 12) & 0xF

            self.control.set_return_value(
                self._register(register)
            )

            return

        raise CPU123RuntimeError(
            f"Opcode {opcode.name} has no execution implementation"
        )

    def step(self) -> bool:
        """Execute one instruction.

        Returns False when execution has halted.
        """

        if not self._loaded:
            raise CPU123Error(
                "No program loaded. Call load() first."
            )

        if self.control.halted:
            return False

        if self.control.cycles >= self.max_cycles:
            raise CPU123RuntimeError(
                f"Execution limit exceeded: {self.max_cycles} cycles"
            )

        try:
            instruction = self.control.fetch(
                self.instructions
            )

            if instruction is None:
                return False

            self._execute_instruction(instruction)

            self.instructions_executed += 1

            return not self.control.halted

        except (
            ALUError,
            ControlUnitError,
            IndexError,
            TypeError,
            ValueError,
        ) as exc:
            raise CPU123RuntimeError(
                f"Execution error at address "
                f"{self.control.state.pc - 1}: {exc}"
            ) from exc

    def run(
        self,
        program: bytes | bytearray | ExecutableImage | list[DecodedInstruction] | None = None,
        constants: list[Any] | None = None,
        symbols: list[str] | None = None,
    ) -> ExecutionResult:
        """Execute a program until HALT, RETURN, or the end of the program."""

        if program is not None:
            self.load(
                program,
                constants=constants,
                symbols=symbols
            )

        if not self._loaded:
            raise CPU123Error(
                "No program loaded"
            )

        while not self.control.halted:
            self.step()

        return self.get_result()

    def get_result(self) -> ExecutionResult:
        return ExecutionResult(
            halted=self.control.halted,
            return_value=self.control.return_value,
            output=list(self.output),
            cycles=self.control.cycles,
            instructions_executed=self.instructions_executed,
            registers=self.registers.snapshot(),
            flags=self.flags.snapshot(),
            variables=self.memory.dump_variables(),
            stack=self.memory.dump_stack(),
        )

    def dump_state(self) -> str:
        return (
            "===== CPU123 STATE =====\n"
            f"PC: {self.control.pc}\n"
            f"Halted: {self.control.halted}\n"
            f"Cycles: {self.control.cycles}\n\n"
            "===== REGISTERS =====\n"
            f"{self.registers}\n\n"
            "===== FLAGS =====\n"
            f"{self.flags}\n\n"
            "===== VARIABLES =====\n"
            f"{self.memory.dump_variables()}\n\n"
            "===== STACK =====\n"
            f"{self.memory.dump_stack()}\n"
        )


# Main compatibility alias.
VirtualMachine = CPU123VirtualMachine

