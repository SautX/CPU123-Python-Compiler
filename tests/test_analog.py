
"""CPU123 analog subsystem unit tests."""

from email.mime import text
import unittest

from analog import (
    AnalogControl,
    AnalogMode,
    AnalogOpcode,
    AnalogInstructionHandler,
)

from cpu123 import RegisterFile


class TestAnalogControl(unittest.TestCase):

    def setUp(self):
        self.analog = AnalogControl()

    def test_default_channel_count(self):
        self.assertEqual(
            len(self.analog.channels),
            8
        )

    def test_adc_minimum_voltage(self):
        self.analog.set_input_voltage(0, 0.0)

        result = self.analog.read_adc(0)

        self.assertEqual(result, 0)

    def test_adc_maximum_voltage(self):
        self.analog.set_input_voltage(0, 5.0)

        result = self.analog.read_adc(0)

        self.assertEqual(result, 4095)

    def test_adc_middle_voltage(self):
        self.analog.set_input_voltage(0, 2.5)

        result = self.analog.read_adc(0)

        self.assertIn(result, (2047, 2048))

    def test_adc_voltage_conversion(self):
        self.analog.set_input_voltage(0, 2.5)

        result = self.analog.read_adc_voltage(0)

        self.assertAlmostEqual(
            result,
            2.5,
            places=2
        )

    def test_adc_overrange(self):
        self.analog.set_input_voltage(0, 7.0)

        channel = self.analog.get_channel(0)

        self.assertTrue(channel.input_overrange)

        self.assertEqual(
            channel.input_voltage,
            5.0
        )

    def test_dac_minimum_voltage(self):
        code = self.analog.write_dac_voltage(
            0,
            0.0
        )

        self.assertEqual(code, 0)

        self.assertAlmostEqual(
            self.analog.read_dac_voltage(0),
            0.0
        )

    def test_dac_maximum_voltage(self):
        code = self.analog.write_dac_voltage(
            0,
            5.0
        )

        self.assertEqual(code, 4095)

        self.assertAlmostEqual(
            self.analog.read_dac_voltage(0),
            5.0
        )

    def test_dac_code_conversion(self):
        self.analog.write_dac(
            0,
            2048
        )

        voltage = self.analog.read_dac_voltage(0)

        self.assertAlmostEqual(
            voltage,
            2.5,
            places=2
        )

    def test_channel_mode(self):
        self.analog.set_mode(
            0,
            AnalogMode.INPUT
        )

        self.assertEqual(
            self.analog.get_channel(0).mode,
            AnalogMode.INPUT
        )

    def test_output_channel_rejects_adc(self):
        self.analog.set_mode(
            0,
            AnalogMode.OUTPUT
        )

        with self.assertRaises(Exception):
            self.analog.read_adc(0)

    def test_input_channel_rejects_dac(self):
        self.analog.set_mode(
            0,
            AnalogMode.INPUT
        )

        with self.assertRaises(Exception):
            self.analog.write_dac(0, 100)

    def test_custom_resolution(self):
        self.analog.configure_channel(
            0,
            adc_bits=8,
            dac_bits=8
        )

        self.analog.set_input_voltage(0, 5.0)

        self.assertEqual(
            self.analog.read_adc(0),
            255
        )

    def test_threshold_comparison(self):
        self.analog.set_input_voltage(0, 4.0)

        self.analog.set_threshold(
            0,
            3.0
        )

        result = self.analog.compare_threshold(0)

        self.assertTrue(result)

    def test_threshold_less_than(self):
        self.analog.set_input_voltage(0, 1.0)

        self.analog.set_threshold(
            0,
            3.0
        )

        result = self.analog.compare_threshold(
            0,
            "<"
        )

        self.assertTrue(result)

    def test_invalid_channel(self):
        with self.assertRaises(Exception):
            self.analog.read_adc(100)

    def test_invalid_voltage_range(self):
        with self.assertRaises(Exception):
            self.analog.configure_channel(
                0,
                voltage_min=5.0,
                voltage_max=1.0
            )


class TestAnalogInstructionHandler(unittest.TestCase):

    def setUp(self):
        self.registers = RegisterFile()

        self.analog_control = AnalogControl()

        self.handler = AnalogInstructionHandler(
            registers=self.registers,
            analog_control=self.analog_control
        )

    def test_adc_read_instruction(self):
        self.analog_control.set_input_voltage(
            0,
            2.5
        )

        result = self.handler.execute(
            "ADC_READ",
            0,
            destination="R0"
        )

        self.assertIn(
            self.registers.read("R0"),
            (2047, 2048)
        )

        self.assertEqual(
            result.opcode,
            "ADC_READ"
        )

    def test_adc_read_voltage_instruction(self):
        self.analog_control.set_input_voltage(
            0,
            2.0
        )

        result = self.handler.execute(
            "ADC_READ_VOLTAGE",
            0,
            destination="R1"
        )

        self.assertAlmostEqual(
            self.registers.read("R1"),
            2.0,
            places=2
        )

        self.assertAlmostEqual(
            result.result,
            2.0,
            places=2
        )

    def test_dac_write_instruction(self):
        result = self.handler.execute(
            "DAC_WRITE",
            0,
            2048
        )

        self.assertEqual(
            self.analog_control.read_dac(0),
            2048
        )

        self.assertEqual(
            result.opcode,
            "DAC_WRITE"
        )

    def test_dac_read_instruction(self):
        self.handler.execute(
            "DAC_WRITE",
            0,
            1000
        )

        result = self.handler.execute(
            "DAC_READ",
            0,
            destination="R2"
        )

        self.assertEqual(
            self.registers.read("R2"),
            1000
        )

        self.assertEqual(
            result.result,
            1000
        )

    def test_threshold_instruction(self):
        self.analog_control.set_input_voltage(
            0,
            4.0
        )

        self.handler.execute(
            "SET_THRESHOLD",
            0,
            3.0
        )

        result = self.handler.execute(
            "ADC_COMPARE",
            0,
            destination="R3"
        )

        self.assertTrue(result.result)
        self.assertTrue(self.registers.read("R3"))

    def test_mode_instruction(self):
        result = self.handler.execute(
            "SET_MODE",
            0,
            "INPUT"
        )

        self.assertEqual(
            result.result,
            "INPUT"
        )

    def test_input_voltage_instruction(self):
        result = self.handler.execute(
            "SET_INPUT_VOLTAGE",
            0,
            3.3
        )

        self.assertAlmostEqual(
            result.result,
            3.3
        )

    def test_encoded_adc_read(self):
        self.analog_control.set_input_voltage(
            0,
            5.0
        )

        operand = (
            (0 << 12) | 0
        )

        self.handler.execute_encoded(
            AnalogOpcode.ADC_READ,
            operand
        )

        self.assertEqual(
            self.registers.read("R0"),
            4095
        )

    def test_encoded_dac_write(self):
        self.registers.write(
            "R1",
            2048
        )

        operand = (
            (1 << 12) | 0
        )

        self.handler.execute_encoded(
            AnalogOpcode.DAC_WRITE,
            operand
        )

        self.assertEqual(
            self.analog_control.read_dac(0),
            2048
        )

    def test_encoded_dac_read(self):
        self.handler.execute(
            "DAC_WRITE",
            0,
            1024
        )

        operand = (
            (2 << 12) | 0
        )

        self.handler.execute_encoded(
            AnalogOpcode.DAC_READ,
            operand
        )

        self.assertEqual(
            self.registers.read("R2"),
            1024
        )

    def test_encoded_set_mode(self):
        # Mode 0 = INPUT; channel 0.
        operand = 0x0000

        self.handler.execute_encoded(
            AnalogOpcode.SET_MODE,
            operand
        )

        self.assertEqual(
            self.analog_control.get_channel(0).mode,
            AnalogMode.INPUT
        )

    def test_statistics(self):
        self.handler.execute(
            "SET_INPUT_VOLTAGE",
            0,
            2.0
        )

        self.handler.execute(
            "ADC_READ",
            0
        )

        statistics = self.handler.get_statistics()

        self.assertEqual(
            statistics["instructions_executed"],
            2
        )

    def test_reset(self):
        self.handler.execute(
            "SET_INPUT_VOLTAGE",
            0,
            4.0
        )

        self.handler.reset()

        self.assertEqual(
            self.analog_control.get_channel(0).input_voltage,
            0.0
        )

        self.assertEqual(
            self.handler.instructions_executed,
            0
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)




## 7. Example: CPU123 analog operations


from cpu123 import RegisterFile

from analog import (
    AnalogControl,
    AnalogMode,
    AnalogInstructionHandler,
)

# Create CPU123 registers.
registers = RegisterFile()

# Create analog controller.
analog = AnalogControl(
    channel_count=8,
    voltage_min=0.0,
    voltage_max=5.0,
    adc_bits=12,
    dac_bits=12,
)

handler = AnalogInstructionHandler(
    registers=registers,
    analog_control=analog,
)

# Configure channel 0 as input.
handler.execute(
    "SET_MODE",
    0,
    AnalogMode.INPUT,
)

# Simulate a 3.3V analog sensor reading.
handler.execute(
    "SET_INPUT_VOLTAGE",
    0,
    3.3,
)

# Convert analog voltage into a digital value.
adc_result = handler.execute(
    "ADC_READ",
    0,
    destination="R0",
)

print("ADC digital value:", registers.read("R0"))

# Configure a voltage threshold.
handler.execute(
    "SET_THRESHOLD",
    0,
    2.5,
)

# Compare measured voltage with threshold.
comparison = handler.execute(
    "ADC_COMPARE",
    0,
    destination="R1",
)

print("Threshold crossed:", comparison.result)

# Configure channel 1 as output.
handler.execute(
    "SET_MODE",
    1,
    AnalogMode.OUTPUT,
)

# Convert a digital code into analog voltage.
dac_result = handler.execute(
    "DAC_WRITE",
    1,
    2048,
)

print("DAC output voltage:", analog.read_dac_voltage(1))

# Print statistics.
print(handler.get_statistics())



