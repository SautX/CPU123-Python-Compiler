"""
CPU123 Compiler - End-to-End Frontend Tests

Tests the source parsing and normalized AST generation.
"""

import unittest

from frontend.parser import Parser, ParserError
from frontend.ast_generator import ASTGenerator


class TestCPU123Compiler(unittest.TestCase):

    def compile_source(self, source):
        """Parse source and generate normalized AST."""

        parser = Parser(source)
        ast_tree = parser.parse()

        generator = ASTGenerator(ast_tree)

        return generator.generate()

    # --------------------------------------------------
    # BASIC COMPILATION
    # --------------------------------------------------

    def test_simple_assignment(self):

        source = "a = 10"

        result = self.compile_source(source)

        self.assertEqual(
            result["node_type"],
            "Program"
        )

        self.assertEqual(
            result["body"][0]["node_type"],
            "Assignment"
        )

    # --------------------------------------------------
    # ARITHMETIC
    # --------------------------------------------------

    def test_arithmetic_expression(self):

        source = "result = 10 + 20"

        result = self.compile_source(source)

        expression = result["body"][0]["value"]

        self.assertEqual(
            expression["node_type"],
            "BinaryOperation"
        )

        self.assertEqual(
            expression["operator"],
            "Add"
        )

    # --------------------------------------------------
    # VARIABLES
    # --------------------------------------------------

    def test_variable_assignment(self):

        source = """
a = 10
b = 20
c = a + b
"""

        result = self.compile_source(source)

        self.assertEqual(
            len(result["body"]),
            3
        )

        self.assertEqual(
            result["body"][2]["value"]["node_type"],
            "BinaryOperation"
        )

    # --------------------------------------------------
    # FLOAT
    # --------------------------------------------------

    def test_float_constant(self):

        source = "x = 10.5"

        result = self.compile_source(source)

        constant = result["body"][0]["value"]

        self.assertEqual(
            constant["data_type"],
            "float"
        )

        self.assertEqual(
            constant["value"],
            10.5
        )

    # --------------------------------------------------
    # BOOLEAN
    # --------------------------------------------------

    def test_boolean_constant(self):

        source = "flag = True"

        result = self.compile_source(source)

        constant = result["body"][0]["value"]

        self.assertEqual(
            constant["data_type"],
            "bool"
        )

    # --------------------------------------------------
    # PRINT
    # --------------------------------------------------

    def test_print_statement(self):

        source = "print(100)"

        result = self.compile_source(source)

        expression = result["body"][0]

        self.assertEqual(
            expression["node_type"],
            "ExpressionStatement"
        )

        self.assertEqual(
            expression["value"]["node_type"],
            "FunctionCall"
        )

    # --------------------------------------------------
    # CONDITIONAL
    # --------------------------------------------------

    def test_if_statement(self):

        source = """
x = 10

if x > 5:
    y = 20
"""

        result = self.compile_source(source)

        if_statement = result["body"][1]

        self.assertEqual(
            if_statement["node_type"],
            "IfStatement"
        )

        self.assertEqual(
            if_statement["condition"]["node_type"],
            "Comparison"
        )

    # --------------------------------------------------
    # LOOP
    # --------------------------------------------------

    def test_while_loop(self):

        source = """
x = 0

while x < 5:
    x = x + 1
"""

        result = self.compile_source(source)

        self.assertEqual(
            result["body"][1]["node_type"],
            "WhileLoop"
        )

    # --------------------------------------------------
    # FUNCTION
    # --------------------------------------------------

    def test_function_definition(self):

        source = """
def add(a, b):
    return a + b
"""

        result = self.compile_source(source)

        function = result["body"][0]

        self.assertEqual(
            function["node_type"],
            "FunctionDefinition"
        )

        self.assertEqual(
            function["name"],
            "add"
        )

        self.assertEqual(
            function["arguments"],
            ["a", "b"]
        )

    # --------------------------------------------------
    # PARSER ERROR
    # --------------------------------------------------

    def test_invalid_syntax(self):

        source = "x = "

        with self.assertRaises(ParserError):
            Parser(source).parse()

    # --------------------------------------------------
    # AST NODE COUNT
    # --------------------------------------------------

    def test_ast_node_count(self):

        parser = Parser("x = 10 + 20")

        parser.parse()

        self.assertGreater(
            parser.get_node_count(),
            0
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)