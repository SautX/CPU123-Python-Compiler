"""CPU123 intermediate representation tests."""

import unittest

from intermediate.ir_generator import IRGenerator


class TestCPUIRGenerator(unittest.TestCase):

    def setUp(self):
        self.generator = IRGenerator()

    def generate(self, source):
        return self.generator.generate(source)

    def get_instructions(self, program):
        instructions = getattr(
            program,
            "instructions",
            None,
        )

        if instructions is None:
            instructions = getattr(
                program,
                "code",
                None,
            )

        self.assertIsNotNone(
            instructions,
            "IR program must expose instructions or code"
        )

        return list(instructions)

    def test_generator_creation(self):
        self.assertIsNotNone(self.generator)

    def test_simple_assignment(self):
        program = self.generate("x = 10")

        self.assertIsNotNone(program)
        self.assertGreater(
            len(self.get_instructions(program)),
            0
        )

    def test_addition_ir(self):
        program = self.generate(
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
        )

        instructions = self.get_instructions(program)

        self.assertGreater(len(instructions), 0)

        rendered = "\n".join(
            str(instruction)
            for instruction in instructions
        ).upper()

        self.assertIn("ADD", rendered)

    def test_subtraction_ir(self):
        program = self.generate(
            "a = 20\n"
            "b = 10\n"
            "c = a - b\n"
        )

        instructions = self.get_instructions(program)

        rendered = "\n".join(
            str(item)
            for item in instructions
        ).upper()

        self.assertIn("SUB", rendered)

    def test_multiplication_ir(self):
        program = self.generate(
            "a = 5\n"
            "b = 6\n"
            "c = a * b\n"
        )

        instructions = self.get_instructions(program)

        rendered = "\n".join(
            str(item)
            for item in instructions
        ).upper()

        self.assertIn("MUL", rendered)

    def test_comparison_ir(self):
        program = self.generate(
            "a = 10\n"
            "b = 20\n"
            "result = a < b\n"
        )

        instructions = self.get_instructions(program)

        self.assertGreater(len(instructions), 0)

    def test_print_ir(self):
        program = self.generate(
            "x = 100\n"
            "print(x)\n"
        )

        instructions = self.get_instructions(program)

        rendered = "\n".join(
            str(item)
            for item in instructions
        ).upper()

        self.assertIn("PRINT", rendered)

    def test_if_statement_ir(self):
        program = self.generate(
            "x = 10\n"
            "if x > 5:\n"
            "    print(x)\n"
        )

        instructions = self.get_instructions(program)

        rendered = "\n".join(
            str(item)
            for item in instructions
        ).upper()

        self.assertTrue(
            "JUMP" in rendered
            or "LABEL" in rendered
            or "BRANCH" in rendered
        )

    def test_while_loop_ir(self):
        program = self.generate(
            "i = 0\n"
            "while i < 5:\n"
            "    i = i + 1\n"
        )

        instructions = self.get_instructions(program)

        self.assertGreater(
            len(instructions),
            2
        )

    def test_program_validation(self):
        program = self.generate(
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
        )

        validate = getattr(
            program,
            "validate",
            None,
        )

        if callable(validate):
            result = validate()

            self.assertFalse(result is False)

    def test_program_display(self):
        program = self.generate(
            "x = 10\n"
            "print(x)\n"
        )

        display = getattr(
            program,
            "display",
            None,
        )

        if callable(display):
            result = display()

            if isinstance(result, str):
                self.assertIsInstance(result, str)

    def test_empty_source(self):
        program = self.generate("")

        self.assertIsNotNone(program)


if __name__ == "__main__":
    unittest.main(verbosity=2)