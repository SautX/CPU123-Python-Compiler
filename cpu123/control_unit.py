"""CPU123 control unit."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ControlUnitError(RuntimeError):
    pass


@dataclass
class ControlState:
    pc: int = 0
    halted: bool = False
    cycles: int = 0
    current_instruction: Any = None
    return_value: Any = None
    returned: bool = False


class ControlUnit:
    """Control and sequencing logic for CPU123."""

    def __init__(
        self,
        program_length: int = 0
    ) -> None:
        self.program_length = int(program_length)

        if self.program_length < 0:
            raise ValueError(
                "Program length cannot be negative"
            )

        self.state = ControlState()

    @property
    def pc(self) -> int:
        return self.state.pc

    @pc.setter
    def pc(self, value: int) -> None:
        self.set_pc(value)

    @property
    def halted(self) -> bool:
        return self.state.halted

    @property
    def cycles(self) -> int:
        return self.state.cycles

    @property
    def return_value(self) -> Any:
        return self.state.return_value

    def set_program_length(self, length: int) -> None:
        length = int(length)

        if length < 0:
            raise ValueError(
                "Program length cannot be negative"
            )

        self.program_length = length

    def set_pc(self, address: int) -> None:
        address = int(address)

        if not 0 <= address <= self.program_length:
            raise ControlUnitError(
                f"Program counter out of range: {address}"
            )

        self.state.pc = address

    def advance_pc(self, amount: int = 1) -> None:
        self.set_pc(
            self.state.pc + int(amount)
        )

    def jump(self, address: int) -> None:
        self.set_pc(address)

    def branch_if(
        self,
        condition: bool,
        address: int
    ) -> bool:
        if bool(condition):
            self.jump(address)
            return True

        return False

    def fetch(self, instructions: list[Any]) -> Any:
        """Fetch the instruction at PC and advance PC."""

        if self.state.halted:
            return None

        if self.state.pc >= len(instructions):
            self.halt()
            return None

        instruction = instructions[self.state.pc]

        # PC points to the next instruction before execution.
        self.state.pc += 1

        self.state.current_instruction = instruction
        self.state.cycles += 1

        return instruction

    def halt(self) -> None:
        self.state.halted = True

    def stop(self) -> None:
        self.halt()

    def set_return_value(self, value: Any = None) -> None:
        self.state.return_value = value
        self.state.returned = True
        self.halt()

    def reset(self) -> None:
        self.state = ControlState()

    def snapshot(self) -> dict[str, Any]:
        return {
            "pc": self.state.pc,
            "halted": self.state.halted,
            "cycles": self.state.cycles,
            "return_value": self.state.return_value,
            "returned": self.state.returned,
        }


CPU123ControlUnit = ControlUnit