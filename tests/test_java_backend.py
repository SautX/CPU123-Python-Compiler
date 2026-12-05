import unittest

from backend.instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)

from java_backend import JavaCodeGenerator


class TestCPU123JavaBackend(unittest.TestCase):

    def test_generate_java_program(self):
        instructions = [
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.imm(10, "INT"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R1", "INT"),
                    MachineOperand.imm(20, "INT"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "ADD_I",
                (
                    MachineOperand.reg("R2", "INT"),
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.reg("R1", "INT"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "PRINT",
                (
                    MachineOperand.reg("R2", "INT"),
                ),
                "INT"
            ),
            SelectedInstruction("HALT"),
        ]

        generator = JavaCodeGenerator()

        source = generator.generate(instructions)

        self.assertIn("public final class CPU123Program", source)
        self.assertIn("public static Object run()", source)
        self.assertIn("System.out.println", source)
        self.assertIn("add(", source)

    def test_generate_java_file(self):
        instructions = [
            SelectedInstruction("HALT")
        ]

        generator = JavaCodeGenerator()

        path = generator.generate_file(
            instructions,
            "output/CPU123Program.java"
        )

        self.assertTrue(path.exists())

        source = path.read_text(encoding="utf-8")

        self.assertIn("CPU123Program", source)

    def test_invalid_opcode(self):
        instructions = [
            SelectedInstruction("UNKNOWN_OPERATION")
        ]

        generator = JavaCodeGenerator(strict=True)

        with self.assertRaises(Exception):
            generator.generate(instructions)


if __name__ == "__main__":
    unittest.main(verbosity=2)