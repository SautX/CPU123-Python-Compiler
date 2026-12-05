"""CPU123 Arithmetic Logic Unit."""

from __future__ import annotations

from typing import Any

from .flags import FlagsRegister
from .instruction_set import Opcode


class ALUError(RuntimeError):
    pass


class ALU:
    """CPU123 ALU with configurable signed integer width."""

    def __init__(
        self,
        integer_width: int = 32,
        flags: FlagsRegister | None = None
    ) -> None:
        if integer_width < 2 or integer_width > 64:
            raise ValueError(
                "Integer width must be between 2 and 64 bits"
            )

        self.integer_width = integer_width
        self.flags = flags or FlagsRegister()

        self.mask = (1 << integer_width) - 1
        self.sign_bit = 1 << (integer_width - 1)

        self.minimum = -(1 << (integer_width - 1))
        self.maximum = (1 << (integer_width - 1)) - 1

        self.operations_executed = 0

    def _wrap_integer(self, value: int) -> int:
        """Convert an integer to signed fixed-width representation."""
        value = int(value) & self.mask

        if value & self.sign_bit:
            value -= (1 << self.integer_width)

        return value

    def _integer_result(
        self,
        raw: int,
        carry: bool = False
    ) -> int:
        result = self._wrap_integer(raw)

        overflow = not (
            self.minimum <= int(raw) <= self.maximum
        )

        self.flags.update_result(
            result,
            carry=carry,
            overflow=overflow
        )

        return result

    def _float_result(self, value: Any) -> float:
        result = float(value)

        self.flags.update_result(result)
        return result

    def _check_division(
        self,
        divisor: Any
    ) -> None:
        if divisor == 0:
            raise ALUError(
                "Division by zero"
            )

    @staticmethod
    def _truncating_division(
        left: int,
        right: int
    ) -> int:
        """Integer division truncated toward zero."""
        if right == 0:
            raise ALUError(
                "Integer division by zero"
            )

        quotient = abs(left) // abs(right)

        if (left < 0) != (right < 0):
            quotient = -quotient

        return quotient

    def execute(
        self,
        opcode: int | Opcode | str,
        a: Any = 0,
        b: Any = None
    ) -> Any:
        """Execute an ALU operation and return the result."""

        if isinstance(opcode, str):
            try:
                operation = Opcode[opcode.upper()]
            except KeyError as exc:
                raise ALUError(
                    f"Unknown ALU operation: {opcode}"
                ) from exc

        else:
            try:
                operation = Opcode(int(opcode))
            except ValueError as exc:
                raise ALUError(
                    f"Unknown ALU opcode: {opcode}"
                ) from exc

        self.operations_executed += 1

        # Integer arithmetic
        if operation == Opcode.ADD_I:
            left = int(a)
            right = int(b)
            raw = left + right

            return self._integer_result(
                raw,
                carry=raw > self.maximum
            )

        if operation == Opcode.SUB_I:
            left = int(a)
            right = int(b)
            raw = left - right

            return self._integer_result(
                raw,
                carry=left >= right
            )

        if operation == Opcode.MUL_I:
            raw = int(a) * int(b)

            return self._integer_result(
                raw,
                carry=raw < self.minimum or raw > self.maximum
            )

        if operation == Opcode.DIV_I:
            left = int(a)
            right = int(b)

            self._check_division(right)

            return self._integer_result(
                self._truncating_division(left, right)
            )

        if operation == Opcode.FLOOR_DIV_I:
            left = int(a)
            right = int(b)

            self._check_division(right)

            return self._integer_result(
                left // right
            )

        if operation == Opcode.MOD_I:
            left = int(a)
            right = int(b)

            self._check_division(right)

            return self._integer_result(
                left % right
            )

        if operation == Opcode.POW_I:
            left = int(a)
            right = int(b)

            if right < 0:
                result = left ** right
                self.flags.update_result(result)
                return result

            raw = pow(left, right)

            return self._integer_result(
                raw,
                carry=raw < self.minimum or raw > self.maximum
            )

        if operation == Opcode.NEG_I:
            return self._integer_result(-int(a))

        if operation == Opcode.POS_I:
            return self._integer_result(+int(a))

        # Floating-point arithmetic
        if operation == Opcode.ADD_F:
            return self._float_result(float(a) + float(b))

        if operation == Opcode.SUB_F:
            return self._float_result(float(a) - float(b))

        if operation == Opcode.MUL_F:
            return self._float_result(float(a) * float(b))

        if operation == Opcode.DIV_F:
            self._check_division(float(b))

            return self._float_result(
                float(a) / float(b)
            )

        if operation == Opcode.NEG_F:
            return self._float_result(-float(a))

        if operation == Opcode.POS_F:
            return self._float_result(+float(a))

        if operation == Opcode.POW_F:
            return self._float_result(
                float(a) ** float(b)
            )

        # Comparisons
        comparisons = {
            Opcode.CMP_EQ: lambda x, y: x == y,
            Opcode.CMP_NE: lambda x, y: x != y,
            Opcode.CMP_LT: lambda x, y: x < y,
            Opcode.CMP_LE: lambda x, y: x <= y,
            Opcode.CMP_GT: lambda x, y: x > y,
            Opcode.CMP_GE: lambda x, y: x >= y,
        }

        if operation in comparisons:
            result = comparisons[operation](a, b)
            self.flags.update_result(result)
            return bool(result)

        # Logical operations
        if operation == Opcode.AND:
            result = bool(a) and bool(b)
            self.flags.update_result(result)
            return result

        if operation == Opcode.OR:
            result = bool(a) or bool(b)
            self.flags.update_result(result)
            return result

        if operation == Opcode.NOT:
            result = not bool(a)
            self.flags.update_result(result)
            return result

        # Bitwise operations
        if operation == Opcode.BIT_AND:
            return self._integer_result(
                int(a) & int(b)
            )

        if operation == Opcode.BIT_OR:
            return self._integer_result(
                int(a) | int(b)
            )

        if operation == Opcode.BIT_XOR:
            return self._integer_result(
                int(a) ^ int(b)
            )

        if operation == Opcode.BIT_NOT:
            return self._integer_result(
                ~int(a)
            )

        if operation == Opcode.SHL:
            shift = int(b)

            if not 0 <= shift < self.integer_width:
                raise ALUError(
                    f"Invalid left shift amount: {shift}"
                )

            raw = int(a) << shift

            return self._integer_result(
                raw,
                carry=raw < self.minimum or raw > self.maximum
            )

        if operation == Opcode.SHR:
            shift = int(b)

            if not 0 <= shift < self.integer_width:
                raise ALUError(
                    f"Invalid right shift amount: {shift}"
                )

            return self._integer_result(
                int(a) >> shift
            )

        # Type conversions
        if operation == Opcode.INT_TO_FLOAT:
            return self._float_result(float(int(a)))

        if operation == Opcode.FLOAT_TO_INT:
            return self._integer_result(int(float(a)))

        raise ALUError(
            f"Operation {operation.name} is not supported by ALU"
        )

    def reset_statistics(self) -> None:
        self.operations_executed = 0

    def statistics(self) -> dict[str, int]:
        return {
            "operations_executed": self.operations_executed,
            "integer_width": self.integer_width,
        }


CPU123ALU = ALU