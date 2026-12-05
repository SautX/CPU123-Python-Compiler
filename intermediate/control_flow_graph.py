
"""
CPU123 Compiler
Control Flow Graph (CFG)
"""

from collections import deque

from .basic_blocks import BasicBlockBuilder

from .ir_instruction import IROpcode


class ControlFlowGraph:

    def __init__(self, instructions):

        self.instructions = list(instructions)

        self.builder = BasicBlockBuilder(
            self.instructions
        )

        self.blocks = []

        self.entry_block = None

        self.exit_blocks = []

    # =====================================================
    # BUILD CFG
    # =====================================================

    def build(self):

        self.blocks = self.builder.build()

        if not self.blocks:
            return self

        self.entry_block = self.blocks[0].block_id

        self.exit_blocks.clear()

        # Clear previous connections.
        for block in self.blocks:

            block.predecessors.clear()
            block.successors.clear()

        for index, block in enumerate(self.blocks):

            last = block.last_instruction

            if last is None:
                continue

            # ---------------------------------------------
            # UNCONDITIONAL JUMP
            # ---------------------------------------------

            if last.opcode == IROpcode.JUMP:

                self._connect_label(
                    block,
                    last.target
                )

            # ---------------------------------------------
            # CONDITIONAL BRANCH
            # ---------------------------------------------

            elif last.opcode in {
                IROpcode.BRANCH_TRUE,
                IROpcode.BRANCH_FALSE
            }:

                self._connect_label(
                    block,
                    last.target
                )

                # Fall-through successor.
                if index + 1 < len(self.blocks):

                    self._connect(
                        block,
                        self.blocks[index + 1]
                    )

            # ---------------------------------------------
            # RETURN
            # ---------------------------------------------

            elif last.opcode == IROpcode.RETURN:

                self.exit_blocks.append(
                    block.block_id
                )

            # ---------------------------------------------
            # NORMAL FALL-THROUGH
            # ---------------------------------------------

            else:

                if index + 1 < len(self.blocks):

                    self._connect(
                        block,
                        self.blocks[index + 1]
                    )

                else:

                    self.exit_blocks.append(
                        block.block_id
                    )

        return self

    # =====================================================
    # CONNECT BLOCKS
    # =====================================================

    def _connect(self, source, destination):

        source.add_successor(
            destination.block_id
        )

        destination.add_predecessor(
            source.block_id
        )

    def _connect_label(self, source, label):

        target_id = self.builder.label_to_block.get(
            label
        )

        if target_id is None:

            raise ValueError(
                f"CFG references undefined label: {label}"
            )

        target_block = self.get_block(target_id)

        if target_block is not None:

            self._connect(
                source,
                target_block
            )

    # =====================================================
    # BLOCK LOOKUP
    # =====================================================

    def get_block(self, block_id):

        for block in self.blocks:

            if block.block_id == block_id:
                return block

        return None

    # =====================================================
    # REACHABILITY
    # =====================================================

    def reachable_blocks(self):

        if self.entry_block is None:
            return set()

        visited = set()

        queue = deque(
            [self.entry_block]
        )

        while queue:

            current = queue.popleft()

            if current in visited:
                continue

            visited.add(current)

            block = self.get_block(current)

            if block is None:
                continue

            for successor in block.successors:

                if successor not in visited:
                    queue.append(successor)

        return visited

    # =====================================================
    # UNREACHABLE BLOCKS
    # =====================================================

    def unreachable_blocks(self):

        reachable = self.reachable_blocks()

        return {
            block.block_id
            for block in self.blocks
            if block.block_id not in reachable
        }

    # =====================================================
    # REMOVE UNREACHABLE BLOCKS
    # =====================================================

    def remove_unreachable_blocks(self):

        unreachable = self.unreachable_blocks()

        self.blocks = [
            block
            for block in self.blocks
            if block.block_id not in unreachable
        ]

        self.builder.blocks = self.blocks

        for block in self.blocks:

            block.successors.difference_update(
                unreachable
            )

            block.predecessors.difference_update(
                unreachable
            )

        return len(unreachable)

    # =====================================================
    # GRAPH STATISTICS
    # =====================================================

    def statistics(self):

        edge_count = sum(
            len(block.successors)
            for block in self.blocks
        )

        return {

            "blocks": len(self.blocks),

            "edges": edge_count,

            "entry_block": self.entry_block,

            "exit_blocks": self.exit_blocks,

            "reachable_blocks": len(
                self.reachable_blocks()
            ),

            "unreachable_blocks": len(
                self.unreachable_blocks()
            )
        }

    # =====================================================
    # DISPLAY
    # =====================================================

    def display(self):

        print("\n========== CONTROL FLOW GRAPH ==========")

        for block in self.blocks:

            print(f"\nB{block.block_id}")

            for instruction in block.instructions:

                print("   ", instruction)

            print(
                "   Successors:",
                sorted(block.successors)
            )

            print(
                "   Predecessors:",
                sorted(block.predecessors)
            )

        print("\nCFG Statistics:")

        for key, value in self.statistics().items():

            print(f"{key}: {value}")

        print("========================================")

    # =====================================================
    # EXPORT GRAPHVIZ DOT
    # =====================================================

    def to_dot(self):

        lines = [
            "digraph CPU123_CFG {",
            '    node [shape=box, fontname="Courier"];'
        ]

        for block in self.blocks:

            content = [
                str(instruction)
                for instruction in block.instructions
                if instruction.opcode != IROpcode.LABEL
            ]

            text = "\\l".join(content) + "\\l"

            lines.append(
                f'    B{block.block_id} '
                f'[label="B{block.block_id}:\\l{text}"];'
            )

            for successor in sorted(block.successors):

                lines.append(
                    f"    B{block.block_id} -> B{successor};"
                )

        lines.append("}")

        return "\n".join(lines)

    # =====================================================
    # EXPORT DOT FILE
    # =====================================================

    def export_dot(self, filename):

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(self.to_dot())

