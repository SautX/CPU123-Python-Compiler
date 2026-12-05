"""Dependency-aware, basic-block instruction scheduling for CPU123."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .instruction_selector import (
    SelectedInstruction,
    instruction_defs_uses,
    is_side_effecting,
)


@dataclass
class SchedulingResult:
    instructions: list[SelectedInstruction]
    scheduled_blocks: int
    moved_instructions: int


class InstructionScheduler:
    """Stable list scheduler.

    Scheduling is block-local: labels and control-flow operations are
    barriers, and memory/IO operations retain their relative order.
    """

    DEFAULT_LATENCY = {
        "MUL_I": 3,
        "MUL_F": 4,
        "DIV_I": 5,
        "DIV_F": 7,
        "FLOOR_DIV_I": 5,
        "MOD_I": 5,
        "POW_I": 6,
        "ADD_I": 1,
        "SUB_I": 1,
        "ADD_F": 2,
        "SUB_F": 2,
        "CMP_EQ": 1,
        "CMP_NE": 1,
        "CMP_LT": 1,
        "CMP_LE": 1,
        "CMP_GT": 1,
        "CMP_GE": 1,
    }

    def __init__(
        self,
        latency: dict[str, int] | None = None
    ) -> None:
        self.latency = dict(self.DEFAULT_LATENCY)

        if latency:
            self.latency.update({
                key.upper(): int(value)
                for key, value in latency.items()
            })

    @staticmethod
    def _is_terminator(
        instruction: SelectedInstruction
    ) -> bool:
        return instruction.opcode.upper() in {
            "JUMP",
            "JUMP_IF_FALSE",
            "JUMP_IF_TRUE",
            "RETURN",
            "HALT",
        }

    def _blocks(
        self,
        instructions: list[SelectedInstruction]
    ) -> list[list[SelectedInstruction]]:
        blocks: list[list[SelectedInstruction]] = []
        current: list[SelectedInstruction] = []

        for instruction in instructions:
            if (
                instruction.opcode.upper() == "LABEL"
                and current
            ):
                blocks.append(current)
                current = []

            current.append(instruction)

            if self._is_terminator(instruction):
                blocks.append(current)
                current = []

        if current:
            blocks.append(current)

        return blocks

    def _schedule_block(
        self,
        block: list[SelectedInstruction]
    ) -> list[SelectedInstruction]:
        n = len(block)

        if n < 3:
            return list(block)

        successors: list[set[int]] = [
            set() for _ in range(n)
        ]

        indegree = [0] * n

        last_def: dict[str, int] = {}
        outstanding_uses: dict[str, set[int]] = {}

        previous_side_effect: int | None = None
        prior_nodes: set[int] = set()

        for i, instruction in enumerate(block):
            defs, uses = instruction_defs_uses(instruction)
            deps: set[int] = set()

            for name in uses:
                if name in last_def:
                    deps.add(last_def[name])

                outstanding_uses.setdefault(
                    name, set()
                ).add(i)

            for name in defs:
                if name in last_def:
                    deps.add(last_def[name])

                deps.update(
                    outstanding_uses.get(name, set())
                )

                outstanding_uses[name] = set()
                last_def[name] = i

            if is_side_effecting(instruction):
                deps.update(prior_nodes)
                previous_side_effect = i

            elif previous_side_effect is not None:
                deps.add(previous_side_effect)

            for dependency in deps:
                if (
                    dependency != i
                    and i not in successors[dependency]
                ):
                    successors[dependency].add(i)
                    indegree[i] += 1

            prior_nodes.add(i)

        critical = [
            self.latency.get(
                item.opcode.upper(), 1
            )
            for item in block
        ]

        for i in range(n - 1, -1, -1):
            if successors[i]:
                critical[i] += max(
                    critical[j]
                    for j in successors[i]
                )

        ready = [
            i for i in range(n)
            if indegree[i] == 0
        ]

        result: list[SelectedInstruction] = []

        while ready:
            ready.sort(
                key=lambda i: (-critical[i], i)
            )

            chosen = ready.pop(0)
            result.append(block[chosen])

            for nxt in sorted(successors[chosen]):
                indegree[nxt] -= 1

                if indegree[nxt] == 0:
                    ready.append(nxt)

        if len(result) != n:
            return list(block)

        return result

    def schedule(
        self,
        instructions: Iterable[SelectedInstruction],
        with_stats: bool = False
    ):
        original = list(instructions)
        blocks = self._blocks(original)

        output: list[SelectedInstruction] = []

        for block in blocks:
            output.extend(
                self._schedule_block(block)
            )

        moved = (
            sum(
                a is not b
                for a, b in zip(original, output)
            )
            if len(original) == len(output)
            else 0
        )

        result = SchedulingResult(
            output,
            len(blocks),
            moved
        )

        return result if with_stats else result.instructions

    run = schedule