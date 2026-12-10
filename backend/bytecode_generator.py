"""CPU123 bytecode encoder: 8-bit opcode + 16-bit operand.

Encoding:
- Three registers: rd[15:12], rs1[11:8], rs2[7:4].
- Two registers: rd[15:12], rs[11:8].
- Register + constant/symbol/stack index: reg[15:12], index[11:0].
- Conditional branch: condition register[15:12], address[11:0].
- Unconditional branch: 16-bit absolute instruction address.

Constants and variable names are stored in executable tables.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
import struct
from typing import Any, Iterable

from .instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)


class BytecodeGenerationError(RuntimeError):
    pass


class CPU123Opcode(IntEnum):
    NOP = 0x00
    HALT = 0x01
    LOAD_CONST = 0x02
    LOAD_VAR = 0x03
    STORE_VAR = 0x04
    MOV = 0x05
    LOAD_SPILL = 0x06
    STORE_SPILL = 0x07

    ADD_I = 0x10
    SUB_I = 0x11
    MUL_I = 0x12
    DIV_I = 0x13
    FLOOR_DIV_I = 0x14
    MOD_I = 0x15
    POW_I = 0x16
    NEG_I = 0x17
    POS_I = 0x18

    ADD_F = 0x20
    SUB_F = 0x21
    MUL_F = 0x22
    DIV_F = 0x23
    NEG_F = 0x24
    POS_F = 0x25
    POW_F = 0x26

    CMP_EQ = 0x30
    CMP_NE = 0x31
    CMP_LT = 0x32
    CMP_LE = 0x33
    CMP_GT = 0x34
    CMP_GE = 0x35
    AND = 0x36
    OR = 0x37
    NOT = 0x38
    BIT_AND = 0x39
    BIT_OR = 0x3A
    BIT_XOR = 0x3B
    BIT_NOT = 0x3C
    SHL = 0x3D
    SHR = 0x3E
    INT_TO_FLOAT = 0x3F

    JUMP = 0x40
    JUMP_IF_FALSE = 0x41
    JUMP_IF_TRUE = 0x42
    FLOAT_TO_INT = 0x43

    PRINT_INT = 0x50
    PRINT_FLOAT = 0x51
    PRINT_BOOL = 0x52
    PRINT_ANY = 0x53
    RETURN = 0x54
    RAISE_RANGE_STEP_ZERO = 0x55
    CALL = 0x56
    LOAD_ARG = 0x57
    TO_STRING = 0x58
    SET_ARG = 0x59


@dataclass(frozen=True)
class BytecodeInstruction:
    opcode: int
    operand: int = 0
    mnemonic: str = ""
    address: int = 0
    source_line: int | None = None

    def encode(self) -> bytes:
        if not 0 <= int(self.opcode) <= 0xFF:
            raise BytecodeGenerationError(
                f"Opcode out of 8-bit range: {self.opcode}"
            )

        if not 0 <= int(self.operand) <= 0xFFFF:
            raise BytecodeGenerationError(
                f"Operand out of 16-bit range: {self.operand}"
            )

        return bytes((
            int(self.opcode),
            (int(self.operand) >> 8) & 0xFF,
            int(self.operand) & 0xFF,
        ))

    @property
    def word(self) -> int:
        return (
            (int(self.opcode) << 16)
            | int(self.operand)
        )

    @property
    def hex(self) -> str:
        return f"{self.word:06X}"


@dataclass
class BytecodeProgram:
    instructions: list[BytecodeInstruction] = field(
        default_factory=list
    )
    constants: list[tuple[str, Any]] = field(
        default_factory=list
    )
    symbols: list[str] = field(default_factory=list)
    labels: dict[str, int] = field(default_factory=dict)
    version: int = 1

    MAGIC = b"CPU3"

    def instruction_bytes(self) -> bytes:
        return b"".join(
            item.encode()
            for item in self.instructions
        )

    def to_bytes(self) -> bytes:
        """Serialize a self-contained CPU123 executable image.

        Layout:
        magic(4), version(1), instruction_count(2),
        constant_count(2), symbol_count(2),
        3-byte instructions, tagged constants, UTF-8 symbols.
        """
        if len(self.instructions) > 0xFFFF:
            raise BytecodeGenerationError(
                "CPU123 image exceeds 65535 instructions"
            )

        if (
            len(self.constants) > 0x1000
            or len(self.symbols) > 0x1000
        ):
            raise BytecodeGenerationError(
                "Constant/symbol pool exceeds 4096 entries"
            )

        header = struct.pack(
            ">4sBHHH",
            self.MAGIC,
            self.version,
            len(self.instructions),
            len(self.constants),
            len(self.symbols),
        )

        body = bytearray(self.instruction_bytes())

        for kind, value in self.constants:
            if kind == "BOOL":
                body.extend(
                    b"\x03" + bytes((1 if value else 0,))
                )

            elif kind == "FLOAT":
                body.extend(
                    b"\x02" + struct.pack(">d", float(value))
                )

            elif kind == "STRING":
                data = str(value).encode("utf-8")

                if len(data) > 0xFFFF:
                    raise BytecodeGenerationError(
                        "String constant is too long"
                    )

                body.extend(
                    b"\x04"
                    + struct.pack(">H", len(data))
                    + data
                )

            else:
                integer = int(value)

                try:
                    packed = struct.pack(">q", integer)
                except struct.error as exc:
                    raise BytecodeGenerationError(
                        "Integer constant outside signed 64-bit range: "
                        f"{value}"
                    ) from exc

                body.extend(b"\x01" + packed)

        for symbol in self.symbols:
            data = symbol.encode("utf-8")

            if len(data) > 0xFFFF:
                raise BytecodeGenerationError(
                    f"Symbol name too long: {symbol!r}"
                )

            body.extend(
                struct.pack(">H", len(data)) + data
            )

        return header + bytes(body)

    def to_hex(self) -> str:
        return "\n".join(
            f"{item.address:04X}: {item.hex}  {item.mnemonic}"
            for item in self.instructions
        )


class BytecodeGenerator:
    _ALU_OPS = {
        "ADD_I", "SUB_I", "MUL_I", "DIV_I",
        "FLOOR_DIV_I", "MOD_I", "POW_I",
        "ADD_F", "SUB_F", "MUL_F", "DIV_F", "POW_F",
        "CMP_EQ", "CMP_NE", "CMP_LT",
        "CMP_LE", "CMP_GT", "CMP_GE",
        "AND", "OR", "BIT_AND", "BIT_OR",
        "BIT_XOR", "SHL", "SHR",
    }

    _UNARY_OPS = {
        "NEG_I", "POS_I", "NEG_F", "POS_F",
        "NOT", "BIT_NOT",
        "INT_TO_FLOAT", "FLOAT_TO_INT",
    }

    def __init__(self) -> None:
        self._constant_index: dict[tuple[str, Any], int] = {}
        self._symbol_index: dict[str, int] = {}

    @staticmethod
    def _reg_code(operand: MachineOperand) -> int:
        if operand.kind != "reg":
            raise BytecodeGenerationError(
                "Expected an allocated physical register, "
                f"got {operand.kind}:{operand.value!r}"
            )

        name = str(operand.value).upper()

        if name.startswith("R") and name[1:].isdigit():
            value = int(name[1:])
        elif name.isdigit():
            value = int(name)
        else:
            raise BytecodeGenerationError(
                f"Invalid CPU123 register name: {name}"
            )

        if not 0 <= value <= 15:
            raise BytecodeGenerationError(
                f"CPU123 register number must be 0..15, got {value}"
            )

        return value

    @staticmethod
    def _constant_key(
        operand: MachineOperand
    ) -> tuple[str, Any]:
        value = operand.value
        dtype = str(operand.data_type).upper()

        if isinstance(value, bool) or dtype == "BOOL":
            return "BOOL", bool(value)

        if isinstance(value, float) or dtype == "FLOAT":
            return "FLOAT", float(value)

        if isinstance(value, str) or dtype == "STRING":
            return "STRING", str(value)

        return "INT", int(value)

    def _constant_id(
        self,
        operand: MachineOperand,
        constants: list[tuple[str, Any]]
    ) -> int:
        key = self._constant_key(operand)

        if key not in self._constant_index:
            if len(constants) >= 0x1000:
                raise BytecodeGenerationError(
                    "More than 4096 constants are not supported"
                )

            self._constant_index[key] = len(constants)
            constants.append(key)

        return self._constant_index[key]

    def _symbol_id(
        self,
        operand: MachineOperand,
        symbols: list[str]
    ) -> int:
        if operand.kind != "symbol":
            raise BytecodeGenerationError(
                "Expected symbol operand, "
                f"got {operand.kind}:{operand.value!r}"
            )

        name = str(operand.value)

        if name not in self._symbol_index:
            if len(symbols) >= 0x1000:
                raise BytecodeGenerationError(
                    "More than 4096 symbols are not supported"
                )

            self._symbol_index[name] = len(symbols)
            symbols.append(name)

        return self._symbol_index[name]

    @staticmethod
    def _label_name(operand: MachineOperand) -> str:
        if operand.kind != "label":
            raise BytecodeGenerationError(
                "Expected label operand, "
                f"got {operand.kind}:{operand.value!r}"
            )

        return str(operand.value)

    @staticmethod
    def _pack_three_registers(
        operands: tuple[MachineOperand, ...]
    ) -> int:
        if len(operands) != 3:
            raise BytecodeGenerationError(
                "Three-register instruction expects rd, rs1, rs2"
            )

        rd, rs1, rs2 = (
            BytecodeGenerator._reg_code(item)
            for item in operands
        )

        return (
            (rd << 12)
            | (rs1 << 8)
            | (rs2 << 4)
        )

    @staticmethod
    def _pack_two_registers(
        operands: tuple[MachineOperand, ...]
    ) -> int:
        if len(operands) != 2:
            raise BytecodeGenerationError(
                "Two-register instruction expects rd, rs"
            )

        rd, rs = (
            BytecodeGenerator._reg_code(item)
            for item in operands
        )

        return (rd << 12) | (rs << 8)

    def _encode_one(
        self,
        instruction: SelectedInstruction,
        address: int,
        labels: dict[str, int],
        constants: list[tuple[str, Any]],
        symbols: list[str],
    ) -> BytecodeInstruction:
        op = instruction.opcode.upper()
        ops = instruction.operands

        try:
            opcode = CPU123Opcode[op]

        except KeyError:
            if op == "PRINT":
                value_type = (
                    ops[0].data_type.upper()
                    if ops
                    else instruction.result_type.upper()
                )

                opcode = {
                    "INT": CPU123Opcode.PRINT_INT,
                    "FLOAT": CPU123Opcode.PRINT_FLOAT,
                    "BOOL": CPU123Opcode.PRINT_BOOL,
                }.get(
                    value_type,
                    CPU123Opcode.PRINT_ANY
                )

            else:
                raise BytecodeGenerationError(
                    f"No CPU123 opcode mapping for {op}"
                )

        operand = 0

        if op in {"NOP", "HALT", "RAISE_RANGE_STEP_ZERO"}:
            if ops:
                raise BytecodeGenerationError(f"{op} expects no operands")

        elif op == "CALL":
            if len(ops) != 1:
                raise BytecodeGenerationError("CALL expects one function label")
            target = self._label_name(ops[0])
            if target not in labels:
                raise BytecodeGenerationError(f"Undefined function label: {target}")
            operand = labels[target]
            if not 0 <= operand <= 0xFFFF:
                raise BytecodeGenerationError("CALL target exceeds 16-bit address range")

        elif op in {"LOAD_ARG", "SET_ARG"}:
            if len(ops) != 2:
                raise BytecodeGenerationError(f"{op} expects (register, argument_slot)")
            slot_operand = ops[1]
            if slot_operand.kind != "imm":
                raise BytecodeGenerationError(f"{op} argument slot must be an immediate")
            slot = int(slot_operand.value)
            if not 0 <= slot <= 0x0FFF:
                raise BytecodeGenerationError(f"Argument slot out of range: {slot}")
            operand = (self._reg_code(ops[0]) << 12) | slot

        elif op == "TO_STRING":
            operand = self._pack_two_registers(ops)

        elif op == "LOAD_CONST":
            if len(ops) != 2 or ops[1].kind != "imm":
                raise BytecodeGenerationError(
                    "LOAD_CONST expects (register, immediate)"
                )

            register = self._reg_code(ops[0])
            constant_id = self._constant_id(
                ops[1], constants
            )

            operand = (register << 12) | constant_id

        elif op == "LOAD_VAR":
            if len(ops) != 2:
                raise BytecodeGenerationError(
                    "LOAD_VAR expects (register, symbol)"
                )

            operand = (
                (self._reg_code(ops[0]) << 12)
                | self._symbol_id(ops[1], symbols)
            )

        elif op == "STORE_VAR":
            if len(ops) != 2:
                raise BytecodeGenerationError(
                    "STORE_VAR expects (symbol, register)"
                )

            operand = (
                (self._reg_code(ops[1]) << 12)
                | self._symbol_id(ops[0], symbols)
            )

        elif op == "MOV":
            operand = self._pack_two_registers(ops)

        elif op == "LOAD_SPILL":
            if len(ops) != 2:
                raise BytecodeGenerationError(
                    "LOAD_SPILL expects (register, stack_slot)"
                )

            slot = int(ops[1].value)

            if not 0 <= slot <= 0x0FFF:
                raise BytecodeGenerationError(
                    f"Stack slot out of range: {slot}"
                )

            operand = (
                (self._reg_code(ops[0]) << 12)
                | slot
            )

        elif op == "STORE_SPILL":
            if len(ops) != 2:
                raise BytecodeGenerationError(
                    "STORE_SPILL expects (stack_slot, register)"
                )

            slot = int(ops[0].value)

            if not 0 <= slot <= 0x0FFF:
                raise BytecodeGenerationError(
                    f"Stack slot out of range: {slot}"
                )

            operand = (
                (self._reg_code(ops[1]) << 12)
                | slot
            )

        elif op in self._ALU_OPS:
            operand = self._pack_three_registers(ops)

        elif op in self._UNARY_OPS:
            operand = self._pack_two_registers(ops)

        elif op == "JUMP":
            target = self._label_name(ops[0])

            if target not in labels:
                raise BytecodeGenerationError(
                    f"Undefined jump label: {target}"
                )

            operand = labels[target]

            if operand > 0xFFFF:
                raise BytecodeGenerationError(
                    "JUMP target exceeds 16-bit address range"
                )

        elif op in {"JUMP_IF_FALSE", "JUMP_IF_TRUE"}:
            if len(ops) != 2:
                raise BytecodeGenerationError(
                    f"{op} expects (condition_register, label)"
                )

            target = self._label_name(ops[1])

            if target not in labels:
                raise BytecodeGenerationError(
                    f"Undefined jump label: {target}"
                )

            address_value = labels[target]

            if address_value > 0x0FFF:
                raise BytecodeGenerationError(
                    "Conditional jump target exceeds 12-bit address range"
                )

            operand = (
                (self._reg_code(ops[0]) << 12)
                | address_value
            )

        elif op == "PRINT":
            if len(ops) != 1:
                raise BytecodeGenerationError(
                    "PRINT expects one register"
                )

            operand = self._reg_code(ops[0]) << 12

        elif op == "RETURN":
            if ops:
                operand = self._reg_code(ops[0]) << 12

        else:
            raise BytecodeGenerationError(
                f"Encoder for {op} is not implemented"
            )

        return BytecodeInstruction(
            int(opcode),
            operand,
            op,
            address,
            instruction.source_line
        )

    def generate(
        self,
        instructions: Iterable[SelectedInstruction]
    ) -> BytecodeProgram:
        source = list(instructions)

        self._constant_index = {}
        self._symbol_index = {}

        labels: dict[str, int] = {}
        instruction_address = 0

        for item in source:
            if item.opcode.upper() == "LABEL":
                if not item.operands:
                    raise BytecodeGenerationError(
                        "LABEL instruction has no label name"
                    )

                name = str(item.operands[0].value)

                if name in labels:
                    raise BytecodeGenerationError(
                        f"Duplicate label: {name}"
                    )

                labels[name] = instruction_address

            else:
                instruction_address += 1

        if instruction_address > 0xFFFF:
            raise BytecodeGenerationError(
                "Program exceeds 65535 CPU123 instructions"
            )

        constants: list[tuple[str, Any]] = []
        symbols: list[str] = []
        output: list[BytecodeInstruction] = []

        for item in source:
            if item.opcode.upper() == "LABEL":
                continue

            output.append(
                self._encode_one(
                    item,
                    len(output),
                    labels,
                    constants,
                    symbols
                )
            )

        return BytecodeProgram(
            output,
            constants,
            symbols,
            labels
        )

    compile = generate
