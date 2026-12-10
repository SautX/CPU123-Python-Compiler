
"""
CPU123 Compiler - Parser

Performs syntax analysis using Python's AST parser.
"""

import ast

from typing import Optional


class ParserError(Exception):
    """Raised when parsing fails."""

    def __init__(
        self,
        message: str,
        line: Optional[int] = None,
        column: Optional[int] = None
    ):
        self.line = line
        self.column = column

        location = ""

        if line is not None:
            location = f" at line {line}"

            if column is not None:
                location += f", column {column}"

        super().__init__(message + location)


class Parser:
    """CPU123 source parser."""

    def __init__(self, source_code: str, filename="<input>"):
        self.source_code = source_code
        self.filename = filename
        self.ast_tree = None

    def _tokens_to_source(self, tokens) -> str:
        """Reconstruct source code from lexer tokens using their positions."""

        lines = [[]]

        for token in tokens:
            token_type = getattr(token, "type", "")
            value = getattr(token, "value", "")
            line_no = max(1, getattr(token, "line", 1))
            column = max(0, getattr(token, "column", 0))

            if token_type == "DEDENT":
                continue

            while len(lines) < line_no:
                lines.append([])

            line_index = line_no - 1
            column_index = column

            for char in str(value):
                if char == "\n":
                    line_index += 1
                    column_index = 0

                    while len(lines) <= line_index:
                        lines.append([])

                    continue

                while len(lines[line_index]) < column_index:
                    lines[line_index].append(" ")

                if len(lines[line_index]) == column_index:
                    lines[line_index].append(char)
                else:
                    lines[line_index][column_index] = char

                column_index += 1

        return "\n".join("".join(line) for line in lines)

    def parse(self) -> ast.Module:
        """Parse source code or lexer tokens into an AST."""

        try:
            if isinstance(self.source_code, str):
                source = self.source_code

            elif isinstance(self.source_code, list):
                source = self._tokens_to_source(self.source_code)

            else:
                raise ParserError(
                    "Parser input must be source code text or a token list."
                )

            self.ast_tree = ast.parse(
                source,
                filename=self.filename,
                mode="exec"
            )

            return self.ast_tree

        except SyntaxError as error:
            raise ParserError(
                error.msg,
                error.lineno,
                error.offset
            ) from error

        except ValueError as error:
            raise ParserError(str(error)) from error

    def get_ast(self) -> ast.Module:
        """Return the parsed AST."""

        if self.ast_tree is None:
            raise ParserError(
                "AST is not available. Call parse() first."
            )

        return self.ast_tree

    def display_ast(self):
        """Display the AST in readable format."""

        tree = self.get_ast()

        print(
            ast.dump(
                tree,
                indent=4,
                include_attributes=True
            )
        )

    def get_node_count(self) -> int:
        """Return total AST node count."""

        return sum(
            1 for _ in ast.walk(self.get_ast())
        )

    def get_node_types(self):
        """Return the AST node types."""

        return [
            type(node).__name__
            for node in ast.walk(self.get_ast())
        ]


if __name__ == "__main__":

    source = """
a = 10
b = 20
c = a + b
print(c)
"""

    parser = Parser(source)

    try:
        tree = parser.parse()

        print("CPU123 PARSER OUTPUT")
        print("-" * 50)

        parser.display_ast()

        print(
            "\nTotal AST Nodes:",
            parser.get_node_count()
        )

    except ParserError as error:
        print("[PARSER ERROR]", error)
