import unittest

from dsp import (
    MACUnit,
    Accumulator,
    CircularBuffer,
    FIRFilter,
    IIRFilter,
    DSPInstructionHandler,
)
from cpu123 import RegisterFile


class TestCPU123DSP(unittest.TestCase):

    def test_mac(self):
        mac = MACUnit()

        result = mac.mac(5, 6, 10)

        self.assertEqual(result, 40)

    def test_accumulator(self):
        acc = Accumulator()

        acc.add(10)
        acc.add(20)

        self.assertEqual(acc.read(), 30)

    def test_accumulator_clear(self):
        acc = Accumulator()

        acc.add(100)
        acc.clear()

        self.assertEqual(acc.read(), 0)

    def test_circular_buffer(self):
        buffer = CircularBuffer(3)

        buffer.write(10)
        buffer.write(20)
        buffer.write(30)

        self.assertEqual(buffer.read_delay(0), 30)
        self.assertEqual(buffer.read_delay(1), 20)
        self.assertEqual(buffer.read_delay(2), 10)

    def test_circular_buffer_overwrite(self):
        buffer = CircularBuffer(3)

        for value in [10, 20, 30, 40]:
            buffer.write(value)

        self.assertEqual(buffer.read_delay(0), 40)
        self.assertEqual(buffer.read_delay(1), 30)
        self.assertEqual(buffer.read_delay(2), 20)

    def test_fir_filter(self):
        fir = FIRFilter([0.5, 0.5])

        output = fir.process([2.0, 4.0, 6.0])

        expected = [1.0, 3.0, 5.0]

        for actual, target in zip(output, expected):
            self.assertAlmostEqual(actual, target)

    def test_iir_filter(self):
        iir = IIRFilter(
            b_coefficients=[0.5],
            a_coefficients=[1.0, -0.5]
        )

        output = iir.process([1.0, 0.0, 0.0])

        expected = [0.5, 0.25, 0.125]

        for actual, target in zip(output, expected):
            self.assertAlmostEqual(actual, target)

    def test_dsp_mac_handler(self):
        registers = RegisterFile()

        registers.write("R0", 4)
        registers.write("R1", 5)

        dsp = DSPInstructionHandler(
            registers=registers
        )

        result = dsp.execute(
            "MAC",
            "R0",
            "R1",
            destination="R2"
        )

        self.assertEqual(result.result, 20)
        self.assertEqual(registers.read("R2"), 20)

    def test_dsp_fir_handler(self):
        dsp = DSPInstructionHandler()

        dsp.create_fir_filter(
            "lowpass",
            [0.5, 0.5]
        )

        first = dsp.execute(
            "FIR",
            "lowpass",
            2.0
        )

        second = dsp.execute(
            "FIR",
            "lowpass",
            4.0
        )

        self.assertAlmostEqual(first.result, 1.0)
        self.assertAlmostEqual(second.result, 3.0)

    def test_dsp_iir_handler(self):
        dsp = DSPInstructionHandler()

        dsp.create_iir_filter(
            "feedback",
            [0.5],
            [1.0, -0.5]
        )

        result = dsp.execute(
            "IIR",
            "feedback",
            1.0
        )

        self.assertAlmostEqual(result.result, 0.5)

    def test_dsp_instruction_handler_accumulator(self):
        dsp = DSPInstructionHandler()

        dsp.execute("ACC_LOAD", 100)
        dsp.execute("ACC_ADD", 25)

        result = dsp.execute("ACC_READ")

        self.assertEqual(result.result, 125)


if __name__ == "__main__":
    unittest.main(verbosity=2)