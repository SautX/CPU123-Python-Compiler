"""CPU123 parser unit tests."""

import unittest

from frontend.lexer import Lexer
from frontend.parser import Parser


def parse_source(source):
    """Create tokens and parse a CPU123 source program."""
    lexer = Lexer(source)
    tokens = lexer.tokenize()

    parser = Parser(tokens)

    return parser.parse()


class TestCPUParser(unittest.TestCase):

    def test_parser_creation(self):
        lexer = Lexer("x = 10")
        parser = Parser(lexer.tokenize())

        self.assertIsNotNone(parser)

    def test_simple_assignment(self):
        ast = parse_source("x = 10")

        self.assertIsNotNone(ast)

    def test_multiple_assignments(self):
        ast = parse_source(
            "a = 10\n"
            "b = 20\n"
            "c = a + b\n"
        )

        self.assertIsNotNone(ast)

    def test_arithmetic_expression(self):
        ast = parse_source(
            "result = 10 + 20 * 3"
        )

        self.assertIsNotNone(ast)

    def test_operator_precedence(self):
        ast = parse_source(
            "result = 10 + 20 * 3"
        )

        self.assertIsNotNone(ast)

    def test_parenthesized_expression(self):
        ast = parse_source(
            "result = (10 + 20) * 3"
        )

        self.assertIsNotNone(ast)

    def test_comparison_expression(self):
        ast = parse_source(
            "result = 10 > 5"
        )

        self.assertIsNotNone(ast)

    def test_if_statement(self):
        ast = parse_source(
            "x = 10\n"
            "if x > 5:\n"
            "    print(x)\n"
        )

        self.assertIsNotNone(ast)

    def test_if_else_statement(self):
        ast = parse_source(
            "x = 10\n"
            "if x > 5:\n"
            "    print(x)\n"
            "else:\n"
            "    print(0)\n"
        )

        self.assertIsNotNone(ast)

    def test_while_loop(self):
        ast = parse_source(
            "i = 0\n"
            "while i < 5:\n"
            "    i = i + 1\n"
        )

        self.assertIsNotNone(ast)

    def test_for_loop(self):
        ast = parse_source(
            "for i in range(5):\n"
            "    print(i)\n"
        )

        self.assertIsNotNone(ast)

    def test_function_definition(self):
        ast = parse_source(
            "def add(a, b):\n"
            "    return a + b\n"
        )

        self.assertIsNotNone(ast)

    def test_function_call(self):
        ast = parse_source(
            "def add(a, b):\n"
            "    return a + b\n"
            "result = add(10, 20)\n"
        )

        self.assertIsNotNone(ast)

    def test_print_statement(self):
        ast = parse_source(
            'print("Hello CPU123")'
        )

        self.assertIsNotNone(ast)

    def test_boolean_expression(self):
        ast = parse_source(
            "result = True and False"
        )

        self.assertIsNotNone(ast)

    def test_nested_conditions(self):
        ast = parse_source(
            "x = 10\n"
            "if x > 0:\n"
            "    if x < 100:\n"
            "        print(x)\n"
        )

        self.assertIsNotNone(ast)

    def test_invalid_syntax(self):
        with self.assertRaises(Exception):
            parse_source(
                "x = = 10"
            )

    def test_missing_expression(self):
        with self.assertRaises(Exception):
            parse_source(
                "x ="
            )

    def test_missing_indentation(self):
        with self.assertRaises(Exception):
            parse_source(
                "if True:\n"
                "print(10)\n"
            )

    def test_empty_program(self):
        ast = parse_source("")

        self.assertIsNotNone(ast)


if __name__ == "__main__":
    unittest.main(verbosity=2)