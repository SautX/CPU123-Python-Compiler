
"""CPU123 instruction set definitions.

Instruction width: 24 bits
Opcode width:       8 bits
Operand width:      16 bits
Instruction size:   3 bytes
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, IntEnum


INSTRUCTION_BITS = 24
OPCODE_BITS = 8
OPERAND_BITS = 16
INSTRUCTION_SIZE = 3

MAX_OPCODE = (1 << OPCODE_BITS) - 1
MAX_OPERAND = (1 << OPERAND_BITS) - 1
MAX_INSTRUCTION = (1 << INSTRUCTION_BITS) - 1

REGISTER_COUNT = 16
REGISTER_BITS = 4
REGISTER_MASK = 0xF


class Opcode(IntEnum):
    """CPU123 machine instruction opcodes."""

    # System and data movement
    NOP = 0x00
    HALT = 0x01
    LOAD_CONST = 0x02
    LOAD_VAR = 0x03
    STORE_VAR = 0x04
    MOV = 0x05
    LOAD_SPILL = 0x06
    STORE_SPILL = 0x07

    # Integer arithmetic
    ADD_I = 0x10
    SUB_I = 0x11
    MUL_I = 0x12
    DIV_I = 0x13
    FLOOR_DIV_I = 0x14
    MOD_I = 0x15
    POW_I = 0x16
    NEG_I = 0x17
    POS_I = 0x18

    # Floating-point arithmetic
    ADD_F = 0x20
    SUB_F = 0x21
    MUL_F = 0x22
    DIV_F = 0x23
    NEG_F = 0x24
    POS_F = 0x25
    POW_F = 0x26

    # Comparison and logical operations
    CMP_EQ = 0x30
    CMP_NE = 0x31
    CMP_LT = 0x32
    CMP_LE = 0x33
    CMP_GT = 0x34
    CMP_GE = 0x35

    AND = 0x36
    OR = 0x37
    NOT = 0x38

    # Bitwise operations
    BIT_AND = 0x39
    BIT_OR = 0x3A
    BIT_XOR = 0x3B
    BIT_NOT = 0x3C
    SHL = 0x3D
    SHR = 0x3E

    # Type conversions and control flow
    INT_TO_FLOAT = 0x3F
    JUMP = 0x40
    JUMP_IF_FALSE = 0x41
    JUMP_IF_TRUE = 0x42
    FLOAT_TO_INT = 0x43

    # Input/output and return
    PRINT_INT = 0x50
    PRINT_FLOAT = 0x51
    PRINT_BOOL = 0x52
    PRINT_ANY = 0x53
    RETURN = 0x54
    RAISE_RANGE_STEP_ZERO = 0x55

    # Function calls and runtime conversion
    CALL = 0x56
    LOAD_ARG = 0x57
    TO_STRING = 0x58
    SET_ARG = 0x59


class InstructionFormat(Enum):
    """Operand layouts supported by CPU123."""

    NONE = "none"
    REGISTER_CONSTANT = "register_constant"
    REGISTER_SYMBOL = "register_symbol"
    TWO_REGISTERS = "two_registers"
    THREE_REGISTERS = "three_registers"
    REGISTER_STACK = "register_stack"
    ABSOLUTE_ADDRESS = "absolute_address"
    REGISTER_ADDRESS = "register_address"
    REGISTER_ONLY = "register_only"


@dataclass(frozen=True)
class Instruction:
    """Decoded CPU123 instruction."""

    opcode: int
    operand: int
    address: int = 0

    @property
    def word(self) -> int:
        return (
            (int(self.opcode) << OPERAND_BITS)
            | int(self.operand)
        )

    @property
    def hex(self) -> str:
        return f"{self.word:06X}"

    @property
    def mnemonic(self) -> str:
        try:
            return Opcode(self.opcode).name
        except ValueError:
            return f"UNKNOWN_{self.opcode:02X}"

    def encode(self) -> bytes:
        if not 0 <= int(self.opcode) <= MAX_OPCODE:
            raise ValueError("Opcode exceeds 8-bit range")

        if not 0 <= int(self.operand) <= MAX_OPERAND:
            raise ValueError("Operand exceeds 16-bit range")

        return bytes([
            int(self.opcode),
            (int(self.operand) >> 8) & 0xFF,
            int(self.operand) & 0xFF,
        ])

    @classmethod
    def decode(
        cls,
        data: bytes,
        address: int = 0
    ) -> "Instruction":
        if len(data) != INSTRUCTION_SIZE:
            raise ValueError(
                "A CPU123 instruction must contain exactly 3 bytes"
            )

        opcode = data[0]
        operand = (data[1] << 8) | data[2]

        return cls(
            opcode=opcode,
            operand=operand,
            address=address
        )


def pack_instruction(
    opcode: int | Opcode,
    operand: int = 0
) -> int:
    """Pack an opcode and operand into one 24-bit integer."""

    opcode_value = int(opcode)
    operand_value = int(operand)

    if not 0 <= opcode_value <= MAX_OPCODE:
        raise ValueError("Opcode must fit in 8 bits")

    if not 0 <= operand_value <= MAX_OPERAND:
        raise ValueError("Operand must fit in 16 bits")

    return (
        (opcode_value << OPERAND_BITS)
        | operand_value
    )


def unpack_instruction(
    word: int
) -> tuple[int, int]:
    """Return the opcode and operand from a 24-bit word."""

    value = int(word)

    if not 0 <= value <= MAX_INSTRUCTION:
        raise ValueError("Instruction must fit in 24 bits")

    opcode = (value >> OPERAND_BITS) & MAX_OPCODE
    operand = value & MAX_OPERAND

    return opcode, operand
