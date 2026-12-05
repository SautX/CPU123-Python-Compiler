
"""
CPU123 Python Compiler
Main Entry Point

Purpose:
    Accept Python source files.
    Validate Python syntax.
    Initialize compiler output directories.
    Provide the command-line interface.

The actual CPU123 compilation pipeline will be
connected after frontend and backend implementation.
"""

import argparse
import ast
import sys
from pathlib import Path

from config import (
    PROJECT_NAME,
    VERSION,
    OUTPUT_DIR,
    ASSEMBLY_DIR,
    MACHINE_CODE_DIR,
    JAVA_DIR,
    LOG_DIR,
)


def display_banner():
    """Display compiler information."""

    print("=" * 65)
    print(f" {PROJECT_NAME}")
    print(f" Version: {VERSION}")
    print(" Python to CPU123 Compiler")
    print("=" * 65)


def initialize_project():
    """Create required output directories."""

    directories = [
        OUTPUT_DIR,
        ASSEMBLY_DIR,
        MACHINE_CODE_DIR,
        JAVA_DIR,
        LOG_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


def validate_input_file(file_path):
    """Check whether the input Python file exists."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Input file not found: {path}"
        )

    if not path.is_file():
        raise ValueError(
            f"Input path is not a file: {path}"
        )

    if path.suffix.lower() != ".py":
        raise ValueError(
            "Input must be a Python (.py) file."
        )

    return path


def validate_python_syntax(file_path):
    """Validate Python source code using AST."""

    source_path = validate_input_file(file_path)

    try:
        source_code = source_path.read_text(
            encoding="utf-8"
        )

        ast.parse(
            source_code,
            filename=str(source_path)
        )

        print("\n[PASS] Python syntax validation successful.")
        print(f"[INFO] Input file: {source_path}")

        return True

    except SyntaxError as error:
        print("\n[FAIL] Python syntax error.")
        print(f"Line: {error.lineno}")
        print(f"Column: {error.offset}")
        print(f"Message: {error.msg}")

        return False


def compile_program(file_path):
    """
    Main compiler pipeline.

    Future stages:
        1. Lexical analysis
        2. Parsing and AST generation
        3. Semantic analysis
        4. Intermediate representation
        5. Optimization
        6. CPU123 instruction selection
        7. Register allocation
        8. Assembly generation
        9. Machine code encoding
        10. Hexadecimal generation
    """

    source_path = validate_input_file(file_path)

    if not validate_python_syntax(source_path):
        return False

    print("\n[INFO] Source code is valid.")
    print("[INFO] CPU123 compiler backend is not connected yet.")
    print("[NEXT] Implement frontend and backend modules.")

    return False


def create_argument_parser():
    """Configure command-line arguments."""

    parser = argparse.ArgumentParser(
        prog="CPU123 Compiler",
        description=(
            "Custom Python-to-CPU123 machine code compiler"
        ),
        epilog=(
            "Example: python main.py --check examples/hello.py"
        )
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {VERSION}"
    )

    parser.add_argument(
        "--check",
        metavar="FILE",
        help="Validate Python source syntax."
    )

    parser.add_argument(
        "--compile",
        metavar="FILE",
        help="Compile Python source into CPU123 machine code."
    )

    return parser


def main():
    """Application entry point."""

    parser = create_argument_parser()
    args = parser.parse_args()

    display_banner()
    initialize_project()

    try:
        if args.check:
            success = validate_python_syntax(args.check)
            sys.exit(0 if success else 1)

        elif args.compile:
            success = compile_program(args.compile)
            sys.exit(0 if success else 1)

        else:
            parser.print_help()

    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"\n[ERROR] {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
