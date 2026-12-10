"""
CPU123 Java Backend Code Generator.

Converts CPU123 intermediate representation or selected machine
instructions into executable Java source code.

Supported features:
    - Integer arithmetic
    - Floating-point arithmetic
    - Boolean and logical operations
    - Comparisons
    - Bitwise operations
    - Type conversions
    - Constants and variables
    - Virtual and physical registers
    - Labels and jumps
    - Conditional branches
    - Printing
    - Return and halt
    - Register allocator spill slots
    - Java source file generation

Requires:
    java_backend/java_templates.py
"""

from __future__ import annotations

import math
import json
from pathlib import Path
from typing import Any, Sequence

from .java_templates import (
    JavaTemplateConfig,
    JavaTemplates,
    JavaTemplateError,
    sanitize_java_identifier,
)


class JavaGenerationError(RuntimeError):
    """Raised when Java source generation fails."""


class JavaCodeGenerator:
    """Generate Java source code from CPU123 instructions."""

    # ---------------------------------------------------------
    # OPCODE ALIASES
    # ---------------------------------------------------------

    ALIASES = {
        "ASSIGN": "MOV",
        "COPY": "MOV",
        "MOVE": "MOV",
        "STORE": "STORE_VAR",
        "LOAD": "LOAD_VAR",

        "JMP": "JUMP",
        "BR": "JUMP",
        "BRANCH": "JUMP",

        "BRANCH_FALSE": "JUMP_IF_FALSE",
        "JZ": "JUMP_IF_FALSE",

        "BRANCH_TRUE": "JUMP_IF_TRUE",
        "JNZ": "JUMP_IF_TRUE",

        "RET": "RETURN",
        "OUTPUT": "PRINT",
        "WRITE": "PRINT",
        "STOP": "HALT",
        "NOOP": "NOP",

        "LOGICAL_AND": "AND",
        "LOGICAL_OR": "OR",
        "LOGICAL_NOT": "NOT",

        "BITWISE_AND": "BIT_AND",
        "BITWISE_OR": "BIT_OR",
        "BITWISE_XOR": "BIT_XOR",
        "BITWISE_NOT": "BIT_NOT",

        "LEFT_SHIFT": "SHL",
        "RIGHT_SHIFT": "SHR",
    }

    BINARY_HELPERS = {
        "ADD": "add",
        "SUB": "sub",
        "MUL": "mul",
        "DIV": "div",
        "FLOOR_DIV": "floorDiv",
        "MOD": "mod",
        "POW": "power",

        "EQ": "cmpEq",
        "NE": "cmpNe",
        "LT": "cmpLt",
        "LE": "cmpLe",
        "GT": "cmpGt",
        "GE": "cmpGe",

        "CMP_EQ": "cmpEq",
        "CMP_NE": "cmpNe",
        "CMP_LT": "cmpLt",
        "CMP_LE": "cmpLe",
        "CMP_GT": "cmpGt",
        "CMP_GE": "cmpGe",

        "AND": "logicalAnd",
        "OR": "logicalOr",

        "BIT_AND": "bitAnd",
        "BIT_OR": "bitOr",
        "BIT_XOR": "bitXor",

        "SHL": "shiftLeft",
        "SHR": "shiftRight",
    }

    UNARY_HELPERS = {
        "NEG": "negate",
        "POS": "positive",
        "NOT": "logicalNot",
        "BIT_NOT": "bitNot",

        "INT_TO_FLOAT": "intToFloat",
        "FLOAT_TO_INT": "floatToInt",
    }

    TYPE_SUFFIXES = (
        "_INTEGER",
        "_FLOAT",
        "_DOUBLE",
        "_BOOL",
        "_INT",
        "_I",
        "_F",
    )

    CONSTANT_OPCODES = {
        "LOAD_CONST",
        "CONST",
        "LOAD_INT",
        "LOAD_FLOAT",
        "LOAD_BOOL",
    }

    BINARY_OPCODES = set(BINARY_HELPERS)

    UNARY_OPCODES = set(UNARY_HELPERS)

    # ---------------------------------------------------------
    # INITIALIZATION
    # ---------------------------------------------------------

    def __init__(
        self,
        class_name: str = "CPU123Program",
        package_name: str | None = None,
        strict: bool = True,
        include_main: bool = True,
        include_comments: bool = True,
    ) -> None:

        self.class_name = sanitize_java_identifier(
            class_name
        )

        self.package_name = package_name

        self.strict = bool(strict)

        self.include_main = bool(include_main)

        self.include_comments = bool(include_comments)

        self.warnings: list[str] = []

        self.generated_instruction_count = 0

        self.generated_labels: dict[str, int] = {}

    # ---------------------------------------------------------
    # GENERAL OBJECT ACCESS
    # ---------------------------------------------------------

    @staticmethod
    def _get_attr(
        obj: Any,
        names: Sequence[str],
        default: Any = None,
    ) -> Any:

        if obj is None:
            return default

        for name in names:

            if hasattr(obj, name):

                value = getattr(obj, name)

                if value is not None:
                    return value

        return default

    @staticmethod
    def _enum_text(value: Any) -> str:

        if value is None:
            return ""

        name = getattr(value, "name", None)

        if name is not None:
            return str(name).upper()

        value = getattr(value, "value", value)

        return str(value).upper()

    @classmethod
    def _normalize_opcode(cls, opcode: Any) -> str:

        text = cls._enum_text(opcode)

        for prefix in (
            "IROPCODE.",
            "OPCODE.",
            "IR_",
        ):

            if text.startswith(prefix):
                text = text[len(prefix):]

        text = text.replace("-", "_")
        text = text.replace(" ", "_")

        return cls.ALIASES.get(text, text)

    @classmethod
    def _opcode(cls, instruction: Any) -> str:

        raw = cls._get_attr(
            instruction,
            (
                "opcode",
                "op",
                "operation",
                "mnemonic",
            ),
        )

        if raw is None:

            raise JavaGenerationError(
                f"Instruction has no opcode: {instruction!r}"
            )

        return cls._normalize_opcode(raw)

    # ---------------------------------------------------------
    # INSTRUCTION EXTRACTION
    # ---------------------------------------------------------

    @classmethod
    def _args(cls, instruction: Any) -> list[Any]:

        values = cls._get_attr(
            instruction,
            (
                "args",
                "operands",
                "inputs",
                "sources",
            ),
        )

        if values is not None:

            if isinstance(values, (list, tuple)):
                return list(values)

            return [values]

        result = []

        for name in (
            "left",
            "right",
            "arg1",
            "arg2",
            "src",
            "value",
        ):

            value = getattr(
                instruction,
                name,
                None
            )

            if value is not None:
                result.append(value)

        return result

    @classmethod
    def _destination(cls, instruction: Any) -> Any:

        return cls._get_attr(
            instruction,
            (
                "dest",
                "destination",
                "result",
                "out",
            ),
        )

    @classmethod
    def _instructions(cls, program: Any) -> list[Any]:

        if isinstance(program, (list, tuple)):
            return list(program)

        values = cls._get_attr(
            program,
            (
                "instructions",
                "code",
                "ir",
            ),
        )

        if values is None:

            raise JavaGenerationError(
                "Input program does not contain an instruction sequence"
            )

        try:
            return list(values)

        except TypeError as exc:

            raise JavaGenerationError(
                "Program instructions are not iterable"
            ) from exc

    # ---------------------------------------------------------
    # OPERAND HANDLING
    # ---------------------------------------------------------

    @classmethod
    def _operand_kind(cls, operand: Any) -> str:

        kind = cls._get_attr(
            operand,
            (
                "kind",
                "operand_kind",
                "type_kind",
            ),
            "",
        )

        return cls._enum_text(kind)

    @classmethod
    def _operand_raw_value(cls, operand: Any) -> Any:

        if isinstance(
            operand,
            (int, float, bool, str)
        ) or operand is None:

            return operand

        return cls._get_attr(
            operand,
            (
                "value",
                "constant",
                "literal",
                "name",
                "identifier",
                "id",
            ),
            operand,
        )

    @classmethod
    def _is_constant(cls, operand: Any) -> bool:

        if isinstance(
            operand,
            (int, float, bool)
        ) or operand is None:

            return True

        kind = cls._operand_kind(operand)

        if any(
            token in kind
            for token in (
                "CONST",
                "IMM",
                "IMMEDIATE",
                "LITERAL",
                "NUMBER",
            )
        ):

            return True

        flag = getattr(
            operand,
            "is_constant",
            False
        )

        if callable(flag):

            try:
                flag = flag()

            except Exception:
                flag = False

        return bool(flag)

    @classmethod
    def _key(cls, operand: Any) -> str:
        """Convert an IR variable/register operand into a map key."""

        if operand is None:

            raise JavaGenerationError(
                "Missing destination or variable operand"
            )

        kind = cls._operand_kind(operand)

        if any(
            token in kind
            for token in (
                "CONST",
                "IMM",
                "IMMEDIATE",
                "LITERAL",
            )
        ):

            raise JavaGenerationError(
                "A constant cannot be used as a destination"
            )

        value = cls._operand_raw_value(operand)

        if value is None:

            raise JavaGenerationError(
                f"Cannot determine operand name: {operand!r}"
            )

        return str(value)

    # ---------------------------------------------------------
    # JAVA LITERAL CONVERSION
    # ---------------------------------------------------------

    @staticmethod
    def _java_string(value: str) -> str:

        return json.dumps(
            value,
            ensure_ascii=False,
        )

    @classmethod
    def _literal_expression(cls, value: Any) -> str:

        if value is None:
            return "null"

        if isinstance(value, bool):

            return (
                "true"
                if value
                else "false"
            )

        if isinstance(value, int):
            return f"({value}L)"

        if isinstance(value, float):

            if math.isnan(value):
                return "Double.NaN"

            if math.isinf(value):

                return (
                    "Double.POSITIVE_INFINITY"
                    if value > 0
                    else "Double.NEGATIVE_INFINITY"
                )

            return f"({repr(value)}d)"

        if isinstance(value, str):

            return cls._java_string(value)

        raise JavaGenerationError(
            f"Unsupported Java literal: {value!r}"
        )

    @classmethod
    def _expression(cls, operand: Any) -> str:
        """Convert a constant or variable operand into a Java expression."""

        if isinstance(
            operand,
            (int, float, bool)
        ) or operand is None:

            return cls._literal_expression(operand)

        if cls._is_constant(operand):

            value = cls._operand_raw_value(operand)

            if value is operand:

                raise JavaGenerationError(
                    f"Invalid constant operand: {operand!r}"
                )

            return cls._literal_expression(value)

        kind = cls._operand_kind(operand)

        if "LABEL" in kind:

            raise JavaGenerationError(
                "A label cannot be used as a value"
            )

        key = cls._key(operand)

        return (
            "values.getOrDefault("
            f"{cls._java_string(key)}, 0L)"
        )

    # ---------------------------------------------------------
    # LABEL RESOLUTION
    # ---------------------------------------------------------

    @classmethod
    def _label_name(cls, value: Any) -> str:

        if value is None:

            raise JavaGenerationError(
                "Missing label name"
            )

        if isinstance(value, str):
            return value

        raw = cls._get_attr(
            value,
            (
                "name",
                "identifier",
                "id",
                "value",
                "label",
            ),
        )

        if raw is None:

            raise JavaGenerationError(
                f"Cannot determine label name: {value!r}"
            )

        return str(raw)

    @classmethod
    def _label_from_instruction(
        cls,
        instruction: Any,
        args: list[Any],
    ) -> str:

        value = cls._get_attr(
            instruction,
            (
                "label",
                "name",
                "target",
            ),
        )

        if value is None and args:
            value = args[0]

        return cls._label_name(value)

    @classmethod
    def _branch_target(
        cls,
        instruction: Any,
        args: list[Any],
    ) -> str:

        value = cls._get_attr(
            instruction,
            (
                "target",
                "jump_target",
                "label",
            ),
        )

        if value is None and args:
            value = args[-1]

        return cls._label_name(value)

    def _resolve_labels(
        self,
        instructions: list[Any],
    ) -> dict[str, int]:
        """Resolve labels to Java switch-case instruction indices."""

        labels: dict[str, int] = {}

        for index, instruction in enumerate(instructions):

            opcode = self._opcode(instruction)

            if opcode != "LABEL":
                continue

            args = self._args(instruction)

            name = self._label_from_instruction(
                instruction,
                args,
            )

            if name in labels:

                raise JavaGenerationError(
                    f"Duplicate label: {name}"
                )

            labels[name] = index

        # Check all branch instructions.
        for instruction in instructions:

            opcode = self._opcode(instruction)

            if opcode not in {
                "JUMP",
                "JUMP_IF_FALSE",
                "JUMP_IF_TRUE",
            }:
                continue

            target = self._branch_target(
                instruction,
                self._args(instruction),
            )

            if target not in labels:

                raise JavaGenerationError(
                    f"Undefined branch target: {target}"
                )

        return labels

    # ---------------------------------------------------------
    # INSTRUCTION ARGUMENT HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _binary_parts(
        args: list[Any],
        destination: Any,
    ) -> tuple[Any, Any, Any]:

        if destination is not None and len(args) >= 2:

            return (
                destination,
                args[0],
                args[1],
            )

        if destination is None and len(args) >= 3:

            return (
                args[0],
                args[1],
                args[2],
            )

        raise JavaGenerationError(
            "Binary operation requires destination and two inputs"
        )

    @staticmethod
    def _unary_parts(
        args: list[Any],
        destination: Any,
    ) -> tuple[Any, Any]:

        if destination is not None and args:

            return (
                destination,
                args[0],
            )

        if destination is None and len(args) >= 2:

            return (
                args[0],
                args[1],
            )

        raise JavaGenerationError(
            "Unary operation requires destination and one input"
        )

    @staticmethod
    def _constant_parts(
        instruction: Any,
        args: list[Any],
        destination: Any,
    ) -> tuple[Any, Any]:

        if destination is not None:

            if args:
                return destination, args[0]

            value = JavaCodeGenerator._get_attr(
                instruction,
                (
                    "value",
                    "constant",
                    "literal",
                ),
            )

            if value is not None:
                return destination, value

        elif len(args) >= 2:

            return (
                args[0],
                args[1],
            )

        raise JavaGenerationError(
            "Constant instruction requires destination and value"
        )

    # ---------------------------------------------------------
    # TYPE AND SPILL HELPERS
    # ---------------------------------------------------------

    @classmethod
    def _result_type(cls, instruction: Any) -> str:

        return cls._enum_text(
            cls._get_attr(
                instruction,
                (
                    "result_type",
                    "data_type",
                    "type",
                    "value_type",
                ),
                "",
            )
        )

    @classmethod
    def _spill_key(cls, operand: Any) -> str:
        """Create a spill-map key without treating its index as a variable."""

        value = cls._operand_raw_value(operand)

        if value is None:

            raise JavaGenerationError(
                "Spill slot cannot be None"
            )

        if not isinstance(value, (int, str)):

            raise JavaGenerationError(
                f"Invalid spill slot: {operand!r}"
            )

        return f"__spill_{value}"

    @classmethod
    def _is_label_operand(cls, operand: Any) -> bool:

        return "LABEL" in cls._operand_kind(operand)

    # ---------------------------------------------------------
    # BINARY OPCODE NORMALIZATION
    # ---------------------------------------------------------

    @classmethod
    def _split_typed_opcode(
        cls,
        opcode: str,
    ) -> tuple[str, str]:

        for suffix in cls.TYPE_SUFFIXES:

            if opcode.endswith(suffix):

                return (
                    opcode[:-len(suffix)],
                    suffix,
                )

        return opcode, ""

    # ---------------------------------------------------------
    # MAIN INSTRUCTION LOWERING
    # ---------------------------------------------------------

    def _emit_instruction(
        self,
        instruction: Any,
        index: int,
        labels: dict[str, int],
        instruction_count: int,
    ) -> list[str]:

        opcode = self._opcode(instruction)

        args = self._args(instruction)

        destination = self._destination(instruction)

        # -----------------------------------------------------
        # LABEL
        # -----------------------------------------------------

        if opcode == "LABEL":

            return ["pc++;"]

        # -----------------------------------------------------
        # NOP
        # -----------------------------------------------------

        if opcode == "NOP":

            return ["pc++;"]

        # -----------------------------------------------------
        # HALT
        # -----------------------------------------------------

        if opcode == "HALT":

            return [
                f"pc = {instruction_count};"
            ]

        # -----------------------------------------------------
        # LOAD CONSTANT
        # -----------------------------------------------------

        if opcode in self.CONSTANT_OPCODES:

            dest, value = self._constant_parts(
                instruction,
                args,
                destination,
            )

            expression = self._expression(value)

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"{expression});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # LOAD VARIABLE
        # -----------------------------------------------------

        if opcode == "LOAD_VAR":

            if destination is not None and args:

                dest = destination
                variable = args[0]

            elif destination is None and len(args) >= 2:

                dest = args[0]
                variable = args[1]

            else:

                raise JavaGenerationError(
                    "LOAD_VAR requires destination and variable"
                )

            variable_key = self._key(variable)

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"values.getOrDefault("
                    f"{self._java_string(variable_key)}, 0L));"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # STORE VARIABLE
        # -----------------------------------------------------

        if opcode == "STORE_VAR":

            if destination is not None and args:

                variable = destination
                value = args[0]

            elif destination is None and len(args) >= 2:

                variable = args[0]
                value = args[1]

            else:

                raise JavaGenerationError(
                    "STORE_VAR requires variable and value"
                )

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(variable))}, "
                    f"{self._expression(value)});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # MOV
        # -----------------------------------------------------

        if opcode == "MOV":

            dest, source = self._unary_parts(
                args,
                destination,
            )

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"{self._expression(source)});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # TYPE CONVERSION
        # -----------------------------------------------------

        if opcode in {
            "CONVERT",
            "INT_TO_FLOAT",
            "FLOAT_TO_INT",
        }:

            dest, source = self._unary_parts(
                args,
                destination,
            )

            conversion = opcode

            if conversion == "CONVERT":

                target_type = self._result_type(instruction)

                source_type = self._enum_text(
                    self._get_attr(
                        source,
                        (
                            "data_type",
                            "type",
                            "value_type",
                        ),
                        "",
                    )
                )

                if target_type in {
                    "FLOAT",
                    "DOUBLE",
                }:

                    conversion = "INT_TO_FLOAT"

                elif target_type in {
                    "INT",
                    "INTEGER",
                }:

                    conversion = "FLOAT_TO_INT"

                else:

                    conversion = "MOV"

            if conversion == "MOV":

                expression = self._expression(source)

            else:

                helper = self.UNARY_HELPERS[conversion]

                expression = (
                    f"{helper}("
                    f"{self._expression(source)}"
                    f")"
                )

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"{expression});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # BINARY OPERATIONS
        # -----------------------------------------------------

        base_opcode, type_suffix = (
            self._split_typed_opcode(opcode)
        )

        if base_opcode in self.BINARY_HELPERS:

            dest, left, right = self._binary_parts(
                args,
                destination,
            )

            left_expression = self._expression(left)

            right_expression = self._expression(right)

            # Integer division truncates toward zero.
            if (
                base_opcode == "DIV"
                and type_suffix in {
                    "_INT",
                    "_INTEGER",
                    "_I",
                }
            ):

                helper = "integerDiv"

            else:

                helper = self.BINARY_HELPERS[base_opcode]

            expression = (
                f"{helper}("
                f"{left_expression}, "
                f"{right_expression}"
                f")"
            )

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"{expression});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # UNARY OPERATIONS
        # -----------------------------------------------------

        if base_opcode in self.UNARY_HELPERS:

            dest, source = self._unary_parts(
                args,
                destination,
            )

            helper = self.UNARY_HELPERS[base_opcode]

            expression = (
                f"{helper}("
                f"{self._expression(source)}"
                f")"
            )

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"{expression});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # UNCONDITIONAL JUMP
        # -----------------------------------------------------

        if opcode == "JUMP":

            target = self._branch_target(
                instruction,
                args,
            )

            return [
                f"pc = {labels[target]};"
            ]

        # -----------------------------------------------------
        # CONDITIONAL JUMP
        # -----------------------------------------------------

        if opcode in {
            "JUMP_IF_FALSE",
            "JUMP_IF_TRUE",
        }:

            target = self._branch_target(
                instruction,
                args,
            )

            condition = self._get_attr(
                instruction,
                (
                    "condition",
                    "cond",
                ),
            )

            if args:

                if (
                    len(args) >= 2
                    and self._is_label_operand(args[-1])
                ):

                    condition = args[0]

                elif condition is None:

                    condition = args[0]

            if condition is None:

                raise JavaGenerationError(
                    f"{opcode} requires a condition operand"
                )

            condition_expression = self._expression(
                condition
            )

            if opcode == "JUMP_IF_FALSE":

                condition_expression = (
                    f"!truth({condition_expression})"
                )

            else:

                condition_expression = (
                    f"truth({condition_expression})"
                )

            return [
                f"if ({condition_expression}) {{",
                f"    pc = {labels[target]};",
                "} else {",
                "    pc++;",
                "}",
            ]

        # -----------------------------------------------------
        # PRINT
        # -----------------------------------------------------

        if opcode in {
            "PRINT",
            "PRINT_INT",
            "PRINT_FLOAT",
            "PRINT_BOOL",
            "PRINT_ANY",
        }:

            value = (
                args[0]
                if args
                else self._get_attr(
                    instruction,
                    (
                        "value",
                        "src",
                        "arg",
                    ),
                )
            )

            if value is None:

                raise JavaGenerationError(
                    f"{opcode} requires a value"
                )

            expression = self._expression(value)

            if opcode == "PRINT_INT":

                expression = f"integer({expression})"

            elif opcode == "PRINT_FLOAT":

                expression = f"number({expression})"

            elif opcode == "PRINT_BOOL":

                expression = f"truth({expression})"

            return [
                f"printValue({expression});",
                "pc++;",
            ]

        # -----------------------------------------------------
        # RETURN
        # -----------------------------------------------------

        if opcode == "RETURN":

            if args:

                expression = self._expression(args[0])

            else:

                value = self._get_attr(
                    instruction,
                    (
                        "value",
                        "src",
                        "result",
                    ),
                )

                expression = (
                    "null"
                    if value is None
                    else self._expression(value)
                )

            # Store the return value and exit the execution loop.
            # This avoids an unreachable Java break after return.
            return [
                (
                    'values.put("__returnValue", '
                    f"{expression});"
                ),
                f"pc = {instruction_count};",
            ]

        # -----------------------------------------------------
        # LOAD SPILL
        # -----------------------------------------------------

        if opcode == "LOAD_SPILL":

            if destination is not None and args:

                dest = destination
                slot = args[0]

            elif destination is None and len(args) >= 2:

                dest = args[0]
                slot = args[1]

            else:

                raise JavaGenerationError(
                    "LOAD_SPILL requires destination and stack slot"
                )

            slot_key = self._spill_key(slot)

            return [
                (
                    f"values.put("
                    f"{self._java_string(self._key(dest))}, "
                    f"values.getOrDefault("
                    f"{self._java_string(slot_key)}, 0L));"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # STORE SPILL
        # -----------------------------------------------------

        if opcode == "STORE_SPILL":

            if len(args) >= 2:

                slot = args[0]
                source = args[1]

            else:

                raise JavaGenerationError(
                    "STORE_SPILL requires stack slot and source"
                )

            slot_key = self._spill_key(slot)

            return [
                (
                    f"values.put("
                    f"{self._java_string(slot_key)}, "
                    f"{self._expression(source)});"
                ),
                "pc++;",
            ]

        # -----------------------------------------------------
        # UNKNOWN INSTRUCTION
        # -----------------------------------------------------

        message = (
            f"Unsupported CPU123 opcode {opcode!r} "
            f"at instruction {index}"
        )

        if self.strict:

            raise JavaGenerationError(message)

        self.warnings.append(message)

        if self.include_comments:

            return [
                f"// {message}",
                "pc++;",
            ]

        return ["pc++;"]

    # ---------------------------------------------------------
    # JAVA TEMPLATE FINALIZATION
    # ---------------------------------------------------------

    @staticmethod
    def _finalize_java_source(
        source: str,
    ) -> str:
        """Ensure the generated Java run method returns its saved value."""

        original = "        return null;"

        replacement = (
            '        return values.get("__returnValue");'
        )

        if original not in source:

            raise JavaGenerationError(
                "Java template is missing its expected "
                "'return null' final return statement. "
                "Check java_templates.py."
            )

        return source.replace(
            original,
            replacement,
            1,
        )

    # ---------------------------------------------------------
    # MAIN JAVA SOURCE GENERATION
    # ---------------------------------------------------------

    def generate(
        self,
        program: Any,
        class_name: str | None = None,
        package_name: str | None = None,
    ) -> str:
        """Generate a complete Java class from CPU123 instructions."""

        self.warnings.clear()

        try:

            instructions = self._instructions(program)

            self.generated_instruction_count = len(
                instructions
            )

            # Resolve labels before generating branch statements.
            labels = self._resolve_labels(
                instructions
            )

            self.generated_labels = dict(labels)

            cases: list[str] = []

            for index, instruction in enumerate(instructions):

                body = self._emit_instruction(
                    instruction=instruction,
                    index=index,
                    labels=labels,
                    instruction_count=len(instructions),
                )

                if (
                    self.include_comments
                    and self._get_attr(
                        instruction,
                        (
                            "line",
                            "line_number",
                            "lineno",
                        ),
                    ) is not None
                ):

                    line_number = self._get_attr(
                        instruction,
                        (
                            "line",
                            "line_number",
                            "lineno",
                        ),
                    )

                    body.insert(
                        0,
                        f"// Source line {line_number}"
                    )

                cases.append(
                    JavaTemplates.render_case(
                        index,
                        "\n".join(body),
                    )
                )

            config = JavaTemplateConfig(
                class_name=(
                    class_name
                    if class_name is not None
                    else self.class_name
                ),

                package_name=(
                    package_name
                    if package_name is not None
                    else self.package_name
                ),

                include_main=self.include_main,

                include_comments=self.include_comments,
            )

            source = JavaTemplates.render(
                case_blocks="\n".join(cases),
                instruction_count=len(instructions),
                config=config,
            )

            # Preserve Java return values.
            source = self._finalize_java_source(source)

            return source

        except JavaGenerationError:

            raise

        except JavaTemplateError as exc:

            raise JavaGenerationError(
                f"Java template generation failed: {exc}"
            ) from exc

        except Exception as exc:

            raise JavaGenerationError(
                f"Java generation failed: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # FILE GENERATION
    # ---------------------------------------------------------

    def generate_file(
        self,
        program: Any,
        output_path: str | Path = "output/java/Program.java",
        class_name: str | None = None,
        package_name: str | None = None,
    ) -> Path:
        """Generate and save a Java source file."""

        target = Path(output_path)

        if target.suffix.lower() != ".java":

            raise JavaGenerationError(
                "Output file must have a .java extension"
            )

        effective_class_name = (
            class_name
            if class_name is not None
            else target.stem
        )

        source = self.generate(
            program,
            class_name=effective_class_name,
            package_name=package_name,
        )

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        target.write_text(
            source,
            encoding="utf-8",
            newline="\n",
        )

        return target

    def compile_source(
        self,
        program: Any,
        class_name: str | None = None,
        package_name: str | None = None,
    ) -> str:
        """Generate Java source. This method does not run javac."""

        return self.generate(
            program,
            class_name=class_name,
            package_name=package_name,
        )

    def translate(
        self,
        program: Any,
        class_name: str | None = None,
        package_name: str | None = None,
    ) -> str:

        return self.generate(
            program,
            class_name=class_name,
            package_name=package_name,
        )

    def get_statistics(self) -> dict[str, Any]:

        return {
            "class_name": self.class_name,
            "instructions_generated": (
                self.generated_instruction_count
            ),
            "labels_resolved": len(
                self.generated_labels
            ),
            "warnings": len(self.warnings),
            "strict_mode": self.strict,
            "include_main": self.include_main,
        }


# Backward-compatible class names.
JavaGenerator = JavaCodeGenerator
JavaBackend = JavaCodeGenerator