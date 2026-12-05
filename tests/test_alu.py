"""CPU123 ALU unit tests."""

import unittest

from cpu123.alu import ALU, ALUError
from cpu123.instruction_set import Opcode
from cpu123.flags import FlagsRegister


class TestCPU123ALU(unittest.TestCase):

    def setUp(self):
        self.flags = FlagsRegister()

        self.alu = ALU(
            integer_width=32,
            flags=self.flags,
        )

    # Integer arithmetic

    def test_addition(self):
        self.assertEqual(
            self.alu.execute(Opcode.ADD_I, 10, 20),
            30
        )

    def test_subtraction(self):
        self.assertEqual(
            self.alu.execute(Opcode.SUB_I, 30, 10),
            20
        )

    def test_multiplication(self):
        self.assertEqual(
            self.alu.execute(Opcode.MUL_I, 5, 6),
            30
        )

    def test_integer_division(self):
        self.assertEqual(
            self.alu.execute(Opcode.DIV_I, 20, 4),
            5
        )

    def test_integer_division_truncates_toward_zero(self):
        self.assertEqual(
            self.alu.execute(Opcode.DIV_I, -7, 2),
            -3
        )

    def test_floor_division(self):
        self.assertEqual(
            self.alu.execute(Opcode.FLOOR_DIV_I, -7, 2),
            -4
        )

    def test_modulo(self):
        self.assertEqual(
            self.alu.execute(Opcode.MOD_I, 17, 5),
            2
        )

    def test_negative_modulo(self):
        self.assertEqual(
            self.alu.execute(Opcode.MOD_I, -7, 3),
            2
        )

    def test_integer_power(self):
        self.assertEqual(
            self.alu.execute(Opcode.POW_I, 2, 5),
            32
        )

    def test_integer_negation(self):
        self.assertEqual(
            self.alu.execute(Opcode.NEG_I, 10),
            -10
        )

    def test_integer_positive(self):
        self.assertEqual(
            self.alu.execute(Opcode.POS_I, -10),
            -10
        )

    # Floating-point arithmetic

    def test_float_addition(self):
        result = self.alu.execute(
            Opcode.ADD_F,
            1.5,
            2.5
        )

        self.assertAlmostEqual(result, 4.0)

    def test_float_subtraction(self):
        result = self.alu.execute(
            Opcode.SUB_F,
            5.5,
            2.0
        )

        self.assertAlmostEqual(result, 3.5)

    def test_float_multiplication(self):
        result = self.alu.execute(
            Opcode.MUL_F,
            2.5,
            4.0
        )

        self.assertAlmostEqual(result, 10.0)

    def test_float_division(self):
        result = self.alu.execute(
            Opcode.DIV_F,
            10.0,
            4.0
        )

        self.assertAlmostEqual(result, 2.5)

    def test_float_power(self):
        result = self.alu.execute(
            Opcode.POW_F,
            2.0,
            3.0
        )

        self.assertAlmostEqual(result, 8.0)

    def test_float_negation(self):
        result = self.alu.execute(
            Opcode.NEG_F,
            2.5
        )

        self.assertAlmostEqual(result, -2.5)

    # Comparisons

    def test_equal(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_EQ, 10, 10)
        )

    def test_not_equal(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_NE, 10, 20)
        )

    def test_less_than(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_LT, 5, 10)
        )

    def test_less_equal(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_LE, 10, 10)
        )

    def test_greater_than(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_GT, 20, 10)
        )

    def test_greater_equal(self):
        self.assertTrue(
            self.alu.execute(Opcode.CMP_GE, 10, 10)
        )

    # Logical operations

    def test_logical_and(self):
        self.assertTrue(
            self.alu.execute(Opcode.AND, True, True)
        )

    def test_logical_or(self):
        self.assertTrue(
            self.alu.execute(Opcode.OR, False, True)
        )

    def test_logical_not(self):
        self.assertTrue(
            self.alu.execute(Opcode.NOT, False)
        )

    # Bitwise operations

    def test_bitwise_and(self):
        self.assertEqual(
            self.alu.execute(Opcode.BIT_AND, 12, 10),
            8
        )

    def test_bitwise_or(self):
        self.assertEqual(
            self.alu.execute(Opcode.BIT_OR, 12, 10),
            14
        )

    def test_bitwise_xor(self):
        self.assertEqual(
            self.alu.execute(Opcode.BIT_XOR, 12, 10),
            6
        )

    def test_bitwise_not(self):
        self.assertEqual(
            self.alu.execute(Opcode.BIT_NOT, 0),
            -1
        )

    def test_left_shift(self):
        self.assertEqual(
            self.alu.execute(Opcode.SHL, 5, 2),
            20
        )

    def test_right_shift(self):
        self.assertEqual(
            self.alu.execute(Opcode.SHR, 20, 2),
            5
        )

    # Conversions

    def test_int_to_float(self):
        result = self.alu.execute(
            Opcode.INT_TO_FLOAT,
            25
        )

        self.assertEqual(result, 25.0)

    def test_float_to_int(self):
        result = self.alu.execute(
            Opcode.FLOAT_TO_INT,
            25.9
        )

        self.assertEqual(result, 25)

    # Errors

    def test_integer_division_by_zero(self):
        with self.assertRaises(ALUError):
            self.alu.execute(Opcode.DIV_I, 10, 0)

    def test_float_division_by_zero(self):
        with self.assertRaises(ALUError):
            self.alu.execute(Opcode.DIV_F, 10.0, 0.0)

    def test_modulo_by_zero(self):
        with self.assertRaises(ALUError):
            self.alu.execute(Opcode.MOD_I, 10, 0)

    def test_invalid_shift(self):
        with self.assertRaises(ALUError):
            self.alu.execute(Opcode.SHL, 10, 32)

    def test_unknown_opcode(self):
        with self.assertRaises(ALUError):
            self.alu.execute("UNKNOWN_OPCODE", 10, 20)

    # Flags and statistics

    def test_zero_flag(self):
        self.alu.execute(Opcode.SUB_I, 10, 10)

        self.assertTrue(self.flags.zero)

    def test_negative_flag(self):
        self.alu.execute(Opcode.SUB_I, 5, 10)

        self.assertTrue(self.flags.negative)

    def test_overflow_flag(self):
        self.alu.execute(
            Opcode.ADD_I,
            2147483647,
            1
        )

        self.assertTrue(self.flags.overflow)

    def test_operation_statistics(self):
        self.alu.execute(Opcode.ADD_I, 10, 20)
        self.alu.execute(Opcode.MUL_I, 5, 6)

        statistics = self.alu.statistics()

        self.assertEqual(
            statistics["operations_executed"],
            2
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)