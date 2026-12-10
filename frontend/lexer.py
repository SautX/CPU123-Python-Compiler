
"""
CPU123 Compiler - Lexer

Converts Python source code into a token stream.

Uses Python's built-in tokenize module for reliable
lexical recognition.
"""

import io
import tokenize
import keyword

from dataclasses import dataclass
from typing import List, Optional


class LexerError(Exception):
    """Raised when lexical analysis fails."""


@dataclass
class Token:
    """Represents a lexical token."""

    type: str
    value: str
    line: int
    column: int

    def __repr__(self):
        return (
            f"Token(type={self.type!r}, "
            f"value={self.value!r}, "
            f"line={self.line}, "
            f"column={self.column})"
        )


class Lexer:
    """Python source code lexer."""

    def __init__(self, source_code: str):
        self.source_code = source_code
        self.tokens: List[Token] = []

    def tokenize(self) -> List[Token]:
        """Generate tokens from source code."""

        self.tokens = []

        try:
            generator = tokenize.generate_tokens(
                io.StringIO(self.source_code).readline
            )

            for item in generator:

                token_type = tokenize.tok_name[item.type]
                value = item.string

                # Ignore comments and nonessential whitespace.
                if item.type in (
                    tokenize.COMMENT,
                    tokenize.NL,
                    tokenize.ENCODING,
                ):
                    continue

                # Preserve NEWLINE and INDENT/DEDENT.
                if item.type == tokenize.ENDMARKER:
                    break

                if item.type == tokenize.NAME:
                    if keyword.iskeyword(value):
                        token_type = "KEYWORD"
                    else:
                        token_type = "IDENTIFIER"

                elif item.type == tokenize.NUMBER:
                    token_type = self._number_type(value)

                elif item.type == tokenize.STRING:
                    token_type = "STRING"

                elif item.type == tokenize.OP:
                    if value in {"@", "@=", "..."}:
                        raise LexerError(
                            f"Unsupported operator {value!r} "
                            f"at line {item.start[0]}, "
                            f"column {item.start[1]}"
                        )

                    token_type = "OPERATOR"
                elif item.type == tokenize.NEWLINE:
                    token_type = "NEWLINE"

                elif item.type == tokenize.INDENT:
                    token_type = "INDENT"

                elif item.type == tokenize.DEDENT:
                    token_type = "DEDENT"

                elif item.type == tokenize.ERRORTOKEN:
                    if value.isspace():
                        continue

                    raise LexerError(
                        f"Invalid token {value!r} "
                        f"at line {item.start[0]}, "
                        f"column {item.start[1]}"
                    )

                self.tokens.append(
                    Token(
                        type=token_type,
                        value=value,
                        line=item.start[0],
                        column=item.start[1],
                    )
                )

        except (tokenize.TokenError, IndentationError) as error:
            raise LexerError(
                f"Lexical analysis failed: {error}"
            ) from error

        return self.tokens

    @staticmethod
    def _number_type(value: str) -> str:
        """Classify numeric literals."""

        cleaned = value.replace("_", "").lower()

        if cleaned.endswith(("j",)):
            return "COMPLEX"

        if any(char in cleaned for char in (".", "e")):
            return "FLOAT"

        return "INTEGER"

    def display_tokens(self):
        """Print the generated token stream."""

        for token in self.tokens:
            print(token)


if __name__ == "__main__":

    source = """
a = 10
b = 20.5
c = a + b
print(c)
"""

    lexer = Lexer(source)
    tokens = lexer.tokenize()

    print("CPU123 LEXER OUTPUT")
    print("-" * 50)

    lexer.display_tokens()
