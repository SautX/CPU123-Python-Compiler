
"""
===============================================================
CPU123 PYTHON COMPILER
MAIN OPTIMIZER ENGINE
===============================================================

File:
    optimizer/optimizer.py

Responsibilities:
    1. Manage optimization passes
    2. Execute constant propagation
    3. Execute constant folding
    4. Execute strength reduction
    5. Execute dead code elimination
    6. Iterate until stable
    7. Validate optimized IR
    8. Generate optimization reports

===============================================================
"""

from intermediate.ir import IRProgram

from .constant_folding import (
    ConstantFolder,
    ConstantPropagator
)

from .dead_code_elimination import DeadCodeEliminator

from .strength_reduction import StrengthReducer


# =============================================================
# EXCEPTION
# =============================================================

class OptimizationError(Exception):
    """Raised when IR optimization fails."""


# =============================================================
# OPTIMIZER
# =============================================================

class Optimizer:
    """
    CPU123 Intermediate Representation Optimizer.
    """

    def __init__(
        self,
        enable_constant_folding=True,
        enable_constant_propagation=True,
        enable_copy_propagation=True,
        enable_strength_reduction=True,
        enable_dead_code_elimination=True,
        max_iterations=10,
        integer_width=32
    ):

        if max_iterations < 1:

            raise ValueError(
                "max_iterations must be at least 1."
            )

        self.enable_constant_folding = enable_constant_folding

        self.enable_constant_propagation = enable_constant_propagation

        self.enable_copy_propagation = enable_copy_propagation

        self.enable_strength_reduction = enable_strength_reduction

        self.enable_dead_code_elimination = enable_dead_code_elimination

        self.max_iterations = max_iterations

        self.integer_width = integer_width

        self.program = None

        self.iterations = 0

        self.statistics = {}

        self._reset_statistics()

    # =========================================================
    # RESET STATISTICS
    # =========================================================

    def _reset_statistics(self):

        self.statistics = {

            "constant_folding": 0,

            "constant_propagation": 0,

            "copy_propagation": 0,

            "strength_reduction": 0,

            "dead_temporaries_removed": 0,

            "unreachable_instructions_removed": 0,

            "nops_removed": 0,

            "total_instructions_removed": 0,

            "original_instruction_count": 0,

            "optimized_instruction_count": 0,

            "iterations": 0
        }

    # =========================================================
    # PROGRAM SIGNATURE
    # =========================================================

    @staticmethod
    def _program_signature(instructions):
        """
        Create a deterministic signature for convergence
        detection.
        """

        signature = []

        for instruction in instructions:

            signature.append((

                instruction.opcode.value,

                repr(instruction.dest),

                tuple(
                    repr(argument)
                    for argument in instruction.args
                ),

                instruction.target,

                instruction.result_type.value,

                instruction.line,

                repr(instruction.metadata)

            ))

        return tuple(signature)

    # =========================================================
    # CONSTANT AND COPY PROPAGATION
    # =========================================================

    def _run_propagation(self, instructions):
        """Execute local propagation."""

        if not (
            self.enable_constant_propagation
            or self.enable_copy_propagation
        ):

            return instructions

        propagator = ConstantPropagator()

        optimized = propagator.optimize(
            instructions
        )

        result = propagator.get_statistics()

        if self.enable_constant_propagation:

            self.statistics[
                "constant_propagation"
            ] += result["constant_propagations"]

        if self.enable_copy_propagation:

            self.statistics[
                "copy_propagation"
            ] += result["copy_propagations"]

        return optimized

    # =========================================================
    # CONSTANT FOLDING
    # =========================================================

    def _run_constant_folding(self, instructions):

        if not self.enable_constant_folding:

            return instructions

        folder = ConstantFolder()

        optimized = folder.optimize(
            instructions
        )

        result = folder.get_statistics()

        self.statistics[
            "constant_folding"
        ] += result["folded_instructions"]

        return optimized

    # =========================================================
    # STRENGTH REDUCTION
    # =========================================================

    def _run_strength_reduction(self, instructions):

        if not self.enable_strength_reduction:

            return instructions

        reducer = StrengthReducer(
            integer_width=self.integer_width
        )

        optimized = reducer.optimize(
            instructions
        )

        result = reducer.get_statistics()

        self.statistics[
            "strength_reduction"
        ] += result["strength_reductions"]

        return optimized

    # =========================================================
    # DEAD CODE ELIMINATION
    # =========================================================

    def _run_dead_code_elimination(self, instructions):

        if not self.enable_dead_code_elimination:

            return instructions

        eliminator = DeadCodeEliminator()

        optimized = eliminator.optimize(
            instructions
        )

        result = eliminator.get_statistics()

        self.statistics[
            "dead_temporaries_removed"
        ] += result["dead_temporaries_removed"]

        self.statistics[
            "unreachable_instructions_removed"
        ] += result["unreachable_instructions_removed"]

        self.statistics[
            "nops_removed"
        ] += result["nops_removed"]

        return optimized

    # =========================================================
    # COMPLETE OPTIMIZATION PIPELINE
    # =========================================================

    def optimize(self, program=None):
        """
        Execute the entire optimization pipeline.

        Args:
            program: IRProgram object.

        Returns:
            Optimized IRProgram.
        """

        if program is not None:

            self.program = program

        if self.program is None:

            raise OptimizationError(
                "No IRProgram was provided."
            )

        if not isinstance(self.program, IRProgram):

            raise OptimizationError(
                "Expected an intermediate.IRProgram."
            )

        self._reset_statistics()

        instructions = list(
            self.program.instructions
        )

        # -----------------------------------------------------
        # INITIAL VALIDATION
        # -----------------------------------------------------

        try:

            self.program.validate()

        except ValueError as error:

            raise OptimizationError(
                f"Input IR validation failed: {error}"
            ) from error

        original_count = len(instructions)

        self.statistics[
            "original_instruction_count"
        ] = original_count

        # -----------------------------------------------------
        # ITERATIVE OPTIMIZATION
        # -----------------------------------------------------

        for iteration in range(self.max_iterations):

            self.iterations = iteration + 1

            previous_signature = (
                self._program_signature(instructions)
            )

            # Pass 1: Constant and copy propagation.
            instructions = self._run_propagation(
                instructions
            )

            # Pass 2: Constant folding.
            instructions = self._run_constant_folding(
                instructions
            )

            # Pass 3: Strength reduction.
            instructions = self._run_strength_reduction(
                instructions
            )

            # Pass 4: Re-fold generated constant expressions.
            instructions = self._run_constant_folding(
                instructions
            )

            # Pass 5: Dead code elimination.
            instructions = self._run_dead_code_elimination(
                instructions
            )

            current_signature = (
                self._program_signature(instructions)
            )

            # Stop when no more transformations occur.
            if current_signature == previous_signature:

                break

        # -----------------------------------------------------
        # UPDATE PROGRAM
        # -----------------------------------------------------

        self.program.instructions = instructions

        # -----------------------------------------------------
        # FINAL VALIDATION
        # -----------------------------------------------------

        try:

            self.program.validate()

        except ValueError as error:

            raise OptimizationError(
                f"Optimized IR validation failed: {error}"
            ) from error

        # -----------------------------------------------------
        # FINAL STATISTICS
        # -----------------------------------------------------

        optimized_count = len(instructions)

        self.statistics[
            "optimized_instruction_count"
        ] = optimized_count

        self.statistics[
            "total_instructions_removed"
        ] = max(
            0,
            original_count - optimized_count
        )

        self.statistics[
            "iterations"
        ] = self.iterations

        return self.program

    # =========================================================
    # OPTIMIZATION REPORT
    # =========================================================

    def get_statistics(self):

        return self.statistics.copy()

    def display_statistics(self):

        print("\n")
        print("=" * 65)

        print("CPU123 OPTIMIZATION REPORT")

        print("=" * 65)

        print(
            f"{'Original instructions':<38}: "
            f"{self.statistics['original_instruction_count']}"
        )

        print(
            f"{'Optimized instructions':<38}: "
            f"{self.statistics['optimized_instruction_count']}"
        )

        print(
            f"{'Instructions removed':<38}: "
            f"{self.statistics['total_instructions_removed']}"
        )

        print("-" * 65)

        print("OPTIMIZATION PASSES")

        print("-" * 65)

        for key in (

            "constant_folding",

            "constant_propagation",

            "copy_propagation",

            "strength_reduction",

            "dead_temporaries_removed",

            "unreachable_instructions_removed",

            "nops_removed"

        ):

            print(
                f"{key:<38}: "
                f"{self.statistics[key]}"
            )

        print("-" * 65)

        print(
            f"{'Optimization iterations':<38}: "
            f"{self.statistics['iterations']}"
        )

        print("=" * 65)

    # =========================================================
    # DISPLAY OPTIMIZED PROGRAM
    # =========================================================

    def display(self):

        if self.program is None:

            raise OptimizationError(
                "No optimized program available."
            )

        self.program.display()


# =============================================================
# COMPATIBILITY ALIAS
# =============================================================

CompilerOptimizer = Optimizer


# =============================================================
# STANDALONE TEST
# =============================================================

if __name__ == "__main__":

    from intermediate.ir_generator import IRGenerator

    source = """
a = 10
b = 20

c = a + b

d = c * 8

unused = d * 2

result = d + 0

print(result)
"""

    print("\nCPU123 COMPILER OPTIMIZER")

    print("=" * 65)

    # Generate initial IR.
    generator = IRGenerator()

    program = generator.generate(source)

    print("\nBEFORE OPTIMIZATION")

    program.display()

    # Run optimizer.
    optimizer = Optimizer(
        enable_constant_folding=True,
        enable_constant_propagation=True,
        enable_copy_propagation=True,
        enable_strength_reduction=True,
        enable_dead_code_elimination=True,
        max_iterations=10,
        integer_width=32
    )

    optimized_program = optimizer.optimize(
        program
    )

    print("\nAFTER OPTIMIZATION")

    optimized_program.display()

    # Generate report.
    optimizer.display_statistics()

    print("\n[PASS] CPU123 optimization completed.")
