
"""
===============================================================
CPU123 PYTHON COMPILER
DEAD CODE ELIMINATION
===============================================================

File:
    optimizer/dead_code_elimination.py

Features:
    1. Remove unused temporary calculations
    2. Repeated dead-code elimination
    3. Remove instructions after unconditional jumps
    4. Remove instructions after returns
    5. Preserve side effects
    6. Preserve variable assignments
    7. Preserve branch labels

Safety:
    Named variable assignments are preserved by default.
    Only unused compiler-generated temporaries are removed.

===============================================================
"""

from intermediate.ir_instructions import (
    OperandKind,
    IROpcode
)


class DeadCodeEliminator:
    """Dead Code Elimination engine."""

    def __init__(self):

        self.dead_temporaries_removed = 0

        self.unreachable_instructions_removed = 0

        self.nop_removed = 0

    # =========================================================
    # REACHABLE STRAIGHT-LINE INSTRUCTIONS
    # =========================================================

    def remove_unreachable_instructions(self, instructions):
        """
        Remove instructions after an unconditional jump or
        return until the next label.

        Conditional branches are not treated as terminators
        because their fall-through paths remain executable.
        """

        optimized = []

        unreachable = False

        for instruction in instructions:

            opcode = instruction.opcode

            # Every label starts a new possible entry point.
            if opcode == IROpcode.LABEL:

                unreachable = False

                optimized.append(instruction)

                continue

            if unreachable:

                self.unreachable_instructions_removed += 1

                continue

            optimized.append(instruction)

            # Only unconditional control transfers stop
            # sequential execution.
            if opcode in {
                IROpcode.JUMP,
                IROpcode.RETURN
            }:

                unreachable = True

        return optimized

    # =========================================================
    # COLLECT TEMPORARY USES
    # =========================================================

    @staticmethod
    def collect_uses(instructions):
        """Collect all referenced temporary operands."""

        used = set()

        for instruction in instructions:

            for argument in instruction.args:

                if argument.kind == OperandKind.TEMPORARY:

                    used.add(argument)

        return used

    # =========================================================
    # IDENTIFY DEAD INSTRUCTIONS
    # =========================================================

    def remove_dead_temporaries(self, instructions):
        """
        Remove definitions whose temporary result is unused.

        Side-effecting instructions are always preserved.
        """

        used = self.collect_uses(instructions)

        optimized = []

        for instruction in instructions:

            destination = instruction.dest

            removable = (

                destination is not None

                and destination.kind == OperandKind.TEMPORARY

                and destination not in used

                and not instruction.has_side_effect()

                and instruction.opcode not in {
                    IROpcode.LABEL,
                    IROpcode.NOP
                }
            )

            if removable:

                self.dead_temporaries_removed += 1

                continue

            optimized.append(instruction)

        return optimized

    # =========================================================
    # REMOVE NO-OP INSTRUCTIONS
    # =========================================================

    def remove_nops(self, instructions):

        optimized = []

        for instruction in instructions:

            if instruction.opcode == IROpcode.NOP:

                self.nop_removed += 1

                continue

            optimized.append(instruction)

        return optimized

    # =========================================================
    # COMPLETE DCE
    # =========================================================

    def optimize(self, instructions):
        """
        Run dead-code elimination until no more changes occur.
        """

        self.dead_temporaries_removed = 0

        self.unreachable_instructions_removed = 0

        self.nop_removed = 0

        instructions = list(instructions)

        while True:

            original_count = len(instructions)

            # Pass 1: Remove unreachable sequential code.
            instructions = self.remove_unreachable_instructions(
                instructions
            )

            # Pass 2: Remove unused temporaries.
            instructions = self.remove_dead_temporaries(
                instructions
            )

            # Pass 3: Remove NOPs.
            instructions = self.remove_nops(
                instructions
            )

            if len(instructions) == original_count:
                break

        return instructions

    # =========================================================
    # STATISTICS
    # =========================================================

    def get_statistics(self):

        return {

            "dead_temporaries_removed":
                self.dead_temporaries_removed,

            "unreachable_instructions_removed":
                self.unreachable_instructions_removed,

            "nops_removed":
                self.nop_removed,

            "total_removed":
                (
                    self.dead_temporaries_removed
                    + self.unreachable_instructions_removed
                    + self.nop_removed
                )
        }


# =============================================================
# STANDALONE TEST
# =============================================================

if __name__ == "__main__":

    from intermediate.ir_generator import IRGenerator

    source = """
a = 10
b = 20

unused = a + b

result = a * b

print(result)
"""

    program = IRGenerator().generate(source)

    print("\nBEFORE DEAD CODE ELIMINATION")

    program.display()

    eliminator = DeadCodeEliminator()

    program.instructions = eliminator.optimize(
        program.instructions
    )

    print("\nAFTER DEAD CODE ELIMINATION")

    program.display()

    print("\nOPTIMIZATION STATISTICS")

    print(eliminator.get_statistics())
