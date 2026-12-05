"""CPU123 compiler output management package."""

from .output_manager import (
    OutputManager,
    OutputManagerError,
    OutputPaths,
)

__all__ = [
    "OutputManager",
    "OutputManagerError",
    "OutputPaths",
]