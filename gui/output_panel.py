"""CPU123 compiler output and diagnostics panel."""

from __future__ import annotations

import json
import tkinter as tk
from tkinter import ttk, font as tkfont
from typing import Any


class OutputPanel(ttk.Frame):
    """Tabbed output panel for CPU123 compiler."""

    TAB_NAMES = (
        "Output",
        "Errors",
        "IR",
        "Assembly",
        "Hex",
        "Java",
        "Statistics",
    )

    def __init__(
        self,
        master: Any,
        theme: str = "dark",
        font_size: int = 10,
        **kwargs: Any,
    ) -> None:

        super().__init__(master, **kwargs)

        self.theme = theme

        self.content_font = tkfont.Font(
            family="Consolas",
            size=font_size,
        )

        self.notebook = ttk.Notebook(self)

        self.notebook.pack(
            fill="both",
            expand=True,
        )

        self.widgets: dict[str, tk.Text] = {}
        self.frames: dict[str, ttk.Frame] = {}

        self._create_tabs()
        self._configure_theme()

    def _create_tabs(self) -> None:
        """Create a text widget for each output tab."""

        for tab_name in self.TAB_NAMES:

            frame = ttk.Frame(self.notebook)

            text = tk.Text(
                frame,
                wrap="none",
                font=self.content_font,
                padx=8,
                pady=8,
                borderwidth=0,
                relief="flat",
                undo=False,
                state="disabled",
            )

            vertical = ttk.Scrollbar(
                frame,
                orient="vertical",
                command=text.yview,
            )

            horizontal = ttk.Scrollbar(
                frame,
                orient="horizontal",
                command=text.xview,
            )

            text.configure(
                yscrollcommand=vertical.set,
                xscrollcommand=horizontal.set,
            )

            frame.rowconfigure(0, weight=1)
            frame.columnconfigure(0, weight=1)

            text.grid(
                row=0,
                column=0,
                sticky="nsew",
            )

            vertical.grid(
                row=0,
                column=1,
                sticky="ns",
            )

            horizontal.grid(
                row=1,
                column=0,
                sticky="ew",
            )

            self.notebook.add(
                frame,
                text=tab_name,
            )

            self.widgets[tab_name] = text
            self.frames[tab_name] = frame

    def _configure_theme(self) -> None:

        if self.theme == "dark":

            for text in self.widgets.values():

                text.configure(
                    background="#1E1E1E",
                    foreground="#D4D4D4",
                    insertbackground="#FFFFFF",
                    selectbackground="#264F78",
                    selectforeground="#FFFFFF",
                )

            self.widgets["Errors"].configure(
                foreground="#F48771"
            )

            self.widgets["Hex"].configure(
                foreground="#B5CEA8"
            )

        else:

            for text in self.widgets.values():

                text.configure(
                    background="#FFFFFF",
                    foreground="#202020",
                    insertbackground="#000000",
                    selectbackground="#ADD6FF",
                    selectforeground="#000000",
                )

            self.widgets["Errors"].configure(
                foreground="#B00020"
            )

    def set_theme(self, theme: str) -> None:

        if theme not in {"dark", "light"}:

            raise ValueError(
                "Theme must be 'dark' or 'light'"
            )

        self.theme = theme

        self._configure_theme()

    def _get_tab(self, tab_name: str) -> tk.Text:

        if tab_name not in self.widgets:

            raise KeyError(
                f"Unknown output tab: {tab_name}"
            )

        return self.widgets[tab_name]

    def set_text(
        self,
        tab_name: str,
        content: Any,
        select: bool = False,
    ) -> None:
        """Replace the text of a selected output tab."""

        widget = self._get_tab(tab_name)

        if isinstance(content, str):
            value = content

        elif content is None:
            value = ""

        else:
            value = str(content)

        widget.configure(state="normal")

        widget.delete(
            "1.0",
            "end",
        )

        if value:
            widget.insert(
                "1.0",
                value,
            )

        widget.configure(state="disabled")

        if select:
            self.show_tab(tab_name)

    def append_text(
        self,
        tab_name: str,
        content: Any,
        newline: bool = True,
        select: bool = False,
    ) -> None:

        widget = self._get_tab(tab_name)

        widget.configure(state="normal")

        widget.insert(
            "end",
            str(content),
        )

        if newline:
            widget.insert("end", "\n")

        widget.see("end")

        widget.configure(state="disabled")

        if select:
            self.show_tab(tab_name)

    def clear_tab(self, tab_name: str) -> None:

        self.set_text(
            tab_name,
            "",
        )

    def clear_all(self) -> None:

        for tab_name in self.TAB_NAMES:
            self.clear_tab(tab_name)

    def show_tab(self, tab_name: str) -> None:
        """Select an output tab by name."""

        frame = self.frames.get(tab_name)

        if frame is None:

            raise KeyError(
                f"Unknown output tab: {tab_name}"
            )

        self.notebook.select(frame)

    # ---------------------------------------------------------
    # Convenience methods
    # ---------------------------------------------------------

    def set_output(self, content: Any) -> None:

        self.set_text(
            "Output",
            content,
            select=True,
        )

    def append_output(self, content: Any) -> None:

        self.append_text(
            "Output",
            content,
        )

    def set_errors(self, content: Any) -> None:

        self.set_text(
            "Errors",
            content,
            select=True,
        )

    def set_ir(self, content: Any) -> None:

        self.set_text(
            "IR",
            content,
        )

    def set_assembly(self, content: Any) -> None:

        self.set_text(
            "Assembly",
            content,
        )

    def set_hex(self, content: Any) -> None:

        self.set_text(
            "Hex",
            content,
        )

    def set_java(self, content: Any) -> None:

        self.set_text(
            "Java",
            content,
        )

    def set_statistics(self, content: Any) -> None:

        if isinstance(content, dict):

            formatted = json.dumps(
                content,
                indent=4,
                default=str,
            )

        else:

            formatted = str(content)

        self.set_text(
            "Statistics",
            formatted,
        )

    def show_compile_results(
        self,
        ir: str = "",
        assembly: str = "",
        hex_code: str = "",
        statistics: dict[str, Any] | None = None,
    ) -> None:

        self.set_ir(ir)
        self.set_assembly(assembly)
        self.set_hex(hex_code)

        if statistics is not None:
            self.set_statistics(statistics)

        self.show_tab("Assembly")

    def get_text(self, tab_name: str) -> str:

        widget = self._get_tab(tab_name)

        return widget.get(
            "1.0",
            "end-1c",
        )

    def copy_tab(self, tab_name: str) -> None:

        content = self.get_text(tab_name)

        self.clipboard_clear()
        self.clipboard_append(content)


CPU123OutputPanel = OutputPanel