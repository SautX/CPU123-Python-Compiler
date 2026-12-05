
"""
CPU123 Compiler
Intermediate Representation Package
"""

from .ir_instructions import (
    IRType,
    OperandKind,
    Operand,
    IROpcode,
    IRInstruction
)

from .ir import IRProgram

from .ir_generator import (
    IRGenerator,
    IRGenerationError
)

from .ir_optimizer import IROptimizer

from .basic_blocks import (
    BasicBlock,
    BasicBlockBuilder
)

from .control_flow_graph import ControlFlowGraph


__all__ = [

    "IRType",
    "OperandKind",
    "Operand",
    "IROpcode",
    "IRInstruction",

    "IRProgram",

    "IRGenerator",
    "IRGenerationError",

    "IROptimizer",

    "BasicBlock",
    "BasicBlockBuilder",

    "ControlFlowGraph"
]
