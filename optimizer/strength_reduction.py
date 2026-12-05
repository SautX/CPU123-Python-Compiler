
"""
===============================================================
CPU123 PYTHON COMPILER
STRENGTH REDUCTION
===============================================================

File:
    optimizer/strength_reduction.py

Features:
    1. Multiplication by powers of two
    2. Multiplication by zero
    3. Multiplication by one
    4. Multiplication by negative one
    5. Multiplication by negative powers of two
    6. Addition by zero
    7. Subtraction by zero
    8. Division by one where semantics permit
    9. Integer floor division by one
    10. Integer exponent simplification

Target:
    CPU123 32-bit integer ALU

Important:
    Multiplication-to-shift transformations assume
    compatible 32-bit integer shift and multiplication
    semantics in the CPU123 execution model.

===============================================================
"""

from intermediate.ir_instructions import (
    Operand,
    OperandKind,
    IRInstruction,
    IROpcode,
    IRType
)


class StrengthReducer:
    """Strength reduction optimization engine."""

    def __init__(self, integer_width=32):

        if integer_width <= 0:

            raise ValueError(
                "Integer width must be positive."
            )

        self.integer_width = integer_width

        self.reductions = 0

        self.temporary_counter = 0

    # =========================================================
    # INTEGER VALIDATION
    # =========================================================

    @staticmethod
    def _is_integer_constant(operand):

        return (
            operand.is_constant()
            and type(operand.value) is int
        )

    @staticmethod
    def _is_integer_operand(operand):

        return operand.data_type in (
            IRType.INT,
            IRType.UNKNOWN
        )

    def _is_integer_operation(self, instruction):

        return (
            instruction.result_type == IRType.INT
            and all(
                self._is_integer_operand(arg)
                for arg in instruction.args
            )
        )

    # =========================================================
    # INSTRUCTION CREATION
    # =========================================================

    @staticmethod
    def _create_instruction(
        original,
        opcode,
        dest,
        args
    ):

        return IRInstruction(
            opcode=opcode,
            dest=dest,
            args=tuple(args),
            target=original.target,
            result_type=original.result_type,
            line=original.line,
            metadata=original.metadata.copy()
        )

    def _create_temporary(self):

        name = f"sr_tmp_{self.temporary_counter}"

        self.temporary_counter += 1

        return Operand.temporary(
            name,
            IRType.INT
        )

    # =========================================================
    # MOV REPLACEMENT
    # =========================================================

    def _make_mov(self, instruction, source):

        return self._create_instruction(
            instruction,
            IROpcode.MOV,
            instruction.dest,
            (source,)
        )

    # =========================================================
    # NEGATIVE MULTIPLICATION
    # =========================================================

    def _negative_power_of_two(
        self,
        instruction,
        source,
        exponent
    ):
        """
        Convert:

            x * -(2^k)

        Into:

            t = SHL x, k
            dest = NEG t
        """

        temporary = self._create_temporary()

        shift_instruction = self._create_instruction(
            instruction,
            IROpcode.SHL,
            temporary,
            (
                source,
                Operand.constant(exponent)
            )
        )

        neg_instruction = self._create_instruction(
            instruction,
            IROpcode.NEG,
            instruction.dest,
            (temporary,)
        )

        return [
            shift_instruction,
            neg_instruction
        ]

    # =========================================================
    # MULTIPLICATION OPTIMIZATION
    # =========================================================

    def _reduce_multiplication(self, instruction):

        if len(instruction.args) != 2:
            return None

        if not self._is_integer_operation(instruction):
            return None

        left, right = instruction.args

        constant = None
        source = None

        if self._is_integer_constant(right):

            constant = right.value

            source = left

        elif self._is_integer_constant(left):

            constant = left.value

            source = right

        else:

            return None

        # -----------------------------------------------------
        # MULTIPLICATION BY ZERO
        # -----------------------------------------------------

        if constant == 0:

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    Operand.constant(0)
                )
            ]

        # -----------------------------------------------------
        # MULTIPLICATION BY ONE
        # -----------------------------------------------------

        if constant == 1:

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    source
                )
            ]

        # -----------------------------------------------------
        # MULTIPLICATION BY NEGATIVE ONE
        # -----------------------------------------------------

        if constant == -1:

            self.reductions += 1

            return [

                self._create_instruction(
                    instruction,
                    IROpcode.NEG,
                    instruction.dest,
                    (source,)
                )
            ]

        # -----------------------------------------------------
        # MULTIPLICATION BY POWER OF TWO
        # -----------------------------------------------------

        absolute_value = abs(constant)

        if (
            absolute_value > 0
            and (
                absolute_value
                & (absolute_value - 1)
            ) == 0
        ):

            exponent = absolute_value.bit_length() - 1

            # CPU123 is a 32-bit architecture.
            if exponent >= self.integer_width:

                return None

            # Positive power of two.
            if constant > 0:

                self.reductions += 1

                return [

                    self._create_instruction(
                        instruction,
                        IROpcode.SHL,
                        instruction.dest,
                        (
                            source,
                            Operand.constant(exponent)
                        )
                    )

                ]

            # Negative power of two.
            self.reductions += 1

            return self._negative_power_of_two(
                instruction,
                source,
                exponent
            )

        return None

    # =========================================================
    # ADDITION OPTIMIZATION
    # =========================================================

    def _reduce_addition(self, instruction):

        if len(instruction.args) != 2:
            return None

        if not self._is_integer_operation(instruction):
            return None

        left, right = instruction.args

        if (
            self._is_integer_constant(right)
            and right.value == 0
        ):

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    left
                )
            ]

        if (
            self._is_integer_constant(left)
            and left.value == 0
        ):

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    right
                )
            ]

        return None

    # =========================================================
    # SUBTRACTION OPTIMIZATION
    # =========================================================

    def _reduce_subtraction(self, instruction):

        if len(instruction.args) != 2:
            return None

        if not self._is_integer_operation(instruction):
            return None

        left, right = instruction.args

        # x - 0 = x
        if (
            self._is_integer_constant(right)
            and right.value == 0
        ):

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    left
                )
            ]

        # 0 - x = -x
        if (
            self._is_integer_constant(left)
            and left.value == 0
        ):

            self.reductions += 1

            return [

                self._create_instruction(
                    instruction,
                    IROpcode.NEG,
                    instruction.dest,
                    (right,)
                )
            ]

        return None

    # =========================================================
    # DIVISION OPTIMIZATION
    # =========================================================

    def _reduce_division(self, instruction):

        if len(instruction.args) != 2:
            return None

        if not self._is_integer_operation(instruction):
            return None

        left, right = instruction.args

        # x // 1 = x
        if (
            self._is_integer_constant(right)
            and right.value == 1
            and instruction.opcode == IROpcode.FLOOR_DIV
        ):

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    left
                )
            ]

        return None

    # =========================================================
    # POWER OPTIMIZATION
    # =========================================================

    def _reduce_power(self, instruction):

        if len(instruction.args) != 2:
            return None

        if not self._is_integer_operation(instruction):
            return None

        base, exponent = instruction.args

        if not self._is_integer_constant(exponent):
            return None

        # x ** 0 = 1
        if exponent.value == 0:

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    Operand.constant(1)
                )
            ]

        # x ** 1 = x
        if exponent.value == 1:

            self.reductions += 1

            return [
                self._make_mov(
                    instruction,
                    base
                )
            ]

        return None

    # =========================================================
    # SINGLE INSTRUCTION REDUCTION
    # =========================================================

    def reduce_instruction(self, instruction):
        """Optimize an individual IR instruction."""

        if instruction.dest is None:
            return None

        if instruction.opcode == IROpcode.MUL:

            return self._reduce_multiplication(
                instruction
            )

        if instruction.opcode == IROpcode.ADD:

            return self._reduce_addition(
                instruction
            )

        if instruction.opcode == IROpcode.SUB:

            return self._reduce_subtraction(
                instruction
            )

        if instruction.opcode == IROpcode.FLOOR_DIV:

            return self._reduce_division(
                instruction
            )

        if instruction.opcode == IROpcode.POW:

            return self._reduce_power(
                instruction
            )

        return None

    # =========================================================
    # OPTIMIZE PROGRAM
    # =========================================================

    def optimize(self, instructions):

        self.reductions = 0

        self.temporary_counter = 0

        optimized = []

        for instruction in instructions:

            replacement = self.reduce_instruction(
                instruction
            )

            if replacement is not None:

                optimized.extend(replacement)

            else:

                optimized.append(instruction)

        return optimized

    # =========================================================
    # STATISTICS
    # =========================================================

    def get_statistics(self):

        return {
            "strength_reductions": self.reductions,
            "integer_width": self.integer_width
        }


# =============================================================
# STANDALONE TEST
# =============================================================

if __name__ == "__main__":

    from intermediate.ir_generator import IRGenerator

    source = """
a = 10
b = a * 8
c = b * 1
d = c + 0
e = d * -1

print(e)
"""

    program = IRGenerator().generate(source)

    print("\nBEFORE STRENGTH REDUCTION")

    program.display()

    reducer = StrengthReducer(
        integer_width=32
    )

    program.instructions = reducer.optimize(
        program.instructions
    )

    print("\nAFTER STRENGTH REDUCTION")

    program.display()

    print("\nSTATISTICS")

    print(reducer.get_statistics())
