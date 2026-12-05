"""CPU123 label resolution and branch validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)


class LabelResolutionError(RuntimeError):
    """Raised when a label or branch target cannot be resolved."""


@dataclass
class LabelResolutionResult:
    labels: dict[str, int] = field(default_factory=dict)

    # Original instruction index -> machine instruction address.
    instruction_addresses: dict[int, int] = field(default_factory=dict)

    instruction_count: int = 0

    def get_address(self, label: str) -> int:
        if label not in self.labels:
            raise LabelResolutionError(
                f"Undefined label: {label}"
            )

        return self.labels[label]


class LabelResolver:
    """Resolve symbolic labels to CPU123 instruction addresses."""

    BRANCH_OPCODES = {
        "JUMP",
        "JUMP_IF_FALSE",
        "JUMP_IF_TRUE",
    }

    def __init__(
        self,
        allow_end_label: bool = True,
        max_address: int = 0xFFFF,
    ) -> None:
        self.allow_end_label = allow_end_label
        self.max_address = max_address

    @staticmethod
    def _label_name(
        instruction: SelectedInstruction
    ) -> str:
        if not instruction.operands:
            raise LabelResolutionError(
                "LABEL instruction has no operand"
            )

        operand = instruction.operands[0]

        if operand.kind != "label":
            raise LabelResolutionError(
                "LABEL instruction must contain a label operand"
            )

        return str(operand.value)

    @staticmethod
    def _branch_target(
        instruction: SelectedInstruction
    ) -> str:
        if not instruction.operands:
            raise LabelResolutionError(
                f"{instruction.opcode} has no target operand"
            )

        target = instruction.operands[-1]

        if target.kind != "label":
            raise LabelResolutionError(
                f"{instruction.opcode} target must be a label, "
                f"not {target.kind}"
            )

        return str(target.value)

    def resolve(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> LabelResolutionResult:
        """First pass: determine addresses and collect labels."""
        source = list(instructions)

        labels: dict[str, int] = {}
        instruction_addresses: dict[int, int] = {}

        address = 0

        # PASS 1: Assign addresses to labels and instructions.
        for source_index, instruction in enumerate(source):
            opcode = instruction.opcode.upper()

            if opcode == "LABEL":
                name = self._label_name(instruction)

                if name in labels:
                    raise LabelResolutionError(
                        f"Duplicate label: {name}"
                    )

                labels[name] = address

            else:
                instruction_addresses[source_index] = address
                address += 1

        if address > self.max_address + 1:
            raise LabelResolutionError(
                f"Program exceeds maximum address range "
                f"0..{self.max_address}"
            )

        # PASS 2: Validate all branch references.
        for instruction in source:
            opcode = instruction.opcode.upper()

            if opcode not in self.BRANCH_OPCODES:
                continue

            target = self._branch_target(instruction)

            if target not in labels:
                raise LabelResolutionError(
                    f"Undefined branch target: {target}"
                )

            target_address = labels[target]

            if target_address > self.max_address:
                raise LabelResolutionError(
                    f"Target address out of range: "
                    f"{target} -> {target_address}"
                )

            if (
                not self.allow_end_label
                and target_address == address
            ):
                raise LabelResolutionError(
                    f"Label {target} points beyond the last instruction"
                )

            if opcode in {
                "JUMP_IF_FALSE",
                "JUMP_IF_TRUE",
            } and target_address > 0x0FFF:
                raise LabelResolutionError(
                    f"Conditional branch target {target} "
                    "exceeds the 12-bit address range"
                )

        return LabelResolutionResult(
            labels=labels,
            instruction_addresses=instruction_addresses,
            instruction_count=address,
        )

    def resolve_labels(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> dict[str, int]:
        """Return only the label-to-address mapping."""
        return self.resolve(instructions).labels

    def get_label_address(
        self,
        label: str,
        result: LabelResolutionResult,
    ) -> int:
        return result.get_address(label)

    def remove_label_instructions(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> list[SelectedInstruction]:
        """Remove LABEL pseudo-instructions after resolution."""
        return [
            instruction
            for instruction in instructions
            if instruction.opcode.upper() != "LABEL"
        ]

    def validate(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> bool:
        """Return True when all labels and branch references are valid."""
        self.resolve(instructions)
        return True


# Convenient standalone function.
def resolve_labels(
    instructions: Iterable[SelectedInstruction],
) -> dict[str, int]:
    return LabelResolver().resolve_labels(instructions)