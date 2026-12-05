
"""
CPU123 Compiler - AST Generator

Converts Python's native AST into a normalized
CPU123 intermediate frontend representation.
"""

import ast

from typing import Any, Dict, List


class ASTGenerator:
    """Generates normalized AST representations."""

    def __init__(self, ast_tree: ast.Module):
        if not isinstance(ast_tree, ast.Module):
            raise TypeError(
                "Expected a Python ast.Module object."
            )

        self.ast_tree = ast_tree

    def generate(self) -> Dict[str, Any]:
        """Generate the complete normalized AST."""

        return {
            "node_type": "Program",
            "body": [
                self.visit(statement)
                for statement in self.ast_tree.body
            ],
            "source": {
                "line_count": len(
                    self.ast_tree.body
                )
            }
        }

    def visit(self, node: ast.AST) -> Dict[str, Any]:
        """Dispatch AST nodes to appropriate handlers."""

        method_name = f"visit_{type(node).__name__}"
        method = getattr(
            self,
            method_name,
            self.generic_visit
        )

        return method(node)

    def generic_visit(self, node: ast.AST):
        """Handle unsupported AST node types."""

        raise NotImplementedError(
            f"Unsupported AST node: {type(node).__name__}"
        )

    # ------------------------------------------------------
    # CONSTANTS
    # ------------------------------------------------------

    def visit_Constant(self, node):
        return {
            "node_type": "Constant",
            "value": node.value,
            "data_type": self.get_type(node.value),
        }

    # ------------------------------------------------------
    # IDENTIFIERS
    # ------------------------------------------------------

    def visit_Name(self, node):
        return {
            "node_type": "Name",
            "identifier": node.id,
            "context": type(node.ctx).__name__,
        }

    # ------------------------------------------------------
    # ASSIGNMENT
    # ------------------------------------------------------

    def visit_Assign(self, node):
        return {
            "node_type": "Assignment",
            "targets": [
                self.visit(target)
                for target in node.targets
            ],
            "value": self.visit(node.value),
        }

    def visit_AnnAssign(self, node):
        return {
            "node_type": "AnnotatedAssignment",
            "target": self.visit(node.target),
            "annotation": self.visit(node.annotation),
            "value": (
                self.visit(node.value)
                if node.value is not None else None
            ),
        }

    # ------------------------------------------------------
    # EXPRESSIONS
    # ------------------------------------------------------

    def visit_BinOp(self, node):
        return {
            "node_type": "BinaryOperation",
            "operator": type(node.op).__name__,
            "left": self.visit(node.left),
            "right": self.visit(node.right),
        }

    def visit_UnaryOp(self, node):
        return {
            "node_type": "UnaryOperation",
            "operator": type(node.op).__name__,
            "operand": self.visit(node.operand),
        }

    def visit_Compare(self, node):
        return {
            "node_type": "Comparison",
            "left": self.visit(node.left),
            "operators": [
                type(operator).__name__
                for operator in node.ops
            ],
            "comparators": [
                self.visit(comparator)
                for comparator in node.comparators
            ],
        }

    def visit_BoolOp(self, node):
        return {
            "node_type": "BooleanOperation",
            "operator": type(node.op).__name__,
            "values": [
                self.visit(value)
                for value in node.values
            ],
        }

    def visit_IfExp(self, node):
        return {
            "node_type": "ConditionalExpression",
            "test": self.visit(node.test),
            "body": self.visit(node.body),
            "orelse": self.visit(node.orelse),
        }

    # ------------------------------------------------------
    # OUTPUT
    # ------------------------------------------------------

    def visit_Expr(self, node):
        return {
            "node_type": "ExpressionStatement",
            "value": self.visit(node.value),
        }

    def visit_Call(self, node):
        return {
            "node_type": "FunctionCall",
            "function": self.visit(node.func),
            "arguments": [
                self.visit(argument)
                for argument in node.args
            ],
            "keywords": [
                {
                    "name": keyword.arg,
                    "value": self.visit(keyword.value)
                }
                for keyword in node.keywords
            ],
        }

    # ------------------------------------------------------
    # CONTROL FLOW
    # ------------------------------------------------------

    def visit_If(self, node):
        return {
            "node_type": "IfStatement",
            "condition": self.visit(node.test),
            "body": [
                self.visit(statement)
                for statement in node.body
            ],
            "else_body": [
                self.visit(statement)
                for statement in node.orelse
            ],
        }

    def visit_While(self, node):
        return {
            "node_type": "WhileLoop",
            "condition": self.visit(node.test),
            "body": [
                self.visit(statement)
                for statement in node.body
            ],
        }

    def visit_For(self, node):
        return {
            "node_type": "ForLoop",
            "target": self.visit(node.target),
            "iterator": self.visit(node.iter),
            "body": [
                self.visit(statement)
                for statement in node.body
            ],
        }

    # ------------------------------------------------------
    # FUNCTIONS
    # ------------------------------------------------------

    def visit_FunctionDef(self, node):
        return {
            "node_type": "FunctionDefinition",
            "name": node.name,
            "arguments": [
                argument.arg
                for argument in node.args.args
            ],
            "body": [
                self.visit(statement)
                for statement in node.body
            ],
        }

    def visit_Return(self, node):
        return {
            "node_type": "Return",
            "value": (
                self.visit(node.value)
                if node.value is not None else None
            ),
        }

    # ------------------------------------------------------
    # TYPE UTILITIES
    # ------------------------------------------------------

    @staticmethod
    def get_type(value):
        """Determine the Python constant type."""

        if isinstance(value, bool):
            return "bool"

        if isinstance(value, int):
            return "int"

        if isinstance(value, float):
            return "float"

        if isinstance(value, complex):
            return "complex"

        if isinstance(value, str):
            return "str"

        if value is None:
            return "NoneType"

        return type(value).__name__


if __name__ == "__main__":

    source = """
a = 10
b = 20
c = a + b
print(c)
"""

    import ast

    tree = ast.parse(source)

    generator = ASTGenerator(tree)

    normalized_ast = generator.generate()

    import pprint

    pprint.pprint(
        normalized_ast,
        sort_dicts=False
    )
