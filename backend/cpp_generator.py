"""CPU123 C++17 source generator for the project's intermediate representation."""
from __future__ import annotations
import json
import math
import re
from pathlib import Path
from typing import Any

class CppGenerationError(RuntimeError):
    """Raised when the IR cannot be translated safely to C++."""

class CppCodeGenerator:
    BINARY = {
        "ADD":"+","ADD_INT":"+","ADD_FLOAT":"+","SUB":"-","SUB_INT":"-","SUB_FLOAT":"-",
        "MUL":"*","MUL_INT":"*","MUL_FLOAT":"*","DIV":"/","DIV_INT":"/","DIV_FLOAT":"/",
        "MOD":"%","EQ":"==","CMP_EQ":"==","NE":"!=","CMP_NE":"!=","LT":"<","CMP_LT":"<",
        "LE":"<=","CMP_LE":"<=","GT":">","CMP_GT":">","GE":">=","CMP_GE":">=",
        "AND":"&&","LOGICAL_AND":"&&","OR":"||","LOGICAL_OR":"||",
        "BIT_AND":"&","BIT_OR":"|","BIT_XOR":"^","SHL":"<<","SHR":">>",
    }
    UNARY = {"NEG":"-","UNARY_NEG":"-","POS":"+","NOT":"!","LOGICAL_NOT":"!","BIT_NOT":"~"}
    CONST_OPS = {"CONST","LOAD_CONST","LOAD_INT","LOAD_FLOAT","LOAD_BOOL"}
    LABEL_OPS = {"LABEL","MARK_LABEL"}
    JUMP_OPS = {"JUMP","JMP","BR","BRANCH"}
    FALSE_OPS = {"JUMP_IF_FALSE","BRANCH_FALSE","JZ"}
    TRUE_OPS = {"JUMP_IF_TRUE","BRANCH_TRUE","JNZ"}
    PRINT_OPS = {"PRINT","PRINT_INT","PRINT_FLOAT","PRINT_BOOL","OUTPUT","WRITE"}
    STOP_OPS = {"HALT","STOP","RETURN","RET"}

    def __init__(self, class_name: str = "CPU123Program", strict: bool = True,
                 include_comments: bool = True) -> None:
        self.class_name = self._identifier(class_name)
        self.strict = bool(strict)
        self.include_comments = bool(include_comments)
        self.warnings: list[str] = []
        self.generated_instruction_count = 0

    @staticmethod
    def _identifier(value: Any) -> str:
        name = re.sub(r"\W", "_", str(value or "value"))
        if not name or name[0].isdigit():
            name = "_" + name
        return name

    @staticmethod
    def _get(obj: Any, names: tuple[str, ...], default: Any = None) -> Any:
        if isinstance(obj, dict):
            for n in names:
                if obj.get(n) is not None:
                    return obj[n]
        else:
            for n in names:
                value = getattr(obj, n, None)
                if value is not None:
                    return value
        return default

    @classmethod
    def _instructions(cls, program: Any) -> list[Any]:
        if isinstance(program, (list, tuple)):
            return list(program)
        items = cls._get(program, ("instructions", "code", "ir"))
        if items is None:
            raise CppGenerationError("Program must expose instructions, code, or ir.")
        return list(items)

    @classmethod
    def _opcode(cls, ins: Any) -> str:
        raw = cls._get(ins, ("opcode", "op", "operation", "mnemonic"))
        if raw is None:
            raise CppGenerationError(f"Instruction has no opcode: {ins!r}")
        raw = getattr(raw, "name", getattr(raw, "value", raw))
        op = str(raw).upper().replace("-", "_").replace(" ", "_")
        for prefix in ("IROPCODE.", "OPCODE.", "IR_"):
            if op.startswith(prefix):
                op = op[len(prefix):]
        aliases = {"ASSIGN":"MOV","MOVE":"MOV","COPY":"MOV","OUTPUT":"PRINT",
                   "WRITE":"PRINT","STOP":"HALT","JMP":"JUMP","BRANCH":"JUMP",
                   "BRANCH_FALSE":"JUMP_IF_FALSE","JZ":"JUMP_IF_FALSE",
                   "BRANCH_TRUE":"JUMP_IF_TRUE","JNZ":"JUMP_IF_TRUE",
                   "LOGICAL_NOT":"NOT"}
        return aliases.get(op, op)

    @classmethod
    def _args(cls, ins: Any) -> list[Any]:
        values = cls._get(ins, ("args", "operands", "inputs", "sources"))
        if values is not None:
            return list(values) if isinstance(values, (list, tuple)) else [values]
        return [v for k in ("left","right","value","source","condition","target")
                if (v := cls._get(ins, (k,))) is not None]

    @classmethod
    def _dest(cls, ins: Any) -> Any:
        return cls._get(ins, ("dest","destination","result","output"))

    @classmethod
    def _name(cls, value: Any) -> str:
        raw = cls._get(value, ("name","id","value"), value)
        return cls._identifier(raw)

    @classmethod
    def _expr(cls, value: Any) -> str:
        if value is None: return "0"
        if isinstance(value, bool): return "1" if value else "0"
        if isinstance(value, (int,float)):
            if isinstance(value,float) and not math.isfinite(value): return "0.0L"
            return repr(value) + ("L" if isinstance(value,int) else "L")
        if isinstance(value,str): return "v_" + cls._identifier(value)
        kind = cls._get(value, ("kind",), "")
        raw = cls._get(value, ("value","data","name","id"))
        kind = str(getattr(kind,"name",kind)).upper()
        if raw is not None and any(k in kind for k in ("CONST","IMMEDIATE","LITERAL","NUMBER")):
            return cls._expr(raw)
        return "v_" + cls._name(raw if raw is not None else value)

    @staticmethod
    def _literal(value: Any) -> str:
        if isinstance(value,bool): return "1" if value else "0"
        if isinstance(value,(int,float)): return repr(value) + "L"
        return "0"

    def _emit(self, ins: Any, i: int, labels: dict[str,int]) -> list[str]:
        op, args, dest = self._opcode(ins), self._args(ins), self._dest(ins)
        d = "v_" + self._name(dest) if dest is not None else None
        a = self._expr(args[0]) if args else "0"
        b = self._expr(args[1]) if len(args)>1 else "0"
        if op in self.LABEL_OPS: return ["++pc;"]
        if op in self.JUMP_OPS:
            target = args[0] if args else self._get(ins,("label","name","target"))
            key = str(self._get(target,("value","name"),target))
            if key not in labels: raise CppGenerationError(f"Unknown label {key!r} at instruction {i}.")
            return [f"pc = {labels[key]};"]
        if op in self.FALSE_OPS | self.TRUE_OPS:
            if len(args)<2: raise CppGenerationError(f"{op} requires condition and label.")
            key = str(self._get(args[1],("value","name"),args[1]))
            if key not in labels: raise CppGenerationError(f"Unknown label {key!r}.")
            test = f"!({a})" if op in self.FALSE_OPS else f"({a})"
            return [f"if ({test}) pc = {labels[key]}; else ++pc;"]
        if op in self.CONST_OPS:
            if d is None: raise CppGenerationError(f"{op} requires a destination.")
            value = args[0] if args else self._get(ins,("value","constant"),0)
            return [f"{d} = {self._literal(value)};","++pc;"]
        if op in {"MOV","STORE","STORE_VAR","COPY"}:
            if d is None:
                if len(args)<2: raise CppGenerationError(f"{op} requires destination and value.")
                d, a = "v_"+self._name(args[0]), self._expr(args[1])
            return [f"{d} = {a};","++pc;"]
        if op in self.BINARY:
            if d is None or len(args)<2: raise CppGenerationError(f"{op} requires dest and two args.")
            return [f"{d} = ({a} {self.BINARY[op]} {b});","++pc;"]
        if op == "POW":
            if d is None or len(args)<2: raise CppGenerationError("POW requires dest and two args.")
            return [f"{d} = std::pow({a}, {b});","++pc;"]
        if op == "FLOOR_DIV":
            if d is None or len(args)<2: raise CppGenerationError("FLOOR_DIV requires dest and two args.")
            return [f"{d} = std::floor({a} / {b});","++pc;"]
        if op in self.UNARY:
            if d is None: raise CppGenerationError(f"{op} requires a destination.")
            return [f"{d} = ({self.UNARY[op]}{a});","++pc;"]
        if op in {"INT_TO_FLOAT","CAST_FLOAT"}:
            return [f"{d} = static_cast<long double>({a});","++pc;"]
        if op in {"FLOAT_TO_INT","CAST_INT"}:
            return [f"{d} = static_cast<long long>({a});","++pc;"]
        if op in self.PRINT_OPS:
            value = args[0] if args else dest
            return [f"std::cout << {self._expr(value)} << '\\n';","++pc;"]
        if op in self.STOP_OPS: return ["pc = instruction_count;"]
        if op in {"NOP","NO_OP"}: return ["++pc;"]
        message = f"Unsupported IR opcode {op!r} at instruction {i}"
        if self.strict: raise CppGenerationError(message)
        self.warnings.append(message)
        return [f"// {message}","++pc;"]

    def generate(self, program: Any, class_name: str | None = None) -> str:
        self.warnings.clear()
        instructions = self._instructions(program)
        self.generated_instruction_count = len(instructions)
        labels = {}
        for i, ins in enumerate(instructions):
            if self._opcode(ins) in self.LABEL_OPS:
                label = self._get(ins,("label","name","dest","target"))
                if label is not None:
                    labels[str(self._get(label,("value","name"),label))] = i
        declared = sorted({"v_"+self._name(self._dest(ins)) for ins in instructions
                           if self._dest(ins) is not None})
        cases = []
        for i, ins in enumerate(instructions):
            body = self._emit(ins,i,labels)
            line = self._get(ins,("line","line_number","lineno"))
            comment = f"            // Source line {line}\n" if self.include_comments and line else ""
            cases.append(f"        case {i}: {{\n{comment}" +
                         "\n".join("            "+x for x in body) +
                         "\n            break;\n        }")
        vars_decl = ", ".join(declared) if declared else "__cpu123_unused"
        return (
            "// Generated by CPU123 C++ Backend\n"
            "// C++17 source generated from CPU123 IR.\n"
            "#include <cmath>\n#include <iostream>\n\n"
            "int main() {\n"
            f"    long double {vars_decl} = 0;\n"
            "    long long pc = 0;\n"
            f"    const long long instruction_count = {len(instructions)};\n"
            "    while (pc >= 0 && pc < instruction_count) {\n"
            "        switch (pc) {\n" + "\n".join(cases) + "\n"
            "        default: pc = instruction_count; break;\n"
            "        }\n    }\n    return 0;\n}\n"
        )

    def generate_file(self, program: Any, output_path: str | Path = "output/cpp/CPU123Program.cpp",
                      class_name: str | None = None) -> Path:
        target = Path(output_path)
        if target.suffix.lower() != ".cpp":
            raise CppGenerationError("Output file must have a .cpp extension.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.generate(program,class_name),encoding="utf-8")
        return target

CppGenerator = CppCodeGenerator
CppBackend = CppCodeGenerator
