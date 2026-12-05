
"""
CPU123 Compiler
Intermediate Representation - IR Program Manager
"""

from dataclasses import dataclass, field
from typing import List, Optional

from .ir_instructions import (
    Operand,
    IRInstruction,
    IROpcode,
    IRType
)


@dataclass
class IRProgram:

    instructions: List[IRInstruction] = field(
        default_factory=list
    )

    functions: dict = field(default_factory=dict)

    temp_counter: int = 0

    label_counter: int = 0

    # -----------------------------------------------------
    # TEMPORARY GENERATION
    # -----------------------------------------------------

    def new_temp(self, data_type=IRType.UNKNOWN):

        name = f"t{self.temp_counter}"
        self.temp_counter += 1

        return Operand.temporary(name, data_type)

    # -----------------------------------------------------
    # LABEL GENERATION
    # -----------------------------------------------------

    def new_label(self, prefix="L"):

        label = f"{prefix}{self.label_counter}"
        self.label_counter += 1

        return label

    # -----------------------------------------------------
    # EMIT INSTRUCTION
    # -----------------------------------------------------

    def emit(
        self,
        opcode,
        dest=None,
        args=(),
        target=None,
        result_type=IRType.UNKNOWN,
        line=None,
        metadata=None
    ):

        instruction = IRInstruction(
            opcode=opcode,
            dest=dest,
            args=tuple(args),
            target=target,
            result_type=result_type,
            line=line,
            metadata=metadata or {}
        )

        self.instructions.append(instruction)

        return instruction

    # -----------------------------------------------------
    # LABEL
    # -----------------------------------------------------

    def emit_label(self, label):

        return self.emit(
            IROpcode.LABEL,
            target=label
        )

    # -----------------------------------------------------
    # APPEND
    # -----------------------------------------------------

    def append(self, instruction):

        if not isinstance(instruction, IRInstruction):
            raise TypeError("Expected IRInstruction")

        self.instructions.append(instruction)

    def extend(self, instructions):

        for instruction in instructions:
            self.append(instruction)

    # -----------------------------------------------------
    # CLEAR
    # -----------------------------------------------------

    def clear(self):

        self.instructions.clear()
        self.functions.clear()

        self.temp_counter = 0
        self.label_counter = 0

    # -----------------------------------------------------
    # PROGRAM VALIDATION
    # -----------------------------------------------------

    def validate(self):

        labels = set()
        references = []

        errors = []

        for index, instruction in enumerate(
            self.instructions
        ):

            if instruction.opcode == IROpcode.LABEL:

                if not instruction.target:
                    errors.append(
                        f"Instruction {index}: Empty label."
                    )

                elif instruction.target in labels:
                    errors.append(
                        f"Instruction {index}: Duplicate label "
                        f"{instruction.target}."
                    )

                else:
                    labels.add(instruction.target)

            if instruction.is_branch():

                if instruction.target:
                    references.append(
                        (index, instruction.target)
                    )

                else:
                    errors.append(
                        f"Instruction {index}: Missing branch target."
                    )

        for index, target in references:

            if target not in labels:
                errors.append(
                    f"Instruction {index}: Undefined label {target}."
                )

        if errors:
            raise ValueError(
                "\n".join(errors)
            )

        return True

    # -----------------------------------------------------
    # FORMATTED IR OUTPUT
    # -----------------------------------------------------

    def to_string(self):

        lines = []

        for index, instruction in enumerate(
            self.instructions
        ):

            if instruction.opcode == IROpcode.LABEL:

                lines.append(f"\n{instruction}")

            else:

                lines.append(
                    f"    {index:04d}: {instruction}"
                )

        return "\n".join(lines)

    # -----------------------------------------------------
    # DISPLAY
    # -----------------------------------------------------

    def display(self):

        print("\n========== CPU123 INTERMEDIATE CODE ==========")

        print(self.to_string())

        print("\nTotal instructions:", len(self.instructions))

        print("Temporary variables:", self.temp_counter)

        print("Labels generated:", self.label_counter)

        print("==============================================")

    # -----------------------------------------------------
    # STATISTICS
    # -----------------------------------------------------

    def statistics(self):

        result = {}

        for instruction in self.instructions:

            name = instruction.opcode.value

            result[name] = result.get(name, 0) + 1

        return result

    # -----------------------------------------------------
    # EXPORT TAC
    # -----------------------------------------------------

    def export_tac(self, filename):

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(
                "CPU123 THREE ADDRESS CODE\n"
            )

            file.write("=" * 50 + "\n")

            file.write(self.to_string())

            file.write("\n")

    # -----------------------------------------------------
    # ITERATION
    # -----------------------------------------------------

    def __iter__(self):

        return iter(self.instructions)

    def __len__(self):

        return len(self.instructions)
