"""CPU123 Python Compiler Streamlit dashboard. Run: python -m streamlit run app.py"""
from __future__ import annotations
import os, shutil, subprocess, tempfile, traceback
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = "a = 10\nb = 20\nc = a + b\nprint(c)\n"
DEFAULTS = {
    "cpu123_source": DEFAULT_SOURCE, "cpu123_ir": None, "cpu123_ir_text": "",
    "cpu123_build": None, "cpu123_execution": None, "cpu123_java": "",
    "cpu123_cpp": "", "cpu123_error": "", "cpu123_status": "Ready",
    "cpu123_stdout": "",
}
st.set_page_config(page_title="CPU123 Python Compiler", page_icon="⚙️", layout="wide")
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def build_ir(source: str) -> Any:
    from intermediate.ir_generator import IRGenerator
    return IRGenerator().generate(source)

def format_ir(program: Any) -> str:
    if program is None:
        return "No intermediate representation generated."
    display = getattr(program, "display", None)
    if callable(display):
        try:
            result = display()
            if result is not None:
                return str(result)
        except Exception:
            pass
    for name in ("instructions", "code", "ir"):
        value = getattr(program, name, None)
        if value is not None:
            return "\n".join(map(str, value))
    return str(program)

def compile_cpu123(ir_program: Any) -> Any:
    from backend.cpu123_codegen import CPU123CodeGenerator
    return CPU123CodeGenerator().generate(ir_program)

def execute_cpu123(build_result: Any) -> tuple[Any, str]:
    from architecture.virtual_machine import CPU123VirtualMachine
    binary = getattr(build_result, "binary", None)
    if binary is None:
        binary = getattr(build_result, "machine_code", None)
    if binary is None:
        raise RuntimeError("Backend result has no binary or machine_code attribute.")
    vm = CPU123VirtualMachine()
    output = StringIO()
    with redirect_stdout(output):
        result = vm.run(binary)
    return result, output.getvalue()

def generate_java_source(ir_program: Any) -> str:
    from java_backend.java_generator import JavaCodeGenerator
    return JavaCodeGenerator(
        class_name="CPU123Program", strict=True,
        include_main=True, include_comments=True
    ).generate(ir_program)

def generate_cpp_source(ir_program: Any) -> str:
    from backend.cpp_generator import CppCodeGenerator
    return CppCodeGenerator(class_name="CPU123Program", strict=True).generate(ir_program)

def optional_compile_run(language: str, source: str) -> tuple[bool, str]:
    # Runs only after the user explicitly opts in. Do not expose this to untrusted users.
    with tempfile.TemporaryDirectory(prefix="cpu123_") as folder:
        work = Path(folder)
        if language == "cpp":
            compiler = shutil.which("g++") or shutil.which("clang++")
            if not compiler:
                return False, "g++/clang++ not found. Install a C++17 compiler."
            src, exe = work / "CPU123Program.cpp", work / ("program.exe" if os.name == "nt" else "program")
            src.write_text(source, encoding="utf-8")
            build = subprocess.run([compiler, "-std=c++17", str(src), "-o", str(exe)],
                                   capture_output=True, text=True, timeout=30, cwd=work)
            if build.returncode:
                return False, build.stdout + build.stderr
            run = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10, cwd=work)
            return run.returncode == 0, run.stdout + run.stderr
        javac, java = shutil.which("javac"), shutil.which("java")
        if not javac or not java:
            return False, "Java JDK not found. Install a JDK and add javac/java to PATH."
        src = work / "CPU123Program.java"
        src.write_text(source, encoding="utf-8")
        build = subprocess.run([javac, str(src)], capture_output=True, text=True, timeout=30, cwd=work)
        if build.returncode:
            return False, build.stdout + build.stderr
        run = subprocess.run([java, "-cp", str(work), "CPU123Program"],
                             capture_output=True, text=True, timeout=10, cwd=work)
        return run.returncode == 0, run.stdout + run.stderr

def reset_results():
    for key, value in DEFAULTS.items():
        if key != "cpu123_source":
            st.session_state[key] = value

with st.sidebar:
    st.title("⚙️ CPU123")
    st.caption("Python → IR → CPU123 / Java / C++")
    page = st.radio("Navigation", ["Compiler Dashboard", "Architecture", "Project Information"])
    st.divider()
    st.caption("Backend targets")
    st.write("CPU123 24-bit machine code")
    st.write("Java source")
    st.write("C++17 source")

if page == "Architecture":
    st.title("CPU123 Architecture")
    st.write("CPU123 is a custom register-based architecture. The documented instruction format is 24 bits: 8-bit opcode + 16-bit operand.")
    image_path = BASE_DIR / "assets" / "cpu123_architecture.png"
    if image_path.exists():
        st.image(str(image_path))
    else:
        st.info("Place your diagram at assets/cpu123_architecture.png to display it here.")
    a, b, c = st.columns(3)
    a.metric("Instruction width", "24 bits")
    b.metric("Opcode", "8 bits")
    c.metric("Operand", "16 bits")
    st.code("Python Source\n   ↓\nIR Generator\n   ↓\nIntermediate Representation\n   ├── CPU123 Backend → Machine Code\n   ├── Java Backend   → Java Source\n   └── C++ Backend    → C++17 Source", language="text")

elif page == "Project Information":
    st.title("Project Information")
    st.subheader("CPU123 Python Compiler")
    st.write("A Python-to-CPU123 compiler project with an intermediate representation, CPU123 backend, VM execution, and Java/C++ source generators.")
    st.code("intermediate/     IR generation and optimization\nbackend/          CPU123 backend + cpp_generator.py\njava_backend/     Java generator + templates\narchitecture/     CPU123 ISA, ALU, memory and VM\noutput/           Generated artifacts\napp.py            Streamlit dashboard", language="text")
    st.markdown("[GitHub repository](https://github.com/SautX/CPU123-Python-Compiler)")

else:
    st.title("CPU123 Python Compiler")
    st.caption("Compile Python source into CPU123 machine code, Java, and C++.")
    col1, col2 = st.columns([1.4, 1])
    with col1:
        st.subheader("Python source")
        st.text_area("Source", key="cpu123_source", height=280, label_visibility="collapsed")
        c1, c2, c3, c4 = st.columns(4)
        compile_clicked = c1.button("Compile CPU123", type="primary", use_container_width=True)
        run_clicked = c2.button("Run CPU123", use_container_width=True)
        java_clicked = c3.button("Generate Java", use_container_width=True)
        cpp_clicked = c4.button("Generate C++", use_container_width=True)
        clear_clicked = st.button("Clear generated results")
    with col2:
        st.subheader("Build status")
        st.metric("Status", st.session_state.cpu123_status)
        if st.session_state.cpu123_error:
            st.error(st.session_state.cpu123_error)
        elif st.session_state.cpu123_ir is not None:
            st.success("IR is ready.")
        else:
            st.info("Enter source code and select an action.")

    if clear_clicked:
        reset_results()
        st.rerun()

    if compile_clicked or run_clicked or java_clicked or cpp_clicked:
        try:
            ir = build_ir(st.session_state.cpu123_source)
            st.session_state.cpu123_ir = ir
            st.session_state.cpu123_ir_text = format_ir(ir)
            st.session_state.cpu123_error = ""
            st.session_state.cpu123_status = "IR generated"
            if compile_clicked or run_clicked:
                st.session_state.cpu123_build = compile_cpu123(ir)
                st.session_state.cpu123_status = "CPU123 compiled"
            if run_clicked:
                result, output = execute_cpu123(st.session_state.cpu123_build)
                st.session_state.cpu123_execution = result
                st.session_state.cpu123_stdout = output
                st.session_state.cpu123_status = "Executed"
            if java_clicked:
                st.session_state.cpu123_java = generate_java_source(ir)
                st.session_state.cpu123_status = "Java generated"
            if cpp_clicked:
                st.session_state.cpu123_cpp = generate_cpp_source(ir)
                st.session_state.cpu123_status = "C++ generated"
        except Exception as exc:
            st.session_state.cpu123_error = f"{type(exc).__name__}: {exc}"
            st.session_state.cpu123_status = "Error"
            with st.expander("Technical traceback"):
                st.code(traceback.format_exc())

    st.divider()
    tabs = st.tabs(["Execution Console", "Intermediate Code", "CPU123 Assembly",
                    "Machine Code", "Java Backend", "C++ Backend"])
    with tabs[0]:
        st.subheader("Execution Console")
        if st.session_state.cpu123_execution is None:
            st.info("Click Run CPU123 to execute the current program.")
        else:
            st.code(st.session_state.cpu123_stdout or "(No captured stdout.)")
            st.write("VM result:", st.session_state.cpu123_execution)
    with tabs[1]:
        st.subheader("Intermediate Representation")
        st.code(st.session_state.cpu123_ir_text or "No IR generated yet.", language="text")
    with tabs[2]:
        st.subheader("CPU123 Assembly")
        result = st.session_state.cpu123_build
        asm = getattr(result, "assembly", None) if result is not None else None
        st.code(str(asm) if asm is not None else "Compile to generate assembly.", language="asm")
    with tabs[3]:
        st.subheader("Machine Code")
        result = st.session_state.cpu123_build
        machine = None
        if result is not None:
            for field in ("hex_dump", "hex", "machine_code", "binary"):
                machine = getattr(result, field, None)
                if machine is not None:
                    break
        st.code(str(machine) if machine is not None else "Compile to generate machine code.", language="text")
    with tabs[4]:
        st.subheader("Generated Java")
        java_src = st.session_state.cpu123_java
        if java_src:
            st.code(java_src, language="java")
            st.download_button("Download CPU123Program.java", java_src,
                               file_name="CPU123Program.java", mime="text/x-java")
            if st.checkbox("I trust this source and want to compile/run Java locally"):
                if st.button("Compile and run Java"):
                    ok, output = optional_compile_run("java", java_src)
                    (st.success if ok else st.error)(output or "Completed.")
        else:
            st.info("Click Generate Java to generate source from the current IR.")
    with tabs[5]:
        st.subheader("Generated C++17")
        cpp_src = st.session_state.cpu123_cpp
        if cpp_src:
            st.code(cpp_src, language="cpp")
            st.download_button("Download CPU123Program.cpp", cpp_src,
                               file_name="CPU123Program.cpp", mime="text/x-c++src")
            if st.checkbox("I trust this source and want to compile/run C++ locally"):
                if st.button("Compile and run C++"):
                    ok, output = optional_compile_run("cpp", cpp_src)
                    (st.success if ok else st.error)(output or "Completed.")
        else:
            st.info("Click Generate C++ to generate C++17 source from the current IR.")