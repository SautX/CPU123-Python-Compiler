
"""
================================================================
CPU123 PYTHON COMPILER
CONSTANT FOLDING AND PROPAGATION ENGINE
================================================================

File:
    optimizer/constant_folding.py

Features:
    1. Constant Folding
    2. Constant Propagation
    3. Copy Propagation
    4. Integer Arithmetic
    5. Floating-Point Arithmetic
    6. Comparison Operations
    7. Logical Operations
    8. Bitwise Operations
    9. Unary Operations
    10. Type Conversions
    11. Safe Constant Evaluation
    12. Integer Overflow Protection
    13. Optimization Statistics

================================================================
"""

import math

from intermediate.ir_instructions import (
    Operand,
    OperandKind,
    IRInstruction,
    IROpcode,
    IRType
)


# ==============================================================
# CONSTANT FOLDING ENGINE
# ==============================================================

class ConstantFolder:
    """
    Evaluates expressions whose operands are compile-time
    constants and replaces them with MOV instructions.
    """

    BINARY_OPERATIONS = {

        # Arithmetic
        IROpcode.ADD: lambda a, b: a + b,
        IROpcode.SUB: lambda a, b: a - b,
        IROpcode.MUL: lambda a, b: a * b,
        IROpcode.DIV: lambda a, b: a / b,
        IROpcode.FLOOR_DIV: lambda a, b: a // b,
        IROpcode.MOD: lambda a, b: a % b,
        IROpcode.POW: lambda a, b: a ** b,

        # Comparisons
        IROpcode.CMP_EQ: lambda a, b: a == b,
        IROpcode.CMP_NE: lambda a, b: a != b,
        IROpcode.CMP_LT: lambda a, b: a < b,
        IROpcode.CMP_LE: lambda a, b: a <= b,
        IROpcode.CMP_GT: lambda a, b: a > b,
        IROpcode.CMP_GE: lambda a, b: a >= b,

        # Logical
        IROpcode.AND: lambda a, b: bool(a) and bool(b),
        IROpcode.OR: lambda a, b: bool(a) or bool(b),

        # Bitwise
        IROpcode.BIT_AND: lambda a, b: a & b,
        IROpcode.BIT_OR: lambda a, b: a | b,
        IROpcode.BIT_XOR: lambda a, b: a ^ b,

        # Shifts
        IROpcode.SHL: lambda a, b: a << b,
        IROpcode.SHR: lambda a, b: a >> b,
    }

    UNARY_OPERATIONS = {

        IROpcode.NEG: lambda a: -a,
        IROpcode.POS: lambda a: +a,
        IROpcode.NOT: lambda a: not a,
        IROpcode.BIT_NOT: lambda a: ~a,
    }

    CONVERSION_OPERATIONS = {

        IROpcode.INT_TO_FLOAT: float,
        IROpcode.FLOAT_TO_INT: int,
        IROpcode.BOOL_TO_INT: lambda a: int(bool(a)),
    }

    def __init__(
        self,
        max_power_exponent=1024,
        max_integer_bits=4096,
        max_shift_count=4096
    ):

        self.max_power_exponent = max_power_exponent
        self.max_integer_bits = max_integer_bits
        self.max_shift_count = max_shift_count

        self.fold_count = 0
        self.failed_folds = 0

    # ==========================================================
    # RESULT VALIDATION
    # ==========================================================

    def _validate_result(self, result):
        """
        Validate folded constants and prevent excessively
        large or non-finite values.
        """

        if isinstance(result, int) and not isinstance(result, bool):

            if result.bit_length() > self.max_integer_bits:

                raise ValueError(
                    "Integer constant exceeds folding limit."
                )

        if isinstance(result, float):

            if not math.isfinite(result):

                raise ValueError(
                    "Non-finite floating-point result."
                )

        return result

    # ==========================================================
    # OPERAND TYPE VALIDATION
    # ==========================================================

    @staticmethod
    def _is_integer(value):

        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def _is_numeric(value):

        return isinstance(value, (int, float)) and not isinstance(
            value, bool
        )

    # ==========================================================
    # BINARY OPERATION EVALUATION
    # ==========================================================

    def _evaluate_binary(self, opcode, left, right):
        """
        Evaluate binary operations safely.
        """

        # Bitwise operations require integers.
        if opcode in (
            IROpcode.BIT_AND,
            IROpcode.BIT_OR,
            IROpcode.BIT_XOR,
            IROpcode.SHL,
            IROpcode.SHR
        ):

            if not self._is_integer(left):

                raise TypeError(
                    "Bitwise operation requires integer operands."
                )

            if not self._is_integer(right):

                raise TypeError(
                    "Bitwise operation requires integer operands."
                )

        # Shift validation.
        if opcode in (IROpcode.SHL, IROpcode.SHR):

            if right < 0 or right > self.max_shift_count:

                raise ValueError(
                    "Invalid shift count."
                )

        # Power validation.
        if opcode == IROpcode.POW:

            if not self._is_numeric(left) or not self._is_numeric(right):

                raise TypeError(
                    "Power operation requires numeric operands."
                )

            if abs(right) > self.max_power_exponent:

                raise ValueError(
                    "Exponent exceeds folding limit."
                )

        # Prevent accidental boolean arithmetic.
        if opcode in (
            IROpcode.ADD,
            IROpcode.SUB,
            IROpcode.MUL,
            IROpcode.DIV,
            IROpcode.FLOOR_DIV,
            IROpcode.MOD
        ):

            if not self._is_numeric(left):

                raise TypeError("Invalid numeric operand.")

            if not self._is_numeric(right):

                raise TypeError("Invalid numeric operand.")

        operation = self.BINARY_OPERATIONS.get(opcode)

        if operation is None:

            raise ValueError(
                f"Unsupported operation: {opcode}"
            )

        result = operation(left, right)

        return self._validate_result(result)

    # ==========================================================
    # UNARY OPERATION EVALUATION
    # ==========================================================

    def _evaluate_unary(self, opcode, value):

        if opcode in (IROpcode.NEG, IROpcode.POS):

            if not self._is_numeric(value):

                raise TypeError(
                    "Unary arithmetic requires numeric input."
                )

        if opcode == IROpcode.BIT_NOT:

            if not self._is_integer(value):

                raise TypeError(
                    "Bitwise NOT requires an integer."
                )

        operation = self.UNARY_OPERATIONS.get(opcode)

        if operation is None:

            raise ValueError(
                f"Unsupported unary operation: {opcode}"
            )

        result = operation(value)

        return self._validate_result(result)

    # ==========================================================
    # TYPE CONVERSION
    # ==============================================================

    def _evaluate_conversion(self, opcode, value):

        operation = self.CONVERSION_OPERATIONS.get(opcode)

        if operation is None:

            raise ValueError(
                f"Unsupported conversion: {opcode}"
            )

        if opcode == IROpcode.INT_TO_FLOAT:

            if not self._is_numeric(value):

                raise TypeError("Invalid float conversion.")

        elif opcode == IROpcode.FLOAT_TO_INT:

            if not self._is_numeric(value):

                raise TypeError("Invalid integer conversion.")

        result = operation(value)

        return self._validate_result(result)

    # ==========================================================
    # INSTRUCTION REBUILDING
    # ==========================================================

    @staticmethod
    def _rebuild_instruction(instruction, **changes):
        """
        Preserve instruction metadata when replacing an
        instruction.
        """

        values = {

            "opcode": instruction.opcode,

            "dest": instruction.dest,

            "args": instruction.args,

            "target": instruction.target,

            "result_type": instruction.result_type,

            "line": instruction.line,

            "metadata": instruction.metadata.copy()
        }

        values.update(changes)

        return IRInstruction(**values)

    # ==========================================================
    # REPLACE WITH CONSTANT MOV
    # ==========================================================

    def _make_constant_move(self, instruction, value):

        return self._rebuild_instruction(

            instruction,

            opcode=IROpcode.MOV,

            args=(Operand.constant(value),)

        )

    # ==========================================================
    # FOLD SINGLE INSTRUCTION
    # ==========================================================

    def fold_instruction(self, instruction):
        """
        Attempt to fold one instruction.

        Returns:
            IRInstruction: folded instruction
            None: if folding is not possible
        """

        if instruction.dest is None:

            return None

        args = instruction.args

        opcode = instruction.opcode

        try:

            # --------------------------------------------------
            # BINARY OPERATIONS
            # --------------------------------------------------

            if (
                opcode in self.BINARY_OPERATIONS
                and len(args) == 2
                and all(arg.is_constant() for arg in args)
            ):

                left = args[0].value

                right = args[1].value

                result = self._evaluate_binary(
                    opcode,
                    left,
                    right
                )

                return self._make_constant_move(
                    instruction,
                    result
                )

            # --------------------------------------------------
            # UNARY OPERATIONS
            # --------------------------------------------------

            if (
                opcode in self.UNARY_OPERATIONS
                and len(args) == 1
                and args[0].is_constant()
            ):

                result = self._evaluate_unary(
                    opcode,
                    args[0].value
                )

                return self._make_constant_move(
                    instruction,
                    result
                )

            # --------------------------------------------------
            # TYPE CONVERSIONS
            # --------------------------------------------------

            if (
                opcode in self.CONVERSION_OPERATIONS
                and len(args) == 1
                and args[0].is_constant()
            ):

                result = self._evaluate_conversion(
                    opcode,
                    args[0].value
                )

                return self._make_constant_move(
                    instruction,
                    result
                )

        except (
            ArithmeticError,
            TypeError,
            ValueError,
            OverflowError,
            MemoryError
        ):

            self.failed_folds += 1

            return None

        return None

    # ==========================================================
    # OPTIMIZE INSTRUCTION LIST
    # ==========================================================

    def optimize(self, instructions):
        """
        Fold all eligible instructions.
        """

        optimized = []

        self.fold_count = 0

        self.failed_folds = 0

        for instruction in instructions:

            replacement = self.fold_instruction(
                instruction
            )

            if replacement is not None:

                optimized.append(replacement)

                self.fold_count += 1

            else:

                optimized.append(instruction)

        return optimized

    # ==========================================================
    # STATISTICS
    # ==========================================================

    def get_statistics(self):

        return {

            "folded_instructions": self.fold_count,

            "failed_folds": self.failed_folds
        }


# ==============================================================
# CONSTANT AND COPY PROPAGATION ENGINE
# ==============================================================

class ConstantPropagator:
    """
    Performs local constant and copy propagation.

    Propagation is restricted to straight-line regions.
    It is cleared at labels and control-flow boundaries
    to avoid unsafe substitutions across branches and loops.
    """

    CONTROL_FLOW_BOUNDARIES = {

        IROpcode.LABEL,
        IROpcode.JUMP,
        IROpcode.BRANCH_FALSE,
        IROpcode.BRANCH_TRUE,
        IROpcode.RETURN
    }

    SIDE_EFFECT_BOUNDARIES = {

        IROpcode.CALL,
        IROpcode.STORE
    }

    def __init__(
        self,
        enable_constants=True,
        enable_copies=True
    ):

        self.enable_constants = enable_constants

        self.enable_copies = enable_copies

        self.constant_count = 0

        self.copy_count = 0

        self.invalidations = 0

    # ==========================================================
    # RESOLVE OPERAND
    # ==========================================================

    @staticmethod
    def _resolve(operand, environment):
        """
        Resolve chained constant and copy substitutions.
        """

        current = operand

        visited = set()

        while current in environment:

            if current in visited:

                break

            visited.add(current)

            current = environment[current]

        return current

    # ==========================================================
    # INVALIDATE DESTINATION
    # ==========================================================

    def _invalidate(self, destination, environment):
        """
        Invalidate a destination and aliases that depend on it.
        """

        if destination in environment:

            environment.pop(destination, None)

            self.invalidations += 1

        stale = [

            key

            for key, value in environment.items()

            if value == destination
        ]

        for key in stale:

            environment.pop(key, None)

            self.invalidations += 1

    # ==========================================================
    # RECORD ASSIGNMENT
    # ==========================================================

    def _record_assignment(
        self,
        instruction,
        arguments,
        environment
    ):

        destination = instruction.dest

        if destination is None:

            return

        if destination.kind not in (
            OperandKind.TEMPORARY,
            OperandKind.VARIABLE
        ):

            return

        self._invalidate(
            destination,
            environment
        )

        if instruction.opcode != IROpcode.MOV:

            return

        if len(arguments) != 1:

            return

        source = arguments[0]

        # Record constant assignment.
        if source.is_constant() and self.enable_constants:

            environment[destination] = source

        # Record copy assignment.
        elif (
            source.kind in (
                OperandKind.TEMPORARY,
                OperandKind.VARIABLE
            )
            and source != destination
            and self.enable_copies
        ):

            environment[destination] = source

    # ==========================================================
    # OPTIMIZE INSTRUCTION LIST
    # ==========================================================

    def optimize(self, instructions):
        """
        Perform local propagation.

        The method never propagates information through
        branch boundaries.
        """

        optimized = []

        environment = {}

        self.constant_count = 0

        self.copy_count = 0

        self.invalidations = 0

        for instruction in instructions:

            opcode = instruction.opcode

            # --------------------------------------------------
            # CONTROL FLOW BOUNDARY
            # --------------------------------------------------

            if opcode in self.CONTROL_FLOW_BOUNDARIES:

                environment.clear()

                optimized.append(instruction)

                continue

            # --------------------------------------------------
            # SUBSTITUTE OPERANDS
            # --------------------------------------------------

            new_args = []

            for argument in instruction.args:

                replacement = self._resolve(
                    argument,
                    environment
                )

                if replacement != argument:

                    if replacement.is_constant():

                        self.constant_count += 1

                    else:

                        self.copy_count += 1

                new_args.append(replacement)

            # --------------------------------------------------
            # CREATE REPLACEMENT INSTRUCTION
            # --------------------------------------------------

            new_instruction = ConstantFolder._rebuild_instruction(

                instruction,

                args=tuple(new_args)

            )

            optimized.append(new_instruction)

            # --------------------------------------------------
            # RECORD NEW ASSIGNMENTS
            # --------------------------------------------------

            self._record_assignment(
                instruction,
                new_args,
                environment
            )

            # --------------------------------------------------
            # SIDE EFFECT BOUNDARY
            # --------------------------------------------------

            if opcode in self.SIDE_EFFECT_BOUNDARIES:

                environment.clear()

        return optimized

    # ==========================================================
    # STATISTICS
    # ==============================================================

    def get_statistics(self):

        return {

            "constant_propagations": self.constant_count,

            "copy_propagations": self.copy_count,

            "invalidations": self.invalidations
        }


# ==============================================================
# STANDALONE TEST
# ==============================================================

if __name__ == "__main__":

    from intermediate.ir_generator import IRGenerator

    source = """
a = 10
b = 20

c = a + b

d = c * 2

e = d - 5

print(e)
"""

    print("\n" + "=" * 65)

    print("CPU123 CONSTANT FOLDING TEST")

    print("=" * 65)

    # Generate IR.
    generator = IRGenerator()

    program = generator.generate(source)

    print("\nBEFORE OPTIMIZATION")

    program.display()

    # Constant propagation.
    propagator = ConstantPropagator()

    program.instructions = propagator.optimize(
        program.instructions
    )

    print("\nAFTER CONSTANT PROPAGATION")

    program.display()

    print("\nPROPAGATION STATISTICS")

    print(propagator.get_statistics())

    # Constant folding.
    folder = ConstantFolder()

    program.instructions = folder.optimize(
        program.instructions
    )

    print("\nAFTER CONSTANT FOLDING")

    program.display()

    print("\nFOLDING STATISTICS")

    print(folder.get_statistics())

    print("\n[PASS] CONSTANT OPTIMIZATION COMPLETED")

    print("=" * 65)
