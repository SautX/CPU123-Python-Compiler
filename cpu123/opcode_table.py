
"""CPU123 opcode metadata and lookup utilities."""

from __future__ import annotations

from dataclasses import dataclass

from .instruction_set import (
    Opcode,
    InstructionFormat,
)


@dataclass(frozen=True)
class OpcodeSpec:
    opcode: Opcode
    mnemonic: str
    instruction_format: InstructionFormat
    description: str
    latency: int = 1
    side_effect: bool = False

    @property
    def value(self) -> int:
        return int(self.opcode)


def _spec(
    opcode: Opcode,
    fmt: InstructionFormat,
    description: str,
    latency: int = 1,
    side_effect: bool = False,
) -> OpcodeSpec:
    return OpcodeSpec(
        opcode=opcode,
        mnemonic=opcode.name,
        instruction_format=fmt,
        description=description,
        latency=latency,
        side_effect=side_effect,
    )


OPCODE_TABLE: dict[int, OpcodeSpec] = {}


def _add(
    opcode: Opcode,
    fmt: InstructionFormat,
    description: str,
    latency: int = 1,
    side_effect: bool = False,
) -> None:
    key = int(opcode)

    if key in OPCODE_TABLE:
        raise RuntimeError(
            f"Duplicate CPU123 opcode: {opcode.name}"
        )

    OPCODE_TABLE[key] = _spec(
        opcode,
        fmt,
        description,
        latency,
        side_effect,
    )


# System and data movement
_add(Opcode.NOP, InstructionFormat.NONE, "No operation")
_add(
    Opcode.HALT,
    InstructionFormat.NONE,
    "Stop execution",
    side_effect=True,
)

_add(
    Opcode.LOAD_CONST,
    InstructionFormat.REGISTER_CONSTANT,
    "Load a value from the constant pool into a register",
)

_add(
    Opcode.LOAD_VAR,
    InstructionFormat.REGISTER_SYMBOL,
    "Load a variable from memory into a register",
)

_add(
    Opcode.STORE_VAR,
    InstructionFormat.REGISTER_SYMBOL,
    "Store a register value into a variable",
    side_effect=True,
)

_add(
    Opcode.MOV,
    InstructionFormat.TWO_REGISTERS,
    "Copy one register into another",
)

_add(
    Opcode.LOAD_SPILL,
    InstructionFormat.REGISTER_STACK,
    "Load a spilled value from a stack slot",
)

_add(
    Opcode.STORE_SPILL,
    InstructionFormat.REGISTER_STACK,
    "Store a value into a stack slot",
    side_effect=True,
)


# Integer arithmetic
for opcode, description, latency in [
    (Opcode.ADD_I, "Integer addition", 1),
    (Opcode.SUB_I, "Integer subtraction", 1),
    (Opcode.MUL_I, "Integer multiplication", 3),
    (Opcode.DIV_I, "Integer division", 5),
    (Opcode.FLOOR_DIV_I, "Integer floor division", 5),
    (Opcode.MOD_I, "Integer remainder", 5),
    (Opcode.POW_I, "Integer power", 6),
]:
    _add(
        opcode,
        InstructionFormat.THREE_REGISTERS,
        description,
        latency,
    )

for opcode, description in [
    (Opcode.NEG_I, "Integer unary negation"),
    (Opcode.POS_I, "Integer unary plus"),
]:
    _add(
        opcode,
        InstructionFormat.TWO_REGISTERS,
        description,
    )


# Floating-point arithmetic
for opcode, description, latency in [
    (Opcode.ADD_F, "Floating-point addition", 2),
    (Opcode.SUB_F, "Floating-point subtraction", 2),
    (Opcode.MUL_F, "Floating-point multiplication", 4),
    (Opcode.DIV_F, "Floating-point division", 7),
    (Opcode.POW_F, "Floating-point power", 7),
]:
    _add(
        opcode,
        InstructionFormat.THREE_REGISTERS,
        description,
        latency,
    )

for opcode, description in [
    (Opcode.NEG_F, "Floating-point negation"),
    (Opcode.POS_F, "Floating-point unary plus"),
]:
    _add(
        opcode,
        InstructionFormat.TWO_REGISTERS,
        description,
    )


# Comparisons
for opcode, description in [
    (Opcode.CMP_EQ, "Compare equality"),
    (Opcode.CMP_NE, "Compare inequality"),
    (Opcode.CMP_LT, "Compare less than"),
    (Opcode.CMP_LE, "Compare less than or equal"),
    (Opcode.CMP_GT, "Compare greater than"),
    (Opcode.CMP_GE, "Compare greater than or equal"),
]:
    _add(
        opcode,
        InstructionFormat.THREE_REGISTERS,
        description,
    )


# Logical operations
_add(
    Opcode.AND,
    InstructionFormat.THREE_REGISTERS,
    "Logical AND",
)

_add(
    Opcode.OR,
    InstructionFormat.THREE_REGISTERS,
    "Logical OR",
)

_add(
    Opcode.NOT,
    InstructionFormat.TWO_REGISTERS,
    "Logical NOT",
)


# Bitwise operations
for opcode, description in [
    (Opcode.BIT_AND, "Bitwise AND"),
    (Opcode.BIT_OR, "Bitwise OR"),
    (Opcode.BIT_XOR, "Bitwise XOR"),
    (Opcode.SHL, "Left shift"),
    (Opcode.SHR, "Right shift"),
]:
    _add(
        opcode,
        InstructionFormat.THREE_REGISTERS,
        description,
    )

_add(
    Opcode.BIT_NOT,
    InstructionFormat.TWO_REGISTERS,
    "Bitwise NOT",
)


# Conversion
_add(
    Opcode.INT_TO_FLOAT,
    InstructionFormat.TWO_REGISTERS,
    "Convert integer to float",
)

_add(
    Opcode.FLOAT_TO_INT,
    InstructionFormat.TWO_REGISTERS,
    "Convert float to integer",
)


# Control flow
_add(
    Opcode.JUMP,
    InstructionFormat.ABSOLUTE_ADDRESS,
    "Unconditional jump",
    side_effect=True,
)

_add(
    Opcode.JUMP_IF_FALSE,
    InstructionFormat.REGISTER_ADDRESS,
    "Jump when register value is false",
    side_effect=True,
)

_add(
    Opcode.JUMP_IF_TRUE,
    InstructionFormat.REGISTER_ADDRESS,
    "Jump when register value is true",
    side_effect=True,
)


# Input/output
for opcode, description in [
    (Opcode.PRINT_INT, "Print an integer"),
    (Opcode.PRINT_FLOAT, "Print a floating-point value"),
    (Opcode.PRINT_BOOL, "Print a boolean"),
    (Opcode.PRINT_ANY, "Print a value"),
]:
    _add(
        opcode,
        InstructionFormat.REGISTER_ONLY,
        description,
        side_effect=True,
    )


# Return and runtime exceptions
_add(
    Opcode.RETURN,
    InstructionFormat.REGISTER_ONLY,
    "Return a register value",
    side_effect=True,
)

_add(
    Opcode.RAISE_RANGE_STEP_ZERO,
    InstructionFormat.NONE,
    "Raise ValueError when range() step is zero",
    side_effect=True,
)


# Function calls and runtime conversion
_add(
    Opcode.CALL,
    InstructionFormat.ABSOLUTE_ADDRESS,
    "Call a function and save the return address",
    side_effect=True,
)

_add(
    Opcode.LOAD_ARG,
    InstructionFormat.REGISTER_STACK,
    "Load a function argument into a register",
)

_add(
    Opcode.SET_ARG,
    InstructionFormat.REGISTER_STACK,
    "Store an outgoing function argument",
    side_effect=True,
)

_add(
    Opcode.TO_STRING,
    InstructionFormat.TWO_REGISTERS,
    "Convert a register value to a string",
)


def get_opcode_spec(
    opcode: int | Opcode
) -> OpcodeSpec:
    """Retrieve metadata for an opcode."""

    key = int(opcode)

    try:
        return OPCODE_TABLE[key]
    except KeyError as exc:
        raise ValueError(
            f"Unknown CPU123 opcode: 0x{key:02X}"
        ) from exc


def get_opcode_by_name(name: str) -> Opcode:
    """Retrieve an opcode using its mnemonic."""

    try:
        return Opcode[name.strip().upper()]
    except KeyError as exc:
        raise ValueError(
            f"Unknown CPU123 mnemonic: {name}"
        ) from exc


def opcode_exists(opcode: int) -> bool:
    return int(opcode) in OPCODE_TABLE


def list_opcodes() -> list[OpcodeSpec]:
    return [
        OPCODE_TABLE[key]
        for key in sorted(OPCODE_TABLE)
    ]


def print_opcode_table() -> None:
    print(
        f"{'HEX':<8}"
        f"{'MNEMONIC':<18}"
        f"{'FORMAT':<22}"
        f"{'LATENCY':<10}"
        f"DESCRIPTION"
    )

    print("-" * 90)

    for spec in list_opcodes():
        print(
            f"0x{spec.value:02X}   "
            f"{spec.mnemonic:<18}"
            f"{spec.instruction_format.value:<22}"
            f"{spec.latency:<10}"
            f"{spec.description}"
        )
