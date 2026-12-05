
"""
===============================================================
CPU123 PYTHON COMPILER
INTERMEDIATE REPRESENTATION GENERATOR
===============================================================

File:
    intermediate/ir_generator.py

Purpose:
    Convert Python Abstract Syntax Tree (AST) into
    CPU123 Intermediate Representation (IR).

Features:
    1. Integer arithmetic
    2. Floating-point arithmetic
    3. Boolean operations
    4. Bitwise operations
    5. Comparison operations
    6. Unary operations
    7. Variable assignments
    8. Augmented assignments
    9. If / Else statements
    10. Nested conditional statements
    11. While loops
    12. For loops using range()
    13. Nested loops
    14. Break and Continue
    15. Function definitions
    16. Function calls
    17. Function parameters
    18. Return statements
    19. Type conversions
    20. Print operations
    21. Chained comparisons
    22. Conditional expressions
    23. Three-address code generation

Architecture:
    Python AST
        |
        v
    IR Generator
        |
        v
    IRProgram
        |
        v
    Three Address Code
        |
        v
    IR Optimizer
        |
        v
    CPU123 Backend

Note:
    This implements a supported subset of Python.
    It is not a complete Python implementation.

===============================================================
"""

import ast

from typing import Dict, Optional, List, Tuple, Any

from .ir import IRProgram

from .ir_instruction import (
    Operand,
    OperandKind,
    IROpcode,
    IRType
)


# =============================================================
# EXCEPTIONS
# =============================================================

class IRGenerationError(Exception):
    """Raised when IR generation fails."""


# =============================================================
# IR GENERATOR
# =============================================================

class IRGenerator(ast.NodeVisitor):
    """
    Converts Python AST into CPU123 intermediate instructions.
    """

    # ---------------------------------------------------------
    # OPERATOR MAPPING
    # ---------------------------------------------------------

    BINARY_OPERATORS = {

        ast.Add: IROpcode.ADD,
        ast.Sub: IROpcode.SUB,
        ast.Mult: IROpcode.MUL,
        ast.Div: IROpcode.DIV,
        ast.FloorDiv: IROpcode.FLOOR_DIV,
        ast.Mod: IROpcode.MOD,
        ast.Pow: IROpcode.POW,

        ast.BitAnd: IROpcode.BIT_AND,
        ast.BitOr: IROpcode.BIT_OR,
        ast.BitXor: IROpcode.BIT_XOR,

        ast.LShift: IROpcode.SHL,
        ast.RShift: IROpcode.SHR,
    }

    UNARY_OPERATORS = {

        ast.USub: IROpcode.NEG,
        ast.UAdd: IROpcode.POS,
        ast.Not: IROpcode.NOT,
        ast.Invert: IROpcode.BIT_NOT,
    }

    COMPARISON_OPERATORS = {

        ast.Eq: IROpcode.CMP_EQ,
        ast.NotEq: IROpcode.CMP_NE,
        ast.Lt: IROpcode.CMP_LT,
        ast.LtE: IROpcode.CMP_LE,
        ast.Gt: IROpcode.CMP_GT,
        ast.GtE: IROpcode.CMP_GE,
    }

    NUMERIC_TYPES = {
        IRType.INT,
        IRType.FLOAT,
    }

    # ---------------------------------------------------------
    # INITIALIZATION
    # ---------------------------------------------------------

    def __init__(self):

        self.program = IRProgram()

        # Variable type information.
        self.variable_types: Dict[str, IRType] = {}

        # Current function.
        self.current_function: Optional[str] = None

        # Nested loop information.
        # Each item contains:
        #   break_target
        #   continue_target
        self.loop_stack: List[Dict[str, str]] = []

        # Function signatures.
        self.function_signatures = {}

        # Function return type.
        self.function_return_types = {}

    # =========================================================
    # MAIN ENTRY POINT
    # =========================================================

    def generate(self, tree):
        """
        Generate IR from Python source or AST.

        Arguments:
            tree: Python source string or ast.Module

        Returns:
            IRProgram
        """

        if isinstance(tree, str):

            try:
                tree = ast.parse(tree)

            except SyntaxError as error:

                raise IRGenerationError(
                    f"Python syntax error: {error}"
                ) from error

        if not isinstance(tree, ast.Module):

            raise IRGenerationError(
                "Expected Python ast.Module."
            )

        # Reset generator state.
        self.program.clear()

        self.variable_types.clear()

        self.loop_stack.clear()

        self.function_signatures.clear()

        self.function_return_types.clear()

        self.current_function = None

        # Collect function information before generating
        # instructions. This permits forward function references.
        self._collect_function_signatures(tree)

        # Generate IR.
        for statement in tree.body:

            self.visit(statement)

        # Validate branch labels.
        self.program.validate()

        return self.program

    # =========================================================
    # FUNCTION SIGNATURE COLLECTION
    # =========================================================

    def _collect_function_signatures(self, tree):
        """
        Collect top-level function declarations.

        Nested functions and advanced argument conventions
        are not supported in this initial implementation.
        """

        for node in tree.body:

            if not isinstance(node, ast.FunctionDef):
                continue

            if node.name in self.function_signatures:

                raise IRGenerationError(
                    f"Duplicate function definition: {node.name}"
                )

            if node.decorator_list:

                raise IRGenerationError(
                    f"Decorators are not supported: {node.name}"
                )

            if node.args.vararg or node.args.kwarg:

                raise IRGenerationError(
                    f"Variable arguments are unsupported: {node.name}"
                )

            if node.args.kwonlyargs:

                raise IRGenerationError(
                    f"Keyword-only arguments are unsupported: {node.name}"
                )

            if node.args.posonlyargs:

                raise IRGenerationError(
                    f"Positional-only arguments are unsupported: {node.name}"
                )

            if node.args.defaults:

                raise IRGenerationError(
                    f"Default arguments are unsupported: {node.name}"
                )

            if node.args.kw_defaults and any(
                value is not None for value in node.args.kw_defaults
            ):

                raise IRGenerationError(
                    f"Default keyword arguments are unsupported: {node.name}"
                )

            parameters = []

            for argument in node.args.args:

                parameters.append({
                    "name": argument.arg,
                    "type": self.annotation_to_type(
                        argument.annotation
                    )
                })

            return_type = self.annotation_to_type(
                node.returns
            )

            self.function_signatures[node.name] = {
                "parameters": parameters,
                "return_type": return_type,
                "label": f"FUNC_{node.name}"
            }

            self.function_return_types[node.name] = return_type

            self.program.functions[node.name] = {
                "parameters": [
                    parameter["name"]
                    for parameter in parameters
                ],
                "return_type": return_type.value,
                "label": f"FUNC_{node.name}"
            }

    # =========================================================
    # BASIC HELPERS
    # =========================================================

    def _storage_name(self, name: str) -> str:
        """
        Return scope-qualified variable name.

        Global:
            total

        Function local:
            calculate::total
        """

        if self.current_function is not None:

            return f"{self.current_function}::{name}"

        return name

    def variable(self, name: str) -> Operand:
        """Create a variable operand."""

        storage_name = self._storage_name(name)

        dtype = self.variable_types.get(
            storage_name,
            IRType.UNKNOWN
        )

        return Operand.variable(
            storage_name,
            dtype
        )

    def temporary(self, dtype=IRType.UNKNOWN) -> Operand:
        """Generate a new temporary operand."""

        return self.program.new_temp(dtype)

    def constant(self, value) -> Operand:
        """Generate a constant operand."""

        return Operand.constant(value)

    def new_label(self, prefix="L") -> str:
        """Generate a unique label."""

        return self.program.new_label(prefix)

    def emit_label(self, label):
        """Emit an IR label."""

        return self.program.emit_label(label)

    def emit(
        self,
        opcode,
        dest=None,
        args=(),
        target=None,
        dtype=IRType.UNKNOWN,
        node=None,
        metadata=None
    ):
        """
        Emit an intermediate instruction.

        All instructions pass through this helper so source
        line and metadata are preserved consistently.
        """

        return self.program.emit(
            opcode=opcode,
            dest=dest,
            args=tuple(args),
            target=target,
            result_type=dtype,
            line=getattr(node, "lineno", None),
            metadata=metadata or {}
        )

    # =========================================================
    # DATA TYPE UTILITIES
    # =========================================================

    @staticmethod
    def annotation_to_type(annotation):
        """Convert Python type annotations into IRType."""

        if annotation is None:

            return IRType.UNKNOWN

        if isinstance(annotation, ast.Name):

            mapping = {

                "int": IRType.INT,
                "float": IRType.FLOAT,
                "bool": IRType.BOOL,
                "str": IRType.STRING,
            }

            return mapping.get(
                annotation.id,
                IRType.UNKNOWN
            )

        if isinstance(annotation, ast.Constant):

            if annotation.value is None:
                return IRType.VOID

        return IRType.UNKNOWN

    def infer_type(self, node) -> IRType:
        """Infer the intermediate data type of an AST node."""

        if node is None:
            return IRType.VOID

        # -----------------------------------------------------
        # CONSTANT
        # -----------------------------------------------------

        if isinstance(node, ast.Constant):

            if isinstance(node.value, bool):
                return IRType.BOOL

            if isinstance(node.value, int):
                return IRType.INT

            if isinstance(node.value, float):
                return IRType.FLOAT

            if isinstance(node.value, str):
                return IRType.STRING

            if node.value is None:
                return IRType.VOID

            return IRType.UNKNOWN

        # -----------------------------------------------------
        # VARIABLE
        # -----------------------------------------------------

        if isinstance(node, ast.Name):

            storage_name = self._storage_name(node.id)

            return self.variable_types.get(
                storage_name,
                IRType.UNKNOWN
            )

        # -----------------------------------------------------
        # BINARY OPERATION
        # -----------------------------------------------------

        if isinstance(node, ast.BinOp):

            left = self.infer_type(node.left)

            right = self.infer_type(node.right)

            if isinstance(node.op, ast.Div):

                return IRType.FLOAT

            if (
                left == IRType.FLOAT
                or right == IRType.FLOAT
            ):

                return IRType.FLOAT

            if (
                left == IRType.INT
                and right == IRType.INT
            ):

                return IRType.INT

            return IRType.UNKNOWN

        # -----------------------------------------------------
        # UNARY OPERATION
        # -----------------------------------------------------

        if isinstance(node, ast.UnaryOp):

            if isinstance(node.op, ast.Not):

                return IRType.BOOL

            if isinstance(node.op, ast.Invert):

                return IRType.INT

            return self.infer_type(node.operand)

        # -----------------------------------------------------
        # COMPARISON
        # -----------------------------------------------------

        if isinstance(node, (ast.Compare, ast.BoolOp)):

            return IRType.BOOL

        # -----------------------------------------------------
        # CONDITIONAL EXPRESSION
        # -----------------------------------------------------

        if isinstance(node, ast.IfExp):

            left = self.infer_type(node.body)

            right = self.infer_type(node.orelse)

            if left == right:
                return left

            if (
                left in self.NUMERIC_TYPES
                and right in self.NUMERIC_TYPES
            ):

                return IRType.FLOAT

            return IRType.UNKNOWN

        # -----------------------------------------------------
        # FUNCTION CALL
        # -----------------------------------------------------

        if isinstance(node, ast.Call):

            if isinstance(node.func, ast.Name):

                name = node.func.id

                builtin_types = {

                    "int": IRType.INT,
                    "float": IRType.FLOAT,
                    "bool": IRType.BOOL,
                    "str": IRType.STRING,
                    "print": IRType.VOID,
                }

                if name in builtin_types:

                    return builtin_types[name]

                if name in self.function_return_types:

                    return self.function_return_types[name]

        return IRType.UNKNOWN

    # =========================================================
    # TYPE CONVERSION
    # =========================================================

    def convert_operand(
        self,
        operand: Operand,
        target_type: IRType,
        node=None
    ) -> Operand:
        """
        Generate explicit IR conversions where required.
        """

        source_type = operand.data_type

        if source_type == target_type:

            return operand

        if source_type == IRType.UNKNOWN:

            return operand

        # INT -> FLOAT
        if (
            source_type == IRType.INT
            and target_type == IRType.FLOAT
        ):

            result = self.temporary(IRType.FLOAT)

            self.emit(
                IROpcode.INT_TO_FLOAT,
                dest=result,
                args=(operand,),
                dtype=IRType.FLOAT,
                node=node
            )

            return result

        # FLOAT -> INT
        if (
            source_type == IRType.FLOAT
            and target_type == IRType.INT
        ):

            result = self.temporary(IRType.INT)

            self.emit(
                IROpcode.FLOAT_TO_INT,
                dest=result,
                args=(operand,),
                dtype=IRType.INT,
                node=node
            )

            return result

        # BOOL -> INT
        if (
            source_type == IRType.BOOL
            and target_type == IRType.INT
        ):

            result = self.temporary(IRType.INT)

            self.emit(
                IROpcode.BOOL_TO_INT,
                dest=result,
                args=(operand,),
                dtype=IRType.INT,
                node=node
            )

            return result

        raise IRGenerationError(
            f"Unsupported conversion: "
            f"{source_type.value} -> {target_type.value}"
        )

    # =========================================================
    # NUMERIC TYPE PROMOTION
    # =========================================================

    def promote_numeric_operands(
        self,
        left,
        right,
        node=None
    ) -> Tuple[Operand, Operand, IRType]:
        """Promote mixed integer/float operands."""

        left_type = left.data_type

        right_type = right.data_type

        if (
            left_type not in self.NUMERIC_TYPES
            and left_type != IRType.UNKNOWN
        ):

            raise IRGenerationError(
                f"Invalid numeric operand type: {left_type.value}"
            )

        if (
            right_type not in self.NUMERIC_TYPES
            and right_type != IRType.UNKNOWN
        ):

            raise IRGenerationError(
                f"Invalid numeric operand type: {right_type.value}"
            )

        if (
            left_type == IRType.FLOAT
            or right_type == IRType.FLOAT
        ):

            result_type = IRType.FLOAT

            left = self.convert_operand(
                left,
                IRType.FLOAT,
                node
            )

            right = self.convert_operand(
                right,
                IRType.FLOAT,
                node
            )

        elif (
            left_type == IRType.INT
            and right_type == IRType.INT
        ):

            result_type = IRType.INT

        else:

            result_type = IRType.UNKNOWN

        return left, right, result_type

    # =========================================================
    # MODULE
    # =========================================================

    def visit_Module(self, node):

        for statement in node.body:

            self.visit(statement)

    # =========================================================
    # CONSTANTS
    # =========================================================

    def visit_Constant(self, node):

        return self.constant(node.value)

    # =========================================================
    # VARIABLES
    # =========================================================

    def visit_Name(self, node):

        return self.variable(node.id)

    # =========================================================
    # ASSIGNMENT
    # =========================================================

    def visit_Assign(self, node):
        """Handle simple variable assignment."""

        if len(node.targets) != 1:

            raise IRGenerationError(
                "Multiple assignment targets are unsupported."
            )

        target = node.targets[0]

        if not isinstance(target, ast.Name):

            raise IRGenerationError(
                "Only simple variable assignments are supported."
            )

        source = self.visit(node.value)

        dtype = source.data_type

        storage_name = self._storage_name(target.id)

        self.variable_types[storage_name] = dtype

        destination = self.variable(target.id)

        self.emit(
            IROpcode.MOV,
            dest=destination,
            args=(source,),
            dtype=dtype,
            node=node
        )

    def visit_AnnAssign(self, node):
        """Handle annotated variable assignments."""

        if not isinstance(node.target, ast.Name):

            raise IRGenerationError(
                "Annotated assignments require a variable target."
            )

        target_name = node.target.id

        storage_name = self._storage_name(target_name)

        declared_type = self.annotation_to_type(
            node.annotation
        )

        if declared_type == IRType.UNKNOWN:

            raise IRGenerationError(
                f"Unsupported type annotation for '{target_name}'."
            )

        if node.value is None:

            self.variable_types[storage_name] = declared_type

            return

        source = self.visit(node.value)

        source = self.convert_operand(
            source,
            declared_type,
            node
        )

        self.variable_types[storage_name] = declared_type

        self.emit(
            IROpcode.MOV,
            dest=self.variable(target_name),
            args=(source,),
            dtype=declared_type,
            node=node
        )

    # =========================================================
    # AUGMENTED ASSIGNMENT
    # =========================================================

    def visit_AugAssign(self, node):

        if not isinstance(node.target, ast.Name):

            raise IRGenerationError(
                "Augmented assignment requires a variable."
            )

        name = node.target.id

        storage_name = self._storage_name(name)

        if storage_name not in self.variable_types:

            raise IRGenerationError(
                f"Unknown variable in augmented assignment: {name}"
            )

        left = self.variable(name)

        right = self.visit(node.value)

        opcode = self.BINARY_OPERATORS.get(
            type(node.op)
        )

        if opcode is None:

            raise IRGenerationError(
                f"Unsupported augmented operator: "
                f"{type(node.op).__name__}"
            )

        if isinstance(node.op, (
            ast.BitAnd,
            ast.BitOr,
            ast.BitXor,
            ast.LShift,
            ast.RShift
        )):

            result_type = IRType.INT

            if left.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Bitwise operations require integer operands."
                )

            if right.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Bitwise operations require integer operands."
                )

        else:

            left, right, result_type = (
                self.promote_numeric_operands(
                    left,
                    right,
                    node
                )
            )

            if isinstance(node.op, ast.Div):

                result_type = IRType.FLOAT

        destination = self.temporary(result_type)

        self.emit(
            opcode,
            dest=destination,
            args=(left, right),
            dtype=result_type,
            node=node
        )

        self.variable_types[storage_name] = result_type

        self.emit(
            IROpcode.MOV,
            dest=self.variable(name),
            args=(destination,),
            dtype=result_type,
            node=node
        )

    # =========================================================
    # BINARY OPERATIONS
    # =========================================================

    def visit_BinOp(self, node):

        left = self.visit(node.left)

        right = self.visit(node.right)

        opcode = self.BINARY_OPERATORS.get(
            type(node.op)
        )

        if opcode is None:

            raise IRGenerationError(
                f"Unsupported binary operator: "
                f"{type(node.op).__name__}"
            )

        # Bitwise operations.
        if isinstance(node.op, (
            ast.BitAnd,
            ast.BitOr,
            ast.BitXor,
            ast.LShift,
            ast.RShift
        )):

            if left.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Bitwise operations require integers."
                )

            if right.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Bitwise operations require integers."
                )

            result_type = IRType.INT

        else:

            left, right, result_type = (
                self.promote_numeric_operands(
                    left,
                    right,
                    node
                )
            )

            if isinstance(node.op, ast.Div):

                result_type = IRType.FLOAT

        destination = self.temporary(result_type)

        self.emit(
            opcode,
            dest=destination,
            args=(left, right),
            dtype=result_type,
            node=node
        )

        return destination

    # =========================================================
    # UNARY OPERATIONS
    # =========================================================

    def visit_UnaryOp(self, node):

        operand = self.visit(node.operand)

        opcode = self.UNARY_OPERATORS.get(
            type(node.op)
        )

        if opcode is None:

            raise IRGenerationError(
                f"Unsupported unary operator: "
                f"{type(node.op).__name__}"
            )

        if isinstance(node.op, ast.Not):

            result_type = IRType.BOOL

        elif isinstance(node.op, ast.Invert):

            if operand.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Bitwise NOT requires an integer."
                )

            result_type = IRType.INT

        else:

            if operand.data_type not in self.NUMERIC_TYPES and (
                operand.data_type != IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "Unary arithmetic requires numeric operands."
                )

            result_type = operand.data_type

        destination = self.temporary(result_type)

        self.emit(
            opcode,
            dest=destination,
            args=(operand,),
            dtype=result_type,
            node=node
        )

        return destination

    # =========================================================
    # COMPARISON OPERATIONS
    # =========================================================

    def visit_Compare(self, node):
        """
        Handle comparisons.

        Single comparisons:
            a < b

        Chained comparisons:
            a < b < c

        Chained comparisons use short-circuit control flow.
        """

        if not node.ops:

            raise IRGenerationError(
                "Comparison has no operators."
            )

        if len(node.ops) != len(node.comparators):

            raise IRGenerationError(
                "Invalid comparison expression."
            )

        left = self.visit(node.left)

        # Single comparison.
        if len(node.ops) == 1:

            right = self.visit(node.comparators[0])

            opcode = self.COMPARISON_OPERATORS.get(
                type(node.ops[0])
            )

            if opcode is None:

                raise IRGenerationError(
                    f"Unsupported comparison: "
                    f"{type(node.ops[0]).__name__}"
                )

            if (
                left.data_type in self.NUMERIC_TYPES
                and right.data_type in self.NUMERIC_TYPES
            ):

                left, right, _ = (
                    self.promote_numeric_operands(
                        left,
                        right,
                        node
                    )
                )

            elif (
                left.data_type != right.data_type
                and IRType.UNKNOWN not in (
                    left.data_type,
                    right.data_type
                )
            ):

                raise IRGenerationError(
                    "Incompatible comparison operand types."
                )

            destination = self.temporary(IRType.BOOL)

            self.emit(
                opcode,
                dest=destination,
                args=(left, right),
                dtype=IRType.BOOL,
                node=node
            )

            return destination

        # Chained comparison.
        false_label = self.new_label("CMP_FALSE")

        end_label = self.new_label("CMP_END")

        result = self.temporary(IRType.BOOL)

        for operator, comparator in zip(
            node.ops,
            node.comparators
        ):

            right = self.visit(comparator)

            opcode = self.COMPARISON_OPERATORS.get(
                type(operator)
            )

            if opcode is None:

                raise IRGenerationError(
                    f"Unsupported comparison: "
                    f"{type(operator).__name__}"
                )

            comparison = self.temporary(IRType.BOOL)

            self.emit(
                opcode,
                dest=comparison,
                args=(left, right),
                dtype=IRType.BOOL,
                node=node
            )

            self.emit(
                IROpcode.BRANCH_FALSE,
                args=(comparison,),
                target=false_label,
                node=node
            )

            left = right

        self.emit(
            IROpcode.MOV,
            dest=result,
            args=(self.constant(True),),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit(
            IROpcode.JUMP,
            target=end_label,
            node=node
        )

        self.emit_label(false_label)

        self.emit(
            IROpcode.MOV,
            dest=result,
            args=(self.constant(False),),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit_label(end_label)

        return result

    # =========================================================
    # BOOLEAN EXPRESSIONS
    # =========================================================

    def visit_BoolOp(self, node):
        """
        Generate short-circuit Boolean expressions.

        AND:
            Stop when a condition is false.

        OR:
            Stop when a condition is true.

        These operations produce Boolean results in this
        compiler's initial language subset.
        """

        if not node.values:

            raise IRGenerationError(
                "Empty Boolean expression."
            )

        if len(node.values) == 1:

            return self.visit(node.values[0])

        result = self.temporary(IRType.BOOL)

        end_label = self.new_label("BOOL_END")

        if isinstance(node.op, ast.And):

            false_label = self.new_label("BOOL_FALSE")

            for value_node in node.values:

                value = self.visit(value_node)

                self.emit(
                    IROpcode.BRANCH_FALSE,
                    args=(value,),
                    target=false_label,
                    node=node
                )

            self.emit(
                IROpcode.MOV,
                dest=result,
                args=(self.constant(True),),
                dtype=IRType.BOOL,
                node=node
            )

            self.emit(
                IROpcode.JUMP,
                target=end_label,
                node=node
            )

            self.emit_label(false_label)

            self.emit(
                IROpcode.MOV,
                dest=result,
                args=(self.constant(False),),
                dtype=IRType.BOOL,
                node=node
            )

        elif isinstance(node.op, ast.Or):

            true_label = self.new_label("BOOL_TRUE")

            for value_node in node.values:

                value = self.visit(value_node)

                self.emit(
                    IROpcode.BRANCH_TRUE,
                    args=(value,),
                    target=true_label,
                    node=node
                )

            self.emit(
                IROpcode.MOV,
                dest=result,
                args=(self.constant(False),),
                dtype=IRType.BOOL,
                node=node
            )

            self.emit(
                IROpcode.JUMP,
                target=end_label,
                node=node
            )

            self.emit_label(true_label)

            self.emit(
                IROpcode.MOV,
                dest=result,
                args=(self.constant(True),),
                dtype=IRType.BOOL,
                node=node
            )

        else:

            raise IRGenerationError(
                "Unsupported Boolean operation."
            )

        self.emit_label(end_label)

        return result

    # =========================================================
    # CONDITIONAL EXPRESSION
    # =========================================================

    def visit_IfExp(self, node):
        """
        Handle:

            result = a if condition else b
        """

        condition = self.visit(node.test)

        false_label = self.new_label("TERNARY_FALSE")

        end_label = self.new_label("TERNARY_END")

        result_type = self.infer_type(node)

        result = self.temporary(result_type)

        self.emit(
            IROpcode.BRANCH_FALSE,
            args=(condition,),
            target=false_label,
            node=node
        )

        true_value = self.visit(node.body)

        if result_type != IRType.UNKNOWN:

            true_value = self.convert_operand(
                true_value,
                result_type,
                node
            )

        self.emit(
            IROpcode.MOV,
            dest=result,
            args=(true_value,),
            dtype=result_type,
            node=node
        )

        self.emit(
            IROpcode.JUMP,
            target=end_label,
            node=node
        )

        self.emit_label(false_label)

        false_value = self.visit(node.orelse)

        if result_type != IRType.UNKNOWN:

            false_value = self.convert_operand(
                false_value,
                result_type,
                node
            )

        self.emit(
            IROpcode.MOV,
            dest=result,
            args=(false_value,),
            dtype=result_type,
            node=node
        )

        self.emit_label(end_label)

        return result

    # =========================================================
    # IF / ELSE STATEMENTS
    # =========================================================

    def visit_If(self, node):
        """
        Handle:

            if condition:
                ...
            else:
                ...
        """

        condition = self.visit(node.test)

        else_label = self.new_label("IF_ELSE")

        end_label = self.new_label("IF_END")

        self.emit(
            IROpcode.BRANCH_FALSE,
            args=(condition,),
            target=else_label,
            node=node
        )

        # IF body.
        for statement in node.body:

            self.visit(statement)

        if node.orelse:

            self.emit(
                IROpcode.JUMP,
                target=end_label,
                node=node
            )

        self.emit_label(else_label)

        # ELSE body.
        for statement in node.orelse:

            self.visit(statement)

        self.emit_label(end_label)

    # =========================================================
    # WHILE LOOP
    # =========================================================

    def visit_While(self, node):
        """
        Generate a while loop.

        Loop else is supported:
            while condition:
                ...
            else:
                ...

        Break skips the else body.
        """

        condition_label = self.new_label("WHILE")

        natural_end_label = self.new_label("WHILE_NATURAL_END")

        break_end_label = self.new_label("WHILE_BREAK_END")

        self.emit_label(condition_label)

        condition = self.visit(node.test)

        self.emit(
            IROpcode.BRANCH_FALSE,
            args=(condition,),
            target=natural_end_label,
            node=node
        )

        self.loop_stack.append({
            "break_target": break_end_label,
            "continue_target": condition_label
        })

        for statement in node.body:

            self.visit(statement)

        self.loop_stack.pop()

        self.emit(
            IROpcode.JUMP,
            target=condition_label,
            node=node
        )

        # Reaching this block naturally executes loop else.
        self.emit_label(natural_end_label)

        for statement in node.orelse:

            self.visit(statement)

        # BREAK jumps directly here.
        self.emit_label(break_end_label)

    # =========================================================
    # FOR LOOP USING RANGE
    # =========================================================

    def visit_For(self, node):
        """
        Handle:

            for i in range(stop):
                ...

            for i in range(start, stop):
                ...

            for i in range(start, stop, step):
                ...

        Supports:
            Positive step
            Negative step
            Dynamic step
            Nested range loops
            Break
            Continue
            Loop else

        A CPU123 runtime helper is emitted for a dynamic
        zero-step error.
        """

        if not isinstance(node.target, ast.Name):

            raise IRGenerationError(
                "For-loop target must be a simple variable."
            )

        if not (
            isinstance(node.iter, ast.Call)
            and isinstance(node.iter.func, ast.Name)
            and node.iter.func.id == "range"
        ):

            raise IRGenerationError(
                "Only range() for-loops are supported."
            )

        if node.iter.keywords:

            raise IRGenerationError(
                "Keyword arguments in range() are unsupported."
            )

        arguments = node.iter.args

        if not 1 <= len(arguments) <= 3:

            raise IRGenerationError(
                "range() requires 1, 2 or 3 arguments."
            )

        # Evaluate range arguments exactly once.
        evaluated = [
            self.visit(argument)
            for argument in arguments
        ]

        for operand in evaluated:

            if operand.data_type not in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                raise IRGenerationError(
                    "range() arguments must be integers."
                )

        if len(evaluated) == 1:

            start = self.constant(0)

            stop = evaluated[0]

            step = self.constant(1)

        elif len(evaluated) == 2:

            start, stop = evaluated

            step = self.constant(1)

        else:

            start, stop, step = evaluated

        # Statically detect zero step.
        if (
            step.is_constant()
            and step.value == 0
        ):

            raise IRGenerationError(
                "range() arg 3 must not be zero."
            )

        # Loop variable.
        variable_name = node.target.id

        storage_name = self._storage_name(
            variable_name
        )

        self.variable_types[storage_name] = IRType.INT

        loop_variable = self.variable(
            variable_name
        )

        self.emit(
            IROpcode.MOV,
            dest=loop_variable,
            args=(start,),
            dtype=IRType.INT,
            node=node
        )

        # Create loop labels.
        condition_label = self.new_label("FOR")

        positive_label = self.new_label("FOR_POSITIVE")

        negative_label = self.new_label("FOR_NEGATIVE")

        body_label = self.new_label("FOR_BODY")

        increment_label = self.new_label("FOR_INCREMENT")

        natural_end_label = self.new_label("FOR_NATURAL_END")

        break_end_label = self.new_label("FOR_BREAK_END")

        # -----------------------------------------------------
        # CONDITION
        # -----------------------------------------------------

        self.emit_label(condition_label)

        positive = self.temporary(IRType.BOOL)

        self.emit(
            IROpcode.CMP_GT,
            dest=positive,
            args=(step, self.constant(0)),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit(
            IROpcode.BRANCH_TRUE,
            args=(positive,),
            target=positive_label,
            node=node
        )

        # Check for a negative step.
        negative = self.temporary(IRType.BOOL)

        self.emit(
            IROpcode.CMP_LT,
            dest=negative,
            args=(step, self.constant(0)),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit(
            IROpcode.BRANCH_TRUE,
            args=(negative,),
            target=negative_label,
            node=node
        )

        # Dynamic zero-step error.
        # The backend/runtime must implement this helper.
        self.emit(
            IROpcode.CALL,
            args=(
                self.constant(
                    "__cpu123_raise_range_step_zero__"
                ),
            ),
            node=node,
            metadata={
                "runtime_helper": True,
                "exception": "ValueError"
            }
        )

        self.emit(
            IROpcode.JUMP,
            target=break_end_label,
            node=node
        )

        # -----------------------------------------------------
        # POSITIVE STEP: variable < stop
        # -----------------------------------------------------

        self.emit_label(positive_label)

        ascending = self.temporary(IRType.BOOL)

        self.emit(
            IROpcode.CMP_LT,
            dest=ascending,
            args=(loop_variable, stop),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit(
            IROpcode.BRANCH_FALSE,
            args=(ascending,),
            target=natural_end_label,
            node=node
        )

        self.emit(
            IROpcode.JUMP,
            target=body_label,
            node=node
        )

        # -----------------------------------------------------
        # NEGATIVE STEP: variable > stop
        # -----------------------------------------------------

        self.emit_label(negative_label)

        descending = self.temporary(IRType.BOOL)

        self.emit(
            IROpcode.CMP_GT,
            dest=descending,
            args=(loop_variable, stop),
            dtype=IRType.BOOL,
            node=node
        )

        self.emit(
            IROpcode.BRANCH_FALSE,
            args=(descending,),
            target=natural_end_label,
            node=node
        )

        self.emit(
            IROpcode.JUMP,
            target=body_label,
            node=node
        )

        # -----------------------------------------------------
        # LOOP BODY
        # -----------------------------------------------------

        self.emit_label(body_label)

        self.loop_stack.append({

            "break_target": break_end_label,

            # Continue must execute the increment first.
            "continue_target": increment_label
        })

        for statement in node.body:

            self.visit(statement)

        self.loop_stack.pop()

        # -----------------------------------------------------
        # INCREMENT
        # -----------------------------------------------------

        self.emit_label(increment_label)

        self.emit(
            IROpcode.ADD,
            dest=loop_variable,
            args=(loop_variable, step),
            dtype=IRType.INT,
            node=node
        )

        self.emit(
            IROpcode.JUMP,
            target=condition_label,
            node=node
        )

        # -----------------------------------------------------
        # LOOP ELSE
        # -----------------------------------------------------

        # Natural termination executes the else body.
        self.emit_label(natural_end_label)

        for statement in node.orelse:

            self.visit(statement)

        # BREAK bypasses the else body.
        self.emit_label(break_end_label)

    # =========================================================
    # BREAK
    # =========================================================

    def visit_Break(self, node):

        if not self.loop_stack:

            raise IRGenerationError(
                "'break' statement outside a loop."
            )

        target = self.loop_stack[-1]["break_target"]

        self.emit(
            IROpcode.JUMP,
            target=target,
            node=node
        )

    # =========================================================
    # CONTINUE
    # =========================================================

    def visit_Continue(self, node):

        if not self.loop_stack:

            raise IRGenerationError(
                "'continue' statement outside a loop."
            )

        target = self.loop_stack[-1]["continue_target"]

        self.emit(
            IROpcode.JUMP,
            target=target,
            node=node
        )

    # =========================================================
    # FUNCTION CALL
    # =========================================================

    def visit_Call(self, node):
        """
        Handle:
            print(value)
            int(value)
            float(value)
            bool(value)
            user_function(arguments)
        """

        if not isinstance(node.func, ast.Name):

            raise IRGenerationError(
                "Only direct function calls are supported."
            )

        if node.keywords:

            raise IRGenerationError(
                "Keyword arguments in function calls "
                "are not supported."
            )

        function_name = node.func.id

        arguments = [
            self.visit(argument)
            for argument in node.args
        ]

        # -----------------------------------------------------
        # PRINT
        # -----------------------------------------------------

        if function_name == "print":

            if len(arguments) != 1:

                raise IRGenerationError(
                    "Initial CPU123 PRINT supports exactly "
                    "one positional argument."
                )

            self.emit(
                IROpcode.PRINT,
                args=(arguments[0],),
                node=node
            )

            return self.constant(None)

        # -----------------------------------------------------
        # INT CONVERSION
        # -----------------------------------------------------

        if function_name == "int":

            if len(arguments) == 0:

                return self.constant(0)

            if len(arguments) != 1:

                raise IRGenerationError(
                    "int() supports zero or one argument."
                )

            operand = arguments[0]

            if operand.data_type in (
                IRType.INT,
                IRType.UNKNOWN
            ):

                if operand.data_type == IRType.INT:
                    return operand

            if operand.data_type == IRType.BOOL:

                result = self.temporary(IRType.INT)

                self.emit(
                    IROpcode.BOOL_TO_INT,
                    dest=result,
                    args=(operand,),
                    dtype=IRType.INT,
                    node=node
                )

                return result

            if operand.data_type == IRType.FLOAT:

                result = self.temporary(IRType.INT)

                self.emit(
                    IROpcode.FLOAT_TO_INT,
                    dest=result,
                    args=(operand,),
                    dtype=IRType.INT,
                    node=node
                )

                return result

            raise IRGenerationError(
                "Unsupported argument type for int()."
            )

        # -----------------------------------------------------
        # FLOAT CONVERSION
        # -----------------------------------------------------

        if function_name == "float":

            if len(arguments) == 0:

                return self.constant(0.0)

            if len(arguments) != 1:

                raise IRGenerationError(
                    "float() supports zero or one argument."
                )

            operand = arguments[0]

            if operand.data_type == IRType.FLOAT:

                return operand

            if operand.data_type == IRType.INT:

                result = self.temporary(IRType.FLOAT)

                self.emit(
                    IROpcode.INT_TO_FLOAT,
                    dest=result,
                    args=(operand,),
                    dtype=IRType.FLOAT,
                    node=node
                )

                return result

            if operand.data_type == IRType.BOOL:

                integer_result = self.temporary(IRType.INT)

                self.emit(
                    IROpcode.BOOL_TO_INT,
                    dest=integer_result,
                    args=(operand,),
                    dtype=IRType.INT,
                    node=node
                )

                float_result = self.temporary(IRType.FLOAT)

                self.emit(
                    IROpcode.INT_TO_FLOAT,
                    dest=float_result,
                    args=(integer_result,),
                    dtype=IRType.FLOAT,
                    node=node
                )

                return float_result

            raise IRGenerationError(
                "Unsupported argument type for float()."
            )

        # -----------------------------------------------------
        # BOOL CONVERSION
        # -----------------------------------------------------

        if function_name == "bool":

            if len(arguments) == 0:

                return self.constant(False)

            if len(arguments) != 1:

                raise IRGenerationError(
                    "bool() supports zero or one argument."
                )

            operand = arguments[0]

            if operand.data_type == IRType.BOOL:

                return operand

            if operand.data_type == IRType.INT:

                result = self.temporary(IRType.BOOL)

                self.emit(
                    IROpcode.CMP_NE,
                    dest=result,
                    args=(operand, self.constant(0)),
                    dtype=IRType.BOOL,
                    node=node
                )

                return result

            if operand.data_type == IRType.FLOAT:

                result = self.temporary(IRType.BOOL)

                self.emit(
                    IROpcode.CMP_NE,
                    dest=result,
                    args=(operand, self.constant(0.0)),
                    dtype=IRType.BOOL,
                    node=node
                )

                return result

            raise IRGenerationError(
                "Unsupported argument type for bool()."
            )

        # -----------------------------------------------------
        # STRING CONVERSION
        # -----------------------------------------------------

        if function_name == "str":

            if len(arguments) != 1:

                raise IRGenerationError(
                    "str() currently requires one argument."
                )

            destination = self.temporary(IRType.STRING)

            self.emit(
                IROpcode.CALL,
                dest=destination,
                args=(
                    self.constant("__cpu123_str__"),
                    arguments[0]
                ),
                dtype=IRType.STRING,
                node=node,
                metadata={
                    "runtime_helper": True
                }
            )

            return destination

        # -----------------------------------------------------
        # USER-DEFINED FUNCTION
        # -----------------------------------------------------

        signature = self.function_signatures.get(
            function_name
        )

        if signature is None:

            raise IRGenerationError(
                f"Unknown function: {function_name}"
            )

        parameters = signature["parameters"]

        if len(arguments) != len(parameters):

            raise IRGenerationError(
                f"Function '{function_name}' expects "
                f"{len(parameters)} arguments, "
                f"received {len(arguments)}."
            )

        converted_arguments = []

        for argument, parameter in zip(
            arguments,
            parameters
        ):

            expected_type = parameter["type"]

            if expected_type != IRType.UNKNOWN:

                argument = self.convert_operand(
                    argument,
                    expected_type,
                    node
                )

            converted_arguments.append(argument)

        return_type = signature["return_type"]

        destination = None

        if return_type not in (
            IRType.VOID,
            IRType.UNKNOWN
        ):

            destination = self.temporary(return_type)

        elif return_type == IRType.UNKNOWN:

            destination = self.temporary(IRType.UNKNOWN)

        self.emit(
            IROpcode.CALL,
            dest=destination,
            args=(
                self.constant(function_name),
                *converted_arguments
            ),
            dtype=return_type,
            node=node,
            metadata={
                "call_kind": "user_function",
                "function_name": function_name,
                "argument_count": len(arguments),
                "calling_convention": "cpu123_v1"
            }
        )

        if destination is None:

            return self.constant(None)

        return destination

    # =========================================================
    # EXPRESSION STATEMENT
    # =========================================================

    def visit_Expr(self, node):

        self.visit(node.value)

    # =========================================================
    # FUNCTION DEFINITION
    # =========================================================

    def visit_FunctionDef(self, node):
        """
        Generate function declaration and body.

        Calling convention:
            Arguments are received through virtual
            argument operands:

                $arg0
                $arg1
                $arg2

        The backend must implement this ABI.
        """

        if self.current_function is not None:

            raise IRGenerationError(
                "Nested function definitions are unsupported."
            )

        signature = self.function_signatures[node.name]

        previous_types = self.variable_types.copy()

        previous_function = self.current_function

        function_name = node.name

        function_label = signature["label"]

        after_label = self.new_label("AFTER_FUNCTION")

        # Jump over function body during normal execution.
        self.emit(
            IROpcode.JUMP,
            target=after_label,
            node=node
        )

        self.emit_label(function_label)

        self.current_function = function_name

        for index, parameter in enumerate(
            signature["parameters"]
        ):

            parameter_name = parameter["name"]

            parameter_type = parameter["type"]

            self.variable_types[
                self._storage_name(parameter_name)
            ] = parameter_type

            destination = self.variable(parameter_name)

            source = Operand.variable(
                f"$arg{index}",
                parameter_type
            )

            self.emit(
                IROpcode.MOV,
                dest=destination,
                args=(source,),
                dtype=parameter_type,
                node=node,
                metadata={
                    "function_parameter": True,
                    "argument_index": index
                }
            )

        for statement in node.body:

            self.visit(statement)

        # Implicit return when execution reaches the end.
        self.emit(
            IROpcode.RETURN,
            node=node,
            metadata={
                "implicit_return": True
            }
        )

        self.emit_label(after_label)

        # Restore outer scope.
        self.variable_types = previous_types

        self.current_function = previous_function

    # =========================================================
    # RETURN
    # =========================================================

    def visit_Return(self, node):

        if self.current_function is None:

            raise IRGenerationError(
                "'return' outside function."
            )

        if node.value is None:

            self.emit(
                IROpcode.RETURN,
                node=node
            )

            return

        value = self.visit(node.value)

        self.emit(
            IROpcode.RETURN,
            args=(value,),
            node=node,
            dtype=value.data_type
        )

    # =========================================================
    # PASS
    # =========================================================

    def visit_Pass(self, node):

        self.emit(
            IROpcode.NOP,
            node=node
        )

    # =========================================================
    # UNSUPPORTED STATEMENTS
    # =========================================================

    def visit_AsyncFunctionDef(self, node):

        raise IRGenerationError(
            "Async functions are not supported."
        )

    def visit_With(self, node):

        raise IRGenerationError(
            "With statements are not supported."
        )

    def visit_AsyncWith(self, node):

        raise IRGenerationError(
            "Async with statements are not supported."
        )

    def visit_Try(self, node):

        raise IRGenerationError(
            "Try/except statements are not supported."
        )

    def visit_ClassDef(self, node):

        raise IRGenerationError(
            "Class definitions are not supported."
        )

    def visit_Import(self, node):

        raise IRGenerationError(
            "Import statements are not supported."
        )

    def visit_ImportFrom(self, node):

        raise IRGenerationError(
            "Import statements are not supported."
        )

    def visit_Global(self, node):

        raise IRGenerationError(
            "Global declarations are not supported."
        )

    def visit_Nonlocal(self, node):

        raise IRGenerationError(
            "Nonlocal declarations are not supported."
        )

    # =========================================================
    # GENERIC UNSUPPORTED NODE HANDLER
    # =========================================================

    def generic_visit(self, node):
        """
        Reject unsupported AST nodes instead of silently
        generating incomplete or incorrect IR.
        """

        raise IRGenerationError(
            f"Unsupported Python construct: "
            f"{type(node).__name__} "
            f"at line {getattr(node, 'lineno', 'unknown')}"
        )


# =============================================================
# STANDALONE TEST
# =============================================================

if __name__ == "__main__":

    source_code = """

a = 10
b = 20

c = a + b
d = c * 2

if d > 50:

    result = d + 5

else:

    result = 0


for i in range(5):

    result = result + i


def calculate(x: int, y: int) -> int:

    total = x + y

    return total


answer = calculate(10, 20)

print(answer)

"""

    print("=" * 65)

    print("CPU123 INTERMEDIATE REPRESENTATION GENERATOR")

    print("=" * 65)

    try:

        generator = IRGenerator()

        program = generator.generate(source_code)

        print("\n[PASS] IR generation successful.")

        print("\nGenerated Intermediate Code:")

        program.display()

        print("\nFunction Information:")

        for name, information in program.functions.items():

            print(name, information)

        print("\nInstruction Statistics:")

        for opcode, count in program.statistics().items():

            print(f"{opcode:<20} : {count}")

        print("\n[PASS] IR validation successful.")

    except (IRGenerationError, ValueError) as error:

        print("\n[IR GENERATION ERROR]")

        print(error)


