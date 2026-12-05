
"""
CPU123 Compiler
Intermediate Representation - Instruction Definitions

Defines:
    IR data types
    IR operands
    IR opcodes
    IR instructions
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Tuple


# =========================================================
# DATA TYPES
# =========================================================

class IRType(str, Enum):

    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    STRING = "string"
    VOID = "void"
    UNKNOWN = "unknown"


# =========================================================
# OPERAND KINDS
# =========================================================

class OperandKind(str, Enum):

    CONSTANT = "constant"
    VARIABLE = "variable"
    TEMPORARY = "temporary"


# =========================================================
# IR OPERAND
# =========================================================

@dataclass(frozen=True)
class Operand:

    value: Any
    data_type: IRType = IRType.UNKNOWN
    kind: OperandKind = OperandKind.VARIABLE

    @staticmethod
    def constant(value):

        if isinstance(value, bool):
            dtype = IRType.BOOL

        elif isinstance(value, int):
            dtype = IRType.INT

        elif isinstance(value, float):
            dtype = IRType.FLOAT

        elif isinstance(value, str):
            dtype = IRType.STRING

        else:
            dtype = IRType.UNKNOWN

        return Operand(
            value=value,
            data_type=dtype,
            kind=OperandKind.CONSTANT
        )

    @staticmethod
    def variable(name, data_type=IRType.UNKNOWN):

        return Operand(
            value=name,
            data_type=IRType(data_type),
            kind=OperandKind.VARIABLE
        )

    @staticmethod
    def temporary(name, data_type=IRType.UNKNOWN):

        return Operand(
            value=name,
            data_type=IRType(data_type),
            kind=OperandKind.TEMPORARY
        )

    def is_constant(self):
        return self.kind == OperandKind.CONSTANT

    def is_variable(self):
        return self.kind == OperandKind.VARIABLE

    def is_temporary(self):
        return self.kind == OperandKind.TEMPORARY

    def __str__(self):

        if self.kind == OperandKind.CONSTANT:
            if self.data_type == IRType.STRING:
                return repr(self.value)

            if self.data_type == IRType.BOOL:
                return "True" if self.value else "False"

            return str(self.value)

        return str(self.value)


# =========================================================
# OPCODES
# =========================================================

class IROpcode(str, Enum):

    # Data movement
    MOV = "MOV"

    # Arithmetic
    ADD = "ADD"
    SUB = "SUB"
    MUL = "MUL"
    DIV = "DIV"
    FLOOR_DIV = "FLOOR_DIV"
    MOD = "MOD"
    POW = "POW"

    # Unary arithmetic
    NEG = "NEG"
    POS = "POS"

    # Comparison
    CMP_EQ = "CMP_EQ"
    CMP_NE = "CMP_NE"
    CMP_LT = "CMP_LT"
    CMP_LE = "CMP_LE"
    CMP_GT = "CMP_GT"
    CMP_GE = "CMP_GE"

    # Logical
    AND = "AND"
    OR = "OR"
    NOT = "NOT"

    # Bitwise
    BIT_AND = "BIT_AND"
    BIT_OR = "BIT_OR"
    BIT_XOR = "BIT_XOR"
    BIT_NOT = "BIT_NOT"
    SHL = "SHL"
    SHR = "SHR"

    # Type conversion
    INT_TO_FLOAT = "INT_TO_FLOAT"
    FLOAT_TO_INT = "FLOAT_TO_INT"
    BOOL_TO_INT = "BOOL_TO_INT"

    # Program control
    LABEL = "LABEL"
    JUMP = "JUMP"
    BRANCH_TRUE = "BRANCH_TRUE"
    BRANCH_FALSE = "BRANCH_FALSE"

    # Function operations
    CALL = "CALL"
    RETURN = "RETURN"

    # Input/output
    PRINT = "PRINT"

    # Memory operations
    LOAD = "LOAD"
    STORE = "STORE"

    # Special
    NOP = "NOP"


# =========================================================
# IR INSTRUCTION
# =========================================================

@dataclass
class IRInstruction:

    opcode: IROpcode

    dest: Optional[Operand] = None

    args: Tuple[Operand, ...] = field(default_factory=tuple)

    target: Optional[str] = None

    result_type: IRType = IRType.UNKNOWN

    line: Optional[int] = None

    metadata: dict = field(default_factory=dict)

    def __post_init__(self):

        self.opcode = IROpcode(self.opcode)
        self.args = tuple(self.args)
        self.result_type = IRType(self.result_type)

        if self.dest is not None:
            if not isinstance(self.dest, Operand):
                raise TypeError("dest must be an Operand")

        for argument in self.args:
            if not isinstance(argument, Operand):
                raise TypeError(
                    "Every IR argument must be an Operand"
                )

    def is_terminator(self):

        return self.opcode in {
            IROpcode.JUMP,
            IROpcode.BRANCH_TRUE,
            IROpcode.BRANCH_FALSE,
            IROpcode.RETURN
        }

    def is_branch(self):

        return self.opcode in {
            IROpcode.JUMP,
            IROpcode.BRANCH_TRUE,
            IROpcode.BRANCH_FALSE
        }

    def has_side_effect(self):

        return self.opcode in {
            IROpcode.CALL,
            IROpcode.PRINT,
            IROpcode.STORE,
            IROpcode.JUMP,
            IROpcode.BRANCH_TRUE,
            IROpcode.BRANCH_FALSE,
            IROpcode.RETURN
        }

    def uses(self):

        return list(self.args)

    def defines(self):

        if self.dest is None:
            return []

        return [self.dest]

    def __str__(self):

        op = self.opcode.value

        if self.opcode == IROpcode.LABEL:
            return f"{self.target}:"

        if self.opcode == IROpcode.JUMP:
            return f"JUMP {self.target}"

        if self.opcode in {
            IROpcode.BRANCH_TRUE,
            IROpcode.BRANCH_FALSE
        }:

            condition = self.args[0]

            return f"{op} {condition}, {self.target}"

        if self.opcode == IROpcode.RETURN:

            if self.args:
                return f"RETURN {self.args[0]}"

            return "RETURN"

        if self.opcode == IROpcode.PRINT:
            return f"PRINT {self.args[0]}"

        if self.opcode == IROpcode.CALL:

            arguments = ", ".join(
                str(arg) for arg in self.args[1:]
            )

            if self.dest:
                return (
                    f"{self.dest} = CALL "
                    f"{self.args[0]}({arguments})"
                )

            return (
                f"CALL {self.args[0]}({arguments})"
            )

        if self.dest is not None:

            arguments = ", ".join(
                str(arg) for arg in self.args
            )

            return f"{self.dest} = {op} {arguments}"

        arguments = ", ".join(
            str(arg) for arg in self.args
        )

        return f"{op} {arguments}"
