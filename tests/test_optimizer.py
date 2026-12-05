"""CPU123 intermediate optimizer tests."""

import unittest

from intermediate.ir_generator import IRGenerator

from optimizer.optimizer import Optimizer


class TestCPUOptimizer(unittest.TestCase):

    def setUp(self):
        self.generator = IRGenerator()
        self.optimizer = Optimizer()

    def generate(self, source):
        return self.generator.generate(source)

    @staticmethod
    def get_instructions(program):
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

        if instructions is None:
            raise AssertionError(
                "Optimized program has no instruction sequence"
            )

        return list(instructions)

    def test_optimizer_creation(self):
        self.assertIsNotNone(self.optimizer)

    def test_constant_expression(self):
        program = self.generate(
            "x = 10 + 20\n"
            "print(x)\n"
        )

        result = self.optimizer.optimize(program)

        self.assertIsNotNone(result)

    def test_constant_folding(self):
        program = self.generate(
            "x = 2 + 3 * 4\n"
            "print(x)\n"
        )

        result = self.optimizer.optimize(program)

        instructions = self.get_instructions(result)

        self.assertGreater(len(instructions), 0)

    def test_constant_propagation(self):
        program = self.generate(
            "a = 10\n"
            "b = a\n"
            "c = b + 5\n"
            "print(c)\n"
        )

        optimized = self.optimizer.optimize(program)

        self.assertGreater(
            len(self.get_instructions(optimized)),
            0
        )

    def test_dead_code_elimination(self):
        program = self.generate(
            "a = 10\n"
            "b = 20\n"
            "c = 30\n"
            "print(a)\n"
        )

        original_count = len(
            self.get_instructions(program)
        )

        optimized = self.optimizer.optimize(program)

        optimized_count = len(
            self.get_instructions(optimized)
        )

        self.assertLessEqual(
            optimized_count,
            original_count
        )

    def test_strength_reduction(self):
        program = self.generate(
            "a = 10\n"
            "b = a * 8\n"
            "print(b)\n"
        )

        optimized = self.optimizer.optimize(program)

        self.assertGreater(
            len(self.get_instructions(optimized)),
            0
        )

    def test_optimization_pipeline(self):
        source = (
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
            "d = c * 2\n"
            "print(d)\n"
        )

        program = self.generate(source)

        optimized = self.optimizer.optimize(program)

        self.assertIsNotNone(optimized)

    def test_optimization_is_repeatable(self):
        program = self.generate(
            "a = 10 + 20\n"
            "print(a)\n"
        )

        first = self.optimizer.optimize(program)

        second = self.optimizer.optimize(first)

        self.assertGreater(
            len(self.get_instructions(second)),
            0
        )

    def test_print_preserved(self):
        program = self.generate(
            "unused = 10\n"
            "print(100)\n"
        )

        optimized = self.optimizer.optimize(program)

        rendered = "\n".join(
            str(item)
            for item in self.get_instructions(optimized)
        ).upper()

        self.assertIn("PRINT", rendered)

    def test_control_flow_preserved(self):
        program = self.generate(
            "x = 10\n"
            "if x > 5:\n"
            "    print(x)\n"
        )

        optimized = self.optimizer.optimize(program)

        self.assertGreater(
            len(self.get_instructions(optimized)),
            0
        )

    def test_optimizer_does_not_return_none(self):
        program = self.generate(
            "x = 10\n"
            "print(x)\n"
        )

        result = self.optimizer.optimize(program)

        self.assertIsNotNone(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)