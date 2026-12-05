"""CPU123 graphical user interface package."""

from .editor import CodeEditor
from .output_panel import OutputPanel
from .syntax_highlighter import SyntaxHighlighter

__all__ = [
    "CodeEditor",
    "OutputPanel",
    "SyntaxHighlighter",
]