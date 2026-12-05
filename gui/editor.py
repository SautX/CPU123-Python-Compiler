
"""CPU123 source code editor.

Features:
    - Line numbers
    - Current-line highlighting
    - Syntax highlighting integration
    - Dark and light themes
    - Automatic indentation
    - Tab and Shift+Tab indentation
    - Undo and redo
    - Cut, copy, paste and select all
    - File opening and saving
    - Horizontal and vertical scrolling
    - Cursor position tracking
    - Go-to-line functionality
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont

from pathlib import Path
from typing import Any

from .syntax_highlighter import SyntaxHighlighter


class EditorError(RuntimeError):
    """Raised when an editor operation fails."""


class CodeEditor(ttk.Frame):
    """CPU123 source editor implemented using Tkinter."""

    INDENT_SIZE = 4

    def __init__(
        self,
        master: Any,
        theme: str = "dark",
        font_size: int = 11,
        font_family: str = "Consolas",
        tab_width: int = 4,
        show_line_numbers: bool = True,
        current_line_highlight: bool = True,
        **kwargs: Any,
    ) -> None:

        super().__init__(master, **kwargs)

        if theme not in {"dark", "light"}:
            raise ValueError(
                "Theme must be 'dark' or 'light'"
            )

        if font_size < 6 or font_size > 40:
            raise ValueError(
                "Font size must be between 6 and 40"
            )

        if tab_width < 1 or tab_width > 16:
            raise ValueError(
                "Tab width must be between 1 and 16"
            )

        self.theme = theme
        self.font_size = font_size
        self.font_family = font_family
        self.tab_width = tab_width

        self.show_line_numbers = show_line_numbers
        self.current_line_highlight = current_line_highlight

        self.editor_font = tkfont.Font(
            family=font_family,
            size=font_size,
        )

        self.line_font = tkfont.Font(
            family=font_family,
            size=font_size,
        )

        self._destroyed = False
        self._updating_gutter = False

        self._build_widgets()
        self._configure_theme()
        self._configure_tags()
        self._bind_events()

        self.highlighter = SyntaxHighlighter(
            self.text,
            debounce_ms=120,
            theme=self.theme,
        )

        self.text.edit_modified(False)

        self.update_line_numbers()
        self.update_current_line()

    # ---------------------------------------------------------
    # WIDGET CONSTRUCTION
    # ---------------------------------------------------------

    def _build_widgets(self) -> None:
        """Create the editor, line-number gutter and scrollbars."""

        self.gutter = tk.Canvas(
            self,
            width=48,
            highlightthickness=0,
            borderwidth=0,
        )

        self.text = tk.Text(
            self,
            wrap="none",
            undo=True,
            autoseparators=True,
            maxundo=-1,
            font=self.editor_font,
            padx=10,
            pady=8,
            borderwidth=0,
            relief="flat",
            insertwidth=2,
            tabs=(f"{self.tab_width}c",),
            exportselection=True,
            highlightthickness=0,
            spacing1=0,
            spacing2=0,
            spacing3=0,
        )

        self.vertical_scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.text.yview,
        )

        self.horizontal_scrollbar = ttk.Scrollbar(
            self,
            orient="horizontal",
            command=self.text.xview,
        )

        self.text.configure(
            yscrollcommand=self._on_vertical_scroll,
            xscrollcommand=self.horizontal_scrollbar.set,
        )

        if self.show_line_numbers:

            self.gutter.grid(
                row=0,
                column=0,
                sticky="ns",
            )

        self.text.grid(
            row=0,
            column=1,
            sticky="nsew",
        )

        self.vertical_scrollbar.grid(
            row=0,
            column=2,
            sticky="ns",
        )

        self.horizontal_scrollbar.grid(
            row=1,
            column=1,
            sticky="ew",
        )

        self.rowconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

    # ---------------------------------------------------------
    # THEME CONFIGURATION
    # ---------------------------------------------------------

    def _configure_theme(self) -> None:
        """Configure editor colors."""

        if self.theme == "dark":

            self.text.configure(
                background="#1E1E1E",
                foreground="#D4D4D4",
                insertbackground="#FFFFFF",
                selectbackground="#264F78",
                selectforeground="#FFFFFF",
                inactiveselectbackground="#3A3D41",
            )

            self.gutter.configure(
                background="#252526",
            )

        else:

            self.text.configure(
                background="#FFFFFF",
                foreground="#222222",
                insertbackground="#000000",
                selectbackground="#ADD6FF",
                selectforeground="#000000",
                inactiveselectbackground="#DDEEFF",
            )

            self.gutter.configure(
                background="#F0F0F0",
            )

        self._configure_tags()

    def _configure_tags(self) -> None:
        """Configure current-line highlighting."""

        if self.theme == "dark":
            current_background = "#282828"
        else:
            current_background = "#F2F6FC"

        self.text.tag_configure(
            "current_line",
            background=current_background,
        )

        self.text.tag_lower("current_line")

    def set_theme(self, theme: str) -> None:
        """Switch between dark and light themes."""

        if theme not in {"dark", "light"}:
            raise ValueError(
                "Theme must be 'dark' or 'light'"
            )

        self.theme = theme

        self._configure_theme()

        self.highlighter.set_theme(theme)

        self.update_line_numbers()
        self.update_current_line()

    # ---------------------------------------------------------
    # EVENT BINDINGS
    # ---------------------------------------------------------

    def _bind_events(self) -> None:
        """Bind editing and scrolling events."""

        self.text.bind(
            "<KeyRelease>",
            self._on_key_release,
            add="+",
        )

        self.text.bind(
            "<ButtonRelease-1>",
            self._on_cursor_change,
            add="+",
        )

        self.text.bind(
            "<Configure>",
            self._on_resize,
            add="+",
        )

        self.text.bind(
            "<<Modified>>",
            self._on_modified,
            add="+",
        )

        self.text.bind(
            "<MouseWheel>",
            self._on_mouse_wheel,
            add="+",
        )

        self.text.bind(
            "<Button-4>",
            self._on_mouse_wheel,
            add="+",
        )

        self.text.bind(
            "<Button-5>",
            self._on_mouse_wheel,
            add="+",
        )

        self.text.bind(
            "<Tab>",
            self._insert_tab,
        )

        self.text.bind(
            "<Shift-Tab>",
            self._unindent_selection,
        )

        self.text.bind(
            "<Return>",
            self._automatic_indent,
        )

        self.text.bind(
            "<Control-a>",
            self._select_all_event,
        )

        self.text.bind(
            "<Control-A>",
            self._select_all_event,
        )

        self.text.bind(
            "<Control-slash>",
            self._toggle_comment,
        )

        self.text.bind(
            "<FocusIn>",
            self._on_cursor_change,
            add="+",
        )

        self.gutter.bind(
            "<Button-1>",
            self._on_gutter_click,
        )

    # ---------------------------------------------------------
    # SCROLLING
    # ---------------------------------------------------------

    def _on_vertical_scroll(
        self,
        first: str,
        last: str,
    ) -> None:

        self.vertical_scrollbar.set(
            first,
            last,
        )

        self.update_line_numbers()

    def _on_mouse_wheel(self, event: Any) -> str:
        """Handle Windows, macOS and Linux mouse-wheel events."""

        if getattr(event, "num", None) == 4:

            self.text.yview_scroll(
                -1,
                "units",
            )

        elif getattr(event, "num", None) == 5:

            self.text.yview_scroll(
                1,
                "units",
            )

        elif getattr(event, "delta", 0):

            delta = event.delta

            if abs(delta) >= 120:
                units = -int(delta / 120)
            else:
                units = -1 if delta > 0 else 1

            self.text.yview_scroll(
                units,
                "units",
            )

        self.update_line_numbers()

        return "break"

    # ---------------------------------------------------------
    # LINE NUMBERS
    # ---------------------------------------------------------

    def update_line_numbers(self) -> None:
        """Draw visible line numbers in the gutter."""

        if self._destroyed:
            return

        if not self.show_line_numbers:
            return

        if self._updating_gutter:
            return

        self._updating_gutter = True

        try:

            self.gutter.delete("all")

            end_index = self.text.index(
                "end-1c"
            )

            total_lines = int(
                end_index.split(".")[0]
            )

            digits = max(
                2,
                len(str(total_lines)),
            )

            width = (
                self.line_font.measure("9" * digits)
                + 18
            )

            self.gutter.configure(
                width=width,
            )

            current_line = int(
                self.text.index("insert").split(".")[0]
            )

            first_visible = self.text.index(
                "@0,0"
            )

            index = first_visible

            if self.theme == "dark":
                normal_color = "#858585"
                active_color = "#FFFFFF"
            else:
                normal_color = "#777777"
                active_color = "#000000"

            visible_height = self.text.winfo_height()

            while True:

                display_info = self.text.dlineinfo(
                    index
                )

                if display_info is None:
                    break

                y_position = display_info[1]

                line_number = int(
                    index.split(".")[0]
                )

                if line_number == current_line:
                    color = active_color
                else:
                    color = normal_color

                self.gutter.create_text(
                    width - 8,
                    y_position + 1,
                    anchor="ne",
                    text=str(line_number),
                    fill=color,
                    font=self.line_font,
                )

                next_index = self.text.index(
                    f"{index} + 1line"
                )

                if next_index == index:
                    break

                if next_index == "end":
                    break

                next_info = self.text.dlineinfo(
                    next_index
                )

                if next_info is None:
                    break

                if next_info[1] >= visible_height:
                    break

                index = next_index

        except tk.TclError:
            pass

        finally:
            self._updating_gutter = False

    def _on_gutter_click(self, event: Any) -> None:
        """Place the cursor on the line selected in the gutter."""

        try:

            index = self.text.index(
                f"@0,{event.y}"
            )

            line = index.split(".")[0]

            self.go_to_line(
                int(line)
            )

        except (tk.TclError, ValueError):
            pass

    # ---------------------------------------------------------
    # CURRENT LINE
    # ---------------------------------------------------------

    def update_current_line(self) -> None:
        """Highlight the line containing the insertion cursor."""

        if self._destroyed:
            return

        if not self.current_line_highlight:
            return

        try:

            self.text.tag_remove(
                "current_line",
                "1.0",
                "end",
            )

            current_line = self.text.index(
                "insert linestart"
            )

            line_end = self.text.index(
                "insert lineend"
            )

            self.text.tag_add(
                "current_line",
                current_line,
                line_end,
            )

            self.text.tag_lower(
                "current_line"
            )

        except tk.TclError:
            pass

        self.update_line_numbers()

    # ---------------------------------------------------------
    # EDITOR EVENT HANDLERS
    # ---------------------------------------------------------

    def _on_key_release(self, event: Any = None) -> None:

        if self._destroyed:
            return

        self.update_current_line()
        self.update_line_numbers()

    def _on_cursor_change(self, event: Any = None) -> None:

        if self._destroyed:
            return

        self.update_current_line()
        self.update_line_numbers()

    def _on_resize(self, event: Any = None) -> None:

        if self._destroyed:
            return

        self.update_line_numbers()

    def _on_modified(self, event: Any = None) -> None:
        """Update line numbers after text modifications."""

        if self._destroyed:
            return

        try:

            if self.text.edit_modified():
                self.text.edit_modified(False)

        except tk.TclError:
            return

        self.after_idle(
            self._refresh_editor,
        )

    def _refresh_editor(self) -> None:

        if self._destroyed:
            return

        self.update_line_numbers()
        self.update_current_line()

    # ---------------------------------------------------------
    # INDENTATION
    # ---------------------------------------------------------

    def _insert_tab(self, event: Any = None) -> str:
        """Insert spaces instead of a tab character."""

        spaces = " " * self.INDENT_SIZE

        try:

            if self.text.tag_ranges("sel"):

                self.text.delete(
                    "sel.first",
                    "sel.last",
                )

            self.text.insert(
                "insert",
                spaces,
            )

        except tk.TclError:
            pass

        return "break"

    def _automatic_indent(self, event: Any = None) -> str:
        """Insert a newline and preserve the previous line indentation."""

        try:

            current_line = self.text.get(
                "insert linestart",
                "insert",
            )

            indentation = (
                current_line[
                    :len(current_line) - len(
                        current_line.lstrip(" \t")
                    )
                ]
            )

            stripped = current_line.strip()

            if stripped.endswith(":"):
                indentation += " " * self.INDENT_SIZE

            if self.text.tag_ranges("sel"):

                self.text.delete(
                    "sel.first",
                    "sel.last",
                )

            self.text.insert(
                "insert",
                "\n" + indentation,
            )

            self.text.see("insert")

        except tk.TclError:
            pass

        return "break"

    def _unindent_selection(self, event: Any = None) -> str:
        """Remove up to four leading spaces from selected lines."""

        try:

            if self.text.tag_ranges("sel"):

                start = self.text.index(
                    "sel.first linestart"
                )

                end = self.text.index(
                    "sel.last linestart"
                )

                final_line = int(
                    end.split(".")[0]
                )

                last_selected_char = self.text.index(
                    "sel.last"
                )

                last_column = int(
                    last_selected_char.split(".")[1]
                )

                if last_column == 0 and final_line > int(
                    start.split(".")[0]
                ):
                    end = self.text.index(
                        f"{end} - 1line"
                    )

                first_line = int(
                    start.split(".")[0]
                )

                last_line = int(
                    end.split(".")[0]
                )

            else:

                first_line = int(
                    self.text.index("insert").split(".")[0]
                )

                last_line = first_line

            for line_number in range(
                first_line,
                last_line + 1,
            ):

                line_start = f"{line_number}.0"

                line_content = self.text.get(
                    line_start,
                    f"{line_number}.end",
                )

                spaces = len(
                    line_content
                ) - len(
                    line_content.lstrip(" ")
                )

                remove_count = min(
                    self.INDENT_SIZE,
                    spaces,
                )

                if remove_count:
                    self.text.delete(
                        line_start,
                        f"{line_start} + {remove_count}c",
                    )

        except tk.TclError:
            pass

        return "break"

    # ---------------------------------------------------------
    # COMMENT TOGGLE
    # ---------------------------------------------------------

    def _toggle_comment(self, event: Any = None) -> str:
        """Toggle # comments on the selected lines."""

        try:

            if self.text.tag_ranges("sel"):

                first = int(
                    self.text.index(
                        "sel.first linestart"
                    ).split(".")[0]
                )

                last_index = self.text.index(
                    "sel.last"
                )

                last = int(
                    self.text.index(
                        "sel.last linestart"
                    ).split(".")[0]
                )

                if int(last_index.split(".")[1]) == 0 and last > first:
                    last -= 1

            else:

                first = int(
                    self.text.index("insert").split(".")[0]
                )

                last = first

            lines = []

            for line_number in range(
                first,
                last + 1,
            ):

                content = self.text.get(
                    f"{line_number}.0",
                    f"{line_number}.end",
                )

                lines.append(content)

            nonempty = [
                line for line in lines
                if line.strip()
            ]

            should_uncomment = bool(nonempty) and all(
                line.lstrip().startswith("#")
                for line in nonempty
            )

            for offset, line in enumerate(lines):

                line_number = first + offset

                if not line.strip():
                    continue

                start = f"{line_number}.0"

                if should_uncomment:

                    leading = len(line) - len(
                        line.lstrip()
                    )

                    comment_position = (
                        f"{line_number}.{leading}"
                    )

                    self.text.delete(
                        comment_position,
                        f"{comment_position} + 1c",
                    )

                    if self.text.get(
                        comment_position,
                        f"{comment_position} + 1c",
                    ) == " ":

                        self.text.delete(
                            comment_position,
                            f"{comment_position} + 1c",
                        )

                else:

                    leading = len(line) - len(
                        line.lstrip()
                    )

                    position = f"{line_number}.{leading}"

                    self.text.insert(
                        position,
                        "# ",
                    )

            self.update_line_numbers()

        except tk.TclError:
            pass

        return "break"

    # ---------------------------------------------------------
    # SOURCE ACCESS
    # ---------------------------------------------------------

    def get_code(self) -> str:
        """Return all editor source text."""

        return self.text.get(
            "1.0",
            "end-1c",
        )

    def set_code(self, source: str) -> None:
        """Replace the current editor contents."""

        source = str(source)

        self.text.delete(
            "1.0",
            "end",
        )

        self.text.insert(
            "1.0",
            source,
        )

        self.text.mark_set(
            "insert",
            "1.0",
        )

        self.text.see("1.0")

        self.text.edit_modified(False)

        self.highlighter.highlight()

        self.update_line_numbers()
        self.update_current_line()

    def append_code(self, source: str) -> None:
        """Append source text to the editor."""

        self.text.insert(
            "end-1c",
            str(source),
        )

        self.text.see("end")

        self.highlighter.highlight()

        self.update_line_numbers()

    def clear(self) -> None:

        self.set_code("")

    def get_line_count(self) -> int:

        return int(
            self.text.index(
                "end-1c"
            ).split(".")[0]
        )

    def get_cursor_position(self) -> tuple[int, int]:
        """Return one-based line and column."""

        line, column = self.text.index(
            "insert"
        ).split(".")

        return (
            int(line),
            int(column) + 1,
        )

    def get_selected_text(self) -> str | None:

        try:

            return self.text.get(
                "sel.first",
                "sel.last",
            )

        except tk.TclError:

            return None

    def replace_selection(self, value: str) -> None:

        try:

            if self.text.tag_ranges("sel"):

                self.text.delete(
                    "sel.first",
                    "sel.last",
                )

            self.text.insert(
                "insert",
                value,
            )

            self.text.see("insert")

        except tk.TclError:
            pass

    # ---------------------------------------------------------
    # NAVIGATION
    # ---------------------------------------------------------

    def go_to_line(self, line_number: int) -> None:
        """Move cursor to a specific line."""

        line_number = int(line_number)

        if not 1 <= line_number <= self.get_line_count():
            raise ValueError(
                f"Line must be between 1 and {self.get_line_count()}"
            )

        self.text.mark_set(
            "insert",
            f"{line_number}.0",
        )

        self.text.see("insert")

        self.focus_editor()

        self.update_current_line()

    def go_to_position(
        self,
        line_number: int,
        column_number: int,
    ) -> None:

        index = (
            f"{int(line_number)}."
            f"{int(column_number)}"
        )

        self.text.mark_set(
            "insert",
            index,
        )

        self.text.see("insert")

        self.focus_editor()

        self.update_current_line()

    def focus_editor(self) -> None:

        self.text.focus_set()

    # ---------------------------------------------------------
    # EDIT OPERATIONS
    # ---------------------------------------------------------

    def undo(self) -> None:

        try:
            self.text.edit_undo()
        except tk.TclError:
            pass

        self.update_current_line()

    def redo(self) -> None:

        try:
            self.text.edit_redo()
        except tk.TclError:
            pass

        self.update_current_line()

    def cut(self) -> None:

        self.text.event_generate(
            "<<Cut>>"
        )

    def copy(self) -> None:

        self.text.event_generate(
            "<<Copy>>"
        )

    def paste(self) -> None:

        self.text.event_generate(
            "<<Paste>>"
        )

    def select_all(self) -> None:

        self.text.tag_add(
            "sel",
            "1.0",
            "end-1c",
        )

        self.text.mark_set(
            "insert",
            "1.0",
        )

        self.text.see("insert")

    def _select_all_event(self, event: Any = None) -> str:

        self.select_all()
        return "break"

    # ---------------------------------------------------------
    # FONT OPERATIONS
    # ---------------------------------------------------------

    def set_font_size(self, size: int) -> None:

        size = int(size)

        if not 6 <= size <= 40:
            raise ValueError(
                "Font size must be between 6 and 40"
            )

        self.font_size = size

        self.editor_font.configure(
            size=size
        )

        self.line_font.configure(
            size=size
        )

        self.update_line_numbers()

    def increase_font_size(self) -> None:

        self.set_font_size(
            min(40, self.font_size + 1)
        )

    def decrease_font_size(self) -> None:

        self.set_font_size(
            max(6, self.font_size - 1)
        )

    # ---------------------------------------------------------
    # FILE OPENING
    # ---------------------------------------------------------

    def open_file(
        self,
        path: str | Path | None = None,
    ) -> Path | None:
        """Open a source file in the editor."""

        if path is None:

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
                return None

            path = selected

        file_path = Path(path)

        try:

            source = file_path.read_text(
                encoding="utf-8",
            )

            self.set_code(source)

            return file_path

        except (OSError, UnicodeError) as exc:

            messagebox.showerror(
                "Open File Error",
                str(exc),
                parent=self,
            )

            return None

    # ---------------------------------------------------------
    # FILE SAVING
    # ---------------------------------------------------------

    def save_file(
        self,
        path: str | Path | None = None,
    ) -> Path | None:
        """Save editor source to a file."""

        if path is None:

            selected = filedialog.asksaveasfilename(
                parent=self,
                title="Save CPU123 Source",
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

            path = selected

        file_path = Path(path)

        try:

            file_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            file_path.write_text(
                self.get_code(),
                encoding="utf-8",
                newline="\n",
            )

            self.text.edit_modified(False)

            return file_path

        except (OSError, UnicodeError) as exc:

            messagebox.showerror(
                "Save File Error",
                str(exc),
                parent=self,
            )

            return None

    # ---------------------------------------------------------
    # EDITOR STATE
    # ---------------------------------------------------------

    @property
    def modified(self) -> bool:

        try:
            return bool(
                self.text.edit_modified()
            )
        except tk.TclError:
            return False

    def set_modified(self, modified: bool = True) -> None:

        self.text.edit_modified(
            bool(modified)
        )

    def get_editor_state(self) -> dict[str, Any]:

        line, column = self.get_cursor_position()

        return {
            "theme": self.theme,
            "font_size": self.font_size,
            "line_count": self.get_line_count(),
            "cursor_line": line,
            "cursor_column": column,
            "modified": self.modified,
            "show_line_numbers": self.show_line_numbers,
        }

    # ---------------------------------------------------------
    # CLEANUP
    # ---------------------------------------------------------

    def destroy(self) -> None:

        if self._destroyed:
            return

        self._destroyed = True

        if hasattr(self, "highlighter"):
            self.highlighter.close()

        super().destroy()


# Backward-compatible class names.
CPU123Editor = CodeEditor
Editor = CodeEditor
