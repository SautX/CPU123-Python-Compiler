"""CPU123 editor syntax highlighter.

Provides Python-like syntax highlighting for CPU123 source code.

Highlights:
    - Keywords
    - Built-in functions
    - Strings
    - Numbers
    - Comments
    - Operators
    - Boolean values
    - Function declarations
"""

from __future__ import annotations

import re
import tkinter as tk
from tkinter import font
from typing import Any


class SyntaxHighlighter:
    """Syntax highlighter for a Tkinter Text widget."""

    KEYWORDS = {
        "and", "or", "not", "if", "else", "elif",
        "while", "for", "in", "break", "continue",
        "return", "def", "class", "pass", "import",
        "from", "as", "try", "except", "finally",
        "raise", "with", "lambda", "global", "nonlocal",
        "del", "assert", "yield", "match", "case",
        "int", "float", "bool", "str", "void",
        "print", "input", "true", "false", "null",
    }

    BUILTINS = {
        "print", "input", "len", "range", "int",
        "float", "bool", "str", "abs", "max",
        "min", "sum", "round", "type",
    }

    BOOLEAN_VALUES = {
        "True", "False", "true", "false",
    }

    CONSTANTS = {
        "None", "null", "NULL",
    }

    TAGS = (
        "keyword",
        "builtin",
        "string",
        "comment",
        "number",
        "operator",
        "boolean",
        "constant",
        "function",
    )

    TOKEN_PATTERN = re.compile(
        r"""
        (?P<TRIPLE_STRING>
            \"\"\"[\s\S]*?\"\"\"
            |
            '''[\s\S]*?'''
        )
        |
        (?P<STRING>
            "(?:\\.|[^"\\])*"
            |
            '(?:\\.|[^'\\])*'
        )
        |
        (?P<COMMENT>\#[^\n]*)
        |
        (?P<NUMBER>
            \b
            (?:
                0[xX][0-9a-fA-F]+
                |
                0[bB][01]+
                |
                0[oO][0-7]+
                |
                \d+(?:\.\d*)?(?:[eE][+-]?\d+)?
            )
            \b
        )
        |
        (?P<IDENTIFIER>[A-Za-z_$][A-Za-z0-9_$]*)
        |
        (?P<OPERATOR>
            \*\*=?|//=|<<=?|>>=?|==|!=|<=|>=|
            \+=|-=|\*=|/=|%=|&=|\|=|\^=|
            ->|[+\-*/%<>=!&|^~:.,;()\[\]{}]
        )
        """,
        re.VERBOSE,
    )

    COLORS = {
        "keyword": "#C586C0",
        "builtin": "#DCDCAA",
        "string": "#CE9178",
        "comment": "#6A9955",
        "number": "#B5CEA8",
        "operator": "#D4D4D4",
        "boolean": "#569CD6",
        "constant": "#4FC1FF",
        "function": "#DCDCAA",
    }

    def __init__(
        self,
        text_widget: tk.Text,
        debounce_ms: int = 120,
        theme: str = "dark",
    ) -> None:

        self.text = text_widget

        self.debounce_ms = max(
            20,
            int(debounce_ms)
        )

        self.theme = theme

        self._after_id: str | None = None
        self._destroyed = False
        self._highlighting = False

        self._configure_tags()

        self.text.bind(
            "<<Modified>>",
            self._on_modified,
            add="+",
        )

        self.text.bind(
            "<Destroy>",
            self._on_destroy,
            add="+",
        )

        self.highlight()

    def _configure_tags(self) -> None:
        """Configure all syntax-highlighting tags."""

        for tag, color in self.COLORS.items():

            self.text.tag_configure(
                tag,
                foreground=color,
            )

        self.text.tag_raise("comment")

    def _on_modified(self, event: Any = None) -> None:

        if self._destroyed or self._highlighting:
            return

        try:
            modified = self.text.edit_modified()

            if not modified:
                return

            self.text.edit_modified(False)

        except tk.TclError:
            return

        self.schedule_highlight()

    def _on_destroy(self, event: Any = None) -> None:

        if event is not None and event.widget is not self.text:
            return

        self._destroyed = True

        if self._after_id is not None:

            try:
                self.text.after_cancel(self._after_id)
            except tk.TclError:
                pass

            self._after_id = None

    def schedule_highlight(self) -> None:

        if self._destroyed:
            return

        if self._after_id is not None:

            try:
                self.text.after_cancel(self._after_id)
            except tk.TclError:
                pass

        try:
            self._after_id = self.text.after(
                self.debounce_ms,
                self.highlight,
            )

        except tk.TclError:
            self._after_id = None

    def _index(self, position: int) -> str:

        return self.text.index(
            f"1.0 + {position} chars"
        )

    def _apply_token(
        self,
        tag: str,
        start: int,
        end: int,
    ) -> None:

        self.text.tag_add(
            tag,
            self._index(start),
            self._index(end),
        )

    def _identifier_tag(
        self,
        name: str,
        following_text: str,
    ) -> str | None:

        if name in self.BOOLEAN_VALUES:
            return "boolean"

        if name in self.CONSTANTS:
            return "constant"

        if name in self.KEYWORDS:
            if name in self.BUILTINS:
                return "builtin"

            return "keyword"

        if name in self.BUILTINS:
            return "builtin"

        if following_text.lstrip().startswith("("):
            return "function"

        return None

    def highlight(self) -> None:
        """Reapply syntax highlighting to the entire source buffer."""

        if self._destroyed:
            return

        self._after_id = None
        self._highlighting = True

        try:
            source = self.text.get(
                "1.0",
                "end-1c",
            )

            for tag in self.TAGS:

                self.text.tag_remove(
                    tag,
                    "1.0",
                    "end",
                )

            for match in self.TOKEN_PATTERN.finditer(source):

                kind = match.lastgroup

                if kind is None:
                    continue

                start = match.start()
                end = match.end()

                if kind == "TRIPLE_STRING":
                    self._apply_token(
                        "string",
                        start,
                        end,
                    )

                elif kind == "STRING":
                    self._apply_token(
                        "string",
                        start,
                        end,
                    )

                elif kind == "COMMENT":
                    self._apply_token(
                        "comment",
                        start,
                        end,
                    )

                elif kind == "NUMBER":
                    self._apply_token(
                        "number",
                        start,
                        end,
                    )

                elif kind == "IDENTIFIER":

                    following = source[end:]

                    tag = self._identifier_tag(
                        match.group(),
                        following,
                    )

                    if tag is not None:
                        self._apply_token(
                            tag,
                            start,
                            end,
                        )

                elif kind == "OPERATOR":
                    self._apply_token(
                        "operator",
                        start,
                        end,
                    )

            self.text.tag_raise("comment")

        except tk.TclError:
            pass

        finally:
            self._highlighting = False

    def set_theme(self, theme: str) -> None:
        """Change syntax token colors."""

        self.theme = theme

        if theme == "dark":
            self.COLORS.update({
                "keyword": "#C586C0",
                "builtin": "#DCDCAA",
                "string": "#CE9178",
                "comment": "#6A9955",
                "number": "#B5CEA8",
                "operator": "#D4D4D4",
                "boolean": "#569CD6",
                "constant": "#4FC1FF",
                "function": "#DCDCAA",
            })

        elif theme == "light":
            self.COLORS.update({
                "keyword": "#AF00DB",
                "builtin": "#795E26",
                "string": "#A31515",
                "comment": "#008000",
                "number": "#098658",
                "operator": "#333333",
                "boolean": "#0000FF",
                "constant": "#0070C1",
                "function": "#795E26",
            })

        else:
            raise ValueError(
                "Theme must be 'dark' or 'light'"
            )

        self._configure_tags()
        self.highlight()

    def close(self) -> None:

        self._destroyed = True

        if self._after_id is not None:

            try:
                self.text.after_cancel(self._after_id)
            except tk.TclError:
                pass

            self._after_id = None


CPU123SyntaxHighlighter = SyntaxHighlighter