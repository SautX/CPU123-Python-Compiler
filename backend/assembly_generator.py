"""Human-readable CPU123 assembly listing generator."""
from __future__ import annotations

from typing import Iterable

from .instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)


class AssemblyGenerationError(RuntimeError):
    pass


class AssemblyGenerator:
    def __init__(
        self,
        include_header: bool = True,
        include_line_comments: bool = True
    ) -> None:
        self.include_header = include_header
        self.include_line_comments = include_line_comments

    @staticmethod
    def _format_operand(
        operand: MachineOperand
    ) -> str:
        if operand.kind == "reg":
            return str(operand.value)

        if operand.kind == "vreg":
            return str(operand.value)

        if operand.kind == "imm":
            return f"#{operand.value!r}"

        if operand.kind == "label":
            return str(operand.value)

        if operand.kind == "symbol":
            return f"[{operand.value}]"

        if operand.kind == "spill":
            return f"[FP+{operand.value}]"

        return str(operand.value)

    @staticmethod
    def _format_instruction(
        instruction: SelectedInstruction
    ) -> str:
        op = instruction.opcode.upper()
        ops = instruction.operands

        if op == "LABEL":
            label = (
                str(ops[0].value)
                if ops
                else "L_unknown"
            )

            return f"{label}:"

        rendered = ", ".join(
            AssemblyGenerator._format_operand(item)
            for item in ops
        )

        return f"    {op:<16}" + rendered

    def generate(
        self,
        instructions: Iterable[SelectedInstruction],
        frame_size: int = 0,
        register_count: int = 8
    ) -> str:
        lines: list[str] = []

        if self.include_header:
            lines.extend([
                "; CPU123 assembly",
                ".cpu CPU123",
                ".word 24",
                f".registers R0-R{int(register_count) - 1}",
                f".frame {int(frame_size)}",
                ".text",
                "",
            ])

        for instruction in instructions:
            if (
                self.include_line_comments
                and instruction.source_line is not None
            ):
                lines.append(
                    f"    ; source line {instruction.source_line}"
                )

            lines.append(
                self._format_instruction(instruction)
            )

        return "\n".join(lines).rstrip() + "\n"

    def write(
        self,
        instructions: Iterable[SelectedInstruction],
        path: str,
        frame_size: int = 0,
        register_count: int = 8
    ) -> str:
        assembly = self.generate(
            instructions,
            frame_size,
            register_count
        )

        with open(
            path,
            "w",
            encoding="utf-8",
            newline="\n"
        ) as file:
            file.write(assembly)

        return assembly

    compile = generate