"""CPU123 lexer unit tests."""

import unittest

from frontend.lexer import Lexer


def get_tokens(source):
    """Support the common Lexer(source).tokenize() interface."""
    lexer = Lexer(source)

    if hasattr(lexer, "tokenize"):
        result = lexer.tokenize()

        if result is not None:
            return list(result)

    for attribute in ("tokens", "token_list"):
        result = getattr(lexer, attribute, None)

        if result is not None:
            return list(result)

    raise AssertionError(
        "Lexer did not return a token sequence"
    )


def token_value(token):
    for attribute in ("value", "lexeme", "text"):
        if hasattr(token, attribute):
            value = getattr(token, attribute)

            if value is not None:
                return str(value)

    return str(token)


def token_kind(token):
    for attribute in ("type", "kind", "token_type"):
        if hasattr(token, attribute):
            value = getattr(token, attribute)

            if value is not None:
                return str(
                    getattr(value, "name", value)
                ).upper()

    return type(token).__name__.upper()


class TestCPULexer(unittest.TestCase):

    def test_lexer_creation(self):
        lexer = Lexer("x = 10")

        self.assertIsNotNone(lexer)

    def test_identifier_token(self):
        tokens = get_tokens("counter")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("counter", values)

    def test_integer_token(self):
        tokens = get_tokens("number = 123")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("123", values)

    def test_float_token(self):
        tokens = get_tokens("value = 12.5")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("12.5", values)

    def test_arithmetic_operators(self):
        tokens = get_tokens("a + b - c * d / e")

        values = [
            token_value(token)
            for token in tokens
        ]

        for operator in ("+", "-", "*", "/"):
            self.assertIn(operator, values)

    def test_comparison_operators(self):
        tokens = get_tokens("a == b")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("==", values)

    def test_assignment_operator(self):
        tokens = get_tokens("x = 10")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("=", values)

    def test_string_token(self):
        tokens = get_tokens('message = "Hello CPU123"')

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertTrue(
            any("Hello CPU123" in value for value in values)
        )

    def test_boolean_values(self):
        tokens = get_tokens("a = True")

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertTrue(
            any("True" in value for value in values)
        )

    def test_keyword_recognition(self):
        tokens = get_tokens(
            "if x > 10:\n    print(x)"
        )

        kinds = [
            token_kind(token)
            for token in tokens
        ]

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("if", values)
        self.assertIn("print", values)

    def test_comment_handling(self):
        tokens = get_tokens(
            "x = 10 # CPU123 comment"
        )

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("x", values)
        self.assertIn("10", values)

    def test_parentheses(self):
        tokens = get_tokens(
            "result = (a + b) * c"
        )

        values = [
            token_value(token)
            for token in tokens
        ]

        self.assertIn("(", values)
        self.assertIn(")", values)

    def test_multiple_statements(self):
        tokens = get_tokens(
            "a = 10\nb = 20\nc = a + b"
        )

        values = [
            token_value(token)
            for token in tokens
        ]

        for expected in ("a", "b", "c", "10", "20"):
            self.assertIn(expected, values)

    def test_token_line_information(self):
        tokens = get_tokens(
            "a = 10\nb = 20"
        )

        self.assertGreater(len(tokens), 0)

        line_values = []

        for token in tokens:
            line = getattr(token, "line", None)

            if line is not None:
                line_values.append(int(line))

        if line_values:
            self.assertTrue(
                any(line >= 1 for line in line_values)
            )

    def test_empty_source(self):
        tokens = get_tokens("")

        self.assertIsInstance(tokens, list)

    def test_whitespace_source(self):
        tokens = get_tokens("   \n   ")

        self.assertIsInstance(tokens, list)

    def test_unterminated_string(self):
        with self.assertRaises(Exception):
            get_tokens('message = "Hello')

    def test_invalid_character(self):
        with self.assertRaises(Exception):
            get_tokens("x = 10 @@")


if __name__ == "__main__":
    unittest.main(verbosity=2)