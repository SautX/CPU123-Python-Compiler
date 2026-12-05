"""Small, semantics-preserving peephole optimizations for selected CPU123 IR."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .instruction_selector import SelectedInstruction


@dataclass
class BackendOptimizationResult:
    instructions: list[SelectedInstruction]
    removed_nops: int = 0
    removed_self_moves: int = 0
    removed_jump_to_next_label: int = 0

    @property
    def total_changes(self) -> int:
        return (
            self.removed_nops
            + self.removed_self_moves
            + self.removed_jump_to_next_label
        )


class BackendOptimizer:
    """Apply conservative peephole optimizations."""

    def optimize(
        self,
        instructions: Iterable[SelectedInstruction],
        with_stats: bool = False
    ):
        current = list(instructions)

        removed_nops = 0
        removed_self_moves = 0
        removed_jumps = 0

        # Repeat because removing one instruction can expose
        # another jump-to-next-label opportunity.
        changed = True

        while changed:
            changed = False

            output: list[SelectedInstruction] = []
            index = 0

            while index < len(current):
                instruction = current[index]
                op = instruction.opcode.upper()

                # Remove no-operation instructions.
                if op == "NOP":
                    removed_nops += 1
                    changed = True
                    index += 1
                    continue

                # Remove MOV R1, R1 and equivalent self-moves.
                if (
                    op == "MOV"
                    and len(instruction.operands) >= 2
                ):
                    left, right = instruction.operands[:2]

                    if (
                        left.kind == right.kind
                        and left.value == right.value
                    ):
                        removed_self_moves += 1
                        changed = True
                        index += 1
                        continue

                # Remove jumps to the immediately following label.
                if op == "JUMP" and instruction.operands:
                    target = str(
                        instruction.operands[-1].value
                    )

                    next_instruction = (
                        current[index + 1]
                        if index + 1 < len(current)
                        else None
                    )

                    if (
                        next_instruction is not None
                        and next_instruction.opcode.upper() == "LABEL"
                        and next_instruction.operands
                        and str(
                            next_instruction.operands[0].value
                        ) == target
                    ):
                        removed_jumps += 1
                        changed = True
                        index += 1
                        continue

                output.append(instruction)
                index += 1

            current = output

        result = BackendOptimizationResult(
            instructions=current,
            removed_nops=removed_nops,
            removed_self_moves=removed_self_moves,
            removed_jump_to_next_label=removed_jumps,
        )

        return result if with_stats else result.instructions

    run = optimize