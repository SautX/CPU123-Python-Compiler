
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import streamlit as st


# ============================================================
# CPU123 PYTHON COMPILER - STREAMLIT WEB APPLICATION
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
# CUSTOM CSS
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b1120;
        color: #e2e8f0;
    }

    .main-title {
        font-size: 38px;
        font-weight: 800;
        color: #38bdf8;
        margin-bottom: 5px;
    }

    .subtitle {
        font-size: 15px;
        color: #94a3b8;
        margin-bottom: 25px;
    }

    .info-card {
        background: #172033;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #334155;
        margin-bottom: 12px;
    }

    .info-label {
        color: #94a3b8;
        font-size: 13px;
    }

    .info-value {
        color: #38bdf8;
        font-size: 25px;
        font-weight: bold;
    }

    div.stButton > button {
        background-color: #0284c7;
        color: white;
        border-radius: 8px;
        border: none;
        font-weight: bold;
        padding: 10px 20px;
    }

    div.stButton > button:hover {
        background-color: #0369a1;
        color: white;
    }

    </style>
    """,
    unsafe_allow_html=True,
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
    'A Python source analysis environment for the CPU123 processor architecture.'
    '</div>',
    unsafe_allow_html=True,
)

st.divider()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.title("⚙️ CPU123 Studio")

    st.markdown("### Navigation")

    page = st.radio(
        "Select a section",
        [
            "Compiler Dashboard",
            "Architecture",
            "Project Information",
        ],
    )

    st.divider()

    st.markdown("### Processor Specifications")

    st.write("**Architecture:** CPU123")
    st.write("**Instruction width:** 24-bit")
    st.write("**General registers:** 16")
    st.write("**ALU datapath:** 32-bit")
    st.write("**DSP accumulator:** 64-bit")

    st.divider()

    st.caption("CPU123 Python Compiler")
    st.caption("Development build")


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def analyze_python_source(source: str) -> dict:
    """Validate Python syntax and collect source statistics."""

    result = {
        "valid": False,
        "error": None,
        "line_count": len(source.splitlines()),
        "character_count": len(source),
        "node_count": 0,
        "node_types": {},
        "ast": None,
    }

    try:
        parsed_ast = ast.parse(source)

        result["valid"] = True
        result["node_count"] = sum(
            1 for _ in ast.walk(parsed_ast)
        )

        for node in ast.walk(parsed_ast):
            node_type = type(node).__name__

            result["node_types"][node_type] = (
                result["node_types"].get(node_type, 0) + 1
            )

        result["ast"] = parsed_ast

    except SyntaxError as error:
        result["error"] = (
            f"{error.msg} at line {error.lineno}, "
            f"column {error.offset}"
        )

    return result


def generate_cpu123_ast(source: str):
    """Use the project's frontend AST generator if available."""

    try:
        from frontend.parser import Parser
        from frontend.ast_generator import ASTGenerator

        parser = Parser(source, filename="<streamlit-input>")
        python_ast = parser.parse()

        generator = ASTGenerator(python_ast)
        normalized_ast = generator.generate()

        return normalized_ast, None

    except ImportError as error:
        return None, (
            "Frontend modules could not be imported: " + str(error)
        )

    except Exception as error:
        return None, str(error)


# ============================================================
# PAGE 1: COMPILER DASHBOARD
# ============================================================

if page == "Compiler Dashboard":

    st.subheader("🖥️ Compiler Dashboard")

    st.write(
        "Write Python source code and inspect its syntax, "
        "AST structure, and source statistics."
    )

    default_code = """# CPU123 Python Compiler
# Example Python program

a = 10
b = 20

c = a + b

print(c)
"""

    if "cpu123_source" not in st.session_state:
        st.session_state.cpu123_source = default_code

    left, right = st.columns([1.6, 1])

    with left:
        st.markdown("### 📝 Python Source Editor")

        source_code = st.text_area(
            "Python Source Code",
            value=st.session_state.cpu123_source,
            height=400,
            key="source_editor",
            label_visibility="collapsed",
        )

        st.session_state.cpu123_source = source_code

        col1, col2 = st.columns(2)

        with col1:
            analyze_button = st.button(
                "🔍 Analyze Source",
                use_container_width=True,
            )

        with col2:
            clear_button = st.button(
                "🗑️ Clear Editor",
                use_container_width=True,
            )

        if clear_button:
            st.session_state.cpu123_source = ""
            st.rerun()

    with right:
        st.markdown("### 📊 Source Information")

        if analyze_button:
            result = analyze_python_source(source_code)
            st.session_state.analysis_result = result

            if result["valid"]:
                st.success("Python syntax is valid.")
            else:
                st.error(result["error"])

        result = st.session_state.get("analysis_result")

        if result:
            st.metric("Lines of Code", result["line_count"])
            st.metric("Characters", result["character_count"])
            st.metric("AST Nodes", result["node_count"])

            if result["valid"]:
                st.success("Syntax Validation: Passed")
            else:
                st.error("Syntax Validation: Failed")

        else:
            st.info("Click Analyze Source to inspect your code.")

    st.divider()

    st.markdown("### 🔬 Compiler Analysis")

    result = st.session_state.get("analysis_result")

    if result and result["valid"]:

        tab1, tab2, tab3 = st.tabs(
            [
                "AST Structure",
                "Node Statistics",
                "CPU123 Frontend",
            ]
        )

        with tab1:
            st.markdown("#### Python Abstract Syntax Tree")

            try:
                parsed = ast.parse(source_code)
                ast_text = ast.dump(
                    parsed,
                    indent=4,
                )

                st.code(ast_text, language="python")

                st.download_button(
                    "Download Python AST",
                    data=ast_text,
                    file_name="cpu123_python_ast.txt",
                    mime="text/plain",
                )

            except Exception as error:
                st.error(str(error))

        with tab2:
            st.markdown("#### AST Node Distribution")

            node_types = result["node_types"]

            if node_types:
                st.bar_chart(node_types)

                st.json(node_types)

        with tab3:
            st.markdown("#### CPU123 Frontend AST")

            if st.button("Generate Frontend AST"):

                with st.spinner("Generating AST..."):
                    normalized_ast, error = (
                        generate_cpu123_ast(source_code)
                    )

                if error:
                    st.error(error)

                else:
                    st.success("Frontend AST generated.")

                    st.json(normalized_ast)

                    ast_json = json.dumps(
                        normalized_ast,
                        indent=4,
                        default=str,
                    )

                    st.download_button(
                        "Download Frontend AST",
                        data=ast_json,
                        file_name="cpu123_frontend_ast.json",
                        mime="application/json",
                    )

    elif result and not result["valid"]:
        st.warning("Fix the syntax errors before generating an AST.")

    else:
        st.info("Source analysis results will appear here.")


# ============================================================
# PAGE 2: ARCHITECTURE
# ============================================================

elif page == "Architecture":

    st.subheader("🏗️ CPU123 Processor Architecture")

    st.write(
        "Overview of the custom CPU123 processor design."
    )

    architecture_image = (
        ASSETS_DIR / "cpu123_architecture.png"
    )

    if architecture_image.exists():

        st.image(
            str(architecture_image),
            caption="CPU123 Processor Architecture",
            use_container_width=True,
        )

    else:

        st.warning(
            "Architecture image not found. "
            "Place cpu123_architecture.png inside the assets folder."
        )

    st.divider()

    st.markdown("### Processor Components")

    components = {
        "Program Counter": "Tracks the current instruction address.",
        "Instruction Memory": "Stores processor instructions.",
        "Control Unit": "Coordinates instruction decoding and execution.",
        "Register File": "Contains 16 general-purpose registers.",
        "ALU": "Performs arithmetic and logical operations.",
        "Data Memory": "Stores program data.",
        "DSP Unit": "Supports digital signal processing operations.",
    }

    for name, description in components.items():

        with st.expander(name):
            st.write(description)


# ============================================================
# PAGE 3: PROJECT INFORMATION
# ============================================================

elif page == "Project Information":

    st.subheader("📚 About CPU123 Python Compiler")

    st.write(
        """
        CPU123 Python Compiler is a custom processor and compiler
        development project.

        The project aims to provide a software toolchain for
        Python source analysis, intermediate representations,
        processor-specific code generation, and virtual-machine
        execution.
        """
    )

    st.markdown("### Technology Stack")

    technologies = [
        "Python",
        "Streamlit",
        "Abstract Syntax Tree (AST)",
        "Custom CPU123 Instruction Set",
        "Digital Signal Processing",
        "Verilog HDL",
        "Java Backend",
    ]

    for technology in technologies:
        st.write(f"• {technology}")

    st.divider()

    st.markdown("### Project Modules")

    modules = [
        "frontend",
        "backend",
        "cpu123",
        "dsp",
        "analog",
        "java_backend",
        "hardware",
        "gui",
    ]

    for module in modules:

        module_path = BASE_DIR / module

        if module_path.exists():
            st.write(f"✅ {module}")
        else:
            st.write(f"⚪ {module} (not found)")

    st.divider()

    st.markdown("### GitHub Repository")

    st.link_button(
        "View CPU123 on GitHub",
        "https://github.com/SautX/CPU123-Python-Compiler",
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#64748b;padding:15px;">
        CPU123 Python Compiler | Streamlit Web Interface
        <br>
        Custom Processor Architecture Development
    </div>
    """,
    unsafe_allow_html=True,
)
