"""Instruction selection for the CPU123 backend.

The selector intentionally accepts a small range of common IR object shapes:
IR instructions may expose opcode/op, args/operands, and dest/result;
operands may be primitive Python values or objects with kind, value and
data_type/type attributes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional, Sequence


class InstructionSelectionError(RuntimeError):
    """Raised when an IR operation cannot be lowered to CPU123 operations."""


@dataclass(frozen=True)
class MachineOperand:
    kind: str
    value: Any
    data_type: str = "UNKNOWN"

    @classmethod
    def vreg(cls, name: str, data_type: str = "UNKNOWN") -> "MachineOperand":
        return cls("vreg", name, data_type)

    @classmethod
    def reg(cls, name: str, data_type: str = "UNKNOWN") -> "MachineOperand":
        return cls("reg", name, data_type)

    @classmethod
    def imm(cls, value: Any, data_type: str = "UNKNOWN") -> "MachineOperand":
        return cls("imm", value, data_type)

    @classmethod
    def label(cls, name: str) -> "MachineOperand":
        return cls("label", name, "LABEL")

    @classmethod
    def symbol(cls, name: str) -> "MachineOperand":
        return cls("symbol", name, "SYMBOL")


@dataclass
class SelectedInstruction:
    opcode: str
    operands: tuple[MachineOperand, ...] = ()
    result_type: str = "UNKNOWN"
    source_line: Optional[int] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.opcode = str(self.opcode).upper()
        self.operands = tuple(self.operands)
        self.result_type = normalize_type(self.result_type)
        if self.metadata is None:
            self.metadata = {}

    def __str__(self) -> str:
        rendered = ", ".join(format_operand(x) for x in self.operands)
        return f"{self.opcode} {rendered}".rstrip()


def normalize_type(value: Any) -> str:
    if value is None:
        return "UNKNOWN"
    raw = getattr(value, "name", value)
    raw = getattr(raw, "value", raw)
    text = str(raw).upper()
    aliases = {
        "INTEGER": "INT",
        "FLOATING": "FLOAT",
        "DOUBLE": "FLOAT",
        "BOOLEAN": "BOOL",
        "VOID_TYPE": "VOID",
    }
    return aliases.get(text, text)


def _enum_text(value: Any) -> str:
    if value is None:
        return ""
    name = getattr(value, "name", None)
    if name is not None:
        return str(name).upper()
    value = getattr(value, "value", value)
    return str(value).upper()


def _get_attr(obj: Any, names: Sequence[str], default: Any = None) -> Any:
    for name in names:
        if hasattr(obj, name):
            value = getattr(obj, name)
            if value is not None:
                return value
    return default


def _as_sequence(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _instruction_opcode(instruction: Any) -> str:
    raw = _get_attr(
        instruction,
        ("opcode", "op", "operation", "mnemonic")
    )
    if raw is None:
        raise InstructionSelectionError(
            f"IR instruction has no opcode: {instruction!r}"
        )

    text = _enum_text(raw)

    for prefix in ("IROPCODE.", "OPCODE.", "IR_"):
        if text.startswith(prefix):
            text = text[len(prefix):]

    return text.replace(" ", "_").replace("-", "_")


def _instruction_args(instruction: Any) -> list[Any]:
    raw = _get_attr(
        instruction,
        ("args", "operands", "inputs", "sources")
    )

    if raw is not None:
        return _as_sequence(raw)

    values = []

    for name in ("left", "right", "arg1", "arg2", "src", "value"):
        if hasattr(instruction, name):
            value = getattr(instruction, name)

            if value is not None:
                values.append(value)

    return values


def _instruction_type(
    instruction: Any,
    args: Iterable[Any] = ()
) -> str:
    found = _get_attr(
        instruction,
        ("result_type", "data_type", "type", "value_type")
    )

    if found is not None:
        normalized = normalize_type(found)

        if normalized != "UNKNOWN":
            return normalized

    for arg in args:
        found = _get_attr(
            arg,
            ("data_type", "type", "value_type")
        )

        if found is not None:
            value = normalize_type(found)

            if value != "UNKNOWN":
                return value

    return "UNKNOWN"


def _name_of(value: Any) -> str:
    raw = _get_attr(
        value,
        ("name", "identifier", "id", "value"),
        value
    )
    return str(raw)


def _kind_of(value: Any) -> str:
    return _enum_text(
        _get_attr(
            value,
            ("kind", "operand_kind", "type_kind"),
            ""
        )
    )


def _is_constant_object(value: Any) -> bool:
    kind = _kind_of(value)

    return any(
        token in kind
        for token in ("CONST", "IMMEDIATE", "LITERAL", "NUMBER")
    )


def _constant_value(value: Any) -> Any:
    if isinstance(value, (int, float, bool, str)) or value is None:
        return value

    return _get_attr(
        value,
        ("value", "constant", "literal"),
        value
    )


def _virtual_name(value: Any) -> str:
    name = _name_of(value)

    return name if name.startswith("%") else f"%{name}"


def _type_of_operand(
    value: Any,
    fallback: str = "UNKNOWN"
) -> str:
    found = _get_attr(
        value,
        ("data_type", "type", "value_type")
    )

    normalized = (
        normalize_type(found)
        if found is not None
        else "UNKNOWN"
    )

    return (
        normalized
        if normalized != "UNKNOWN"
        else normalize_type(fallback)
    )


def format_operand(operand: MachineOperand) -> str:
    if operand.kind == "imm":
        return repr(operand.value)

    if operand.kind in {"label", "symbol"}:
        return str(operand.value)

    return str(operand.value)


class InstructionSelector:
    """Lower IR instructions into register-oriented CPU123 instructions."""

    _BINARY_BASES = {
        "ADD", "SUB", "MUL", "DIV",
        "FLOOR_DIV", "MOD", "POW"
    }

    _COMPARE = {
        "EQ": "CMP_EQ",
        "NE": "CMP_NE",
        "LT": "CMP_LT",
        "LE": "CMP_LE",
        "GT": "CMP_GT",
        "GE": "CMP_GE",
        "CMP_EQ": "CMP_EQ",
        "CMP_NE": "CMP_NE",
        "CMP_LT": "CMP_LT",
        "CMP_LE": "CMP_LE",
        "CMP_GT": "CMP_GT",
        "CMP_GE": "CMP_GE",
    }

    _ALIASES = {
        "ASSIGN": "MOV",
        "COPY": "MOV",
        "MOVE": "MOV",
        "CAST": "CONVERT",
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
        "NOOP": "NOP",
    }

    def __init__(self, strict: bool = True) -> None:
        self.strict = strict
        self._temp_counter = 0

    def _new_temp(self, data_type: str = "UNKNOWN") -> MachineOperand:
        self._temp_counter += 1

        return MachineOperand.vreg(
            f"%cpu123_tmp_{self._temp_counter}",
            data_type
        )

    def _operand(
        self,
        value: Any,
        fallback_type: str = "UNKNOWN"
    ) -> MachineOperand:
        if isinstance(value, MachineOperand):
            return value

        dtype = _type_of_operand(value, fallback_type)

        if isinstance(value, bool):
            return MachineOperand.imm(value, "BOOL")

        if isinstance(value, (int, float)) or value is None:
            if dtype == "UNKNOWN":
                dtype = "FLOAT" if isinstance(value, float) else "INT"

            return MachineOperand.imm(value, dtype)

        if _is_constant_object(value):
            constant = _constant_value(value)

            if dtype == "UNKNOWN":
                if isinstance(constant, bool):
                    dtype = "BOOL"
                elif isinstance(constant, float):
                    dtype = "FLOAT"
                else:
                    dtype = "INT"

            return MachineOperand.imm(constant, dtype)

        kind = _kind_of(value)

        if "LABEL" in kind or "BLOCK" in kind:
            return MachineOperand.label(_name_of(value))

        return MachineOperand.vreg(
            _virtual_name(value),
            dtype
        )

    def _symbol(self, value: Any) -> MachineOperand:
        if isinstance(value, MachineOperand) and value.kind == "symbol":
            return value

        return MachineOperand.symbol(_name_of(value))

    def _destination(
        self,
        instruction: Any,
        opcode: str
    ) -> Any:
        if opcode in {
            "JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE",
            "LABEL", "RETURN", "PRINT", "HALT", "NOP"
        }:
            return None

        return _get_attr(
            instruction,
            ("dest", "destination", "result", "target", "out")
        )

    def _make(
        self,
        opcode: str,
        operands: Sequence[MachineOperand],
        dtype: str,
        instruction: Any
    ) -> SelectedInstruction:
        line = _get_attr(
            instruction,
            ("line", "line_number", "lineno")
        )

        metadata = _get_attr(
            instruction,
            ("metadata", "attrs"),
            {}
        )

        return SelectedInstruction(
            opcode,
            tuple(operands),
            dtype,
            line,
            dict(metadata) if isinstance(metadata, dict) else {}
        )

    def _materialize_inputs(
        self,
        values: Sequence[Any],
        instruction: Any,
        fallback_type: str = "UNKNOWN"
    ) -> tuple[list[SelectedInstruction], list[MachineOperand]]:
        """Move immediate inputs into temporary registers before ALU operations."""
        prefix: list[SelectedInstruction] = []
        registers: list[MachineOperand] = []

        for value in values:
            operand = self._operand(value, fallback_type)

            if operand.kind == "imm":
                temp = self._new_temp(operand.data_type)

                prefix.append(
                    self._make(
                        "LOAD_CONST",
                        (temp, operand),
                        operand.data_type,
                        instruction
                    )
                )

                registers.append(temp)
            else:
                registers.append(operand)

        return prefix, registers

    def select_instruction(
        self,
        instruction: Any
    ) -> list[SelectedInstruction]:
        raw_op = _instruction_opcode(instruction)
        op = self._ALIASES.get(raw_op, raw_op)

        args = _instruction_args(instruction)
        dtype = _instruction_type(instruction, args)
        dest_raw = self._destination(instruction, op)
        if op == "CALL":
            metadata = _get_attr(
                instruction,
                ("metadata", "attrs"),
                {}
            )

            helper = _constant_value(args[0]) if args else None

            if (
                isinstance(metadata, dict)
                and metadata.get("runtime_helper") is True
                and helper == "__cpu123_raise_range_step_zero__"
            ):
                return [
                    self._make(
                        "RAISE_RANGE_STEP_ZERO",
                        (),
                        "VOID",
                        instruction
                    )
                ]

            if (
                isinstance(metadata, dict)
                and metadata.get("call_kind") == "user_function"
            ):
                function_name = metadata.get("function_name") or helper
                if not isinstance(function_name, str) or not function_name:
                    raise InstructionSelectionError(
                        "User-function CALL is missing function_name"
                    )

                call_args = args[1:] if args else []
                expected_count = metadata.get("argument_count")
                if expected_count is not None and expected_count != len(call_args):
                    raise InstructionSelectionError(
                        f"CALL to {function_name!r} declares "
                        f"{expected_count} arguments but has {len(call_args)}"
                    )

                prefix, argument_ops = self._materialize_inputs(
                    call_args,
                    instruction,
                    dtype
                )

                for index, argument in enumerate(argument_ops):
                    prefix.append(
                        self._make(
                            "SET_ARG",
                            (
                                argument,
                                MachineOperand.imm(index, "INT")
                            ),
                            argument.data_type,
                            instruction
                        )
                    )

                prefix.append(
                    self._make(
                        "CALL",
                        (MachineOperand.label(f"FUNC_{function_name}"),),
                        dtype,
                        instruction
                    )
                )

                if dest_raw is not None:
                    prefix.append(
                        self._make(
                            "MOV",
                            (
                                self._operand(dest_raw, dtype),
                                MachineOperand.reg("R0", dtype)
                            ),
                            dtype,
                            instruction
                        )
                    )

                return prefix

            raise InstructionSelectionError(
                f"Unsupported CALL instruction: {helper!r}"
            )

        if op == "NOP":
            return [self._make("NOP", (), dtype, instruction)]

        if op in {"LABEL", "BASIC_BLOCK"}:
            label = _get_attr(
                instruction,
                ("label", "name", "target", "dest", "result"),
                args[0] if args else ""
            )

            return [
                self._make(
                    "LABEL",
                    (MachineOperand.label(_name_of(label)),),
                    dtype,
                    instruction
                )
            ]

        if op in {"HALT", "STOP"}:
            return [self._make("HALT", (), "VOID", instruction)]

        if op in {"JUMP", "JUMP_IF_FALSE", "JUMP_IF_TRUE"}:
            target = _get_attr(
                instruction,
                ("label", "target", "destination", "dest")
            )

            cond = (
                args[0]
                if args
                else _get_attr(instruction, ("condition", "cond"))
            )

            if target is None and args:
                target = args[-1]

            if target is None:
                raise InstructionSelectionError(
                    f"{raw_op} is missing a target label"
                )

            operands: list[MachineOperand] = []
            prefix: list[SelectedInstruction] = []

            if op != "JUMP":
                if cond is None:
                    raise InstructionSelectionError(
                        f"{raw_op} is missing a condition operand"
                    )

                prefix, condition_ops = self._materialize_inputs(
                    [cond],
                    instruction
                )

                operands.extend(condition_ops)

            operands.append(
                MachineOperand.label(_name_of(target))
            )

            return prefix + [
                self._make(op, operands, "VOID", instruction)
            ]

        if op in {
            "RETURN", "PRINT", "PRINT_INT",
            "PRINT_FLOAT", "PRINT_BOOL"
        }:
            value = (
                args[0]
                if args
                else _get_attr(instruction, ("value", "src", "arg"))
            )

            if op == "RETURN" and value is None:
                return [
                    self._make("RETURN", (), "VOID", instruction)
                ]

            if value is None:
                raise InstructionSelectionError(
                    f"{raw_op} requires a value"
                )

            selected_op = (
                "PRINT"
                if op.startswith("PRINT")
                else "RETURN"
            )

            value_type = _type_of_operand(value, "UNKNOWN")

            if value_type == "UNKNOWN":
                value_type = self._operand(value).data_type

            if value_type in {"UNKNOWN", "VOID"} and dtype not in {
                "UNKNOWN", "VOID"
            }:
                value_type = dtype

            prefix, value_ops = self._materialize_inputs(
                [value],
                instruction,
                value_type
            )

            return prefix + [
                self._make(
                    selected_op,
                    tuple(value_ops),
                    value_type,
                    instruction
                )
            ]

        if op in {"LOAD_VAR", "LOAD"}:
            if dest_raw is None:
                raise InstructionSelectionError(
                    f"{raw_op} requires a destination"
                )

            symbol = (
                args[0]
                if args
                else _get_attr(instruction, ("name", "variable"))
            )

            if symbol is None:
                raise InstructionSelectionError(
                    f"{raw_op} requires a variable name"
                )

            return [
                self._make(
                    "LOAD_VAR",
                    (
                        self._operand(dest_raw, dtype),
                        self._symbol(symbol)
                    ),
                    dtype,
                    instruction
                )
            ]

        if op in {"STORE_VAR", "STORE"}:
            symbol = _get_attr(
                instruction,
                ("name", "variable", "target", "dest")
            )

            value = (
                args[-1]
                if args
                else _get_attr(instruction, ("value", "src"))
            )

            if symbol is None and len(args) >= 2:
                symbol = args[0]

            if value is None or symbol is None:
                raise InstructionSelectionError(
                    f"{raw_op} requires a variable and a value"
                )

            prefix, value_ops = self._materialize_inputs(
                [value],
                instruction,
                dtype
            )

            return prefix + [
                self._make(
                    "STORE_VAR",
                    (self._symbol(symbol), value_ops[0]),
                    dtype,
                    instruction
                )
            ]

        if op in {
            "LOAD_INT", "LOAD_FLOAT", "LOAD_BOOL",
            "LOAD_CONST", "CONST"
        }:
            if dest_raw is None:
                if len(args) >= 2:
                    dest_raw, const_raw = args[0], args[1]
                else:
                    raise InstructionSelectionError(
                        f"{raw_op} requires a destination and constant"
                    )
            else:
                const_raw = (
                    args[0]
                    if args
                    else _get_attr(instruction, ("value", "constant"))
                )

            const_type = {
                "LOAD_INT": "INT",
                "LOAD_FLOAT": "FLOAT",
                "LOAD_BOOL": "BOOL",
            }.get(op, dtype)

            return [
                self._make(
                    "LOAD_CONST",
                    (
                        self._operand(dest_raw, const_type),
                        self._operand(const_raw, const_type)
                    ),
                    const_type,
                    instruction
                )
            ]

        if op in {
            "MOV", "CONVERT", "INT_TO_FLOAT", "FLOAT_TO_INT"
        }:
            if dest_raw is None:
                if len(args) < 2:
                    raise InstructionSelectionError(
                        f"{raw_op} requires destination and source"
                    )

                dest_raw, source_raw = args[0], args[1]
            else:
                source_raw = (
                    args[0]
                    if args
                    else _get_attr(instruction, ("value", "src"))
                )

            if source_raw is None:
                raise InstructionSelectionError(
                    f"{raw_op} is missing its source"
                )

            instruction_metadata = _get_attr(
                instruction,
                ("metadata", "attrs"),
                {}
            )

            if (
                op == "MOV"
                and isinstance(instruction_metadata, dict)
                and instruction_metadata.get("function_parameter") is True
            ):
                argument_index = instruction_metadata.get("argument_index")
                if argument_index is None:
                    raise InstructionSelectionError(
                        "Function parameter is missing argument_index"
                    )

                return [
                    self._make(
                        "LOAD_ARG",
                        (
                            self._operand(dest_raw, dtype),
                            MachineOperand.imm(int(argument_index), "INT")
                        ),
                        dtype,
                        instruction
                    )
                ]

            if op == "MOV":
                source = self._operand(source_raw, dtype)

                if source.kind == "imm":
                    return [
                        self._make(
                            "LOAD_CONST",
                            (self._operand(dest_raw, dtype), source),
                            dtype,
                            instruction
                        )
                    ]

                return [
                    self._make(
                        "MOV",
                        (self._operand(dest_raw, dtype), source),
                        dtype,
                        instruction
                    )
                ]

            conversion = op

            if conversion == "CONVERT":
                from_type = _type_of_operand(source_raw)

                if dtype == "FLOAT" and from_type == "INT":
                    conversion = "INT_TO_FLOAT"
                elif dtype == "INT" and from_type == "FLOAT":
                    conversion = "FLOAT_TO_INT"
                else:
                    conversion = "MOV"

            if conversion == "MOV":
                return [
                    self._make(
                        "MOV",
                        (
                            self._operand(dest_raw, dtype),
                            self._operand(source_raw, dtype)
                        ),
                        dtype,
                        instruction
                    )
                ]

            return [
                self._make(
                    conversion,
                    (
                        self._operand(dest_raw, dtype),
                        self._operand(source_raw)
                    ),
                    dtype,
                    instruction
                )
            ]

        base = op
        forced_type = None

        for suffix, data_type in (
            ("_INT", "INT"),
            ("_FLOAT", "FLOAT"),
            ("_BOOL", "BOOL")
        ):
            if base.endswith(suffix):
                base = base[:-len(suffix)]
                forced_type = data_type
                break

        effective_type = forced_type or dtype

        if effective_type == "UNKNOWN":
            effective_type = _instruction_type(instruction, args)

        if base in self._BINARY_BASES:
            if len(args) < 2 or dest_raw is None:
                if len(args) >= 3 and dest_raw is None:
                    dest_raw, left_raw, right_raw = (
                        args[0], args[1], args[2]
                    )
                else:
                    raise InstructionSelectionError(
                        f"{raw_op} requires destination and two inputs"
                    )
            else:
                left_raw, right_raw = args[0], args[1]

            if (
                base in {"FLOOR_DIV", "MOD"}
                and effective_type == "FLOAT"
            ):
                raise InstructionSelectionError(
                    f"CPU123 backend has no defined floating-point {base} opcode"
                )

            suffix = (
                "F"
                if effective_type in {"FLOAT", "DOUBLE"}
                else "I"
            )

            selected_op = f"{base}_{suffix}"

            prefix, input_ops = self._materialize_inputs(
                [left_raw, right_raw],
                instruction,
                effective_type
            )

            return prefix + [
                self._make(
                    selected_op,
                    (
                        self._operand(dest_raw, effective_type),
                        *input_ops
                    ),
                    effective_type,
                    instruction
                )
            ]

        compare_key = base

        if compare_key in self._COMPARE:
            if len(args) < 2 or dest_raw is None:
                if len(args) >= 3 and dest_raw is None:
                    dest_raw, left_raw, right_raw = (
                        args[0], args[1], args[2]
                    )
                else:
                    raise InstructionSelectionError(
                        f"{raw_op} requires destination and two inputs"
                    )
            else:
                left_raw, right_raw = args[0], args[1]

            prefix, input_ops = self._materialize_inputs(
                [left_raw, right_raw],
                instruction
            )

            return prefix + [
                self._make(
                    self._COMPARE[compare_key],
                    (
                        self._operand(dest_raw, "BOOL"),
                        *input_ops
                    ),
                    "BOOL",
                    instruction
                )
            ]

        unary_map = {
            "NEG": "NEG_F" if effective_type == "FLOAT" else "NEG_I",
            "POS": "POS_F" if effective_type == "FLOAT" else "POS_I",
            "BIT_NOT": "BIT_NOT",
            "NOT": "NOT",
        }

        if base in unary_map:
            source_raw = (
                args[0]
                if args
                else _get_attr(instruction, ("value", "src"))
            )

            if dest_raw is None or source_raw is None:
                raise InstructionSelectionError(
                    f"{raw_op} requires destination and input"
                )

            prefix, input_ops = self._materialize_inputs(
                [source_raw],
                instruction,
                effective_type
            )

            return prefix + [
                self._make(
                    unary_map[base],
                    (
                        self._operand(dest_raw, effective_type),
                        input_ops[0]
                    ),
                    effective_type,
                    instruction
                )
            ]

        binary_misc = {
            "AND": "AND",
            "OR": "OR",
            "BIT_AND": "BIT_AND",
            "BIT_OR": "BIT_OR",
            "BIT_XOR": "BIT_XOR",
            "SHL": "SHL",
            "SHR": "SHR",
        }

        if base in binary_misc:
            if len(args) < 2 or dest_raw is None:
                if len(args) >= 3 and dest_raw is None:
                    dest_raw, left_raw, right_raw = (
                        args[0], args[1], args[2]
                    )
                else:
                    raise InstructionSelectionError(
                        f"{raw_op} requires destination and two inputs"
                    )
            else:
                left_raw, right_raw = args[0], args[1]

            prefix, input_ops = self._materialize_inputs(
                [left_raw, right_raw],
                instruction,
                effective_type
            )

            return prefix + [
                self._make(
                    binary_misc[base],
                    (
                        self._operand(dest_raw, effective_type),
                        *input_ops
                    ),
                    effective_type,
                    instruction
                )
            ]

        if not self.strict:
            operands = []

            if dest_raw is not None:
                operands.append(self._operand(dest_raw, dtype))

            operands.extend(self._operand(x) for x in args)

            return [
                self._make(op, operands, dtype, instruction)
            ]

        raise InstructionSelectionError(
            f"Unsupported IR opcode {raw_op!r}; "
            "add a lowering rule in InstructionSelector"
        )

    def select(self, ir_program: Any) -> list[SelectedInstruction]:
        instructions = _get_attr(
            ir_program,
            ("instructions", "code", "ir"),
            ir_program
        )

        if instructions is None:
            raise InstructionSelectionError(
                "IR program does not expose an instruction sequence"
            )

        self._temp_counter = 0
        selected: list[SelectedInstruction] = []

        for instruction in instructions:
            selected.extend(
                self.select_instruction(instruction)
            )

        return selected


def instruction_defs_uses(
    instruction: SelectedInstruction
) -> tuple[set[str], set[str]]:
    """Return virtual/physical register definitions and uses for an instruction."""
    ops = instruction.operands
    op = instruction.opcode.upper()

    no_def = {
        "NOP", "HALT", "JUMP", "JUMP_IF_FALSE",
        "JUMP_IF_TRUE", "LABEL", "PRINT", "RETURN",
        "STORE_VAR", "STORE_SPILL",
        "RAISE_RANGE_STEP_ZERO", "SET_ARG"
    }

    defs: set[str] = set()
    uses: set[str] = set()

    if (
        op not in no_def
        and ops
        and ops[0].kind in {"vreg", "reg"}
    ):
        defs.add(str(ops[0].value))

    start = 0 if op in no_def else 1
    if op == "CALL":
        # CALL contains only its target label; arguments are set by SET_ARG.
        start = 0
    elif op == "SET_ARG":
        # SET_ARG reads its first operand; its second operand is an immediate slot.
        start = 0

    if op == "STORE_VAR":
        start = 1
    elif op == "STORE_SPILL":
        start = 1

    for operand in ops[start:]:
        if operand.kind in {"vreg", "reg"}:
            uses.add(str(operand.value))

    if (
        op in {"JUMP_IF_FALSE", "JUMP_IF_TRUE"}
        and ops
        and ops[0].kind in {"vreg", "reg"}
    ):
        uses.add(str(ops[0].value))

    return defs, uses


def is_side_effecting(
    instruction: SelectedInstruction
) -> bool:
    return instruction.opcode.upper() in {
        "STORE_VAR",
        "STORE_SPILL",
        "PRINT",
        "RETURN",
        "HALT",
        "JUMP",
        "JUMP_IF_FALSE",
        "JUMP_IF_TRUE",
        "LABEL",
        "CALL",
        "SET_ARG",
        "RAISE_RANGE_STEP_ZERO",
    }