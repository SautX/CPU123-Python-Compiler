
"""
CPU123 Compiler
Basic Block Construction
"""

from dataclasses import dataclass, field

from .ir_instruction import (
    IROpcode,
    IRInstruction
)


@dataclass
class BasicBlock:

    block_id: int

    instructions: list = field(default_factory=list)

    predecessors: set = field(default_factory=set)

    successors: set = field(default_factory=set)

    def add_instruction(self, instruction):

        self.instructions.append(instruction)

    @property
    def first_instruction(self):

        if not self.instructions:
            return None

        return self.instructions[0]

    @property
    def last_instruction(self):

        if not self.instructions:
            return None

        return self.instructions[-1]

    @property
    def is_empty(self):

        return len(self.instructions) == 0

    def has_terminator(self):

        if self.is_empty:
            return False

        return self.last_instruction.is_terminator()

    def add_successor(self, block_id):

        self.successors.add(block_id)

    def add_predecessor(self, block_id):

        self.predecessors.add(block_id)

    def display(self):

        print(f"\nB{self.block_id}:")

        for instruction in self.instructions:
            print("   ", instruction)

        print("   Successors:", sorted(self.successors))
        print("   Predecessors:", sorted(self.predecessors))


class BasicBlockBuilder:

    def __init__(self, instructions):

        self.instructions = list(instructions)

        self.blocks = []

        self.label_to_block = {}

    # -----------------------------------------------------
    # FIND LABELS
    # -----------------------------------------------------

    def find_labels(self):

        labels = {}

        for index, instruction in enumerate(
            self.instructions
        ):

            if instruction.opcode == IROpcode.LABEL:

                labels[instruction.target] = index

        return labels

    # -----------------------------------------------------
    # FIND LEADERS
    # -----------------------------------------------------

    def find_leaders(self):

        if not self.instructions:
            return []

        leaders = {0}

        labels = self.find_labels()

        for index, instruction in enumerate(
            self.instructions
        ):

            # Every label starts a basic block.
            if instruction.opcode == IROpcode.LABEL:
                leaders.add(index)

            # Branch target starts a block.
            if instruction.is_branch():

                if instruction.target in labels:
                    leaders.add(
                        labels[instruction.target]
                    )

            # Instruction after a terminator starts a block.
            if (
                instruction.is_terminator()
                and index + 1 < len(self.instructions)
            ):

                leaders.add(index + 1)

        return sorted(leaders)

    # -----------------------------------------------------
    # BUILD BLOCKS
    # -----------------------------------------------------

    def build(self):

        self.blocks.clear()
        self.label_to_block.clear()

        leaders = self.find_leaders()

        if not leaders:
            return []

        for block_index, start in enumerate(leaders):

            if block_index + 1 < len(leaders):
                end = leaders[block_index + 1]

            else:
                end = len(self.instructions)

            block = BasicBlock(
                block_id=block_index
            )

            block.instructions = self.instructions[
                start:end
            ]

            self.blocks.append(block)

            for instruction in block.instructions:

                if instruction.opcode == IROpcode.LABEL:

                    self.label_to_block[
                        instruction.target
                    ] = block.block_id

        return self.blocks

    # -----------------------------------------------------
    # LOOKUP
    # -----------------------------------------------------

    def get_block(self, block_id):

        for block in self.blocks:

            if block.block_id == block_id:
                return block

        return None

    # -----------------------------------------------------
    # DISPLAY
    # -----------------------------------------------------

    def display(self):

        print("\n========== BASIC BLOCKS ==========")

        for block in self.blocks:
            block.display()

        print("\nTotal basic blocks:", len(self.blocks))

        print("==================================")

