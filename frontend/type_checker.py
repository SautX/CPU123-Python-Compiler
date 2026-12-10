
"""
CPU123 Compiler - Type Checker

Performs:
    Data type inference
    Arithmetic type validation
    Assignment type checking
    Comparison validation
    Boolean expression validation
"""

import ast

from platform import node
from typing import Dict, Optional


class TypeCheckError(Exception):
    """Raised when a type error is detected."""


class TypeChecker(ast.NodeVisitor):
    """Validates Python expression types."""

    SUPPORTED_TYPES = {
        "int",
        "float",
        "bool",
        "str",
        "NoneType",
    }

    def __init__(self):
        self.symbol_types: Dict[str, str] = {}
        self.errors = []
        self.current_function = None

    def check(self, tree: ast.AST) -> bool:
        """Check the complete AST."""

        self.errors.clear()

        self.visit(tree)

        if self.errors:
            message = "\n".join(self.errors)

            raise TypeCheckError(message)

        return True

    def error(self, message, node=None):
        """Record a type error."""

        line = getattr(node, "lineno", None)

        if line is not None:
            message = f"Line {line}: {message}"

        self.errors.append(message)

    @staticmethod
    def constant_type(value):
        """Infer a constant's type."""

        if isinstance(value, bool):
            return "bool"

        if isinstance(value, int):
            return "int"

        if isinstance(value, float):
            return "float"

        if isinstance(value, str):
            return "str"

        if value is None:
            return "NoneType"

        if isinstance(value, complex):
            return "complex"

        return "unknown"

    # ------------------------------------------------------
    # MODULE
    # ------------------------------------------------------

    def visit_Module(self, node):
        for statement in node.body:
            self.visit(statement)

    # ------------------------------------------------------
    # ASSIGNMENT
    # ------------------------------------------------------

    def visit_Assign(self, node):

        value_type = self.infer_type(node.value)

        for target in node.targets:
            if isinstance(target, ast.Name):
                self.symbol_types[target.id] = value_type

            elif isinstance(target, (ast.Tuple, ast.List)):
                self.error(
                    "Tuple/list unpacking is not supported "
                    "by the initial CPU123 type checker.",
                    target
                )

            else:
                self.visit(target)

    def visit_AnnAssign(self, node):

        annotation = self.annotation_type(node.annotation)

        value_type = (
            self.infer_type(node.value)
            if node.value is not None
            else annotation
        )

        if (
            annotation != "unknown"
            and value_type != "unknown"
            and not self.compatible(annotation, value_type)
        ):
            self.error(
                f"Cannot assign {value_type} to {annotation}.",
                node
            )

        if isinstance(node.target, ast.Name):
            self.symbol_types[node.target.id] = annotation

    def annotation_type(self, node):

        if isinstance(node, ast.Name):
            return node.id

        return "unknown"

    # ------------------------------------------------------
    # EXPRESSIONS
    # ------------------------------------------------------

    def infer_type(self, node) -> str:

        if node is None:
            return "NoneType"

        if isinstance(node, ast.Constant):
            return self.constant_type(node.value)

        if isinstance(node, ast.Name):
            return self.symbol_types.get(
                node.id,
                "unknown"
            )    

        if isinstance(node, ast.BinOp):

            left = self.infer_type(node.left)
            right = self.infer_type(node.right)

            numeric = {"int", "float"}

            # Unknown types are allowed for unannotated
            # function parameters.
            if "unknown" in (left, right):
                return "unknown"

            if left not in numeric or right not in numeric:
                self.error(
                    f"Invalid arithmetic operands: "
                    f"{left} and {right}.",
                    node
                )
                return "unknown"

            if isinstance(node.op, ast.Div):
                return "float"

            if left == "float" or right == "float":
                return "float"

            return "int"

        if isinstance(node, ast.UnaryOp):

            operand = self.infer_type(node.operand)

            if isinstance(node.op, ast.Not):
                return "bool"

            if operand not in ("int", "float"):
                self.error(
                    f"Invalid unary operation on {operand}.",
                    node
                )
                return "unknown"

            return operand

        if isinstance(node, ast.Compare):
            return "bool"

        if isinstance(node, ast.BoolOp):
            return "bool"

        if isinstance(node, ast.IfExp):

            body_type = self.infer_type(node.body)
            else_type = self.infer_type(node.orelse)

            if body_type == else_type:
                return body_type

            if {body_type, else_type} <= {"int", "float"}:
                return "float"

            return "unknown"

        if isinstance(node, ast.Call):

            if isinstance(node.func, ast.Name):

                function = node.func.id

                if function == "print":
                    return "NoneType"

                if function == "int":
                    return "int"

                if function == "float":
                    return "float"

                if function == "bool":
                    return "bool"

                if function == "str":
                    return "str"

            return "unknown"

        return "unknown"

    # ------------------------------------------------------
    # BINARY OPERATIONS
    # ------------------------------------------------------

    def visit_BinOp(self, node):

        self.infer_type(node)

        self.visit(node.left)
        self.visit(node.right)

    # ------------------------------------------------------
    # COMPARISONS
    # ------------------------------------------------------

    def visit_Compare(self, node):

        left_type = self.infer_type(node.left)

        for comparator in node.comparators:

            right_type = self.infer_type(comparator)

            numeric = {"int", "float"}

            if (
                left_type != right_type
                and not {left_type, right_type} <= numeric
                and "unknown" not in (left_type, right_type)
            ):
                self.error(
                    f"Incompatible comparison: "
                    f"{left_type} and {right_type}.",
                    node
                )

            left_type = right_type

        self.visit(node.left)

        for comparator in node.comparators:
            self.visit(comparator)

    # ------------------------------------------------------
    # BOOLEAN OPERATIONS
    # ------------------------------------------------------

    def visit_BoolOp(self, node):

        for value in node.values:
            self.visit(value)

    # ------------------------------------------------------
    # CONDITIONS
    # ------------------------------------------------------

    def visit_If(self, node):

        self.visit(node.test)

        for statement in node.body:
            self.visit(statement)

        for statement in node.orelse:
            self.visit(statement)

    def visit_While(self, node):

        self.visit(node.test)

        for statement in node.body:
            self.visit(statement)

        for statement in node.orelse:
            self.visit(statement)

    # ------------------------------------------------------
    # FUNCTIONS
    # ------------------------------------------------------

    def visit_FunctionDef(self, node):

        previous_function = self.current_function
        previous_symbols = self.symbol_types.copy()

        self.current_function = node.name

        for argument in node.args.args:

            annotation = (
                self.annotation_type(argument.annotation)
                if argument.annotation else "unknown"
            )

            self.symbol_types[argument.arg] = annotation

        for statement in node.body:
            self.visit(statement)

        self.symbol_types = previous_symbols
        self.current_function = previous_function

    # ------------------------------------------------------
    # RETURN
    # ------------------------------------------------------

    def visit_Return(self, node):

        if node.value is not None:
            self.visit(node.value)

    # ------------------------------------------------------
    # FUNCTION CALLS
    # ------------------------------------------------------

    def visit_Call(self, node):

        if isinstance(node.func, ast.Name):

            function = node.func.id

            supported = {
                "print",
                "int",
                "float",
                "bool",
                "str",
            }

            if function not in supported:
                self.error(
                    f"Function '{function}' is not "
                    "supported by the initial CPU123 frontend.",
                    node
                )

        for argument in node.args:
            self.visit(argument)

        for keyword in node.keywords:
            self.visit(keyword.value)

    # ------------------------------------------------------
    # UTILITIES
    # ------------------------------------------------------

    @staticmethod
    def compatible(expected, actual):

        if expected == actual:
            return True

        if expected == "float" and actual == "int":
            return True

        return False


if __name__ == "__main__":

    source = """
a = 10
b = 20.5
c = a + b
print(c)
"""

    tree = ast.parse(source)

    checker = TypeChecker()

    try:
        checker.check(tree)

        print("[PASS] Type checking successful.")

        print("\nInferred types:")

        for name, data_type in checker.symbol_types.items():
            print(f"{name}: {data_type}")

    except TypeCheckError as error:
        print("[TYPE ERROR]")
        print(error)
