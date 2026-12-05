
"""
CPU123 Compiler
Intermediate Representation Optimizer

Optimization passes:
    Constant Folding
    Constant Propagation
    Copy Propagation
    Dead Code Elimination
"""

from .ir_instructions import (
    Operand,
    OperandKind,
    IRInstruction,
    IROpcode,
    IRType
)


class IROptimizer:

    BINARY_OPERATIONS = {

        IROpcode.ADD: lambda a, b: a + b,
        IROpcode.SUB: lambda a, b: a - b,
        IROpcode.MUL: lambda a, b: a * b,
        IROpcode.DIV: lambda a, b: a / b,
        IROpcode.FLOOR_DIV: lambda a, b: a // b,
        IROpcode.MOD: lambda a, b: a % b,
        IROpcode.POW: lambda a, b: a ** b,

        IROpcode.CMP_EQ: lambda a, b: a == b,
        IROpcode.CMP_NE: lambda a, b: a != b,
        IROpcode.CMP_LT: lambda a, b: a < b,
        IROpcode.CMP_LE: lambda a, b: a <= b,
        IROpcode.CMP_GT: lambda a, b: a > b,
        IROpcode.CMP_GE: lambda a, b: a >= b,

        IROpcode.AND: lambda a, b: bool(a and b),
        IROpcode.OR: lambda a, b: bool(a or b),

        IROpcode.BIT_AND: lambda a, b: a & b,
        IROpcode.BIT_OR: lambda a, b: a | b,
        IROpcode.BIT_XOR: lambda a, b: a ^ b,

        IROpcode.SHL: lambda a, b: a << b,
        IROpcode.SHR: lambda a, b: a >> b
    }

    UNARY_OPERATIONS = {

        IROpcode.NEG: lambda a: -a,
        IROpcode.POS: lambda a: +a,
        IROpcode.NOT: lambda a: not a,
        IROpcode.BIT_NOT: lambda a: ~a
    }

    # =====================================================
    # INITIALIZATION
    # =====================================================

    def __init__(self, program=None):

        self.program = program

        self.statistics = {
            "constant_folding": 0,
            "constant_propagation": 0,
            "copy_propagation": 0,
            "dead_code_elimination": 0
        }

    # =====================================================
    # CONSTANT FOLDING
    # =====================================================

    def constant_folding(self, instructions):

        optimized = []

        for instruction in instructions:

            opcode = instruction.opcode

            try:

                # Binary operations.
                if (
                    opcode in self.BINARY_OPERATIONS
                    and len(instruction.args) == 2
                    and all(
                        arg.is_constant()
                        for arg in instruction.args
                    )
                ):

                    a = instruction.args[0].value
                    b = instruction.args[1].value

                    result = self.BINARY_OPERATIONS[
                        opcode
                    ](a, b)

                    if isinstance(result, float):
                        if not (-float("inf") < result < float("inf")):
                            raise ValueError("Non-finite result")

                    folded = IRInstruction(
                        opcode=IROpcode.MOV,
                        dest=instruction.dest,
                        args=(Operand.constant(result),),
                        result_type=instruction.result_type,
                        line=instruction.line
                    )

                    optimized.append(folded)

                    self.statistics[
                        "constant_folding"
                    ] += 1

                    continue

                # Unary operations.
                if (
                    opcode in self.UNARY_OPERATIONS
                    and len(instruction.args) == 1
                    and instruction.args[0].is_constant()
                ):

                    value = instruction.args[0].value

                    result = self.UNARY_OPERATIONS[
                        opcode
                    ](value)

                    optimized.append(
                        IRInstruction(
                            opcode=IROpcode.MOV,
                            dest=instruction.dest,
                            args=(Operand.constant(result),),
                            result_type=instruction.result_type,
                            line=instruction.line
                        )
                    )

                    self.statistics[
                        "constant_folding"
                    ] += 1

                    continue

            except (ArithmeticError, TypeError, ValueError, OverflowError):
                # Preserve operations that cannot safely fold.
                pass

            optimized.append(instruction)

        return optimized

    # =====================================================
    # CONSTANT PROPAGATION
    # =====================================================

    def constant_propagation(self, instructions):

        constants = {}

        optimized = []

        for instruction in instructions:

            args = tuple(
                constants.get(arg, arg)
                for arg in instruction.args
            )

            instruction = IRInstruction(
                opcode=instruction.opcode,
                dest=instruction.dest,
                args=args,
                target=instruction.target,
                result_type=instruction.result_type,
                line=instruction.line,
                metadata=instruction.metadata.copy()
            )

            if instruction.dest is not None:

                constants.pop(
                    instruction.dest,
                    None
                )

                if (
                    instruction.opcode == IROpcode.MOV
                    and len(args) == 1
                    and args[0].is_constant()
                ):

                    constants[instruction.dest] = args[0]

                    self.statistics[
                        "constant_propagation"
                    ] += 1

            optimized.append(instruction)

            # Calls and stores may change memory-related values.
            if instruction.opcode in {
                IROpcode.CALL,
                IROpcode.STORE
            }:

                constants.clear()

            # Branch boundaries require conservative handling.
            if instruction.is_terminator():
                constants.clear()

        return optimized

    # =====================================================
    # COPY PROPAGATION
    # =====================================================

    def copy_propagation(self, instructions):

        copies = {}

        optimized = []

        for instruction in instructions:

            args = []

            for argument in instruction.args:

                replacement = copies.get(
                    argument,
                    argument
                )

                args.append(replacement)

                if replacement != argument:

                    self.statistics[
                        "copy_propagation"
                    ] += 1

            instruction = IRInstruction(
                opcode=instruction.opcode,
                dest=instruction.dest,
                args=tuple(args),
                target=instruction.target,
                result_type=instruction.result_type,
                line=instruction.line,
                metadata=instruction.metadata.copy()
            )

            destination = instruction.dest

            if destination is not None:

                # Remove stale aliases.
                copies.pop(destination, None)

                copies = {
                    key: value
                    for key, value in copies.items()
                    if value != destination
                }

                if (
                    instruction.opcode == IROpcode.MOV
                    and len(args) == 1
                    and not args[0].is_constant()
                ):

                    copies[destination] = args[0]

            optimized.append(instruction)

            if instruction.opcode in {
                IROpcode.CALL,
                IROpcode.STORE
            }:

                copies.clear()

            if instruction.is_terminator():
                copies.clear()

        return optimized

    # =====================================================
    # DEAD CODE ELIMINATION
    # =====================================================

    def dead_code_elimination(self, instructions):

        instructions = list(instructions)

        total_removed = 0

        # Repeat because removing one definition may make
        # another definition dead.
        while True:

            used = set()

            for instruction in instructions:

                for argument in instruction.args:

                    if (
                        argument.kind
                        in {
                            OperandKind.TEMPORARY,
                            OperandKind.VARIABLE
                        }
                    ):

                        used.add(argument)

            optimized = []

            removed = 0

            for instruction in instructions:

                destination = instruction.dest

                removable = (

                    destination is not None

                    and destination not in used

                    and not instruction.has_side_effect()

                    and instruction.opcode not in {
                        IROpcode.LABEL,
                        IROpcode.NOP
                    }
                )

                if removable:

                    removed += 1
                    continue

                optimized.append(instruction)

            instructions = optimized

            total_removed += removed

            if removed == 0:
                break

        self.statistics[
            "dead_code_elimination"
        ] += total_removed

        return instructions

    # =====================================================
    # FULL OPTIMIZATION PIPELINE
    # =====================================================

    def optimize(self, program=None):

        if program is not None:
            self.program = program

        if self.program is None:
            raise ValueError(
                "No IRProgram provided."
            )

        instructions = list(
            self.program.instructions
        )

        self.statistics = {
            "constant_folding": 0,
            "constant_propagation": 0,
            "copy_propagation": 0,
            "dead_code_elimination": 0
        }

        # Pass 1
        instructions = self.constant_folding(
            instructions
        )

        # Pass 2
        instructions = self.constant_propagation(
            instructions
        )

        # Pass 3
        instructions = self.copy_propagation(
            instructions
        )

        # Pass 4
        instructions = self.dead_code_elimination(
            instructions
        )

        self.program.instructions = instructions

        # Verify that all remaining branches are valid.
        self.program.validate()

        return self.program

    # =====================================================
    # OPTIMIZATION REPORT
    # =====================================================

    def display_statistics(self):

        print("\n========== IR OPTIMIZATION REPORT ==========")

        for name, count in self.statistics.items():

            print(f"{name}: {count}")

        print(
            "\nTotal optimizations:",
            sum(self.statistics.values())
        )

        print("============================================")
