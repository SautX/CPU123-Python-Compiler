"""Linear-scan register allocation with explicit stack-slot spill code."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .instruction_selector import (
    MachineOperand,
    SelectedInstruction,
    instruction_defs_uses,
)


class RegisterAllocationError(RuntimeError):
    pass


@dataclass
class LiveInterval:
    name: str
    start: int
    end: int
    register: Optional[str] = None
    spill_slot: Optional[int] = None


@dataclass
class AllocationResult:
    instructions: list[SelectedInstruction]
    register_map: dict[str, str]
    spill_map: dict[str, int]
    frame_size: int
    intervals: list[LiveInterval] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)


class RegisterAllocator:
    """Allocate virtual registers to CPU123 registers using linear scan.

    The last `scratch_registers` are reserved for short-lived spill reloads
    and stores.
    """

    def __init__(
        self,
        register_count: int = 8,
        scratch_registers: int = 3
    ) -> None:
        if register_count < 4 or register_count > 16:
            raise ValueError(
                "CPU123 supports 4..16 registers in this backend"
            )

        if scratch_registers < 1 or scratch_registers >= register_count:
            raise ValueError(
                "scratch_registers must be between 1 and register_count - 1"
            )

        self.register_count = register_count
        self.scratch_registers = scratch_registers
        self.allocatable_count = register_count - scratch_registers

        self.allocatable = [
            f"R{i}" for i in range(self.allocatable_count)
        ]

        self.scratch = [
            f"R{i}"
            for i in range(self.allocatable_count, register_count)
        ]

    @staticmethod
    def _all_register_operands(
        instructions: list[SelectedInstruction]
    ) -> dict[str, list[int]]:
        positions: dict[str, list[int]] = {}

        for index, instruction in enumerate(instructions):
            for operand in instruction.operands:
                if operand.kind == "vreg":
                    positions.setdefault(
                        str(operand.value), []
                    ).append(index)

        return positions

    def _build_intervals(
        self,
        instructions: list[SelectedInstruction]
    ) -> list[LiveInterval]:
        positions = self._all_register_operands(instructions)

        intervals = [
            LiveInterval(
                name,
                min(points),
                max(points)
            )
            for name, points in positions.items()
        ]

        return sorted(
            intervals,
            key=lambda item: (
                item.start,
                item.end,
                item.name
            )
        )

    def _allocate_intervals(
        self,
        intervals: list[LiveInterval]
    ) -> tuple[dict[str, str], dict[str, int]]:
        active: list[LiveInterval] = []
        free = list(self.allocatable)

        register_map: dict[str, str] = {}
        spill_map: dict[str, int] = {}

        next_spill = 0

        def expire(before: int) -> None:
            nonlocal active, free

            still_active = []

            for item in active:
                if item.end < before:
                    if item.register is not None:
                        free.append(item.register)
                else:
                    still_active.append(item)

            active = sorted(
                still_active,
                key=lambda x: x.end
            )

            free.sort(
                key=lambda register: int(register[1:])
            )

        for current in intervals:
            expire(current.start)

            if free:
                register = free.pop(0)

                current.register = register
                register_map[current.name] = register

                active.append(current)
                active.sort(key=lambda x: x.end)

                continue

            victim = (
                max(active, key=lambda x: x.end)
                if active
                else None
            )

            if victim is not None and victim.end > current.end:
                current.register = victim.register

                register_map[current.name] = (
                    current.register or ""
                )

                register_map.pop(victim.name, None)

                victim.register = None
                victim.spill_slot = next_spill

                spill_map[victim.name] = next_spill
                next_spill += 1

                active.remove(victim)
                active.append(current)
                active.sort(key=lambda x: x.end)

            else:
                current.spill_slot = next_spill
                spill_map[current.name] = next_spill
                next_spill += 1

        return register_map, spill_map

    def _rewrite_spills(
        self,
        instructions: list[SelectedInstruction],
        register_map: dict[str, str],
        spill_map: dict[str, int],
    ) -> list[SelectedInstruction]:
        rewritten: list[SelectedInstruction] = []

        for instruction in instructions:
            defs, uses = instruction_defs_uses(instruction)

            scratch_for: dict[str, str] = {}
            before: list[SelectedInstruction] = []
            after: list[SelectedInstruction] = []

            spilled_here = [
                str(operand.value)
                for operand in instruction.operands
                if (
                    operand.kind == "vreg"
                    and str(operand.value) in spill_map
                )
            ]

            for name in dict.fromkeys(spilled_here):
                if len(scratch_for) >= len(self.scratch):
                    raise RegisterAllocationError(
                        f"Instruction {instruction} needs more than "
                        f"{len(self.scratch)} spill scratch registers"
                    )

                scratch_for[name] = self.scratch[len(scratch_for)]
                slot = spill_map[name]

                if name in uses:
                    before.append(
                        SelectedInstruction(
                            "LOAD_SPILL",
                            (
                                MachineOperand.reg(scratch_for[name]),
                                MachineOperand.imm(slot, "INT"),
                            ),
                            "INT",
                            instruction.source_line,
                            {"generated_spill_code": True},
                        )
                    )

                if name in defs:
                    after.append(
                        SelectedInstruction(
                            "STORE_SPILL",
                            (
                                MachineOperand.imm(slot, "INT"),
                                MachineOperand.reg(scratch_for[name]),
                            ),
                            "INT",
                            instruction.source_line,
                            {"generated_spill_code": True},
                        )
                    )

            new_operands: list[MachineOperand] = []

            for operand in instruction.operands:
                if operand.kind == "vreg":
                    name = str(operand.value)

                    if name in register_map:
                        new_operands.append(
                            MachineOperand.reg(
                                register_map[name],
                                operand.data_type
                            )
                        )

                    elif name in spill_map:
                        new_operands.append(
                            MachineOperand.reg(
                                scratch_for[name],
                                operand.data_type
                            )
                        )

                    else:
                        raise RegisterAllocationError(
                            f"No allocation found for virtual register {name}"
                        )

                else:
                    new_operands.append(operand)

            rewritten.extend(before)

            rewritten.append(
                SelectedInstruction(
                    instruction.opcode,
                    tuple(new_operands),
                    instruction.result_type,
                    instruction.source_line,
                    dict(instruction.metadata),
                )
            )

            rewritten.extend(after)

        return rewritten

    def allocate(
        self,
        instructions: list[SelectedInstruction]
    ) -> AllocationResult:
        intervals = self._build_intervals(instructions)

        register_map, spill_map = self._allocate_intervals(
            intervals
        )

        output = self._rewrite_spills(
            instructions,
            register_map,
            spill_map
        )

        return AllocationResult(
            instructions=output,
            register_map=register_map,
            spill_map=spill_map,
            frame_size=len(spill_map),
            intervals=intervals,
            stats={
                "virtual_registers": len(intervals),
                "physical_registers_used": len(
                    set(register_map.values())
                ),
                "spilled_values": len(spill_map),
                "spill_loads": sum(
                    item.opcode == "LOAD_SPILL"
                    for item in output
                ),
                "spill_stores": sum(
                    item.opcode == "STORE_SPILL"
                    for item in output
                ),
            },
        )

    run = allocate