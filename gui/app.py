"""CPU123 Compiler IDE application.

Start with:
    python -m gui.app

Expected project modules:
    intermediate.ir_generator
    backend.cpu123_codegen
    cpu123.virtual_machine
    java_backend.java_generator
"""

from __future__ import annotations

import io
import traceback

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from pathlib import Path
from contextlib import redirect_stdout
from typing import Any

from .editor import CodeEditor
from .output_panel import OutputPanel


class CPU123IDE(tk.Tk):
    """Main CPU123 compiler IDE window."""

    DEFAULT_SOURCE = '''# CPU123 sample program

a = 10
b = 20

c = a + b

print(c)
'''

    def __init__(self) -> None:

        super().__init__()

        self.title("CPU123 Python Compiler")
        self.geometry("1250x800")
        self.minsize(850, 550)

        self.theme = "dark"

        self.current_file: Path | None = None
        self.saved_source = ""

        self.last_ir: Any = None
        self.last_build_result: Any = None
        self.last_execution_result: Any = None

        self.status_var = tk.StringVar(
            value="Ready"
        )

        self._configure_window()
        self._create_layout()
        self._create_menu()
        self._bind_shortcuts()

        self.editor.set_code(
            self.DEFAULT_SOURCE
        )

        self.saved_source = self.editor.get_code()

        self.protocol(
            "WM_DELETE_WINDOW",
            self.close_application,
        )

        self.editor.focus_editor()
        self._update_title()
        self._update_cursor_status()

    # ---------------------------------------------------------
    # Window configuration
    # ---------------------------------------------------------

    def _configure_window(self) -> None:

        self.configure(
            background="#252526"
        )

        style = ttk.Style(self)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        if self.theme == "dark":

            style.configure(
                "TFrame",
                background="#252526",
            )

            style.configure(
                "TLabel",
                background="#252526",
                foreground="#D4D4D4",
            )

            style.configure(
                "TNotebook",
                background="#252526",
                borderwidth=0,
            )

            style.configure(
                "TNotebook.Tab",
                background="#333333",
                foreground="#D4D4D4",
                padding=(10, 5),
            )

            style.map(
                "TNotebook.Tab",
                background=[
                    ("selected", "#1E1E1E")
                ],
                foreground=[
                    ("selected", "#FFFFFF")
                ],
            )

            style.configure(
                "TPanedwindow",
                background="#252526",
            )

    # ---------------------------------------------------------
    # Layout
    # ---------------------------------------------------------

    def _create_layout(self) -> None:

        self.toolbar = ttk.Frame(self)
        self.toolbar.pack(
            side="top",
            fill="x",
            padx=5,
            pady=5,
        )

        self._create_toolbar()

        self.paned = ttk.Panedwindow(
            self,
            orient="vertical",
        )

        self.paned.pack(
            fill="both",
            expand=True,
            padx=5,
            pady=(0, 5),
        )

        self.editor = CodeEditor(
            self.paned,
            theme=self.theme,
            font_size=11,
        )

        self.output_panel = OutputPanel(
            self.paned,
            theme=self.theme,
            font_size=10,
        )

        self.paned.add(
            self.editor,
            weight=4,
        )

        self.paned.add(
            self.output_panel,
            weight=2,
        )

        self.status_bar = ttk.Frame(self)

        self.status_bar.pack(
            side="bottom",
            fill="x",
        )

        status_label = ttk.Label(
            self.status_bar,
            textvariable=self.status_var,
            anchor="w",
            padding=(8, 4),
        )

        status_label.pack(
            side="left",
            fill="x",
            expand=True,
        )

        self.editor.text.bind(
            "<KeyRelease>",
            self._on_editor_activity,
            add="+",
        )

        self.editor.text.bind(
            "<ButtonRelease-1>",
            self._on_editor_activity,
            add="+",
        )

    def _create_toolbar(self) -> None:

        buttons = [
            ("New", self.new_file),
            ("Open", self.open_file),
            ("Save", self.save_file),
            ("Compile", self.compile_program),
            ("Run", self.run_program),
            ("Generate Java", self.generate_java),
            ("Clear Output", self.clear_output),
        ]

        for label, command in buttons:

            button = ttk.Button(
                self.toolbar,
                text=label,
                command=command,
            )

            button.pack(
                side="left",
                padx=3,
            )

    # ---------------------------------------------------------
    # Menu
    # ---------------------------------------------------------

    def _create_menu(self) -> None:

        menubar = tk.Menu(self)

        # File menu
        file_menu = tk.Menu(
            menubar,
            tearoff=False,
        )

        file_menu.add_command(
            label="New",
            accelerator="Ctrl+N",
            command=self.new_file,
        )

        file_menu.add_command(
            label="Open",
            accelerator="Ctrl+O",
            command=self.open_file,
        )

        file_menu.add_command(
            label="Save",
            accelerator="Ctrl+S",
            command=self.save_file,
        )

        file_menu.add_command(
            label="Save As",
            accelerator="Ctrl+Shift+S",
            command=self.save_file_as,
        )

        file_menu.add_separator()

        file_menu.add_command(
            label="Exit",
            command=self.close_application,
        )

        menubar.add_cascade(
            label="File",
            menu=file_menu,
        )

        # Edit menu
        edit_menu = tk.Menu(
            menubar,
            tearoff=False,
        )

        edit_menu.add_command(
            label="Undo",
            accelerator="Ctrl+Z",
            command=self.editor.undo,
        )

        edit_menu.add_command(
            label="Redo",
            accelerator="Ctrl+Y",
            command=self.editor.redo,
        )

        edit_menu.add_separator()

        edit_menu.add_command(
            label="Cut",
            accelerator="Ctrl+X",
            command=self.editor.cut,
        )

        edit_menu.add_command(
            label="Copy",
            accelerator="Ctrl+C",
            command=self.editor.copy,
        )

        edit_menu.add_command(
            label="Paste",
            accelerator="Ctrl+V",
            command=self.editor.paste,
        )

        edit_menu.add_command(
            label="Select All",
            accelerator="Ctrl+A",
            command=self.editor.select_all,
        )

        menubar.add_cascade(
            label="Edit",
            menu=edit_menu,
        )

        # Build menu
        build_menu = tk.Menu(
            menubar,
            tearoff=False,
        )

        build_menu.add_command(
            label="Compile",
            accelerator="Ctrl+B",
            command=self.compile_program,
        )

        build_menu.add_command(
            label="Run",
            accelerator="F5",
            command=self.run_program,
        )

        build_menu.add_command(
            label="Generate Java",
            command=self.generate_java,
        )

        build_menu.add_separator()

        build_menu.add_command(
            label="Clear Output",
            command=self.clear_output,
        )

        menubar.add_cascade(
            label="Build",
            menu=build_menu,
        )

        # View menu
        view_menu = tk.Menu(
            menubar,
            tearoff=False,
        )

        view_menu.add_command(
            label="Output",
            command=lambda: self.output_panel.show_tab("Output"),
        )

        view_menu.add_command(
            label="Errors",
            command=lambda: self.output_panel.show_tab("Errors"),
        )

        view_menu.add_command(
            label="IR",
            command=lambda: self.output_panel.show_tab("IR"),
        )

        view_menu.add_command(
            label="Assembly",
            command=lambda: self.output_panel.show_tab("Assembly"),
        )

        view_menu.add_command(
            label="Hex",
            command=lambda: self.output_panel.show_tab("Hex"),
        )

        view_menu.add_command(
            label="Java",
            command=lambda: self.output_panel.show_tab("Java"),
        )

        view_menu.add_command(
            label="Statistics",
            command=lambda: self.output_panel.show_tab("Statistics"),
        )

        menubar.add_cascade(
            label="View",
            menu=view_menu,
        )

        # Help menu
        help_menu = tk.Menu(
            menubar,
            tearoff=False,
        )

        help_menu.add_command(
            label="About CPU123",
            command=self.show_about,
        )

        menubar.add_cascade(
            label="Help",
            menu=help_menu,
        )

        self.configure(menu=menubar)

    # ---------------------------------------------------------
    # Keyboard shortcuts
    # ---------------------------------------------------------

    def _bind_shortcuts(self) -> None:

        self.bind_all(
            "<Control-n>",
            self._shortcut_new,
        )

        self.bind_all(
            "<Control-o>",
            self._shortcut_open,
        )

        self.bind_all(
            "<Control-s>",
            self._shortcut_save,
        )

        self.bind_all(
            "<Control-Shift-S>",
            self._shortcut_save_as,
        )

        self.bind_all(
            "<Control-b>",
            self._shortcut_compile,
        )

        self.bind_all(
            "<F5>",
            self._shortcut_run,
        )

        self.bind_all(
            "<Control-z>",
            self._shortcut_undo,
        )

        self.bind_all(
            "<Control-y>",
            self._shortcut_redo,
        )

    def _shortcut_new(self, event: Any = None):
        self.new_file()
        return "break"

    def _shortcut_open(self, event: Any = None):
        self.open_file()
        return "break"

    def _shortcut_save(self, event: Any = None):
        self.save_file()
        return "break"

    def _shortcut_save_as(self, event: Any = None):
        self.save_file_as()
        return "break"

    def _shortcut_compile(self, event: Any = None):
        self.compile_program()
        return "break"

    def _shortcut_run(self, event: Any = None):
        self.run_program()
        return "break"

    def _shortcut_undo(self, event: Any = None):
        self.editor.undo()
        return "break"

    def _shortcut_redo(self, event: Any = None):
        self.editor.redo()
        return "break"

    # ---------------------------------------------------------
    # Status and title
    # ---------------------------------------------------------

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)
        self.update_idletasks()

    def _on_editor_activity(self, event: Any = None) -> None:

        self._update_title()
        self._update_cursor_status()

    def _update_cursor_status(self) -> None:

        try:

            line, column = self.editor.get_cursor_position()

            total_lines = self.editor.get_line_count()

            self.status_var.set(
                f"Line {line}, Column {column}  |  "
                f"Lines: {total_lines}"
            )

        except (tk.TclError, AttributeError):
            pass

    def _update_title(self) -> None:

        filename = (
            self.current_file.name
            if self.current_file is not None
            else "Untitled"
        )

        dirty = (
            self.editor.get_code() != self.saved_source
        )

        marker = "*" if dirty else ""

        self.title(
            f"{marker}{filename} - CPU123 Python Compiler"
        )

    # ---------------------------------------------------------
    # File operations
    # ---------------------------------------------------------

    def _confirm_discard_changes(self) -> bool:

        if self.editor.get_code() == self.saved_source:
            return True

        answer = messagebox.askyesnocancel(
            "Unsaved Changes",
            "Your source code has unsaved changes.\n\n"
            "Do you want to save before continuing?",
            parent=self,
        )

        if answer is None:
            return False

        if answer:
            return self.save_file() is not None

        return True

    def new_file(self) -> None:

        if not self._confirm_discard_changes():
            return

        self.editor.clear()

        self.current_file = None
        self.saved_source = ""

        self._clear_previous_results()

        self._update_title()

        self._set_status("New file")

        self.editor.focus_editor()

    def open_file(self) -> None:

        if not self._confirm_discard_changes():
            return

        selected = filedialog.askopenfilename(
            parent=self,
            title="Open CPU123 Source",
            filetypes=[
                (
                    "CPU123 Source",
                    "*.py *.cpu *.cpu123 *.txt",
                ),
                ("All Files", "*.*"),
            ],
        )

        if not selected:
            return

        path = Path(selected)

        try:

            source = path.read_text(
                encoding="utf-8"
            )

            self.editor.set_code(source)

            self.current_file = path
            self.saved_source = source

            self._clear_previous_results()

            self._update_title()

            self._set_status(
                f"Opened: {path.name}"
            )

            self.editor.focus_editor()

        except (OSError, UnicodeError) as exc:

            self._report_error(
                "File open failed",
                exc,
            )

    def save_file(self) -> Path | None:

        if self.current_file is None:
            return self.save_file_as()

        result = self.editor.save_file(
            self.current_file
        )

        if result is None:
            return None

        self.current_file = result
        self.saved_source = self.editor.get_code()

        self._update_title()

        self._set_status(
            f"Saved: {result.name}"
        )

        return result

    def save_file_as(self) -> Path | None:

        selected = filedialog.asksaveasfilename(
            parent=self,
            title="Save CPU123 Source As",
            defaultextension=".py",
            filetypes=[
                (
                    "CPU123 Source",
                    "*.py *.cpu *.cpu123",
                ),
                ("All Files", "*.*"),
            ],
        )

        if not selected:
            return None

        result = self.editor.save_file(
            selected
        )

        if result is None:
            return None

        self.current_file = result
        self.saved_source = self.editor.get_code()

        self._update_title()

        self._set_status(
            f"Saved: {result.name}"
        )

        return result

    def close_application(self) -> None:

        if not self._confirm_discard_changes():
            return

        self.destroy()

    # ---------------------------------------------------------
    # Output management
    # ---------------------------------------------------------

    def clear_output(self) -> None:

        self.output_panel.clear_all()

        self._set_status(
            "Output cleared"
        )

    def _clear_previous_results(self) -> None:

        self.last_ir = None
        self.last_build_result = None
        self.last_execution_result = None

        self.output_panel.clear_all()

    # ---------------------------------------------------------
    # Error reporting
    # ---------------------------------------------------------

    def _report_error(
        self,
        title: str,
        error: Exception,
    ) -> None:

        details = (
            f"{title}\n"
            f"{'=' * 65}\n\n"
            f"{type(error).__name__}: {error}\n\n"
            "Traceback:\n"
            f"{traceback.format_exc()}"
        )

        self.output_panel.set_errors(
            details
        )

        self._set_status(
            f"Error: {error}"
        )

    # ---------------------------------------------------------
    # Intermediate representation
    # ---------------------------------------------------------

    @staticmethod
    def _build_ir(source: str) -> Any:
        """Generate IR from the current CPU123 source file."""

        try:

            from intermediate.ir_generator import IRGenerator

        except ImportError as exc:

            raise RuntimeError(
                "Could not import intermediate.ir_generator.IRGenerator. "
                "Check your intermediate package and its dependencies."
            ) from exc

        generator = IRGenerator()

        if not hasattr(generator, "generate"):

            raise RuntimeError(
                "IRGenerator does not implement generate(source)."
            )

        return generator.generate(source)

    @staticmethod
    def _format_ir(program: Any) -> str:
        """Format IR using its display method or instruction sequence."""

        display = getattr(
            program,
            "display",
            None,
        )

        if callable(display):

            captured = io.StringIO()

            with redirect_stdout(captured):
                returned = display()

            if isinstance(returned, str):
                return returned

            printed = captured.getvalue()

            if printed.strip():
                return printed

        instructions = getattr(
            program,
            "instructions",
            None,
        )

        if instructions is None:
            instructions = getattr(
                program,
                "code",
                None,
            )

        if instructions is not None:

            try:

                return "\n".join(
                    f"{index:04d}: {instruction}"
                    for index, instruction in enumerate(
                        instructions
                    )
                )

            except TypeError:
                pass

        return str(program)

    # ---------------------------------------------------------
    # Compiler pipeline
    # ---------------------------------------------------------

    def _compile_pipeline(self) -> Any:
        """Run frontend IR generation and CPU123 code generation."""

        source = self.editor.get_code()

        if not source.strip():

            raise RuntimeError(
                "The editor is empty. Enter a CPU123 program first."
            )

        self._set_status(
            "Compiling source code..."
        )

        # Stage 1: Frontend to intermediate representation.
        ir_program = self._build_ir(source)

        ir_text = self._format_ir(
            ir_program
        )

        self.last_ir = ir_program

        self.output_panel.set_ir(ir_text)

        # Stage 2: CPU123 backend.
        try:

            from backend.cpu123_codegen import CPU123CodeGenerator

        except ImportError as exc:

            raise RuntimeError(
                "Could not import backend.cpu123_codegen.CPU123CodeGenerator."
            ) from exc

        backend = CPU123CodeGenerator()

        result = backend.generate(
            ir_program
        )

        self.last_build_result = result

        assembly = getattr(
            result,
            "assembly",
            "",
        )

        hex_dump = getattr(
            result,
            "hex_dump",
            "",
        )

        statistics = getattr(
            result,
            "stats",
            {},
        )

        self.output_panel.set_assembly(
            assembly
        )

        self.output_panel.set_hex(
            hex_dump
        )

        self.output_panel.set_statistics(
            statistics
        )

        return result

    # ---------------------------------------------------------
    # Compile action
    # ---------------------------------------------------------

    def compile_program(self) -> None:

        try:

            self.output_panel.set_errors("")
            self.output_panel.set_output(
                "Compiling CPU123 program..."
            )

            self._compile_pipeline()

            self.output_panel.set_output(
                "Compilation completed successfully."
            )

            self.output_panel.show_tab(
                "Assembly"
            )

            self._set_status(
                "Compilation successful"
            )

        except Exception as exc:

            self._report_error(
                "Compilation failed",
                exc,
            )

    # ---------------------------------------------------------
    # Run action
    # ---------------------------------------------------------

    def run_program(self) -> None:

        try:

            self.output_panel.set_errors("")
            self.output_panel.set_output(
                "Compiling and running CPU123 program..."
            )

            result = self._compile_pipeline()

            try:

                from cpu123.virtual_machine import (
                    CPU123VirtualMachine,
                )

            except ImportError as exc:

                raise RuntimeError(
                    "Could not import CPU123VirtualMachine. "
                    "Check cpu123/virtual_machine.py."
                ) from exc

            self._set_status(
                "Executing CPU123 machine code..."
            )

            virtual_machine = CPU123VirtualMachine()

            execution = virtual_machine.run(
                result.binary
            )

            self.last_execution_result = execution

            output_lines = getattr(
                execution,
                "output",
                [],
            )

            output_text = getattr(
                execution,
                "output_text",
                None,
            )

            if not output_text:
                output_text = "\n".join(
                    str(value)
                    for value in output_lines
                )

            if not output_text:
                output_text = (
                    "Program completed successfully. "
                    "No output was produced."
                )

            cycles = getattr(
                execution,
                "cycles",
                0,
            )

            instructions = getattr(
                execution,
                "instructions_executed",
                0,
            )

            footer = (
                f"\n\nExecution cycles: {cycles}"
                f"\nInstructions executed: {instructions}"
            )

            self.output_panel.set_output(
                output_text + footer
            )

            self.output_panel.show_tab(
                "Output"
            )

            self._set_status(
                "Program executed successfully"
            )

        except Exception as exc:

            self._report_error(
                "Program execution failed",
                exc,
            )

    # ---------------------------------------------------------
    # Java generation
    # ---------------------------------------------------------

    def generate_java(self) -> None:

        try:

            source = self.editor.get_code()

            if not source.strip():

                raise RuntimeError(
                    "Enter a program before generating Java."
                )

            self._set_status(
                "Generating Java source..."
            )

            ir_program = self._build_ir(source)

            try:

                from java_backend.java_generator import (
                    JavaCodeGenerator,
                )

            except ImportError as exc:

                raise RuntimeError(
                    "Could not import JavaCodeGenerator. "
                    "Check java_backend/java_generator.py."
                ) from exc

            generator = JavaCodeGenerator(
                class_name="CPU123Program",
                strict=True,
            )

            java_source = generator.generate(
                ir_program
            )

            selected = filedialog.asksaveasfilename(
                parent=self,
                title="Save Generated Java Source",
                initialfile="CPU123Program.java",
                defaultextension=".java",
                filetypes=[
                    ("Java Source", "*.java"),
                    ("All Files", "*.*"),
                ],
            )

            if not selected:
                self._set_status(
                    "Java generation cancelled"
                )
                return

            output_path = Path(selected)

            output_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            output_path.write_text(
                java_source,
                encoding="utf-8",
                newline="\n",
            )

            self.output_panel.set_java(
                java_source
            )

            self.output_panel.show_tab(
                "Java"
            )

            self._set_status(
                f"Java source generated: {output_path.name}"
            )

        except Exception as exc:

            self._report_error(
                "Java generation failed",
                exc,
            )

    # ---------------------------------------------------------
    # Help
    # ---------------------------------------------------------

    def show_about(self) -> None:

        messagebox.showinfo(
            "About CPU123",
            "CPU123 Python Compiler\n\n"
            "Custom processor and compiler development project.\n\n"
            "Features:\n"
            "- Frontend and intermediate representation\n"
            "- Compiler optimization\n"
            "- CPU123 backend and virtual machine\n"
            "- DSP and analog subsystems\n"
            "- Java code generation\n"
            "- Graphical source-code editor",
            parent=self,
        )


def main() -> None:
    """Application entry point."""

    app = CPU123IDE()
    app.mainloop()


if __name__ == "__main__":
    main()