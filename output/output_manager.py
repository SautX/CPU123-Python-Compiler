"""CPU123 compiler output manager.

Manages generated compiler artifacts:

    output/
    ├── assembly/
    ├── machine_code/
    ├── java/
    └── execution_logs/

Supported formats:
    Assembly:       .asm
    Machine code:   .cpu123
    Hexadecimal:    .hex
    Java:           .java
    Execution logs: .json and .txt
"""

from __future__ import annotations

import json
import re

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


class OutputManagerError(RuntimeError):
    """Raised when an output operation fails."""


@dataclass(frozen=True)
class OutputPaths:
    """CPU123 output directory locations."""

    root: Path
    assembly: Path
    machine_code: Path
    java: Path
    execution_logs: Path

    @classmethod
    def from_root(
        cls,
        root: str | Path = "output",
    ) -> "OutputPaths":

        root_path = Path(root)

        return cls(
            root=root_path,
            assembly=root_path / "assembly",
            machine_code=root_path / "machine_code",
            java=root_path / "java",
            execution_logs=root_path / "execution_logs",
        )


class OutputManager:
    """Centralized output manager for CPU123.

    Example:

        manager = OutputManager()

        manager.save_assembly(
            assembly,
            "program"
        )

        manager.save_machine_code(
            machine_code,
            "program"
        )

        manager.save_java(
            java_source,
            "program"
        )
    """

    def __init__(
        self,
        output_dir: str | Path = "output",
        create_directories: bool = True,
    ) -> None:

        self.paths = OutputPaths.from_root(
            output_dir
        )

        self._create_directories_enabled = (
            create_directories
        )

        if create_directories:
            self.create_directories()

    # ---------------------------------------------------------
    # DIRECTORY MANAGEMENT
    # ---------------------------------------------------------

    def create_directories(self) -> None:
        """Create all CPU123 output directories."""

        directories = [
            self.paths.root,
            self.paths.assembly,
            self.paths.machine_code,
            self.paths.java,
            self.paths.execution_logs,
        ]

        try:

            for directory in directories:

                directory.mkdir(
                    parents=True,
                    exist_ok=True,
                )

        except OSError as exc:

            raise OutputManagerError(
                f"Could not create output directories: {exc}"
            ) from exc

    def get_directory(
        self,
        category: str,
    ) -> Path:
        """Return an output directory by category."""

        categories = {
            "root": self.paths.root,
            "assembly": self.paths.assembly,
            "machine_code": self.paths.machine_code,
            "java": self.paths.java,
            "execution_logs": self.paths.execution_logs,
        }

        try:
            return categories[category.lower()]

        except KeyError as exc:

            raise OutputManagerError(
                f"Unknown output category: {category}"
            ) from exc

    @staticmethod
    def _safe_name(name: str | Path) -> str:
        """Prevent directory traversal and invalid filenames."""

        value = Path(str(name)).stem

        value = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            value,
        ).strip("_")

        if not value:
            value = "cpu123_program"

        return value

    @staticmethod
    def _timestamp() -> str:

        return datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

    def _target(
        self,
        category: str,
        name: str,
        extension: str,
    ) -> Path:

        directory = self.get_directory(category)

        if self._create_directories_enabled:
            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        safe_name = self._safe_name(name)

        extension = extension.lstrip(".")

        filename = f"{safe_name}.{extension}"

        return directory / filename

    @staticmethod
    def _write_text(
        path: Path,
        content: str,
    ) -> Path:

        try:

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            path.write_text(
                content,
                encoding="utf-8",
                newline="\n",
            )

            return path

        except (OSError, UnicodeError) as exc:

            raise OutputManagerError(
                f"Could not write {path}: {exc}"
            ) from exc

    @staticmethod
    def _write_bytes(
        path: Path,
        content: bytes,
    ) -> Path:

        try:

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            path.write_bytes(content)

            return path

        except OSError as exc:

            raise OutputManagerError(
                f"Could not write binary file {path}: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # ASSEMBLY OUTPUT
    # ---------------------------------------------------------

    def save_assembly(
        self,
        assembly: str | Any,
        filename: str = "program",
    ) -> Path:
        """Save CPU123 assembly source."""

        if not isinstance(assembly, str):
            assembly = getattr(
                assembly,
                "assembly",
                str(assembly),
            )

        target = self._target(
            "assembly",
            filename,
            "asm",
        )

        return self._write_text(
            target,
            assembly,
        )

    # ---------------------------------------------------------
    # MACHINE CODE OUTPUT
    # ---------------------------------------------------------

    def save_machine_code(
        self,
        machine_code: Any,
        filename: str = "program",
    ) -> Path:
        """Save CPU123 executable machine code.

        Accepts:
            bytes
            bytearray
            MachineCodeImage
            CPU123CodegenResult
        """

        if isinstance(machine_code, bytearray):
            data = bytes(machine_code)

        elif isinstance(machine_code, bytes):
            data = machine_code

        else:

            data = getattr(
                machine_code,
                "binary",
                None,
            )

            if data is None:

                image = getattr(
                    machine_code,
                    "machine_code",
                    machine_code,
                )

                data = getattr(
                    image,
                    "data",
                    None,
                )

        if not isinstance(data, bytes):
            raise OutputManagerError(
                "Machine-code input must provide binary bytes"
            )

        target = self._target(
            "machine_code",
            filename,
            "cpu123",
        )

        return self._write_bytes(
            target,
            data,
        )

    def save_hex(
        self,
        hex_code: str | Any,
        filename: str = "program",
    ) -> Path:
        """Save human-readable hexadecimal machine code."""

        if not isinstance(hex_code, str):

            hex_code = getattr(
                hex_code,
                "hex_dump",
                str(hex_code),
            )

        target = self._target(
            "machine_code",
            filename,
            "hex",
        )

        return self._write_text(
            target,
            hex_code.rstrip() + "\n",
        )

    # ---------------------------------------------------------
    # JAVA OUTPUT
    # ---------------------------------------------------------

    def save_java(
        self,
        java_source: str,
        filename: str = "CPU123Program",
    ) -> Path:
        """Save generated Java source."""

        if not isinstance(java_source, str):

            raise OutputManagerError(
                "Java source must be a string"
            )

        target = self._target(
            "java",
            filename,
            "java",
        )

        return self._write_text(
            target,
            java_source,
        )

    # ---------------------------------------------------------
    # EXECUTION LOG OUTPUT
    # ---------------------------------------------------------

    @staticmethod
    def _get_execution_data(
        execution: Any,
    ) -> dict[str, Any]:
        """Extract execution details from an ExecutionResult."""

        if isinstance(execution, dict):
            return dict(execution)

        attributes = (
            "halted",
            "return_value",
            "output",
            "output_text",
            "cycles",
            "instructions_executed",
            "registers",
            "flags",
            "variables",
            "stack",
        )

        result = {}

        for attribute in attributes:

            if hasattr(execution, attribute):

                value = getattr(
                    execution,
                    attribute,
                )

                result[attribute] = value

        return result

    def save_execution_log(
        self,
        execution: Any,
        filename: str | None = None,
        compilation_stats: dict[str, Any] | None = None,
    ) -> dict[str, Path]:
        """Save execution details in JSON and readable TXT formats."""

        if filename is None:
            filename = (
                "execution_"
                + self._timestamp()
            )

        data = self._get_execution_data(
            execution
        )

        log = {
            "project": "CPU123",
            "timestamp": datetime.now().astimezone().isoformat(),
            "execution": data,
            "compilation_statistics": (
                compilation_stats or {}
            ),
        }

        basename = self._safe_name(filename)

        json_target = self._target(
            "execution_logs",
            basename,
            "json",
        )

        text_target = self._target(
            "execution_logs",
            basename,
            "txt",
        )

        json_content = json.dumps(
            log,
            indent=4,
            ensure_ascii=False,
            default=str,
        )

        output = data.get("output")

        if output is None:
            output = []

        if isinstance(output, (list, tuple)):
            output_text = "\n".join(
                str(item)
                for item in output
            )
        else:
            output_text = str(output)

        text_lines = [
            "CPU123 EXECUTION LOG",
            "=" * 60,
            "",
            f"Timestamp: {log['timestamp']}",
            f"Halted: {data.get('halted', 'Unknown')}",
            f"Cycles: {data.get('cycles', 0)}",
            (
                "Instructions executed: "
                f"{data.get('instructions_executed', 0)}"
            ),
            (
                "Return value: "
                f"{data.get('return_value', None)}"
            ),
            "",
            "PROGRAM OUTPUT",
            "-" * 60,
            output_text,
            "",
            "REGISTERS",
            "-" * 60,
            json.dumps(
                data.get("registers", {}),
                indent=4,
                default=str,
            ),
            "",
            "FLAGS",
            "-" * 60,
            json.dumps(
                data.get("flags", {}),
                indent=4,
                default=str,
            ),
            "",
            "VARIABLES",
            "-" * 60,
            json.dumps(
                data.get("variables", {}),
                indent=4,
                default=str,
            ),
            "",
            "STACK",
            "-" * 60,
            json.dumps(
                data.get("stack", {}),
                indent=4,
                default=str,
            ),
        ]

        self._write_text(
            json_target,
            json_content + "\n",
        )

        self._write_text(
            text_target,
            "\n".join(text_lines) + "\n",
        )

        return {
            "json": json_target,
            "text": text_target,
        }

    # ---------------------------------------------------------
    # COMPLETE COMPILATION OUTPUT
    # ---------------------------------------------------------

    def save_compilation(
        self,
        result: Any,
        filename: str = "program",
        java_source: str | None = None,
        execution: Any = None,
    ) -> dict[str, Path]:
        """Save all available artifacts from a backend compilation result.

        Expected CPU123CodegenResult attributes:
            assembly
            binary
            hex_dump
            stats
        """

        output_files: dict[str, Path] = {}

        assembly = getattr(
            result,
            "assembly",
            None,
        )

        if assembly is not None:

            output_files["assembly"] = (
                self.save_assembly(
                    assembly,
                    filename,
                )
            )

        machine_code = getattr(
            result,
            "binary",
            None,
        )

        if machine_code is None:

            image = getattr(
                result,
                "machine_code",
                None,
            )

            if image is not None:
                machine_code = getattr(
                    image,
                    "data",
                    None,
                )

        if machine_code is not None:

            output_files["machine_code"] = (
                self.save_machine_code(
                    machine_code,
                    filename,
                )
            )

        hex_dump = getattr(
            result,
            "hex_dump",
            None,
        )

        if hex_dump is not None:

            output_files["hex"] = (
                self.save_hex(
                    hex_dump,
                    filename,
                )
            )

        if java_source is not None:

            output_files["java"] = (
                self.save_java(
                    java_source,
                    filename,
                )
            )

        if execution is not None:

            statistics = getattr(
                result,
                "stats",
                {},
            )

            logs = self.save_execution_log(
                execution,
                filename=filename,
                compilation_stats=statistics,
            )

            output_files["execution_log_json"] = logs["json"]
            output_files["execution_log_text"] = logs["text"]

        return output_files

    # ---------------------------------------------------------
    # GENERAL UTILITIES
    # ---------------------------------------------------------

    def list_files(
        self,
        category: str,
        extension: str | None = None,
    ) -> list[Path]:
        """List generated files in an output directory."""

        directory = self.get_directory(
            category
        )

        if not directory.exists():
            return []

        if extension is None:
            return sorted(
                item
                for item in directory.iterdir()
                if item.is_file()
            )

        pattern = f"*.{extension.lstrip('.')}"

        return sorted(
            directory.glob(pattern)
        )

    def delete_file(
        self,
        category: str,
        filename: str,
    ) -> bool:
        """Delete one generated file from a known output category."""

        directory = self.get_directory(
            category
        )

        # Only allow a direct filename, never a path.
        name = Path(filename)

        if name.name != filename or filename in {"", ".", ".."}:
            raise OutputManagerError(
                "Only a filename inside the selected output directory is allowed"
            )

        target = directory / name

        if not target.is_file():
            return False

        try:
            target.unlink()
            return True

        except OSError as exc:
            raise OutputManagerError(
                f"Could not delete {target}: {exc}"
            ) from exc

    def get_summary(self) -> dict[str, Any]:
        """Return a summary of output directories and file counts."""

        categories = (
            "assembly",
            "machine_code",
            "java",
            "execution_logs",
        )

        summary = {
            "root": str(self.paths.root),
            "directories": {},
        }

        for category in categories:

            directory = self.get_directory(category)

            files = (
                list(directory.iterdir())
                if directory.exists()
                else []
            )

            summary["directories"][category] = {
                "path": str(directory),
                "exists": directory.exists(),
                "file_count": sum(
                    item.is_file()
                    for item in files
                ),
            }

        return summary


CPU123OutputManager = OutputManager