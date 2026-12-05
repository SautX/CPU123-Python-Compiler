
"""
CPU123 Compiler - Semantic Analyzer

Performs semantic validation of the Python AST.

Checks:
    Undefined identifiers
    Variable initialization
    Scope management
    Function definitions
    Function parameters
    Supported built-in functions
    Data type compatibility
"""

import ast

from .symbol_table import SymbolTable, SymbolTableError
from .type_checker import TypeChecker, TypeCheckError


class SemanticError(Exception):
    """Raised when semantic analysis fails."""


class SemanticAnalyzer(ast.NodeVisitor):
    """Semantic analysis engine."""

    BUILTINS = {
        "print",
        "int",
        "float",
        "bool",
        "str",
    }

    def __init__(self):

        self.symbol_table = SymbolTable()
        self.type_checker = TypeChecker()

        self.errors = []
        self.current_function = None

    # ------------------------------------------------------
    # MAIN ANALYSIS
    # ------------------------------------------------------

    def analyze(self, tree: ast.AST) -> bool:
        """Perform complete semantic analysis."""

        self.errors.clear()

        if not isinstance(tree, ast.Module):
            raise SemanticError(
                "Semantic analyzer requires an ast.Module."
            )

        self.visit(tree)

        # Run type checking separately.
        try:
            self.type_checker.check(tree)

        except TypeCheckError as error:
            self.errors.extend(str(error).splitlines())

        if self.errors:
            raise SemanticError(
                "\n".join(self.errors)
            )

        return True

    # ------------------------------------------------------
    # ERROR HANDLING
    # ------------------------------------------------------

    def report_error(self, message, node=None):

        line = getattr(node, "lineno", None)

        if line is not None:
            message = f"Line {line}: {message}"

        self.errors.append(message)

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

        # Analyze the right-hand side first.
        self.visit(node.value)

        data_type = self.type_checker.infer_type(
            node.value
        )

        for target in node.targets:
            self._assign_target(
                target,
                data_type,
                node.value
            )

    def visit_AnnAssign(self, node):

        if node.value is not None:
            self.visit(node.value)

        annotation = self.type_checker.annotation_type(
            node.annotation
        )

        data_type = (
            self.type_checker.infer_type(node.value)
            if node.value is not None
            else annotation
        )

        self._assign_target(
            node.target,
            annotation if annotation != "unknown" else data_type,
            node.value
        )

    def _assign_target(self, target, data_type, value):

        if isinstance(target, ast.Name):

            name = target.id

            existing = self.symbol_table.lookup(
                name,
                current_only=True
            )

            try:
                if existing is None:

                    self.symbol_table.define(
                        name=name,
                        data_type=data_type,
                        value=(
                            value.value
                            if isinstance(value, ast.Constant)
                            else None
                        ),
                        initialized=True
                    )

                else:

                    self.symbol_table.update(
                        name=name,
                        data_type=data_type,
                        initialized=True
                    )

            except SymbolTableError as error:
                self.report_error(str(error), target)

        elif isinstance(target, (ast.Tuple, ast.List)):

            self.report_error(
                "Tuple and list unpacking is not supported.",
                target
            )

        else:
            self.report_error(
                f"Unsupported assignment target: "
                f"{type(target).__name__}",
                target
            )

    # ------------------------------------------------------
    # VARIABLE ACCESS
    # ------------------------------------------------------

    def visit_Name(self, node):

        if isinstance(node.ctx, ast.Load):

            symbol = self.symbol_table.lookup(node.id)

            if symbol is None:

                self.report_error(
                    f"Undefined variable '{node.id}'.",
                    node
                )

            elif not symbol.initialized:

                self.report_error(
                    f"Variable '{node.id}' "
                    "used before initialization.",
                    node
                )

    # ------------------------------------------------------
    # EXPRESSIONS
    # ------------------------------------------------------

    def visit_BinOp(self, node):

        self.visit(node.left)
        self.visit(node.right)

    def visit_UnaryOp(self, node):

        self.visit(node.operand)

    def visit_Compare(self, node):

        self.visit(node.left)

        for comparator in node.comparators:
            self.visit(comparator)

    def visit_BoolOp(self, node):

        for value in node.values:
            self.visit(value)

    # ------------------------------------------------------
    # FUNCTION CALLS
    # ------------------------------------------------------

    def visit_Call(self, node):

        if isinstance(node.func, ast.Name):

            function_name = node.func.id

            if function_name not in self.BUILTINS:

                symbol = self.symbol_table.lookup(
                    function_name
                )

                if symbol is None or symbol.data_type != "function":
                    self.report_error(
                        f"Unknown function '{function_name}'.",
                        node
                    )

        else:
            self.report_error(
                "Only direct function calls are supported.",
                node
            )

        for argument in node.args:
            self.visit(argument)

        for keyword in node.keywords:
            self.visit(keyword.value)

    # ------------------------------------------------------
    # FUNCTION DEFINITIONS
    # ------------------------------------------------------

    def visit_FunctionDef(self, node):

        if self.symbol_table.lookup(
            node.name,
            current_only=True
        ) is not None:

            self.report_error(
                f"Function '{node.name}' already defined.",
                node
            )
            return

        try:
            self.symbol_table.define(
                name=node.name,
                data_type="function",
                initialized=True
            )

        except SymbolTableError as error:
            self.report_error(str(error), node)
            return

        previous_function = self.current_function
        self.current_function = node.name

        self.symbol_table.enter_scope(node.name)

        for argument in node.args.args:

            argument_type = (
                self.type_checker.annotation_type(
                    argument.annotation
                )
                if argument.annotation else "unknown"
            )

            try:
                self.symbol_table.define(
                    name=argument.arg,
                    data_type=argument_type,
                    initialized=True
                )

            except SymbolTableError as error:
                self.report_error(str(error), argument)

        for statement in node.body:
            self.visit(statement)

        self.symbol_table.exit_scope()

        self.current_function = previous_function

    # ------------------------------------------------------
    # RETURN
    # ------------------------------------------------------

    def visit_Return(self, node):

        if self.current_function is None:

            self.report_error(
                "'return' outside function.",
                node
            )
            return

        if node.value is not None:
            self.visit(node.value)

    # ------------------------------------------------------
    # CONTROL FLOW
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

    def visit_For(self, node):

        self.visit(node.iter)

        if isinstance(node.target, ast.Name):

            try:
                self.symbol_table.define(
                    name=node.target.id,
                    data_type="unknown",
                    initialized=True
                )

            except SymbolTableError:
                self.symbol_table.update(
                    node.target.id,
                    initialized=True
                )

        else:
            self.report_error(
                "Unsupported for-loop target.",
                node.target
            )

        for statement in node.body:
            self.visit(statement)

        for statement in node.orelse:
            self.visit(statement)

    # ------------------------------------------------------
    # OUTPUT
    # ------------------------------------------------------

    def display_errors(self):

        if not self.errors:
            print("[PASS] No semantic errors.")
            return

        print("\nSEMANTIC ERRORS")
        print("=" * 50)

        for error in self.errors:
            print("[ERROR]", error)

    def display_symbol_table(self):
        self.symbol_table.display()


if __name__ == "__main__":

    source = """
a = 10
b = 20
c = a + b

print(c)
"""

    tree = ast.parse(source)

    analyzer = SemanticAnalyzer()

    try:
        analyzer.analyze(tree)

        print("[PASS] Semantic analysis successful.")

        analyzer.display_symbol_table()

    except SemanticError as error:

        print("[FAIL] Semantic analysis failed.")
        print(error)
