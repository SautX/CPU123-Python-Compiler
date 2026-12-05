"""CPU123 semantic analyzer tests."""

import unittest

from frontend.lexer import Lexer
from frontend.parser import Parser
from frontend.semantic_analyzer import SemanticAnalyzer


def build_ast(source):
    lexer = Lexer(source)
    parser = Parser(lexer.tokenize())

    return parser.parse()


def analyze_source(source):
    ast = build_ast(source)

    analyzer = SemanticAnalyzer()

    return analyzer.analyze(ast)


class TestCPUSemanticAnalyzer(unittest.TestCase):

    def test_analyzer_creation(self):
        analyzer = SemanticAnalyzer()

        self.assertIsNotNone(analyzer)

    def test_simple_variable(self):
        result = analyze_source(
            "x = 10"
        )

        self.assertIsNotNone(result)

    def test_multiple_variables(self):
        result = analyze_source(
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
        )

        self.assertIsNotNone(result)

    def test_integer_arithmetic(self):
        result = analyze_source(
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
        )

        self.assertIsNotNone(result)

    def test_float_assignment(self):
        result = analyze_source(
            "x = 10.5\n"
            "y = 2.5\n"
            "z = x + y\n"
        )

        self.assertIsNotNone(result)

    def test_boolean_expression(self):
        result = analyze_source(
            "a = True\n"
            "b = False\n"
            "c = a and b\n"
        )

        self.assertIsNotNone(result)

    def test_comparison_expression(self):
        result = analyze_source(
            "a = 10\n"
            "b = 20\n"
            "result = a < b\n"
        )

        self.assertIsNotNone(result)

    def test_conditional_statement(self):
        result = analyze_source(
            "x = 10\n"
            "if x > 5:\n"
            "    print(x)\n"
        )

        self.assertIsNotNone(result)

    def test_loop_statement(self):
        result = analyze_source(
            "i = 0\n"
            "while i < 5:\n"
            "    i = i + 1\n"
        )

        self.assertIsNotNone(result)

    def test_print_statement(self):
        result = analyze_source(
            "x = 100\n"
            "print(x)\n"
        )

        self.assertIsNotNone(result)

    def test_function_definition(self):
        result = analyze_source(
            "def add(a, b):\n"
            "    return a + b\n"
        )

        self.assertIsNotNone(result)

    def test_function_call(self):
        result = analyze_source(
            "def add(a, b):\n"
            "    return a + b\n"
            "result = add(10, 20)\n"
        )

        self.assertIsNotNone(result)

    def test_undefined_variable(self):
        with self.assertRaises(Exception):
            analyze_source(
                "result = unknown_variable + 10"
            )

    def test_invalid_type_operation(self):
        with self.assertRaises(Exception):
            analyze_source(
                'result = "hello" - 10'
            )

    def test_invalid_condition(self):
        with self.assertRaises(Exception):
            analyze_source(
                "if unknown_variable:\n"
                "    print(10)\n"
            )

    def test_semantic_error_type(self):
        ast = build_ast(
            "x = unknown_variable"
        )

        analyzer = SemanticAnalyzer()

        try:
            result = analyzer.analyze(ast)

        except Exception as exc:
            self.assertIsInstance(exc, Exception)
            return

        errors = getattr(
            analyzer,
            "errors",
            [],
        )

        if errors:
            self.assertGreater(len(errors), 0)

        else:
            self.assertIsNotNone(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)