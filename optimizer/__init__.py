
"""
CPU123 Python Compiler
Optimizer Package
"""

from .optimizer import (
    Optimizer,
    CompilerOptimizer,
    OptimizationError
)

from .constant_folding import (
    ConstantFolder,
    ConstantPropagator
)

from .dead_code_elimination import (
    DeadCodeEliminator
)

from .strength_reduction import (
    StrengthReducer
)


__all__ = [

    "Optimizer",
    "CompilerOptimizer",
    "OptimizationError",

    "ConstantFolder",
    "ConstantPropagator",

    "DeadCodeEliminator",

    "StrengthReducer"
]
