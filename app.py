
from __future__ import annotations

import ast
import io
import json
import traceback
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import streamlit as st


# ============================================================
# CPU123 PYTHON COMPILER - STREAMLIT WEB IDE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"

st.set_page_config(
    page_title="CPU123 Python Compiler",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM STYLING
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #e2e8f0;
    }

    .main-title {
        font-size: 36px;
        font-weight: 800;
        color: #38bdf8;
    }

    .subtitle {
        color: #94a3b8;
        font-size: 15px;
    }

    .stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: bold;
        min-height: 42px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DEFAULT SOURCE
# ============================================================

DEFAULT_SOURCE = """# CPU123 Python Compiler
# Sample program

a = 10
b = 20

c = a + b

print(c)
"""


# ============================================================
# SESSION STATE
# ============================================================

defaults = {
    "cpu123_source": DEFAULT_SOURCE,
    "cpu123_ir": None,
    "cpu123_ir_text": "",
    "cpu123_build": None,
    "cpu123_execution": None,
    "cpu123_java": "",
    "cpu123_error": "",
    "cpu123_status": "Ready",
    "cpu123_action": "",
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ============================================================
# COMPILER PIPELINE
# These functions reuse the existing project modules.
# ============================================================

def build_ir(source: str) -> Any:
    """Generate intermediate representation."""

    if not source.strip():
        raise RuntimeError(
            "The editor is empty. Enter a Python program first."
        )

    try:
        from intermediate.ir_generator import IRGenerator

    except ImportError as exc:
        raise RuntimeError(
            "Could not import intermediate.ir_generator.IRGenerator. "
            "Check your intermediate package and dependencies."
        ) from exc

    generator = IRGenerator()

    if not hasattr(generator, "generate"):
        raise RuntimeError(
            "IRGenerator does not implement generate(source)."
        )

    return generator.generate(source)


def format_ir(program: Any) -> str:
    """Format the IR using the project's existing display interface."""

    display = getattr(program, "display", None)

    if callable(display):
        captured = io.StringIO()

        with redirect_stdout(captured):
            returned = display()

        if isinstance(returned, str):
            return returned

        printed = captured.getvalue()

        if printed.strip():
            return printed

    instructions = getattr(program, "instructions", None)

    if instructions is None:
        instructions = getattr(program, "code", None)

    if instructions is not None:
        try:
            return "\n".join(
                f"{index:04d}: {instruction}"
                for index, instruction in enumerate(instructions)
            )
        except TypeError:
            pass

    return str(program)


def compile_cpu123(source: str) -> dict:
    """Run the existing IR and CPU123 backend pipeline."""

    ir_program = build_ir(source)
    ir_text = format_ir(ir_program)

    try:
        from backend.cpu123_codegen import CPU123CodeGenerator

    except ImportError as exc:
        raise RuntimeError(
            "Could not import backend.cpu123_codegen.CPU123CodeGenerator."
        ) from exc

    backend = CPU123CodeGenerator()
    result = backend.generate(ir_program)

    return {
        "ir": ir_program,
        "ir_text": ir_text,
        "build": result,
    }


def execute_cpu123(build_result: Any) -> Any:
    """Execute compiled binary using the CPU123 virtual machine."""

    try:
        from cpu123.virtual_machine import CPU123VirtualMachine

    except ImportError as exc:
        raise RuntimeError(
            "Could not import CPU123VirtualMachine. "
            "Check cpu123/virtual_machine.py."
        ) from exc

    binary = getattr(build_result, "binary", None)

    if binary is None:
        raise RuntimeError(
            "The CPU123 backend did not return a binary attribute."
        )

    virtual_machine = CPU123VirtualMachine()

    return virtual_machine.run(binary)


def generate_java_source(ir_program: Any) -> str:
    """Generate Java source using the existing Java backend."""

    try:
        from java_backend.java_generator import JavaCodeGenerator

    except ImportError as exc:
        raise RuntimeError(
            "Could not import JavaCodeGenerator. "
            "Check java_backend/java_generator.py."
        ) from exc

    generator = JavaCodeGenerator(
        class_name="CPU123Program",
        strict=True,
    )

    return generator.generate(ir_program)


def get_execution_output(execution: Any) -> str:
    """Extract output and execution statistics."""

    output_lines = getattr(execution, "output", [])

    output_text = getattr(
        execution,
        "output_text",
        None,
    )

    if not output_text:
        if isinstance(output_lines, str):
            output_text = output_lines
        else:
            output_text = "\n".join(
                str(value) for value in output_lines
            )

    if not output_text:
        output_text = (
            "Program completed successfully. "
            "No output was produced."
        )

    cycles = getattr(execution, "cycles", 0)
    instructions = getattr(
        execution,
        "instructions_executed",
        0,
    )

    return (
        f"{output_text}\n\n"
        f"Execution cycles: {cycles}\n"
        f"Instructions executed: {instructions}"
    )


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<div class="main-title">⚡ CPU123 Python Compiler</div>',
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="subtitle">'
    'Python source to CPU123 intermediate representation, '
    'machine code and virtual-machine execution.'
    '</div>',
    unsafe_allow_html=True,
)

st.divider()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("⚙️ CPU123 Studio")

    page = st.radio(
        "Navigation",
        [
            "Compiler Dashboard",
            "Architecture",
            "Project Information",
        ],
    )

    st.divider()

    st.subheader("Processor Specifications")

    st.write("Architecture: CPU123")
    st.write("Instruction width: 24-bit")
    st.write("General registers: 16")
    st.write("ALU datapath: 32-bit")
    st.write("DSP accumulator: 64-bit")

    st.divider()

    st.write("**Compiler Status**")
    st.info(st.session_state.cpu123_status)

    st.caption("CPU123 Python Compiler")


# ============================================================
# COMPILER DASHBOARD
# ============================================================

if page == "Compiler Dashboard":

    st.subheader("🖥️ Compiler Dashboard")

    st.write(
        "Write your Python program, compile it for CPU123, "
        "and execute it using the CPU123 virtual machine."
    )

    left, right = st.columns([1.6, 1])

    with left:

        st.markdown("### 📝 Python Source Editor")

        source = st.text_area(
            "Python Source Code",
            key="cpu123_source",
            height=390,
            label_visibility="collapsed",
        )

        st.caption(
            "Write Python source code in the editor."
        )

    with right:

        st.markdown("### 📊 Source Information")

        line_count = len(source.splitlines())
        character_count = len(source)

        st.metric("Lines of Code", line_count)
        st.metric("Characters", character_count)

        try:
            parsed = ast.parse(source)
            node_count = sum(1 for _ in ast.walk(parsed))
            st.metric("Python AST Nodes", node_count)
            st.success("Python syntax is valid.")

        except SyntaxError as exc:
            st.metric("Python AST Nodes", 0)
            st.warning(
                f"Python syntax issue: {exc.msg}, "
                f"line {exc.lineno}"
            )

    st.divider()

    # --------------------------------------------------------
    # COMPILER ACTION BUTTONS
    # --------------------------------------------------------

    st.markdown("### ⚡ Compiler Controls")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        compile_clicked = st.button(
            "🔧 Compile CPU123",
            use_container_width=True,
        )

    with col2:
        run_clicked = st.button(
            "▶ Run Program",
            use_container_width=True,
        )

    with col3:
        java_clicked = st.button(
            "☕ Generate Java",
            use_container_width=True,
        )

    with col4:
        clear_clicked = st.button(
            "🗑️ Clear",
            use_container_width=True,
        )

    # --------------------------------------------------------
    # CLEAR EDITOR
    # --------------------------------------------------------

    if clear_clicked:

        st.session_state.cpu123_source = ""
        st.session_state.cpu123_ir = None
        st.session_state.cpu123_ir_text = ""
        st.session_state.cpu123_build = None
        st.session_state.cpu123_execution = None
        st.session_state.cpu123_java = ""
        st.session_state.cpu123_error = ""
        st.session_state.cpu123_action = ""
        st.session_state.cpu123_status = "Ready"

        st.rerun()

    # --------------------------------------------------------
    # COMPILE
    # --------------------------------------------------------

    if compile_clicked:

        try:

            with st.spinner("Compiling CPU123 program..."):

                pipeline = compile_cpu123(source)

                st.session_state.cpu123_ir = pipeline["ir"]
                st.session_state.cpu123_ir_text = pipeline["ir_text"]
                st.session_state.cpu123_build = pipeline["build"]

                st.session_state.cpu123_execution = None
                st.session_state.cpu123_error = ""
                st.session_state.cpu123_action = "compile"
                st.session_state.cpu123_status = "Compilation successful"

            st.success(
                "CPU123 compilation completed successfully."
            )

        except Exception as exc:

            st.session_state.cpu123_error = (
                f"{type(exc).__name__}: {exc}\n\n"
                f"{traceback.format_exc()}"
            )

            st.session_state.cpu123_action = "error"
            st.session_state.cpu123_status = "Compilation failed"

            st.error(f"Compilation failed: {exc}")

    # --------------------------------------------------------
    # RUN
    # --------------------------------------------------------

    elif run_clicked:

        try:

            with st.spinner(
                "Compiling and executing on CPU123 VM..."
            ):

                pipeline = compile_cpu123(source)

                st.session_state.cpu123_ir = pipeline["ir"]
                st.session_state.cpu123_ir_text = pipeline["ir_text"]
                st.session_state.cpu123_build = pipeline["build"]

                execution = execute_cpu123(
                    pipeline["build"]
                )

                st.session_state.cpu123_execution = execution
                st.session_state.cpu123_error = ""
                st.session_state.cpu123_action = "run"
                st.session_state.cpu123_status = "Execution successful"

            st.success(
                "CPU123 program executed successfully."
            )

        except Exception as exc:

            st.session_state.cpu123_error = (
                f"{type(exc).__name__}: {exc}\n\n"
                f"{traceback.format_exc()}"
            )

            st.session_state.cpu123_action = "error"
            st.session_state.cpu123_status = "Execution failed"

            st.error(f"Execution failed: {exc}")

    # --------------------------------------------------------
    # JAVA GENERATION
    # --------------------------------------------------------

    elif java_clicked:

        try:

            with st.spinner("Generating Java source..."):

                ir_program = build_ir(source)
                java_source = generate_java_source(ir_program)

                st.session_state.cpu123_ir = ir_program
                st.session_state.cpu123_ir_text = format_ir(ir_program)
                st.session_state.cpu123_java = java_source

                st.session_state.cpu123_error = ""
                st.session_state.cpu123_action = "java"
                st.session_state.cpu123_status = "Java generation successful"

            st.success("Java source generated successfully.")

        except Exception as exc:

            st.session_state.cpu123_error = (
                f"{type(exc).__name__}: {exc}\n\n"
                f"{traceback.format_exc()}"
            )

            st.session_state.cpu123_action = "error"
            st.session_state.cpu123_status = "Java generation failed"

            st.error(f"Java generation failed: {exc}")

    # --------------------------------------------------------
    # COMPILER OUTPUT TABS
    # --------------------------------------------------------

    st.divider()

    st.subheader("🔬 Compiler Output")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Execution Console",
            "Intermediate Code",
            "CPU123 Assembly",
            "Machine Code",
            "Java Backend",
        ]
    )

    with tab1:

        st.markdown("#### Program Execution Output")

        execution = st.session_state.cpu123_execution

        if execution is not None:

            st.success("Execution completed.")

            output_text = get_execution_output(execution)

            st.code(output_text, language="text")

            st.download_button(
                "Download Execution Output",
                data=output_text,
                file_name="cpu123_execution_output.txt",
                mime="text/plain",
            )

        elif st.session_state.cpu123_error:

            st.error("Compiler or execution error.")

            with st.expander("View detailed error"):
                st.code(
                    st.session_state.cpu123_error,
                    language="text",
                )

        else:

            st.info(
                "Click Compile CPU123 or Run Program "
                "to see the results here."
            )

    with tab2:

        st.markdown("#### Intermediate Representation")

        ir_text = st.session_state.cpu123_ir_text

        if ir_text:

            st.code(ir_text, language="text")

            st.download_button(
                "Download IR",
                data=ir_text,
                file_name="cpu123_ir.txt",
                mime="text/plain",
            )

        else:

            st.info("No intermediate representation generated yet.")

    with tab3:

        st.markdown("#### CPU123 Assembly")

        build = st.session_state.cpu123_build

        if build is not None:

            assembly = getattr(build, "assembly", "")

            if assembly:

                st.code(str(assembly), language="asm")

                st.download_button(
                    "Download Assembly",
                    data=str(assembly),
                    file_name="cpu123_program.asm",
                    mime="text/plain",
                )

            else:

                st.warning(
                    "The backend result does not expose "
                    "an assembly attribute."
                )

        else:

            st.info("Compile your program to generate assembly.")

    with tab4:

        st.markdown("#### CPU123 Machine Code")

        build = st.session_state.cpu123_build

        if build is not None:

            hex_dump = getattr(build, "hex_dump", "")

            binary = getattr(build, "binary", None)

            if hex_dump:

                st.code(str(hex_dump), language="text")

                st.download_button(
                    "Download Hex Dump",
                    data=str(hex_dump),
                    file_name="cpu123_program.hex",
                    mime="text/plain",
                )

            else:

                st.info(
                    "The backend did not expose a hex_dump attribute."
                )

            if isinstance(binary, (bytes, bytearray)):

                st.download_button(
                    "Download CPU123 Binary",
                    data=bytes(binary),
                    file_name="cpu123_program.cpu123",
                    mime="application/octet-stream",
                )

            elif isinstance(binary, str):

                st.download_button(
                    "Download CPU123 Binary",
                    data=binary.encode("utf-8"),
                    file_name="cpu123_program.cpu123",
                    mime="application/octet-stream",
                )

            else:

                st.warning(
                    "The binary output is not available as "
                    "bytes or text for download."
                )

            statistics = getattr(build, "stats", {})

            st.markdown("#### Compilation Statistics")

            if statistics:
                st.json(statistics)
            else:
                st.info("No compilation statistics supplied.")

        else:

            st.info("Compile your program to generate machine code.")

    with tab5:

        st.markdown("#### Java Source Code")

        java_source = st.session_state.cpu123_java

        if java_source:

            st.code(java_source, language="java")

            st.download_button(
                "Download Java Source",
                data=java_source,
                file_name="CPU123Program.java",
                mime="text/x-java-source",
            )

        else:

            st.info(
                "Click Generate Java to create Java source code."
            )


# ============================================================
# ARCHITECTURE PAGE
# ============================================================

elif page == "Architecture":

    st.subheader("🏗️ CPU123 Processor Architecture")

    st.write(
        "Explore the CPU123 processor architecture and its components."
    )

    architecture_image = ASSETS_DIR / "cpu123_architecture.png"

    if architecture_image.exists():

        st.image(
            str(architecture_image),
            caption="CPU123 Processor Architecture",
            use_container_width=True,
        )

    else:

        st.warning(
            "Architecture image not found. "
            "Place cpu123_architecture.png inside assets/."
        )

    st.divider()

    components = {
        "Program Counter": "Tracks instruction addresses.",
        "Instruction Memory": "Stores processor instructions.",
        "Control Unit": "Coordinates instruction decoding and execution.",
        "Register File": "Contains general-purpose registers.",
        "ALU": "Performs arithmetic and logical operations.",
        "Data Memory": "Stores program data.",
        "DSP Unit": "Supports digital signal processing operations.",
    }

    for name, description in components.items():

        with st.expander(name):
            st.write(description)


# ============================================================
# PROJECT INFORMATION PAGE
# ============================================================

elif page == "Project Information":

    st.subheader("📚 About CPU123 Python Compiler")

    st.write(
        """
        CPU123 Python Compiler is a custom compiler and processor
        development project.

        Its software toolchain includes Python source processing,
        intermediate representation, CPU123-specific code generation,
        virtual-machine execution and Java source generation.
        """
    )

    st.markdown("### Technology Stack")

    technologies = [
        "Python",
        "Streamlit",
        "Abstract Syntax Tree",
        "Intermediate Representation",
        "Custom CPU123 Instruction Set",
        "Virtual Machine",
        "Verilog HDL",
        "Digital Signal Processing",
        "Java Backend",
    ]

    for technology in technologies:
        st.write(f"• {technology}")

    st.divider()

    st.markdown("### Project Modules")

    modules = [
        "frontend",
        "intermediate",
        "backend",
        "cpu123",
        "dsp",
        "analog",
        "java_backend",
        "hardware",
        "gui",
    ]

    for module in modules:

        if (BASE_DIR / module).exists():
            st.write(f"✅ {module}")
        else:
            st.write(f"⚪ {module} (not found)")

    st.divider()

    st.link_button(
        "View GitHub Repository",
        "https://github.com/SautX/CPU123-Python-Compiler",
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#64748b;padding:15px;">
        CPU123 Python Compiler
        <br>
        Custom Processor and Compiler Development
    </div>
    """,
    unsafe_allow_html=True,
)
