from __future__ import annotations
import ast, io, traceback, shutil, subprocess, tempfile, base64
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
import streamlit as st

ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = "# CPU123 sample\nx = 10\ny = 20\nz = x + y\nprint(z)\n"
DEFAULTS = {
    "cpu123_source": DEFAULT_SOURCE, "cpu123_ir": None, "cpu123_ir_text": "",
    "cpu123_build": None, "cpu123_execution": None, "cpu123_output": "",
    "cpu123_assembly": "", "cpu123_hex": "",
    "cpu123_java": "", "cpu123_cpp": "",
    "cpu123_error": "", "cpu123_traceback": "", "cpu123_status": "Ready",
}
st.set_page_config(page_title="CPU123 Python Compiler", page_icon="⚙️", layout="wide")
for k, v in DEFAULTS.items():
    if k not in st.session_state: st.session_state[k] = v

st.markdown("""
<style>
.stApp{background:#0b1020}.st-key{border-radius:12px}
[data-testid="stSidebar"]{background:#111827}
.hero{padding:20px;border-radius:16px;background:linear-gradient(110deg,#102a43,#172554,#312e81);border:1px solid #334155}
.hero h1{color:#e0f2fe;margin:0}.hero p{color:#bfdbfe;margin:6px 0 0}
.step{background:#111c31;border:1px solid #334155;border-radius:13px;padding:14px;min-height:125px}
.step b{color:#38bdf8}.step h4{margin:5px 0;color:#f8fafc}.step p{color:#cbd5e1;font-size:14px}
.formula{background:#172554;border:1px solid #1d4ed8;border-radius:9px;padding:12px;color:#dbeafe;font-family:monospace}
div.stButton>button,div.stDownloadButton>button{border-radius:9px;min-height:42px;font-weight:650}
</style>
""", unsafe_allow_html=True)

def reset():
    for k,v in DEFAULTS.items():
        if k != "cpu123_source": st.session_state[k] = v

def make_ir(source: str) -> Any:
    if not source.strip(): raise ValueError("Enter Python source code first.")
    ast.parse(source)
    from intermediate.ir_generator import IRGenerator
    return IRGenerator().generate(source)

def fmt_ir(program: Any) -> str:
    display = getattr(program, "display", None)
    if callable(display):
        buf = io.StringIO()
        try:
            with redirect_stdout(buf): returned = display()
            if isinstance(returned, str) and returned.strip(): return returned
            if buf.getvalue().strip(): return buf.getvalue()
        except Exception: pass
    for attr in ("instructions","code","ir"):
        value = getattr(program, attr, None)
        if value is not None:
            try: return "\n".join(f"{i:04d}: {x}" for i,x in enumerate(value))
            except TypeError: return str(value)
    return str(program)

def compile_cpu(ir: Any) -> Any:
    from backend.cpu123_codegen import CPU123CodeGenerator
    return CPU123CodeGenerator().generate(ir)

def run_cpu(build: Any) -> tuple[Any,str]:
    # Support the two VM package locations used in the project history.
    try:
        from architecture.virtual_machine import CPU123VirtualMachine
    except ImportError:
        from cpu123.virtual_machine import CPU123VirtualMachine
    binary = getattr(build, "binary", None)
    if binary is None:
        image = getattr(build, "machine_code", None)
        binary = getattr(image, "data", None)
    if binary is None: raise RuntimeError("Build result has no executable binary.")
    capture = io.StringIO()
    with redirect_stdout(capture): result = CPU123VirtualMachine().run(binary)
    printed = capture.getvalue().strip()
    returned = ""
    if isinstance(result, (str,int,float,bool)): returned = str(result)
    elif result is not None:
        for name in ("output_text","stdout","output","printed_output","result"):
            value = getattr(result,name,None)
            if value is not None:
                returned = "\n".join(map(str,value)) if isinstance(value,(list,tuple)) else str(value)
                if returned.strip(): break
    output = "\n".join(x for x in (printed,returned.strip()) if x)
    return result, output or "Program completed. VM returned no printable output."

def get_hex(build: Any) -> str:
    value = getattr(build,"hex_dump",None)
    image = getattr(build,"machine_code",None)
    if not value and image is not None: value = getattr(image,"hex_dump",None)
    if value: return str(value)
    binary = getattr(build,"binary",None)
    if binary is None and image is not None: binary = getattr(image,"data",None)
    if isinstance(binary,(bytes,bytearray)): return " ".join(f"{b:02X}" for b in binary)
    return ""

def generate_java(ir: Any) -> str:
    from java_backend.java_generator import JavaCodeGenerator
    return JavaCodeGenerator(class_name="CPU123Program",strict=True,include_main=True,include_comments=True).generate(ir)

def generate_cpp(ir: Any) -> str:
    from backend.cpp_generator import CppCodeGenerator
    return CppCodeGenerator(class_name="CPU123Program",strict=True).generate(ir)


# Direct Python-AST transpilers. These emit ordinary Java/C++ source code;
# they do not call the project's CPU123, Java, or C++ backend generators.
def _py_string(node: ast.AST) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    raise ValueError("Only ordinary string literals are supported in this expression.")


def _infer_var_types(tree: ast.Module) -> dict[str, str]:
    types: dict[str, str] = {}
    def expr_type(node: ast.AST) -> str:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool): return "bool"
            if isinstance(node.value, int): return "int"
            if isinstance(node.value, float): return "double"
            if isinstance(node.value, str): return "string"
        if isinstance(node, ast.Compare) or isinstance(node, ast.BoolOp):
            return "bool"
        if isinstance(node, ast.BinOp):
            left, right = expr_type(node.left), expr_type(node.right)
            if "string" in (left, right): return "string"
            if "double" in (left, right) or isinstance(node.op, ast.Div): return "double"
            return "int"
        if isinstance(node, ast.UnaryOp): return expr_type(node.operand)
        if isinstance(node, ast.Name): return types.get(node.id, "int")
        return "int"

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            t = expr_type(node.value)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    old = types.get(target.id)
                    types[target.id] = "double" if "double" in (old, t) else (old or t)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            types[node.target.id] = expr_type(node.value) if node.value else "int"
        elif isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            types.setdefault(node.target.id, expr_type(node.value))
    return types


class _DirectTranspiler:
    def __init__(self, tree: ast.Module, language: str):
        self.tree = tree
        self.language = language
        self.types = _infer_var_types(tree)
        self.indent = 0
        self.declared: set[str] = set()

    def pad(self) -> str:
        return "    " * self.indent

    def expr(self, node: ast.AST) -> str:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                escaped = node.value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
                return f'"{escaped}"'
            if node.value is None: return "null" if self.language == "java" else "nullptr"
            if isinstance(node.value, bool): return "true" if node.value else "false"
            return repr(node.value)
        if isinstance(node, ast.Name): return node.id
        if isinstance(node, ast.BinOp):
            ops = {ast.Add:"+", ast.Sub:"-", ast.Mult:"*", ast.Div:"/", ast.FloorDiv:"/", ast.Mod:"%", ast.Pow:""}
            if isinstance(node.op, ast.Pow):
                return f"Math.pow({self.expr(node.left)}, {self.expr(node.right)})" if self.language == "java" else f"std::pow({self.expr(node.left)}, {self.expr(node.right)})"
            op = ops.get(type(node.op))
            if op is None: raise ValueError(f"Unsupported binary operator: {type(node.op).__name__}")
            return f"({self.expr(node.left)} {op} {self.expr(node.right)})"
        if isinstance(node, ast.UnaryOp):
            ops = {ast.USub:"-", ast.UAdd:"+", ast.Not:"!"}
            op = ops.get(type(node.op))
            if op is None: raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
            return f"({op}{self.expr(node.operand)})"
        if isinstance(node, ast.BoolOp):
            op = " && " if isinstance(node.op, ast.And) else " || "
            return "(" + op.join(self.expr(v) for v in node.values) + ")"
        if isinstance(node, ast.Compare):
            ops = {ast.Eq:"==", ast.NotEq:"!=", ast.Lt:"<", ast.LtE:"<=", ast.Gt:">", ast.GtE:">="}
            parts, left = [], node.left
            for op_node, right in zip(node.ops, node.comparators):
                op = ops.get(type(op_node))
                if op is None: raise ValueError(f"Unsupported comparison: {type(op_node).__name__}")
                parts.append(f"({self.expr(left)} {op} {self.expr(right)})")
                left = right
            return " && ".join(parts)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "range":
            return "range(" + ", ".join(self.expr(a) for a in node.args) + ")"
        raise ValueError(f"Unsupported Python expression: {type(node).__name__}")

    def block(self, statements: list[ast.stmt]) -> str:
        return "".join(self.statement(stmt) for stmt in statements)

    def statement(self, node: ast.stmt) -> str:
        pad = self.pad()
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                raise ValueError("Only simple variable assignments (name = expression) are supported.")
            name = node.targets[0].id
            value = self.expr(node.value)
            if self.language == "java":
                if name not in self.declared:
                    self.declared.add(name)
                    return f"{pad}{self.types.get(name, 'int')} {name} = {value};\n"
                return f"{pad}{name} = {value};\n"
            if name not in self.declared:
                self.declared.add(name)
                return f"{pad}auto {name} = {value};\n"
            return f"{pad}{name} = {value};\n"
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            value = self.expr(node.value) if node.value else "0"
            if self.language == "java":
                t = self.types.get(name, "int")
                self.declared.add(name)
                return f"{pad}{t} {name} = {value};\n"
            self.declared.add(name)
            return f"{pad}auto {name} = {value};\n"
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
            opmap = {ast.Add:"+", ast.Sub:"-", ast.Mult:"*", ast.Div:"/", ast.Mod:"%"}
            op = opmap.get(type(node.op))
            if not op: raise ValueError("Unsupported augmented assignment operator.")
            return f"{pad}{node.target.id} {op}= {self.expr(node.value)};\n"
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Name) and call.func.id == "print":
                args = [self.expr(a) for a in call.args]
                if self.language == "java":
                    return f"{pad}System.out.println(" + ' + " " + '.join(args) + ");\n"
                return f"{pad}std::cout << " + ' << " " << '.join(args) + " << std::endl;\n"
            raise ValueError("Only print(...) function calls are supported as standalone statements.")
        if isinstance(node, ast.If):
            result = f"{pad}if ({self.expr(node.test)}) {{\n"
            self.indent += 1; result += self.block(node.body); self.indent -= 1
            result += f"{pad}}}"
            if node.orelse:
                result += " else {\n"; self.indent += 1
                result += self.block(node.orelse); self.indent -= 1
                result += f"{pad}}}"
            return result + "\n"
        if isinstance(node, ast.While):
            result = f"{pad}while ({self.expr(node.test)}) {{\n"
            self.indent += 1; result += self.block(node.body); self.indent -= 1
            return result + f"{pad}}}\n"
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name) and isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range":
            args = node.iter.args
            if not 1 <= len(args) <= 3: raise ValueError("range() must have one, two, or three arguments.")
            start = "0" if len(args) == 1 else self.expr(args[0])
            stop = self.expr(args[0]) if len(args) == 1 else self.expr(args[1])
            step = "1" if len(args) < 3 else self.expr(args[2])
            name = node.target.id
            if self.language == "java":
                head = f"for (int {name} = {start}; {name} < {stop}; {name} += {step})"
            else:
                head = f"for (int {name} = {start}; {name} < {stop}; {name} += {step})"
            result = f"{pad}{head} {{\n"
            self.indent += 1; result += self.block(node.body); self.indent -= 1
            return result + f"{pad}}}\n"
        if isinstance(node, ast.Pass): return pad + ";\n"
        if isinstance(node, ast.Break): return pad + "break;\n"
        if isinstance(node, ast.Continue): return pad + "continue;\n"
        raise ValueError(f"Unsupported Python statement: {type(node).__name__} (line {getattr(node, 'lineno', '?')}).")

    def generate(self) -> str:
        body = self.block(self.tree.body)
        if self.language == "java":
            return (
                "public class Main {\n"
                "    public static void main(String[] args) {\n"
                + "".join("    " + line if line.strip() else line for line in body.splitlines(keepends=True))
                + "    }\n}\n"
            )
        return (
            "#include <iostream>\n#include <cmath>\n"
            "int main() {\n"
            + "".join("    " + line if line.strip() else line for line in body.splitlines(keepends=True))
            + "    return 0;\n}\n"
        )


def convert_python_direct(source: str, language: str) -> str:
    """Translate a supported Python subset directly from Python AST to Java/C++."""
    if not source.strip():
        raise ValueError("Enter Python code before converting.")
    tree = ast.parse(source)
    if language not in ("java", "cpp"):
        raise ValueError("Target language must be java or cpp.")
    return _DirectTranspiler(tree, language).generate()


def action(name: str):
    try:
        st.session_state.cpu123_error = ""
        st.session_state.cpu123_traceback = ""
        if name in ("java", "cpp"):
            if name == "java":
                st.session_state.cpu123_java = convert_python_direct(st.session_state.cpu123_source, "java")
                st.session_state.cpu123_status = "Standard Java code generated directly from Python"
            else:
                st.session_state.cpu123_cpp = convert_python_direct(st.session_state.cpu123_source, "cpp")
                st.session_state.cpu123_status = "Standard C++17 code generated directly from Python"
            return

        ir = make_ir(st.session_state.cpu123_source)
        st.session_state.cpu123_ir = ir
        st.session_state.cpu123_ir_text = fmt_ir(ir)
        if name in ("compile","run"):
            build = compile_cpu(ir)
            st.session_state.cpu123_build = build
            st.session_state.cpu123_assembly = str(getattr(build,"assembly","") or "")
            st.session_state.cpu123_hex = get_hex(build)
            st.session_state.cpu123_status = "Compiled"
        if name == "run":
            result, output = run_cpu(st.session_state.cpu123_build)
            st.session_state.cpu123_execution = result
            st.session_state.cpu123_output = output
            st.session_state.cpu123_status = "Executed"
    except Exception as exc:
        st.session_state.cpu123_error = f"{type(exc).__name__}: {exc}"
        st.session_state.cpu123_traceback = traceback.format_exc()
        st.session_state.cpu123_status = "Error"

def architecture():
    """Interactive Streamlit walkthrough of the user's supplied CPU123 architecture."""
    import streamlit as st

    st.markdown("""
    <div class="hero">
      <h1>🧠 CPU123 Processor Architecture</h1>
      <p>Explore the original processor diagram, tap each block, and follow the instruction cycle step by step.</p>
    </div>
    """, unsafe_allow_html=True)

    # This is the exact architecture image supplied by the user.
    img = ROOT / "assets" / "cpu123_architecture.jpg"
    if img.exists():
        st.image(str(img), caption="CPU123 Processor Architecture — original supplied diagram",
                 use_container_width=True)
    else:
        st.error("Architecture image not found. Place cpu123_architecture.jpg inside the assets folder.")

    st.markdown("### 1. Tap a block in the processor")
    components = {
        "Program Memory": (
            "Stores the program instructions. The Program Counter supplies the instruction address. "
            "The memory read control (RD) selects the instruction for transfer toward the Instruction Register.",
            "PC → Program Memory → Instruction Register",
            "RD = read instruction; WR = write instruction memory (when supported by the design)."
        ),
        "Digital Data Memory": (
            "Stores program data and intermediate values. The address path selects a location; read and write "
            "controls determine whether data is loaded from memory or stored into memory.",
            "DMAR / address bus → Data Memory ↔ data bus",
            "The diagram labels 24-bit address and 32-bit data paths."
        ),
        "Program Counter (PC)": (
            "Holds the address of the next instruction. During normal sequential execution it advances; "
            "a branch, jump, call or return can replace it with a target address.",
            "PC → program address path → Program Memory",
            "The PC controls instruction sequencing."
        ),
        "Stack Pointer (STAC Pointer)": (
            "Tracks the stack location used for temporary storage, subroutine calls and returns. "
            "Stack operations update the pointer as values are pushed or popped.",
            "Stack Pointer ↔ stack memory",
            "The diagram shows a 24-bit stack pointer."
        ),
        "PMAR and DMAR": (
            "PMAR is the Program Memory Address Register. DMAR is the Digital Memory Address Register. "
            "They hold the address for the relevant memory access.",
            "PC → PMAR → Program Memory; data address → DMAR → Data Memory",
            "Address registers carry locations; data buses carry values."
        ),
        "Instruction Register and Decoder": (
            "The Instruction Register holds the fetched instruction. The decoder interprets the instruction "
            "fields and identifies the operation so the Control Unit can issue the required signals.",
            "Program Memory → IR → Decoder → Control Unit",
            "This is the transition from instruction fetch to instruction decode."
        ),
        "Digital Register File": (
            "Stores working values in the processor. The selected source registers (RS1 and RS2) provide "
            "operands to the ALU; the destination path receives a result during write-back.",
            "Register File → operand paths → ALU; result → Register File",
            "The supplied diagram labels 32-bit register data paths."
        ),
        "ALU": (
            "The Arithmetic Logic Unit performs arithmetic and logical operations such as addition, "
            "subtraction, multiplication, division, comparisons, logical operations and bitwise operations.",
            "Operand A + Operand B → ALU → result",
            "The selected operation is controlled by the decoded instruction."
        ),
        "Accumulator and FLAG": (
            "The accumulator can hold an arithmetic result. The FLAG block stores condition information "
            "such as zero, negative, carry and overflow where those flags are implemented by the CPU design.",
            "ALU result → Accumulator; ALU status → FLAG → Control Unit",
            "Flags can influence conditional branches."
        ),
        "DSP Block": (
            "The DSP block contains specialized units: MAC, Barrel Shifter, Bit Reverse, DSP Accumulator, "
            "Circular Buffer and Loop Control. These support signal-processing operations and repeated data work.",
            "Register / memory operands → DSP datapath → DSP accumulator / result",
            "The DSP accumulator is labelled 64-bit in the supplied diagram."
        ),
        "Control Unit": (
            "Coordinates the processor. It uses the decoded instruction and status information to control "
            "register reads/writes, memory access, ALU selection, accumulator enables and DSP operations.",
            "Decoder + flags → Control Unit → control signals to datapath blocks",
            "The Control Unit coordinates the sequence; the ALU and DSP units perform their own operations."
        ),
    }

    names = list(components.keys())
    if "cpu123_arch_selected" not in st.session_state:
        st.session_state.cpu123_arch_selected = "Program Memory"

    # A compact tap-to-select block panel.
    for start in range(0, len(names), 4):
        cols = st.columns(4)
        for col, name in zip(cols, names[start:start + 4]):
            with col:
                if st.button(name, key=f"arch_block_{start}_{name}", use_container_width=True,
                             type="primary" if st.session_state.cpu123_arch_selected == name else "secondary"):
                    st.session_state.cpu123_arch_selected = name

    selected = st.session_state.cpu123_arch_selected
    desc, flow, signal = components[selected]
    st.markdown(f"#### {selected}")
    st.write(desc)
    st.markdown(f'<div class="formula">{flow}</div>', unsafe_allow_html=True)
    st.info(signal)

    st.markdown("### 2. Step-by-step instruction processing")
    cycle = [
        ("01 · FETCH", "The Program Counter identifies the next instruction address. The address travels through the program-address path to Program Memory. Program Memory returns the instruction to the Instruction Register."),
        ("02 · DECODE", "The Instruction Register presents the instruction to the Decoder. The Decoder identifies the operation and fields, and the Control Unit determines which datapath resources are needed."),
        ("03 · READ OPERANDS", "The Register File selects source registers such as RS1 and RS2. If the instruction needs memory data, the address path and DMAR select the required data-memory location."),
        ("04 · EXECUTE", "The Control Unit selects the required unit. The ALU performs arithmetic/logical work, or the DSP block performs MAC, shifting, bit reversal, circular-buffer or loop operations."),
        ("05 · UPDATE RESULT / FLAGS", "The result is held in the destination path or accumulator. Status flags are updated when applicable and can be sent back to the Control Unit."),
        ("06 · WRITE BACK", "The result is written to the selected register or memory destination. The Control Unit manages the required write-enable and data-transfer signals."),
        ("07 · NEXT INSTRUCTION", "For sequential execution, processing returns to FETCH with the next PC value. A branch, jump, call or return can select a different program address."),
        ("08 · HALT / REPEAT", "If the instruction is HALT, execution stops. Otherwise, the processor repeats the fetch-decode-execute sequence for the next instruction."),
    ]

    if "cpu123_arch_step" not in st.session_state:
        st.session_state.cpu123_arch_step = 0

    step = st.session_state.cpu123_arch_step
    step_title, step_desc = cycle[step]
    st.progress((step + 1) / len(cycle), text=f"Processor cycle step {step + 1} of {len(cycle)}")
    st.markdown(f"#### {step_title}")
    st.write(step_desc)

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        if st.button("← Previous", disabled=step == 0, use_container_width=True, key="arch_prev"):
            st.session_state.cpu123_arch_step -= 1
            st.rerun()
    with c2:
        if st.button("Next step →", disabled=step == len(cycle) - 1, type="primary",
                     use_container_width=True, key="arch_next"):
            st.session_state.cpu123_arch_step += 1
            st.rerun()
    with c3:
        if st.button("↺ Restart cycle", use_container_width=True, key="arch_restart"):
            st.session_state.cpu123_arch_step = 0
            st.rerun()

    with st.expander("Show all processor-cycle steps"):
        for i, (title, detail) in enumerate(cycle, start=1):
            st.markdown(f"**{i}. {title}**")
            st.write(detail)

    st.markdown("### 3. How a simple addition travels through CPU123")
    st.code(
        "Example operation: total = 2 + 3\\n\\n"
        "1. FETCH:       PC selects the instruction.\\n"
        "2. DECODE:      Decoder identifies an addition operation.\\n"
        "3. READ:        Register paths provide values 2 and 3.\\n"
        "4. EXECUTE:     ALU computes 2 + 3 = 5.\\n"
        "5. FLAGS:       Status flags reflect the result.\\n"
        "6. WRITE BACK:  Result 5 is stored in the destination.\\n"
        "7. NEXT:        PC selects the next instruction.",
        language="text",
    )

    st.markdown("### 4. Important architecture note")
    st.warning(
        "The supplied architecture drawing labels the memory interface as 24-bit address / 32-bit data "
        "and shows 32-bit instruction data. The Python compiler backend discussed elsewhere in this app "
        "uses a separate 24-bit instruction encoding (8-bit opcode + 16-bit operand). These are different "
        "representations in the current project; do not assume the diagram's 32-bit RTL instruction format "
        "and the compiler's 24-bit bytecode format are identical."
    )
    st.caption(
        "Educational block-level explanation. Exact bus timing, control-signal polarity and implementation "
        "details should be checked against the CPU123 RTL/ISA source."
    )

def processor_simulator():
    import streamlit.components.v1 as components

    st.markdown("""
    <div class="hero">
      <h1>CPU123 · Beginner-Friendly Manual Simulator</h1>
      <p>Explore the processor visually, inspect every block, practise wires, and learn the instruction cycle one step at a time.</p>
    </div>
    """, unsafe_allow_html=True)

    reference_image = ROOT / "assets" / "cpu123_architecture.jpg"
    if reference_image.exists():
        st.image(str(reference_image), caption="Reference architecture supplied for this CPU123 manual simulator", use_container_width=True)
    else:
        st.warning("Reference image not found at assets/cpu123_architecture.jpg.")

    st.caption("START HERE: choose a block to learn what it does · connect orange OUT to cyan IN · use Step to learn how an instruction moves through the CPU.")

    html = r"""
<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3f7fc;color:#172b46;font:14px Inter,Segoe UI,Arial,sans-serif}
.app{background:#ffffff;border:1px solid #d7e2ef;border-radius:16px;overflow:hidden;box-shadow:0 12px 32px #24466b18}
.header{padding:18px 20px;background:linear-gradient(110deg,#123d70,#176b91 62%,#14877e);border-bottom:1px solid #c9d9e9;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;color:white}
.brand{font-size:20px;font-weight:800;letter-spacing:.3px}.brand small{display:block;color:#d7efff;font-size:11px;font-weight:500;margin-top:4px}
.pill{border:1px solid #31557f;border-radius:20px;padding:6px 10px;color:#9edcff;background:#102844;font-size:11px}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;padding:12px 14px;background:#edf4fb;border-bottom:1px solid #d7e2ef}
button{border:1px solid #bfd0e2;border-radius:9px;padding:10px 13px;background:#ffffff;color:#24415f;font-weight:700;font-size:12px;cursor:pointer;transition:.15s}
button:hover{filter:brightness(1.22);transform:translateY(-1px)}
button:focus-visible{outline:2px solid #63d7ff;outline-offset:2px}
button.primary{background:#176fc1;border-color:#176fc1;color:white}
button.green{background:#07836f;border-color:#07836f;color:white}
button.red{background:#b83c54;border-color:#b83c54;color:white}
button.gold{background:#f1b642;border-color:#d99a20;color:#3d2b08}
button.active{outline:2px solid #58d5ff}
.grid{display:grid;grid-template-columns:minmax(0,1fr) 290px;gap:0;min-height:680px}
.stage-area{min-width:0;padding:14px;background:#f7faff}
.board-wrap{width:100%;overflow:hidden;border:1px solid #c6d8ea;border-radius:12px;background:#f1f6fc}
#board{position:relative;width:1360px;height:930px;transform-origin:top left;background-color:#f7fbff;background-image:linear-gradient(#dce8f4 1px,transparent 1px),linear-gradient(90deg,#dce8f4 1px,transparent 1px);background-size:22px 22px}
#wires{position:absolute;inset:0;width:1360px;height:930px;z-index:2;pointer-events:none;overflow:visible}
.wire{fill:none;stroke:#29c9ef;stroke-width:2.5;opacity:.92;filter:drop-shadow(0 0 3px #14a8db88);marker-end:url(#arrow)}
.wire.controlwire{stroke:#e7b95c;stroke-dasharray:6 4;filter:none}
.wire.buswire{stroke:#8a9fff;stroke-width:3}
.node{position:absolute;z-index:4;width:156px;min-height:104px;padding:8px 9px 7px;border:1px solid #8aaecb;border-radius:12px;background:linear-gradient(145deg,#ffffff,#eaf4ff);box-shadow:0 5px 14px #24466b22;color:#193653;text-align:center;cursor:grab;user-select:none;transition:box-shadow .12s,border-color .12s}.node:active{cursor:grabbing}.node.selected{outline:3px solid #f2b544;box-shadow:0 0 0 5px #f2b54435,0 8px 18px #24466b30}
.node.control{background:linear-gradient(145deg,#e0f1ff,#c5e3ff);border-color:#378bc4}
.node.memory{background:linear-gradient(145deg,#eeeaff,#dcd6ff);border-color:#8272d7}
.node.dsp{background:linear-gradient(145deg,#dcfbf6,#c2f0e8);border-color:#27a99d}
.node.analog{background:linear-gradient(145deg,#e3f9e9,#c9f0d5);border-color:#3aa96d}
.node.busnode{width:340px;min-height:55px;padding:7px 10px;background:linear-gradient(90deg,#d9f2ff,#bce8f8);border:1px solid #3ba6c8}
.node .name{font-size:11px;font-weight:800;line-height:1.2;min-height:25px;display:flex;align-items:center;justify-content:center}
.node .spec{font-size:9px;color:#54728e;line-height:1.2;min-height:13px}
.art{height:32px;margin:4px auto 3px;display:flex;align-items:center;justify-content:center}
.art svg{width:100%;height:32px;max-width:132px}
.node .desc{font-size:9px;color:#476581;line-height:1.2;min-height:12px}
.ports{display:flex;align-items:center;justify-content:space-between;margin-top:5px;color:#496783;font-size:8px;font-weight:800}
.pin{display:inline-block;width:12px;height:12px;border-radius:50%;border:2px solid #d8f6ff;vertical-align:middle;cursor:crosshair;box-shadow:0 0 0 1px #07101d}
.pin.in{background:#1bb9dc}.pin.out{background:#f1a62e}.pin.selected{box-shadow:0 0 0 4px #f8d36d}
.busnode .name{font-size:13px;min-height:18px}.busnode .spec{min-height:10px}
.busnode .art{display:none}.busnode .desc{display:none}
.sidebar{border-left:1px solid #d7e2ef;background:#f0f6fc;padding:13px;min-width:0}
.card{border:1px solid #d3e0ed;background:#ffffff;border-radius:11px;padding:12px;margin-bottom:10px;box-shadow:0 2px 7px #24466b0b}
.card h3{font-size:12px;margin:0 0 8px;color:#17618e}
.status{border-radius:8px;padding:10px;background:#edf5ff;border:1px solid #c4d9ed;color:#294b6b;line-height:1.5;font-size:11px}
.status.good{background:#e5f8ef;border-color:#68c99b;color:#176341}
.status.bad{background:#fff0f2;border-color:#e49aaa;color:#9c2d43}
.status.warn{background:#fff7df;border-color:#e5c46d;color:#75500b}
.small{font-size:10px;color:#526e89;line-height:1.55}
.stage-list{display:grid;gap:5px}
.stage-item{border:1px solid #d7e2ef;border-radius:7px;padding:8px;font-size:10px;color:#526e89;background:#f7faff}
.stage-item.active{border-color:#2a9acb;background:#e5f6ff;color:#15577d;box-shadow:inset 3px 0 #35a8d5}
.stage-item.done{border-color:#75c7a0;color:#23764f;background:#eaf8f0}
#report{white-space:pre-wrap;font:10px/1.55 Consolas,monospace;color:#36536f;max-height:190px;overflow:auto}
.manual{padding:16px;background:#f3f8fd;border-top:1px solid #d7e2ef}
.manual h2{font-size:16px;margin:0 0 12px;color:#175b87}
.manual-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}
.manual-step{background:#ffffff;border:1px solid #d3e0ed;border-radius:10px;padding:12px;box-shadow:0 2px 7px #24466b0b}
.manual-step b{color:#176d9c;font-size:12px}.manual-step p{margin:6px 0 0;color:#526e89;font-size:11px;line-height:1.55}
.connection-list{columns:2;column-gap:24px;margin:0;padding-left:17px;color:#b6c9e1;font-size:10px;line-height:1.6}
.footer{padding:10px 14px;background:#edf4fb;border-top:1px solid #d7e2ef;color:#617c96;font-size:10px}
@media(max-width:900px){.grid{grid-template-columns:1fr}.sidebar{border-left:0;border-top:1px solid #263a56}.manual-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.manual-grid{grid-template-columns:1fr}.connection-list{columns:1}}
</style></head><body>
<div class="app">
 <div class="header"><div class="brand">◈ CPU123 <small>PROCESSOR ARCHITECTURE · INTERACTIVE LAB</small></div><span class="pill">32-bit datapath · 24-bit addressing · 64-bit MAC</span></div>
 <div class="toolbar">
  <button id="btnValidate" class="primary">✓ Validate</button>
  <button id="btnAuto" class="gold">⚡ Auto-connect</button>
  <button id="btnRun" class="green">▶ Run flow</button>
  <button id="btnStep">Step →</button>
  <button id="btnReset">↺ Reset simulation</button>
  <button id="btnClear" class="red">Clear wires</button>
  <button id="btnLayout">Restore layout</button>
  <button id="btnManual">Hide manual</button>
  <button id="btnConnections">Show connections</button>
  <button id="btnHalt" class="red">■ HALT</button>
 </div>
 <div class="grid">
  <div class="stage-area"><div class="board-wrap" id="boardWrap"><div id="board"><svg id="wires" viewBox="0 0 1360 930"><defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0 0 L0 6 L6 3z" fill="#29c9ef"/></marker></defs></svg></div></div></div>
  <aside class="sidebar">
   <div class="card"><h3>SIMULATOR STATUS</h3><div id="status" class="status warn">Ready. Reference connections are loaded. Press Validate to check the complete architecture.</div></div>
   <div class="card"><h3>SELECTED COMPONENT · WHAT DOES IT DO?</h3><div id="componentInfo" class="small">Click any component box on the board. Its role, inputs, outputs and practical example will appear here.</div></div>
   <div class="card"><h3>INSTRUCTION FLOW</h3><div id="stageList" class="stage-list"></div><p id="stageText" class="small">Press Step to move through the CPU123 execution cycle.</p></div>
   <div class="card"><h3>CONNECTION REPORT</h3><div id="report">CPU123 architecture loaded.</div></div>
   <div class="card"><h3>PORT LEGEND</h3><div class="small"><span style="color:#f1a62e">● OUT</span> source signal<br><span style="color:#1bb9dc">● IN</span> destination signal<br><span style="color:#29c9ef">━</span> data / datapath wire<br><span style="color:#e7b95c">┄</span> control signal<br><span style="color:#8a9fff">━</span> bus connection</div></div>
  </aside>
 </div>
 <section class="manual" id="manual">
  <h2>📘 EASY MANUAL · LEARN THE CPU123 BOARD FROM ZERO</h2>
  <div class="manual-grid">
   <div class="manual-step"><b>01 · Read the architecture</b><p>Start with the supplied diagram above. The Control Unit coordinates the processor. PC, SP, PMAR and DMAR are labelled 24-bit. The main data paths are labelled 32-bit. The DSP accumulator is labelled 64-bit.</p></div>
   <div class="manual-step"><b>02 · Understand the ports</b><p>Every block has two small round ports. Orange OUT sends information. Blue IN receives information. Click the orange dot first, then the blue dot. A curved wire will appear. To cancel a selected OUT, click it again or choose another OUT. Drag a block by its body to move it; wires follow the block.</p></div>
   <div class="manual-step"><b>03 · Instruction fetch</b><p>PC → PMAR → Program Memory → IR → Control Unit. The PC supplies the 24-bit address; Program Memory returns a 32-bit instruction.</p></div>
   <div class="manual-step"><b>04 · Decode and execute</b><p>The multi-cycle FSM decodes IR and selects Register, ALU, DSP/MAC, Memory or Analog operation. Control wires are shown dashed gold.</p></div>
   <div class="manual-step"><b>05 · Data and address buses</b><p>Register File, ALU, DSP and Data Memory exchange data on the 32-bit bus. DMAR and memory use the 24-bit address bus.</p></div>
   <div class="manual-step"><b>06 · Write back and branch</b><p>ALU status returns to Control Unit. Results travel through WRITE BACK to Register File. NEXT INSTRUCTION returns to FETCH or selects HALT.</p></div>
   <div class="manual-step"><b>07 · Validate</b><p>Press Validate. The report shows connected and missing paths. Auto-connect restores all reference wires without moving components.</p></div>
   <div class="manual-step"><b>08 · Run step-by-step</b><p>Step moves forward by one stage. Run flow plays the stages automatically. Reset simulation returns to the beginning but keeps your current wires. HALT stops the running sequence.</p></div>
   <div class="manual-step"><b>09 · Manual wiring practice</b><p>Press Clear wires to start from a blank board. Make a path by selecting OUT → IN. Press Validate to compare your wiring with the simulator's reference paths. Auto-connect restores the reference layout.</p></div>
  </div>
  <div id="connectionPanel" style="display:none;margin-top:12px;border-top:1px solid #2b405d;padding-top:10px">
   <h2>COMPLETE REFERENCE CONNECTION FLOW</h2><ol class="connection-list" id="connectionList"></ol>
  </div>
 </section>
 <div class="footer">CPU123 educational block-level simulator · Fixed component layout · Interactive signal connections · Not transistor-level or RTL timing simulation</div>
</div>
<script>
const parts=[
{id:"control",title:"CONTROL UNIT",spec:"Multi-Cycle FSM",kind:"control",x:525,y:22,w:310,desc:"Opcode decoder · FSM · control signals"},
{id:"pc",title:"PROGRAM COUNTER (PC)",spec:"24-bit",kind:"core",x:28,y:145,w:155,desc:"Program address register"},
{id:"sp",title:"STACK POINTER (SP)",spec:"24-bit",kind:"core",x:28,y:275,w:155,desc:"Stack address register"},
{id:"regs",title:"REGISTER FILE",spec:"32 × 32-bit · R0–R31",kind:"core",x:28,y:405,w:170,desc:"General-purpose register bank"},
{id:"pmar",title:"PMAR",spec:"24-bit program address",kind:"core",x:225,y:145,w:155,desc:"Program memory address latch"},
{id:"progmem",title:"PROGRAM MEMORY",spec:"32-bit instruction width",kind:"memory",x:225,y:700,w:185,desc:"Instruction storage"},
{id:"ir",title:"INSTRUCTION REGISTER (IR)",spec:"32-bit",kind:"core",x:225,y:300,w:170,desc:"Instruction / opcode latch"},
{id:"alu",title:"ALU",spec:"32-bit",kind:"core",x:445,y:220,w:155,desc:"Arithmetic and logic operations"},
{id:"flags",title:"ALU RESULT / STATUS FLAGS",spec:"Zero · Carry · Negative · Overflow",kind:"core",x:445,y:380,w:170,desc:"Status feedback to Control Unit"},
{id:"dsp",title:"DSP DATAPATH (MAC)",spec:"64-bit accumulator path",kind:"dsp",x:665,y:165,w:175,desc:"MAC = (A × B) + Acc"},
{id:"acc",title:"DSP ACCUMULATOR",spec:"64-bit",kind:"dsp",x:665,y:330,w:175,desc:"Accumulation result"},
{id:"dmar",title:"DMAR",spec:"24-bit data address",kind:"core",x:885,y:165,w:155,desc:"Data memory address latch"},
{id:"datamem",title:"DATA MEMORY",spec:"32-bit data width",kind:"memory",x:885,y:700,w:185,desc:"Read / write storage"},
{id:"analog",title:"ANALOG CONTROL",spec:"ADC · DAC · Analog I/O",kind:"analog",x:1120,y:135,w:190,desc:"Sensor / actuator controller"},
{id:"adc",title:"ADC CONTROL",spec:"Analog → digital",kind:"analog",x:1120,y:270,w:190,desc:"Sensor sampling"},
{id:"dac",title:"DAC CONTROL",spec:"Digital → analog",kind:"analog",x:1120,y:375,w:190,desc:"Actuator output"},
{id:"analogio",title:"ANALOG I/O",spec:"Input / output",kind:"analog",x:1120,y:480,w:190,desc:"Signal interface"},
{id:"sensors",title:"SENSORS",spec:"Sensor interface",kind:"analog",x:1120,y:585,w:190,desc:"Physical input"},
{id:"actuators",title:"ACTUATORS",spec:"Actuator interface",kind:"analog",x:1120,y:690,w:190,desc:"Physical output"},
{id:"writeback",title:"WRITE BACK",spec:"32-bit result commit",kind:"memory",x:445,y:700,w:155,desc:"Result → Register File"},
{id:"next",title:"NEXT INSTRUCTION?",spec:"YES → FETCH · HALT → STOP",kind:"control",x:665,y:700,w:175,desc:"Program flow decision"},
{id:"halt",title:"CPU123 HALT",spec:"Processor stopped",kind:"control",x:1120,y:800,w:190,desc:"Halt state"}
];
const required=[
["control","pc","Control → PC · PC / branch control","control"],
["control","sp","Control → SP · Stack control","control"],
["control","regs","Control → Register File · Register selection / write enable","control"],
["control","ir","Control → IR · Fetch control","control"],
["control","alu","Control → ALU · Operation control","control"],
["control","dsp","Control → DSP · DSP / MAC control","control"],
["control","dmar","Control → DMAR · Memory control","control"],
["control","analog","Control → Analog · Analog control","control"],
["pc","pmar","PC → PMAR · 24-bit program address","bus"],
["pmar","progmem","PMAR → Program Memory · 24-bit address","bus"],
["progmem","ir","Program Memory → IR · 32-bit instruction","data"],
["ir","control","IR → Control Unit · Instruction decode","control"],
["regs","alu","Register File → ALU · Operand A","data"],
["dataBus","alu","Data Bus → ALU · Operand B","bus"],
["regs","dataBus","Register File → Data Bus · Read data","bus"],
["dataBus","regs","Data Bus → Register File · Write data","bus"],
["alu","dataBus","ALU → Data Bus · 32-bit result","bus"],
["alu","flags","ALU → Status Flags · Result / flags","data"],
["flags","control","Status Flags → Control Unit · Feedback","control"],
["alu","dsp","ALU → DSP · Datapath link","data"],
["dsp","alu","DSP → ALU · Datapath link","data"],
["dataBus","dsp","Data Bus → DSP · Operand input","bus"],
["dsp","dataBus","DSP → Data Bus · Data output","bus"],
["dsp","acc","DSP → Accumulator · 64-bit result","data"],
["acc","dataBus","Accumulator → Data Bus · Result transfer","bus"],
["control","dmar","Control → DMAR · Memory control","control"],
["dmar","addrBus","DMAR → Address Bus · Address transfer","bus"],
["addrBus","dmar","Address Bus → DMAR · Address transfer","bus"],
["addrBus","datamem","Address Bus → Data Memory · 24-bit address","bus"],
["dmar","datamem","DMAR → Data Memory · Memory address","bus"],
["dataBus","datamem","Data Bus → Data Memory · Write data","bus"],
["datamem","dataBus","Data Memory → Data Bus · Read data","bus"],
["control","analog","Control → Analog · Analog control","control"],
["analog","addrBus","Analog → Address Bus · Address connection","bus"],
["addrBus","analog","Address Bus → Analog · Address connection","bus"],
["analog","adc","Analog → ADC · ADC control","control"],
["analog","dac","Analog → DAC · DAC control","control"],
["analog","analogio","Analog → Analog I/O · Interface control","control"],
["analogio","sensors","Analog I/O → Sensors · Sensor interface","data"],
["sensors","analogio","Sensors → Analog I/O · Sensor input","data"],
["analogio","actuators","Analog I/O → Actuators · Actuator interface","data"],
["actuators","analogio","Actuators → Analog I/O · Actuator output","data"],
["dataBus","writeback","Data Bus → Write Back · 32-bit result","bus"],
["writeback","regs","Write Back → Register File · Commit result","data"],
["writeback","next","Write Back → Next Instruction · Commit complete","data"],
["next","pc","Next Instruction → PC · YES / FETCH","control"],
["next","halt","Next Instruction → HALT · Stop","control"]
];
const unique=new Map(required.map(w=>[w[0]+"|"+w[1],w]));
const paths=[...unique.values()];
const board=document.getElementById("board"),svg=document.getElementById("wires");
let wires=paths.map(w=>[w[0],w[1],w[3]]),selectedSource=null,stageIndex=-1,halted=false,runTimer=null,scale=1;
function art(id){
 const shapes={
  control:'<path d="M68 8h28v12H68zM25 44h28v12H25zM111 44h28v12h-28zM82 20L39 44M82 20l43 24" stroke="#8edcff" stroke-width="2" fill="none"/><circle cx="82" cy="14" r="4" fill="#55d9ff"/>',
  pc:'<rect x="36" y="8" width="92" height="42" rx="6" fill="#193e62" stroke="#5db9ef"/><path d="M44 17h76M44 25h76M44 33h50" stroke="#a5dfff" stroke-width="2"/><path d="M22 14v30M142 14v30" stroke="#e8ad4e" stroke-width="3"/>',
  sp:'<rect x="36" y="8" width="92" height="42" rx="6" fill="#193e62" stroke="#5db9ef"/><path d="M48 18h68M48 27h55M48 36h42" stroke="#a5dfff" stroke-width="2"/><path d="M22 14v30M142 14v30" stroke="#e8ad4e" stroke-width="3"/>',
  regs:'<rect x="25" y="6" width="126" height="48" rx="6" fill="#193e62" stroke="#5db9ef"/>'+Array.from({length:8},(_,i)=>`<rect x="${34+(i%4)*28}" y="${14+Math.floor(i/4)*18}" width="22" height="12" rx="2" fill="#28577e" stroke="#83c9f1"/>`).join(""),
  pmar:'<rect x="35" y="8" width="94" height="42" rx="6" fill="#193e62" stroke="#5db9ef"/><path d="M45 20h74M45 29h74M45 38h52" stroke="#a5dfff" stroke-width="2"/>',
  ir:'<rect x="35" y="8" width="94" height="42" rx="6" fill="#193e62" stroke="#5db9ef"/><path d="M45 19h74M45 28h74M45 37h74" stroke="#a5dfff" stroke-width="2"/>',
  alu:'<path d="M36 8h92l-12 42H48z" fill="#176a9d" stroke="#77d5ff" stroke-width="2"/><text x="82" y="34" fill="white" text-anchor="middle" font-size="15" font-weight="bold">ALU</text>',
  flags:'<rect x="28" y="10" width="108" height="38" rx="6" fill="#193e62" stroke="#5db9ef"/><circle cx="48" cy="29" r="7" fill="#45c8a8"/><circle cx="82" cy="29" r="7" fill="#e8b454"/><circle cx="116" cy="29" r="7" fill="#e26d87"/>',
  dsp:'<rect x="26" y="8" width="112" height="42" rx="7" fill="#124c52" stroke="#58d7d0"/><circle cx="55" cy="29" r="11" fill="none" stroke="#8af1e6" stroke-width="2"/><text x="55" y="34" text-anchor="middle" fill="white" font-size="14">×</text><path d="M68 29h30" stroke="#8af1e6" stroke-width="2"/><circle cx="113" cy="29" r="11" fill="none" stroke="#8af1e6" stroke-width="2"/><text x="113" y="34" text-anchor="middle" fill="white" font-size="14">+</text>',
  acc:'<rect x="24" y="8" width="116" height="42" rx="6" fill="#124c52" stroke="#58d7d0"/><path d="M35 20h94M35 29h94M35 38h94" stroke="#8af1e6" stroke-width="2"/>',
  dmar:'<rect x="35" y="8" width="94" height="42" rx="6" fill="#193e62" stroke="#5db9ef"/><path d="M45 20h74M45 29h74M45 38h74" stroke="#a5dfff" stroke-width="2"/>',
  progmem:'<ellipse cx="82" cy="14" rx="39" ry="9" fill="#514c91" stroke="#aaa4ff"/><path d="M43 14v29c0 12 78 12 78 0V14" fill="#292b58" stroke="#aaa4ff"/><ellipse cx="82" cy="43" rx="39" ry="9" fill="#39396e" stroke="#aaa4ff"/>',
  datamem:'<ellipse cx="82" cy="14" rx="39" ry="9" fill="#514c91" stroke="#aaa4ff"/><path d="M43 14v29c0 12 78 12 78 0V14" fill="#292b58" stroke="#aaa4ff"/><ellipse cx="82" cy="43" rx="39" ry="9" fill="#39396e" stroke="#aaa4ff"/>',
  analog:'<rect x="40" y="7" width="84" height="44" rx="7" fill="#164b3d" stroke="#64dba8"/><path d="M48 30c8-26 16 26 24 0s16-26 24 0 16 26 24 0" fill="none" stroke="#8af0bd" stroke-width="2"/>',
  adc:'<rect x="36" y="8" width="92" height="42" rx="6" fill="#164b3d" stroke="#64dba8"/><text x="82" y="34" text-anchor="middle" fill="#baffd8" font-weight="bold">ADC</text>',
  dac:'<rect x="36" y="8" width="92" height="42" rx="6" fill="#164b3d" stroke="#64dba8"/><text x="82" y="34" text-anchor="middle" fill="#baffd8" font-weight="bold">DAC</text>',
  analogio:'<rect x="36" y="8" width="92" height="42" rx="6" fill="#164b3d" stroke="#64dba8"/><text x="82" y="34" text-anchor="middle" fill="#baffd8" font-size="10">ANALOG I/O</text>',
  sensors:'<circle cx="82" cy="29" r="20" fill="#164b3d" stroke="#64dba8" stroke-width="2"/><path d="M82 13v16l12 8" stroke="#baffd8" stroke-width="2" fill="none"/>',
  actuators:'<rect x="43" y="11" width="78" height="36" rx="6" fill="#164b3d" stroke="#64dba8"/><path d="M82 17v24M65 29h34" stroke="#baffd8" stroke-width="3"/>',
  writeback:'<path d="M34 12h96v36H34z" fill="#514c91" stroke="#aaa4ff"/><path d="M48 22h68M48 31h68M48 40h42" stroke="#d0cbff" stroke-width="2"/>',
  next:'<path d="M82 5L133 29 82 53 31 29z" fill="#204e77" stroke="#8edcff" stroke-width="2"/><text x="82" y="33" text-anchor="middle" fill="white" font-size="9">NEXT?</text>',
  halt:'<rect x="39" y="9" width="86" height="40" rx="6" fill="#642f43" stroke="#e78aa2"/><text x="82" y="34" text-anchor="middle" fill="white" font-size="12" font-weight="bold">HALT</text>'
 };
 return `<svg viewBox="0 0 164 60" aria-hidden="true">${shapes[id]||shapes.alu}</svg>`;
}
function createNode(p){
 const n=document.createElement("div");n.className="node "+p.kind;n.id="node-"+p.id;n.dataset.id=p.id;n.style.left=p.x+"px";n.style.top=p.y+"px";n.style.width=p.w+"px";
 n.innerHTML=`<div class="name">${p.title}</div><div class="spec">${p.spec}</div><div class="art">${art(p.id)}</div><div class="desc">${p.desc}</div><div class="ports"><span><i class="pin in" data-id="${p.id}" data-kind="in" title="Input"></i> IN</span><span>OUT <i class="pin out" data-id="${p.id}" data-kind="out" title="Output"></i></span></div>`;
 board.appendChild(n);
}
parts.forEach(createNode);
function createBus(id,title,x,y){
 const n=document.createElement("div");n.className="node busnode";n.dataset.id=id;n.style.width="620px";n.id="node-"+id;n.style.left=x+"px";n.style.top=y+"px";
 n.innerHTML=`<div class="name">${title}</div><div class="spec">Shared system bus</div><div class="ports"><span><i class="pin in" data-id="${id}" data-kind="in"></i> IN</span><span>OUT <i class="pin out" data-id="${id}" data-kind="out"></i></span></div>`;
 board.appendChild(n);
}
createBus("dataBus","32-BIT DATA BUS · READ / WRITE",360,555);
createBus("addrBus","24-BIT ADDRESS BUS",360,625);
function setStatus(text,kind="warn"){const e=document.getElementById("status");e.textContent=text;e.className="status "+kind}
function getPoint(el){const r=el.getBoundingClientRect(),b=board.getBoundingClientRect();return{x:(r.left+r.width/2-b.left)/scale,y:(r.top+r.height/2-b.top)/scale}}
function drawWires(){
 svg.innerHTML='<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0 0 L0 6 L6 3z" fill="#29c9ef"/></marker></defs>';
 wires.forEach(([from,to,type])=>{
  const a=board.querySelector(`.pin.out[data-id="${from}"]`),b=board.querySelector(`.pin.in[data-id="${to}"]`);if(!a||!b)return;
  const p=getPoint(a),q=getPoint(b),dx=q.x-p.x,dy=q.y-p.y;
  const bend=Math.max(28,Math.min(110,Math.abs(dx)*.28+Math.abs(dy)*.08));
  const path=document.createElementNS("http://www.w3.org/2000/svg","path");
  path.setAttribute("d",`M${p.x},${p.y} C${p.x+bend},${p.y+dy*.08} ${q.x-bend},${q.y-dy*.08} ${q.x},${q.y}`);
  path.setAttribute("class","wire "+(type==="control"?"controlwire":type==="bus"?"buswire":""));
  path.dataset.from=from;path.dataset.to=to;svg.appendChild(path);
 });
}
function connect(from,to,type="data",manual=true){
 if(!wires.some(w=>w[0]===from&&w[1]===to)){wires.push([from,to,type]);drawWires()}
}
// Select a component to read its explanation in the right-hand panel.
const componentHelp={
 control:"CONTROL UNIT — the coordinator. It reads the decoded instruction and sends control signals to PC, registers, ALU, memory, DSP and analog blocks. Inputs: instruction + flags. Outputs: control enables and selections.",
 pc:"PROGRAM COUNTER — stores the address of the next instruction. It normally advances to the next instruction, or receives a new address after a branch or jump. Width shown in the supplied diagram: 24 bits.",
 sp:"STACK POINTER — tracks the current stack location used by stack operations, calls and returns. The supplied diagram labels it 24-bit.",
 regs:"DIGITAL REGISTER FILE — stores working values. RS1 and RS2 provide operands; the write-back path stores a result. The diagram shows 32-bit register data.",
 pmar:"PMAR — Program Memory Address Register. Holds the program-memory address supplied by the instruction-fetch path. Address width shown: 24 bits.",
 progmem:"PROGRAM MEMORY — stores instructions. The PC/PMAR path selects an address; the instruction is transferred toward the Instruction Register. The diagram labels 32-bit data.",
 ir:"INSTRUCTION REGISTER — temporarily holds the fetched instruction so the decoder and Control Unit can interpret it. The diagram labels it 32-bit.",
 alu:"ALU — Arithmetic Logic Unit. Performs the arithmetic or logical operation selected by the Control Unit, using values from the register datapath.",
 flags:"FLAG — stores status information produced by the ALU. Status can be used by the Control Unit when deciding conditional program flow. Exact flag set depends on implementation.",
 dsp:"DSP BLOCK — specialised signal-processing section shown with MAC, barrel shifter, bit reverse, circular buffer and loop-control units.",
 acc:"DSP ACCUMULATOR — stores the DSP result. The supplied diagram labels this accumulator 64-bit.",
 dmar:"DMAR — Digital Memory Address Register. Holds the address used to access Digital Data Memory. Address width shown: 24 bits.",
 datamem:"DIGITAL DATA MEMORY — stores data values. The diagram labels 24-bit addressing and 32-bit data.",
 analog:"ANALOG CONTROL — coordinates the analog functions shown on the left of the supplied diagram, including ADC/DAC and analog operations.",
 adc:"ADC CONTROL — represents the analog-to-digital conversion control path. An ADC converts an analog input into a digital value.",
 dac:"DAC CONTROL — represents the digital-to-analog conversion control path. A DAC converts a digital value into an analog output.",
 analogio:"ANALOG I/O — interface between the processor's analog functions and external signal paths.",
 sensors:"SENSORS — provide physical-world signals to the analog input path. This is a conceptual interface in this block-level simulator.",
 actuators:"ACTUATORS — receive output/control signals from the analog output path. This is a conceptual interface in this block-level simulator.",
 writeback:"WRITE BACK — represents the result-return path that commits a completed result to the destination register or storage location.",
 next:"NEXT INSTRUCTION? — chooses whether execution returns to FETCH for another instruction or stops at HALT.",
 halt:"CPU123 HALT — terminal stopped state. Press Reset simulation to restart the teaching sequence."
};
let activeDrag=null;
board.addEventListener("pointerdown",e=>{
 const node=e.target.closest(".node");if(!node||e.target.closest(".pin"))return;
 activeDrag={node,startX:e.clientX,startY:e.clientY,left:parseFloat(node.style.left)||0,top:parseFloat(node.style.top)||0,moved:false};
 node.setPointerCapture?.(e.pointerId);
});
board.addEventListener("pointermove",e=>{
 if(!activeDrag)return;const dx=(e.clientX-activeDrag.startX)/scale,dy=(e.clientY-activeDrag.startY)/scale;
 if(Math.abs(dx)+Math.abs(dy)>3)activeDrag.moved=true;
 activeDrag.node.style.left=Math.max(0,Math.min(1360-activeDrag.node.offsetWidth,activeDrag.left+dx))+"px";
 activeDrag.node.style.top=Math.max(0,Math.min(930-activeDrag.node.offsetHeight,activeDrag.top+dy))+"px";
 drawWires();
});
board.addEventListener("pointerup",()=>{activeDrag=null});
board.addEventListener("click",e=>{
 const node=e.target.closest(".node");
 if(node&&!e.target.closest(".pin")){
  if(node.dataset.id){board.querySelectorAll(".node").forEach(n=>n.classList.remove("selected"));node.classList.add("selected");
   const key=node.dataset.id;document.getElementById("componentInfo").textContent=componentHelp[key]||"Shared bus: carries information between connected CPU blocks.";
  }
  return;
 }
 const pin=e.target.closest(".pin");if(!pin)return;
 const id=pin.dataset.id,kind=pin.dataset.kind;
 if(kind==="out"){if(selectedSource===id){selectedSource=null;pin.classList.remove("selected");setStatus("OUT selection cancelled. Select an orange OUT to begin a new wire.","warn");return}selectedSource=id;board.querySelectorAll(".pin").forEach(x=>x.classList.remove("selected"));pin.classList.add("selected");setStatus("Step 1/2: "+id+" OUT selected. Now click a blue IN port on the receiving block.","warn");return}
 if(!selectedSource){setStatus("Choose an orange OUT port first.","bad");return}
 if(selectedSource===id){setStatus("Choose a different destination component.","bad");return}
 if(wires.some(w=>w[0]===selectedSource&&w[1]===id)){setStatus("That directional connection already exists.","warn");return}
 const from=selectedSource;selectedSource=null;board.querySelectorAll(".pin").forEach(x=>x.classList.remove("selected"));connect(from,id,"data");setStatus("Connected successfully: "+from+" OUT → "+id+" IN. You can now make another connection.","good");
});
function validate(){
 const missing=paths.filter(w=>!wires.some(x=>x[0]===w[0]&&x[1]===w[1]));
 const report=["CPU123 CONNECTION VALIDATION","Required unique paths: "+paths.length,"Connected paths: "+(paths.length-missing.length),"Missing paths: "+missing.length];
 if(missing.length)report.push("MISSING:",...missing.map(w=>w[2]));
 document.getElementById("report").textContent=report.join("\n");
 if(!missing.length){setStatus("✓ CONNECTIONS CORRECT — every reference signal path is present.","good");return true}
 setStatus("Architecture incomplete. See the missing paths in the report.","bad");return false;
}
function autoConnect(){wires=paths.map(w=>[w[0],w[1],w[3]]);selectedSource=null;drawWires();validate();setStatus("All CPU123 reference connections restored.","good")}
const stages=[
 ["FETCH","PC → PMAR → Program Memory → IR. The instruction is fetched using a 24-bit address and returned as a 32-bit word."],
 ["DECODE","IR presents the instruction to the Control Unit. The multi-cycle FSM decodes the operation and issues control signals."],
 ["EXECUTE","The Control Unit selects Register File, ALU, DSP/MAC, Memory or Analog operation."],
 ["MEMORY / DSP / ANALOG","DMAR selects a 24-bit data address. Data Memory exchanges 32-bit data. DSP computes MAC = (A × B) + Acc. Analog controls ADC / DAC."],
 ["WRITE BACK","The result travels on the 32-bit data bus through WRITE BACK to the Register File. ALU status flags feed the Control Unit."],
 ["NEXT INSTRUCTION?","YES returns to FETCH through PC. HALT stops the processor at CPU123 HALT."]
];
function renderStages(){
 document.getElementById("stageList").innerHTML=stages.map((s,i)=>`<div class="stage-item ${i===stageIndex?"active":i<stageIndex?"done":""}">${String(i+1).padStart(2,"0")} · ${s[0]}</div>`).join("");
}
function step(){
 if(halted){setStatus("CPU123 is halted. Press Reset simulation to restart.","bad");return}
 if(stageIndex>=stages.length-1){stageIndex=0}else{stageIndex++}
 renderStages();document.getElementById("stageText").textContent=stages[stageIndex][1];
 setStatus("Stage "+(stageIndex+1)+"/"+stages.length+": "+stages[stageIndex][0],"good");
 document.getElementById("report").textContent+="\n\nSTAGE "+(stageIndex+1)+" · "+stages[stageIndex][0];
 if(stageIndex===stages.length-1)setStatus("NEXT INSTRUCTION? Choose Step for another FETCH cycle, or HALT to stop.","good");
}
async function runFlow(){
 if(halted)resetSimulation();
 stageIndex=-1;renderStages();
 if(runTimer){clearInterval(runTimer);runTimer=null}
 for(let i=0;i<stages.length;i++){
  if(halted)break;
  step();
  await new Promise(resolve=>setTimeout(resolve,850));
 }
 runTimer=null;
}
function resetSimulation(){
 if(runTimer){clearInterval(runTimer);runTimer=null}
 halted=false;stageIndex=-1;renderStages();document.getElementById("stageText").textContent="Simulation reset. All components and wires are preserved.";document.getElementById("report").textContent="Execution counter reset. Architecture wiring preserved.";setStatus("Simulation reset. Ready at CPU123 START.","good");
}
function haltSimulation(){if(runTimer){clearInterval(runTimer);runTimer=null}halted=true;document.getElementById("stageText").textContent="CPU123 HALT — processor stopped.";setStatus("CPU123 HALT — execution stopped.","bad")}
function clearWires(){wires=[];selectedSource=null;board.querySelectorAll(".pin").forEach(p=>p.classList.remove("selected"));drawWires();document.getElementById("report").textContent="All wires cleared. Use orange OUT → cyan IN to reconnect.";setStatus("Wires cleared. Components remain fixed.","warn")}
function restoreLayout(){parts.forEach(p=>{const n=document.getElementById("node-"+p.id);n.style.left=p.x+"px";n.style.top=p.y+"px"});document.getElementById("node-dataBus").style.left="360px";document.getElementById("node-dataBus").style.top="555px";document.getElementById("node-addrBus").style.left="360px";document.getElementById("node-addrBus").style.top="625px";drawWires();setStatus("Fixed CPU123 component layout restored.","good")}
document.getElementById("btnValidate").addEventListener("click",validate);
document.getElementById("btnAuto").addEventListener("click",autoConnect);
document.getElementById("btnRun").addEventListener("click",runFlow);
document.getElementById("btnStep").addEventListener("click",step);
document.getElementById("btnReset").addEventListener("click",resetSimulation);
document.getElementById("btnClear").addEventListener("click",clearWires);
document.getElementById("btnLayout").addEventListener("click",restoreLayout);
document.getElementById("btnHalt").addEventListener("click",haltSimulation);
document.getElementById("btnManual").addEventListener("click",()=>{
 const m=document.getElementById("manual"),b=document.getElementById("btnManual");m.style.display=m.style.display==="none"?"block":"none";b.textContent=m.style.display==="none"?"Show manual":"Hide manual";
});
document.getElementById("btnConnections").addEventListener("click",()=>{
 const p=document.getElementById("connectionPanel"),b=document.getElementById("btnConnections");p.style.display=p.style.display==="none"?"block":"none";b.textContent=p.style.display==="none"?"Show connections":"Hide connections";
});
document.getElementById("connectionList").innerHTML=paths.map(w=>`<li>${w[2]}</li>`).join("");
function fitBoard(){
 const wrap=document.getElementById("boardWrap");
 scale=Math.min(1,(wrap.clientWidth-2)/1360);
 board.style.transform=`scale(${scale})`;
 wrap.style.height=(930*scale+2)+"px";
 drawWires();
}
renderStages();autoConnect();document.getElementById("componentInfo").textContent=componentHelp.control;document.getElementById("node-control").classList.add("selected");fitBoard();
window.addEventListener("resize",fitBoard);
</script></body></html>
"""
    components.html(html, height=1900, scrolling=True)

with st.sidebar:
    st.title("⚙️ CPU123 Studio")
    st.caption("Python → CPU123 / Java / C++")
    page = st.radio("Navigation",["Compiler Dashboard","Architecture","Processor Simulator","Project Information"])
    st.divider()
    st.caption("CPU123 profile")
    st.write("24-bit instruction format")
    st.write("8-bit opcode · 16-bit operand")
    st.info(f"Status: {st.session_state.cpu123_status}")

if page == "Architecture":
    architecture()
elif page == "Processor Simulator":
    processor_simulator()
elif page == "Project Information":
    st.markdown("""
    <div style="padding:28px;border-radius:20px;background:linear-gradient(120deg,#102a43,#172554,#312e81);border:1px solid #475569;margin-bottom:18px">
      <div style="font-size:12px;letter-spacing:2px;color:#93c5fd;font-weight:800">CPU123 · TECHNICAL REFERENCE</div>
      <h1 style="color:#f8fafc;margin:8px 0">Processor Architecture & Design Documentation</h1>
      <p style="color:#dbeafe;font-size:15px;margin:0">A written, interactive technical guide to the CPU123 architecture, instruction set, analog control extension, DSP unit, FIR/IIR examples, FPGA mapping and verification.</p>
    </div>
    """, unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Instruction format", "32-bit")
    m2.metric("Address / operand field", "24-bit")
    m3.metric("FSM states", "7")
    m4.metric("Reference coverage", "Pages 2–18")

    st.warning("Architecture specification note: this reference describes a 32-bit instruction word with a 24-bit operand/address field. The compiler dashboard also displays a separate 24-bit CPU123 profile (8-bit opcode + 16-bit operand). These are distinct formats in the supplied material and are intentionally not merged.")

    st.markdown("## Documentation map")
    overview = [
        ("01", "Executive summary", "Processor concept and current RTL capability"),
        ("02", "Architecture overview", "Data paths, ports and core processor blocks"),
        ("03", "Instruction format", "32-bit word layout and addressing modes"),
        ("04", "Execution process", "FSM, instruction flow and zero-overhead loop"),
        ("05", "Digital & analog ISA", "Opcode groups, transfer operations and analog controls"),
        ("06", "DSP extension", "Signed MAC, barrel shifter, circular buffer and loop controller"),
        ("07", "Signal processing", "FIR low-pass and IIR biquad design examples"),
        ("08", "Implementation", "Fixed-point scaling, FPGA mapping, validation and timing"),
        ("09", "Reference appendices", "Opcode maps, DSP prefixes and example pseudo-programs"),
    ]
    cols = st.columns(3)
    for i, (num, heading, desc) in enumerate(overview):
        with cols[i % 3]:
            st.markdown(f"""
            <div style="background:linear-gradient(145deg,#172554,#111827);border:1px solid #334155;border-radius:13px;padding:15px;min-height:118px;margin-bottom:12px">
              <div style="font-size:11px;color:#7dd3fc;font-weight:800;letter-spacing:1px">MODULE {num}</div>
              <div style="font-size:16px;color:#f8fafc;font-weight:750;margin:7px 0">{heading}</div>
              <div style="font-size:12px;color:#cbd5e1;line-height:1.45">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## 1. Executive Summary")
    st.write("CPU123 is a 32-bit accumulator-oriented processor with a 24-bit architectural address space, a multi-cycle control FSM, Digital instructions, an Analog control extension, and an internal DSP extension. The CPU uses a 32-bit instruction word. Its 31 selects Digital or Analog operation; bits 30:29 select addressing mode; bits 28:26 select the instruction group; bits 25:24 select the operation; and bits 23:0 contain the operand/address field.")
    st.write("The Digital datapath contains accumulator A, operand register B, a 32-bit ALU, status flags, a 24-bit program counter, stack pointer, PMAR and DMAR address registers, a 32-bit instruction register, program memory, data memory, and a general register file. The DSP extension reuses the same AB datapath and Data Memory; it adds signed multiply-accumulate, a 64-bit DSP accumulator, barrel shifting, bit reversal, circular addressing and zero-overhead loop state.")
    st.write("The Analog extension does not numerically execute analog arithmetic in RTL. It decodes an Analog instruction and asserts external control signals such as Analog_ADD, Analog_SUB, DAC_en and SH_en so an external analog datapath can perform the requested operation. Direct Analog mode obtains its operand through the internal Data Memory interface; Immediate Analog mode places the 24-bit operand into B and asserts the sample/hold path.")
    st.write("The DSP extension is sufficient to demonstrate FIR filtering directly. IIR filtering is also possible, especially as a second-order biquad using the Register File for delayed samples and delayed coefficients. For practical fractional filtering, coefficient quantization and fixed-point scaling must be planned carefully. The current RTL has no dedicated external sample-data input, so a real ADC/sample interface must be added or memory-mapped.")

    st.markdown("## 2. CPU123 Architecture Overview")
    st.markdown("### 2.1 Major data paths")
    st.markdown("""
    - **Program path:** PC → PMAR → Program Memory → IR → decoder/control unit.
    - **Data path:** Data Memory / Register File / immediate field → B; accumulator A and B feed the ALU or DSP MAC.
    - **Result path:** ALU result normally writes A and out1. ADD/SUB expose carry in out2; MUL exposes high 32 bits in out2; DIV exposes remainder in out2.
    - **Stack path:** the 24-bit stack pointer supplies a Data Memory address for PUSH, POP, CALL and RET.
    - **Analog path:** decoded Analog instructions assert Analog, DAC_en/SH_en and one of eight operation-control pins.
    - **DSP path:** signed MAC, barrel shifter, bit reversal, circular buffer pointer and loop controller share the CPU datapath and Data Memory.
    """)
    st.markdown("### 2.2 Top-level ports in the current RTL")
    ports = [
        ("cp", "Input", "1", "CPU clock"),
        ("rst", "Input", "1", "Synchronous reset distributed to CPU state blocks"),
        ("out1", "Output", "32", "Primary Digital/DSP result"),
        ("out2", "Output", "32", "Carry/high-product/remainder depending on instruction"),
        ("Analog", "Output", "1", "Analog-instruction active indicator"),
        ("DAC_en", "Output", "1", "Analog Direct path enable"),
        ("SH_en", "Output", "1", "Analog Immediate/sample-hold enable"),
        ("Analog_ADD", "Output", "1", "Analog ADD control"),
        ("Analog_SUB", "Output", "1", "Analog SUB control"),
        ("Analog_MUL", "Output", "1", "Analog MUL control"),
        ("Analog_DIV", "Output", "1", "Analog DIV control"),
        ("Analog_INTEGRATION", "Output", "1", "Analog integrator control"),
        ("Analog_DIFFERENTIATION", "Output", "1", "Analog differentiator control"),
        ("Analog_LOG", "Output", "1", "Analog log control"),
        ("Analog_ANTILOG", "Output", "1", "Analog antilog control"),
    ]
    st.dataframe([{"Port":a,"Direction":b,"Width":c,"Purpose":d} for a,b,c,d in ports], use_container_width=True, hide_index=True)
    st.info("DSP port note: the current RTL comments explicitly state that DSP state is internal and requires no additional FPGA top-level pins. Architecture drawings may show DSP blocks, but they are not top-level outputs in CPU123_WITH_ANALOG_DSP.v.")

    st.markdown("### 2.3 Core processor blocks")
    blocks = [
        ("Program Counter (PC)", "24", "Holds next instruction address. Reset/load via PC; increments via PC_inc; PC_go gates output."),
        ("Stack Pointer (SP)", "24", "Addresses stack in Data Memory. Reset value 0xFFFFFF; PUSH/POP/CALL/RET update it."),
        ("PMAR", "24", "Program Memory Address Register; captures PC during fetch and drives Program Memory address."),
        ("DMAR", "24", "Data Memory Address Register; captures direction/operand address before memory access."),
        ("Instruction Register (IR)", "32", "Captures Program Memory instruction and presents it to decode."),
        ("Accumulator A", "32", "Primary working register; receives ALU, LOAD, POP, DSP and arithmetic results."),
        ("Operand B", "32", "Internal operand register populated from memory, register file or immediate field."),
        ("ALU", "32", "ADD, SUB, MUL, DIV, AND, OR, NOT, XOR and related operations."),
        ("Register File", "32 × 32", "32 registers in current RTL; supports read, write and increment/decrement."),
        ("Program Memory", "32 words × 32 in current demo", "24-bit architectural address input but implemented as 32 physical words in the current demonstration."),
        ("Data Memory", "32 words × 32 in current demo", "24-bit architectural address input but implemented as 32 physical words in the current demonstration."),
        ("DSP Unit", "Internal", "64-bit MAC accumulator, barrel shifter, bit reversal, circular address state and zero-overhead loop state."),
        ("Control Unit / FSM", "3-bit state", "Generates block enables, memory controls, ALU control, branch/stack control, Analog controls and DSP commands."),
    ]
    st.dataframe([{"Block":a,"Width / Size":b,"Current RTL role":c} for a,b,c in blocks], use_container_width=True, hide_index=True)

    st.markdown("### 3.1 Reset behavior")
    st.write("On reset, the PC becomes 0, PMAR/DMAR/IR/A/B/out1/out2/DSP state are cleared, and the stack pointer becomes 0xFFFFFF. The demonstration Data Memory and Register File are initialized with values 1 through 32. These initialization values are test/demo behavior, not a required architectural ISA behavior.")

    st.markdown("## 4. 32-bit Instruction Format and Addressing Modes")
    st.markdown("""
    <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin:12px 0">
      <div style="background:#0f766e;padding:12px 5px;text-align:center;border-radius:8px;color:white"><b>D/A</b><br>bit 31<br><small>1 bit</small></div>
      <div style="background:#1d4ed8;padding:12px 5px;text-align:center;border-radius:8px;color:white"><b>MODE</b><br>30:29<br><small>2 bits</small></div>
      <div style="background:#6d28d9;padding:12px 5px;text-align:center;border-radius:8px;color:white"><b>GROUP</b><br>28:26<br><small>3 bits</small></div>
      <div style="background:#9a3412;padding:12px 5px;text-align:center;border-radius:8px;color:white"><b>OP</b><br>25:24<br><small>2 bits</small></div>
      <div style="background:#334155;padding:12px 5px;text-align:center;border-radius:8px;color:white"><b>OPERAND / ADDRESS</b><br>23:0<br><small>24 bits</small></div>
    </div>
    """, unsafe_allow_html=True)
    fields = [
        ("D/A", "31", "0 = Digital; 1 = Analog"),
        ("MODE", "30:29", "Digital: 00 Direct, 01 Register, 10 Immediate, 11 Indirect. Analog: 00 Direct, 10 Immediate."),
        ("GROUP", "28:26", "000 Arithmetic; 001 Logical; 010 Transfer; 011 Manipulation; 100 Bitwise; 101 Subroutine/control; 110 Conditional branch; 111 DSP."),
        ("OP", "25:24", "Operation inside selected group."),
        ("OPERAND", "23:0", "Memory address, immediate, register selector field, DSP parameter or control subcode."),
    ]
    st.dataframe([{"Field":a,"Bits":b,"Meaning":c} for a,b,c in fields], use_container_width=True, hide_index=True)

    st.markdown("### 4.1 Addressing modes")
    modes = [
        ("Direct", "00", "Operand field is loaded into DMAR; Data Memory is read to obtain B.", "000 → 001 → 010 → 011 → 100"),
        ("Register", "01", "IR[23:19] selects one of 32 Register File registers; read data becomes B.", "000 → 001 → 010 → 100"),
        ("Immediate", "10", "IR[23:0] is zero-extended to 32 bits into B.", "000 → 001 → 010 → 100"),
        ("Indirect", "11", "First Data Memory read obtains a pointer; second read at pointer obtains B.", "000 → 001 → 010 → 011 → 101 → 100"),
    ]
    st.dataframe([{"Mode":a,"Bits":b,"Operand source / behavior":c,"Typical cycle path":d} for a,b,c,d in modes], use_container_width=True, hide_index=True)
    st.warning("Signed immediate caution: Immediate operands are zero-extended (8'b0, IR[23:0]). Therefore negative signed DSP coefficients should be stored as full 32-bit values in the Register File or Data Memory and used with MAC Register/Direct/Indirect instead of MAC Immediate.")

    st.markdown("## 5. Processor FSM and Instruction Execution Process")
    fsm = [
        ("000", "FETCH_ADDRESS", "PC output is enabled and copied into PMAR."),
        ("001", "FETCH_DATA", "PMAR drives Program Memory address; instruction is read into IR; PC increments."),
        ("010", "DECODE / OPERAND PREP", "IR is latched into opcode/mode/group decode; immediate operands or DMAR are prepared."),
        ("011", "MEMORY_READ_1", "Data Memory is read through DMAR; value goes to B. Used by Direct and first stage of Indirect."),
        ("101", "MEMORY_READ_2", "Indirect pointer in B is used as second Data Memory address for B."),
        ("100", "EXECUTE", "ALU, transfer, branch, Analog control or DSP operation is executed; result/state is written."),
        ("110", "STACK_READ / WRITEBACK", "Used by PUSH and RET to read stack and write A/register/PC."),
    ]
    st.dataframe([{"State":a,"Name":b,"Main activity":c} for a,b,c in fsm], use_container_width=True, hide_index=True)
    st.markdown("### 5.1 Example: Immediate ADD")
    st.code("""FETCH_ADDRESS → FETCH_DATA → DECODE → EXECUTE
A = 100
Instruction = ADD Immediate 23 = 0x40000017
B = 23
Result ← A + B = 123
A ← 123; out1 ← 123; flags updated""", language="text")
    st.markdown("### 5.2 Example: Indirect ADD")
    st.code("""IR[23:0] → DMAR
D_MEM[DMAR] → B          // pointer
D_MEM[B] → B             // actual operand
ALU: A + B → out1
Flags updated""", language="text")
    st.markdown("### 5.3 Instruction completion and zero-overhead loop")
    st.write("When a Digital instruction naturally completes in EXECUTE and the current instruction address equals DSP_LOOP_END, the DSP loop controller can redirect PC directly to LOOP_START if LOOP_COUNT is greater than one. No branch instruction or extra loop-check FSM state is inserted.")

    st.markdown("## 6. Digital Instruction Set and Operation")
    st.write("For most Digital instructions, the upper instruction byte [31:24] is enough to identify the mnemonic and addressing mode. The lower 24 bits carry the address/immediate/register field. The table below summarizes the digital mnemonic groups and the supported top-byte prefixes in each addressing mode.")
    digital = [
        ("ADD", "0x00", "0x20", "0x40", "0x60", "A ← A + B; out1=result; flags; out2=carry"),
        ("SUB", "0x01", "0x21", "0x41", "0x61", "A ← A − B; flags; out2=carry/borrow bit"),
        ("MUL", "0x02", "0x22", "0x42", "0x62", "64-bit A×B; low 32 bits in out1, high 32 bits in out2"),
        ("DIV", "0x03", "0x23", "0x43", "0x63", "A/B → out1; remainder in out2; divide-by-zero behavior as specified by RTL"),
        ("AND", "0x04", "0x24", "0x44", "0x64", "A ← A & B; flags"),
        ("OR", "0x05", "0x25", "0x45", "0x65", "A ← A | B; flags"),
        ("NOT", "0x06", "0x26", "0x46", "0x66", "A ← ~B; flags"),
        ("XOR", "0x07", "0x27", "0x47", "0x67", "A ← A ^ B; flags"),
        ("LOADMV", "0x08", "0x28", "0x48", "0x68", "Load selected source into A"),
        ("STORE", "0x09", "0x29", "0x49", "0x69", "Store A to selected destination"),
        ("IN", "0x0A", "0x2A", "0x4A", "0x6A", "Current RTL input transfer using internal memory/register path"),
        ("OUT", "0x0B", "0x2B", "0x4B", "0x6B", "Current RTL output transfer using internal memory/register path"),
        ("PUSH", "0x0C", "0x2C", "—", "0x6C", "Write A to Data Memory stack; decrement SP"),
        ("POP", "0x0D", "0x2D", "—", "0x6D", "Increment SP; read stack; write selected register/A"),
        ("INR", "—", "0x2E", "—", "—", "Increment selected register"),
        ("DCR", "—", "0x2F", "—", "—", "Decrement selected register"),
        ("SHL", "—", "0x30", "—", "—", "A ← A << 1"),
        ("SHR", "—", "0x31", "—", "—", "A ← A >> 1"),
        ("RAL", "—", "0x32", "—", "—", "A rotate-left by one bit"),
        ("RAR", "—", "0x33", "—", "—", "A rotate-right by one bit"),
        ("CALL", "0x14", "—", "0x54", "—", "Push return PC then load target PC"),
        ("RET", "0x15", "—", "—", "—", "Pop PC from stack"),
        ("RST", "0x16", "—", "—", "—", "PC ← 0"),
        ("JMP", "0x17", "—", "0x57", "—", "PC ← target"),
        ("JN", "0x18", "—", "0x58", "—", "Branch when Negative=1"),
        ("JC", "0x19", "—", "0x59", "—", "Branch when Carry=1"),
        ("JZ", "0x1A", "—", "0x5A", "—", "Branch when Zero=1"),
        ("JEP", "0x1B", "—", "0x5B", "—", "Branch when stored Parity Flag=1"),
    ]
    st.dataframe([{"Mnemonic":a,"Direct":b,"Register":c,"Immediate":d,"Indirect":e,"Implemented behavior":f} for a,b,c,d,e,f in digital], use_container_width=True, hide_index=True)
    st.markdown("### 6.1 Arithmetic and logical result handling")
    st.dataframe([
        {"Instruction":"ADD","out1":"32-bit sum","out2":"bit 0 = carry","Flags":"N, C, Z, P updated"},
        {"Instruction":"SUB","out1":"32-bit difference","out2":"bit 0 = carry/borrow from bit 32","Flags":"N, C, Z, P updated"},
        {"Instruction":"MUL","out1":"low 32 bits","out2":"high 32 bits","Flags":"N, Z; P from low result; C=0"},
        {"Instruction":"DIV","out1":"quotient","out2":"remainder","Flags":"N, Z from quotient; C=0"},
        {"Instruction":"AND/OR/NOT/XOR","out1":"result","out2":"unchanged by this group","Flags":"N, Z, P updated; C=0"},
    ], use_container_width=True, hide_index=True)
    st.markdown("### 6.2 Transfer instruction notes")
    st.write("LOADMV, STORE, IN and OUT share the internal Register File/Data Memory datapath. There is no separate external I/O port in the current top-level. Consequently IN/OUT should presently be interpreted as internal transfer operations, not a complete external peripheral I/O subsystem.")
    st.markdown("### 6.3 Stack and subroutine flow")
    st.write("PUSH writes A to D_MEM[SP] and then decrements SP. POP increments SP and uses state 110 to read from the new stack address. CALL pushes the already-incremented return PC, then loads the target PC. RET increments SP and reads the saved return address from Data Memory into PC.")

    st.markdown("## 7. Analog Extension")
    st.write("Analog instructions are selected by instruction bit 31 = 1. The Analog section is a control extension: the CPU decodes the instruction and asserts external control pins required by an analog operation/interface. The RTL does not model analog voltage-domain addition, multiplication, logarithm, integration or differentiation.")
    analog = [
        ("ANALOG_ADD", "0x80", "0xC0", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("ANALOG_SUB", "0x81", "0xC1", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("ANALOG_MUL", "0x82", "0xC2", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("ANALOG_DIV", "0x83", "0xC3", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("INTEGRATION", "0x84", "0xC4", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("DIFFERENTIATION", "0x85", "0xC5", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("LOG", "0x86", "0xC6", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
        ("ANTILOG", "0x87", "0xC7", "Direct D_MEM operand + DAC path; immediate operand in B + SH path"),
    ]
    st.dataframe([{"Analog operation":a,"Direct prefix":b,"Immediate prefix":c,"Behavior":d} for a,b,c,d in analog], use_container_width=True, hide_index=True)
    st.markdown("### 7.1 Analog Direct mode")
    st.code("""MODE = 00
Analog = 1
DAC_en = 1
SH_en = 0
D_MEM_RD = 1
D_MEM_wr = 0
D_MEM_ADDR = operand address
DATA_BUS = D_MEM_dataout
Exactly one operation pin = 1""", language="text")
    st.markdown("### 7.2 Analog Immediate mode")
    st.code("""MODE = 10
Analog = 1
DAC_en = 0
SH_en = 1
D_MEM_RD = 0
D_MEM_wr = 0
B = zero-extended IR[23:0]
Exactly one operation pin = 1""", language="text")
    st.info("Pulse behavior: Analog operation outputs are combinational control strobes asserted in the relevant execution cycle and default LOW otherwise. Validation should check both the active-HIGH pulse and return-to-LOW behavior.")

    st.markdown("## 8. DSP Extension")
    st.write("DSP instructions remain Digital instructions (bit 31 = 0) and use group 111. The DSP unit shares A/B, Data Memory and the Register File with the normal CPU. It adds state and execution hardware optimized for repetitive signal-processing operations.")
    dsp = [
        ("MAC Direct", "0x1C", "B ← D_MEM[address]; DSP_ACC ← DSP_ACC + signed(A) × signed(B)"),
        ("MAC Register", "0x3C", "B ← selected register; signed MAC"),
        ("MAC Immediate", "0x5C", "B ← zero-extended 24-bit immediate; signed MAC caveat applies"),
        ("MAC Indirect", "0x7C", "Pointer read then operand read; signed MAC"),
        ("BARREL LSL", "0x1D", "Aout1 ← A << operand[4:0]"),
        ("BARREL LSR", "0x3D", "Aout1 ← A >> operand[4:0]"),
        ("BARREL ASR", "0x5D", "Aout1 ← signed(A) >>> operand[4:0]"),
        ("BARREL ROR", "0x7D", "Aout1 ← rotate-right by operand[4:0]"),
        ("BITREV", "0x1E", "Reverse low bits of A; NOP/operand width as specified"),
        ("CIRCBASE", "0x3E", "CIRC_BASE ← operand; CIRC_PTR ← operand"),
        ("CIRCLEN", "0x5E", "CIRC_LEN ← operand"),
        ("CLOAD", "0x7E, bit0=0", "Aout1 ← D_MEM[CIRC_PTR]; pointer advances/wraps"),
        ("CSTORE", "0x7E, bit0=1", "D_MEM[CIRC_PTR] ← A; pointer advances/wraps"),
        ("LOOPSTART", "0x1F", "LOOP_START ← operand"),
        ("LOOPEND", "0x3F", "LOOP_END ← operand"),
        ("LOOPCOUNT", "0x5F", "LOOP_COUNT ← operand[15:0]; nonzero activates loop"),
        ("DSPCTRL", "0x7F", "Subcode: ACCCLR 00, ACCLOW 01, ACCHI 10, LOOPCTRL 11"),
    ]
    st.dataframe([{"DSP instruction":a,"Prefix / subcode":b,"Operation":c} for a,b,c in dsp], use_container_width=True, hide_index=True)
    st.markdown("### 8.2 Signed multiply-accumulate")
    st.code("""MAC_PRODUCT_SIGNED = signed(A) * signed(B)
MAC_NEXT = signed(DSP_ACC) + MAC_PRODUCT_SIGNED
DSP_ACC = MAC_NEXT
A is not destroyed by MAC""", language="text")
    st.write("This is the central primitive for FIR/IIR filtering, convolution, dot products and many DSP algorithms.")
    st.markdown("### 8.3 Circular buffer unit")
    st.write("CIRCBASE sets both the circular base and the current pointer. CIRCLEN sets the number of elements. Every CLOAD/CSTORE uses D_MEM[CIRC_PTR], then advances CIRC_PTR. When the pointer reaches BASE + LEN − 1, the next pointer is BASE. If LEN is zero, the pointer does not advance.")
    st.markdown("### 8.4 Zero-overhead loop")
    st.write("LOOPSTART, LOOPEND and LOOPCOUNT define a repeated instruction region. When the instruction at LOOP_END completes and LOOP_COUNT is greater than one, the PC returns to LOOP_START in the same completion cycle. The count decrements automatically.")

    st.markdown("## 9. Memory, Register and Bus Organization")
    st.markdown("### 9.1 Architectural versus current demonstration capacity")
    st.dataframe([
        {"Resource":"Program Memory","Architectural interface / conceptual":"24-bit address; 32-bit instruction; conceptual 2^24 × 32","Current RTL storage":"P_MEMORY[31:0], indexed by P_MAR[4:0]"},
        {"Resource":"Data Memory","Architectural interface / conceptual":"24-bit address; 32-bit data; conceptual 2^24 × 32","Current RTL storage":"D_MEMORY[31:0], indexed by D_MAR[4:0]"},
        {"Resource":"Register File","Architectural interface / conceptual":"Earlier conceptual drawing may show 8 × 32","Current RTL storage":"32 × 32; selected by 5-bit REG_SEL"},
    ], use_container_width=True, hide_index=True)
    st.warning("Address aliasing: because the demonstration memories use only address bits [4:0], addresses 0, 32, 64, etc. select the same physical location. Full 24-bit memory capacity requires BRAM/external memory implementation and wider address decoding.")
    st.markdown("### 9.2 Internal Data Memory buses")
    st.write("The RTL creates an internal 24-bit ADDRESS_BUS and 32-bit DATA_BUS shared by Digital and Analog Direct operations. These buses are internal, not top-level FPGA ports. DATA_BUS selects D_MEM_dataout during reads and D_MEM_data during writes.")

    st.markdown("## 10. Flags, Branches and Control Flow")
    st.dataframe([
        {"Flag":"Negative (N)","Generation":"Result[31]","Used by":"JN"},
        {"Flag":"Carry (C)","Generation":"ADD/SUB carry; zero for other ALU operations","Used by":"JC"},
        {"Flag":"Zero (Z)","Generation":"Result == 0","Used by":"JZ"},
        {"Flag":"Parity (P)","Generation":"Reduction XOR of Result (odd parity indicator)","Used by":"JEP in current RTL"},
    ], use_container_width=True, hide_index=True)
    st.warning("JEP naming mismatch: Reduction XOR is 1 when Result contains an odd number of 1 bits. The current JEP condition branches when Parity=1, so it is implemented as odd-parity branch even though the mnemonic/comment says even-parity branch. This documentation reports the RTL behavior without changing it.")

    st.markdown("## 11. FIR Low-Pass Filter Using the DSP Extension")
    st.write("An N-tap FIR filter is defined by y[n] = Σ(k=0 to N−1) h[k] × x[n−k]. This maps naturally to CPU123 because the DSP MAC performs one signed product and accumulation, while circular addressing stores and traverses input-sample history.")
    st.markdown("### 11.1 Recommended FIR data organization")
    st.markdown("""
    <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0">
      <div style="background:#164e63;color:white;padding:12px;border-radius:9px"><b>New sample x[n]</b></div>
      <div style="color:#7dd3fc;font-size:22px">→</div>
      <div style="background:#1e3a8a;color:white;padding:12px;border-radius:9px"><b>CSTORE → circular sample buffer</b></div>
      <div style="color:#7dd3fc;font-size:22px">→</div>
      <div style="background:#4c1d95;color:white;padding:12px;border-radius:9px"><b>CLOAD → A → signed MAC</b></div>
      <div style="color:#7dd3fc;font-size:22px">→</div>
      <div style="background:#14532d;color:white;padding:12px;border-radius:9px"><b>DSP_ACC → ACCLOW → BARREL ASR → y[n]</b></div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("### 11.2 Five-tap low-pass demonstration")
    st.write("A simple normalized smoothing FIR is y[n] = (x[n] + 4x[n−1] + 6x[n−2] + 4x[n−3] + x[n−4]) / 16. Coefficients are [1, 4, 6, 4, 1], so final normalization is an arithmetic right shift by 4. This example is intentionally integer-based so the current 32-bit ACCLOW + barrel shifter path can demonstrate filtering without a 64-bit fractional extraction operation.")
    st.dataframe([
        {"Step":"Initialization","Pseudo instruction":"CIRCBASE #0; CIRCLEN #5","Hex word / role":"0x3E000000; 0x5E000005","Effect":"Base=0; pointer=0; five-sample circular buffer"},
        {"Step":"Initialization","Pseudo instruction":"CSTORE","Hex word / role":"0x7E000001","Effect":"Store new sample; pointer advances"},
        {"Step":"1","Pseudo instruction":"ACCCLR","Hex word / role":"0x7F000000","Effect":"Clear FIR accumulator"},
        {"Step":"2","Pseudo instruction":"CLOAD; MAC #1","Hex word / role":"0x7E000000; 0x5C000001","Effect":"Load oldest/sample position and accumulate coefficient product"},
        {"Step":"3","Pseudo instruction":"CLOAD; MAC #4","Hex word / role":"0x7E000000; 0x5C000004","Effect":"Next sample; accumulate ×4"},
        {"Step":"4","Pseudo instruction":"CLOAD; MAC #6","Hex word / role":"0x7E000000; 0x5C000006","Effect":"Center sample; accumulate ×6"},
        {"Step":"5","Pseudo instruction":"CLOAD; MAC #4","Hex word / role":"0x7E000000; 0x5C000004","Effect":"Next sample; accumulate ×4"},
        {"Step":"6","Pseudo instruction":"CLOAD; MAC #1","Hex word / role":"0x7E000000; 0x5C000001","Effect":"Newest sample; accumulate ×1"},
        {"Step":"7","Pseudo instruction":"ACCLOW","Hex word / role":"0x7F000001","Effect":"Move low accumulator word to A/out1"},
        {"Step":"8","Pseudo instruction":"BARREL ASR #4","Hex word / role":"0x5D000004","Effect":"Divide filtered sum by 16"},
    ], use_container_width=True, hide_index=True)
    st.markdown("### 11.3 Circular-buffer ordering")
    st.write("After CSTORE, CIRC_PTR advances to the next location. Once the buffer is full, that location is the oldest sample. Therefore N consecutive CLOADs traverse oldest-to-newest and finally return the pointer to the next write position. For a non-symmetric FIR, arrange the coefficient order to match this traversal; reversing the coefficient order produces the same result only for symmetric coefficients.")
    st.markdown("### 11.4 Numeric example")
    st.code("""Samples in traversal order: 10, 20, 30, 40, 50
Weighted sum = 1×10 + 4×20 + 6×30 + 4×40 + 1×50
             = 480
480 >> 4 = 30
Filtered output y[n] = 30""", language="text")
    st.markdown("### 11.5 General fractional-coefficient FIR")
    st.write("For a practical designed low-pass filter, compute coefficients offline (for example 15, 31 or 63 taps), quantize them, then store them as signed fixed-point values in the Register File or Data Memory. For a Q1.15 sample and Q1.15 coefficient, each product has 30 fractional bits; after accumulation, an arithmetic right shift by 15 returns a Q1.15 result, provided the final accumulated value remains within the signed 32-bit range.")
    st.info("Generic FIR loop limitation: the current circular generator tracks sample history well, but there is no second independent coefficient pointer for coefficient memory. For efficient FIR, coefficients can be accessed through Register/Direct instructions, or coefficient traversal can be made more efficient with a future dual-AGU/coefficient pointer.")
    st.markdown("### 11.6 Approximate throughput at a 100 MHz clock")
    st.write("Immediate MAC, CLOAD/CSTORE, ACC control and barrel instructions use the short 4-state path (fetch address, fetch data, decode, execute). The demonstrated 5-tap unrolled FIR requires approximately 16 + 8N clocks per output sample: CSTORE + ACCCLR + N×(CLOAD/MAC) + ACCLOW + ASR. For N=5 this is about 56 clocks, corresponding to roughly 1.79 million output samples per second at 100 MHz before external I/O overhead.")

    st.markdown("## 12. IIR Low-Pass Filter Using the DSP Extension")
    st.write("A practical IIR should be implemented as one or more second-order sections (biquads) instead of a high-order direct-form polynomial. A biquad is: y[n] = b0x[n] + b1x[n−1] + b2x[n−2] − a1y[n−1] − a2y[n−2], assuming a0 = 1.")
    st.markdown("### 12.1 Why the Register File is useful for a biquad")
    st.write("Only four delayed data states are needed: x[n−1], x[n−2], y[n−1], y[n−2]. These can be kept in registers, while five coefficient registers hold b0, b1, b2, −a1 and −a2. This avoids needing a second circular pointer for output history.")
    st.dataframe([
        {"Register":"R0","Suggested content":"x[n−1]"},
        {"Register":"R1","Suggested content":"x[n−2]"},
        {"Register":"R2","Suggested content":"y[n−1]"},
        {"Register":"R3","Suggested content":"y[n−2]"},
        {"Register":"R4","Suggested content":"b0"},
        {"Register":"R5","Suggested content":"b1"},
        {"Register":"R6","Suggested content":"b2"},
        {"Register":"R7","Suggested content":"−a1"},
        {"Register":"R8","Suggested content":"−a2"},
        {"Register":"R9","Suggested content":"temporary copy of x[n]"},
        {"Register":"R10","Suggested content":"temporary copy of new y[n]"},
    ], use_container_width=True, hide_index=True)
    st.markdown("### 12.2 Biquad execution sequence")
    st.dataframe([
        {"Step":"1","Pseudo instruction(s)":"STORE R9","Purpose":"Save current input x[n] because A will be reused."},
        {"Step":"2","Pseudo instruction(s)":"ACCCLR","Purpose":"Clear DSP accumulator."},
        {"Step":"3","Pseudo instruction(s)":"MAC R4","Purpose":"ACC ← x[n] × b0 (A still holds x[n])."},
        {"Step":"4","Pseudo instruction(s)":"LOAD R0; MAC R5","Purpose":"ACC += x[n−1] × b1."},
        {"Step":"5","Pseudo instruction(s)":"LOAD R1; MAC R6","Purpose":"ACC += x[n−2] × b2."},
        {"Step":"6","Pseudo instruction(s)":"LOAD R2; MAC R7","Purpose":"ACC += y[n−1] × (−a1)."},
        {"Step":"7","Pseudo instruction(s)":"LOAD R3; MAC R8","Purpose":"ACC += y[n−2] × (−a2)."},
        {"Step":"8","Pseudo instruction(s)":"ACCLOW","Purpose":"Move low accumulator word to A/out1."},
        {"Step":"9","Pseudo instruction(s)":"BARREL ASR #F","Purpose":"Scale fixed-point product back to sample Q format."},
        {"Step":"10","Pseudo instruction(s)":"STORE R10","Purpose":"Save new y[n]."},
        {"Step":"11–14","Pseudo instruction(s)":"LOAD / STORE register updates","Purpose":"Shift x[n−1], x[n−2], y[n−1], y[n−2] history for next sample."},
    ], use_container_width=True, hide_index=True)
    st.caption("Pseudo-assembly note: the CPU123 document describes mnemonic names for encoded machine words, not a formal assembler syntax. LOAD Rn, STORE Rn and MAC Rn are human-readable names for the corresponding Register-mode encodings.")
    st.markdown("### 12.3 Example 2nd-order Butterworth low-pass coefficients")
    st.write("Illustrative design example only: Fs = 10 kHz and Fc = 1 kHz gives approximate floating-point coefficients b0 = 0.06745553, b1 = 0.1349105, b2 = 0.06745553, a1 = −1.142980, a2 = 0.4128016. The MAC sequence uses signed products and accumulator arithmetic.")
    st.write("Because one feedback coefficient magnitude exceeds 1, Q1.15 is not sufficient for all coefficients. A convenient demonstration format is sample data in Q1.15 and coefficients in Q2.14. All products then contain 29 fractional bits, and a final arithmetic shift by 14 returns the output to Q1.15.")
    st.dataframe([
        {"Coefficient":"b0","Float":"0.06745553","Q2.14 integer":"1105","16-bit hex (sign-extend to 32 bits)":"0x0451"},
        {"Coefficient":"b1","Float":"0.1349105","Q2.14 integer":"2210","16-bit hex (sign-extend to 32 bits)":"0x08A2"},
        {"Coefficient":"b2","Float":"0.06745553","Q2.14 integer":"1105","16-bit hex (sign-extend to 32 bits)":"0x0451"},
        {"Coefficient":"−a1","Float":"1.142980","Q2.14 integer":"18727","16-bit hex (sign-extend to 32 bits)":"0x4927"},
        {"Coefficient":"−a2","Float":"−0.4128016","Q2.14 integer":"−6763","16-bit hex (sign-extend to 32 bits)":"0xE595"},
    ], use_container_width=True, hide_index=True)
    st.markdown("### 12.4 IIR stability and numerical safety")
    st.markdown("""
    - Design coefficients offline and confirm all poles are inside the unit circle before quantization.
    - After coefficient quantization, re-check pole locations and frequency response because fixed-point rounding can change stability and gain.
    - Use biquad cascades for orders above two; each section has its own four history states.
    - Provide guardroom so the accumulated sum stays within the signed range that will be extracted by ACCLOW before scaling.
    - Add saturation logic for production-quality audio/control filtering. The current CPU does not implement saturating arithmetic.
    """)
    st.markdown("### 12.5 Approximate biquad throughput")
    st.write("The straightforward register-based sequence above uses about 22 short-path instructions, approximately 88 clocks per sample. At a 100 MHz CPU clock this is roughly 1.14 million samples/second before external sample I/O and any additional coefficient conversion. Optimized state organization or dedicated biquad instructions could reduce this substantially.")

    st.markdown("## 13. Fixed-Point Arithmetic and Scaling")
    st.dataframe([
        {"Quantity":"ADC / sample data","Recommended example format":"Q1.15 (signed)","Reason":"Simple 16-bit normalized sample in a 32-bit sign-extended register."},
        {"Quantity":"FIR coefficients","Recommended example format":"Q1.15 if |h[k]| < 1","Reason":"Product has 30 fractional bits; arithmetic shift 15 returns Q1.15."},
        {"Quantity":"IIR biquad coefficients","Recommended example format":"Q2.14 in the example","Reason":"Supports coefficients up to nearly 2; products with Q1.15 samples have 29 fractional bits."},
        {"Quantity":"DSP accumulator","Recommended example format":"64-bit signed","Reason":"Provides wide accumulation headroom; ACCLOW/ACCHI expose halves separately."},
    ], use_container_width=True, hide_index=True)
    st.markdown("### 13.1 Current accumulator extraction limitation")
    st.write("CPU123 provides ACCLOW and ACCHI as separate 32-bit reads, while the barrel shifter operates on 32-bit A. There is no single instruction path that performs a 64-bit right shift with rounding and extracts the desired 32 bits. Therefore fixed-point filters should be scaled so the final accumulated value fits in DSP_ACC[31:0] before ACCLOW, or the DSP ISA should be extended with a 64-bit scale/extract/saturate operation.")

    st.markdown("## 14. FPGA DSP-Slice Mapping and Performance")
    st.write("The RTL target is Xilinx Spartan-7 XC7S50CSGA324-1. The expression signed(A) × signed(B) plus a wide accumulator is a natural candidate for FPGA DSP resources, but CPU123 currently uses 32×32-bit operands and a 64-bit accumulator. A Spartan-7 DSP48E1 primitive contains a narrower dedicated multiplier and 48-bit arithmetic path, so Vivado may require multiple DSP slices and/or LUT logic for a full 32×32→64 MAC.")
    st.write("If the goal is one physical DSP slice per MAC, constrain signal widths to fit the primitive (for example an appropriate sample/coefficient width) and use a matching accumulator width. If numerical precision is more important than single-slice usage, keep the 32×32/64 architecture and let synthesis map the operation across resources.")
    st.markdown("### 14.1 Performance improvement path")
    st.markdown("""
    - Pipeline the MAC datapath if higher Fmax is required.
    - Replace the single-cycle combinational 32-bit DIV/MOD path with an iterative or pipelined divider; it is likely to be a critical timing path.
    - Add a coefficient address generator or second circular pointer for long FIR/IIR structures.
    - Add a 64-bit scale/round/saturate output stage to exploit full DSP accumulator precision.
    - Use BRAM-backed Program/Data Memory for realistic depths.
    """)

    st.markdown("## 15. Verification and Validation")
    st.write("CPU123 was verified with self-checking testbenches that automatically compare the DUT state/result against expected values. This is preferable to manual waveform inspection because every regression can produce an explicit PASS/FAIL and a final error count. Waveforms are then used only for explanation and debugging.")
    st.dataframe([
        {"Regression":"Digital","Observed result":"75 directed tests, 335 checks, errors=0, RESULT=PASS"},
        {"Regression":"Analog","Observed result":"18 tests, 160 checks, errors=0, RESULT=PASS"},
        {"Regression":"DSP","Observed result":"35 DSP execute events, 60 checks, errors=0, RESULT=PASS"},
    ], use_container_width=True, hide_index=True)
    st.write("The Digital regression covers arithmetic/logical operations in all four addressing modes, transfer operations, stack operations, shifts/rotates, subroutine control and conditional branches. The Analog regression covers all eight operations in Direct and Immediate modes and checks unsupported Analog modes. The DSP regression covers signed MAC, accumulator access, all barrel modes, bit reversal, CIRCBASE/CIRCLEN, CLOAD/CSTORE, loop setup/completion and wrap.")
    st.info("Interpretation: a passing RTL functional regression proves the described digital logic behavior for the tested vectors. It does not by itself prove FPGA timing closure, analog-circuit accuracy, ADC/DAC performance or behavior for every possible input.")

    st.markdown("## 16. Clocking and Timing")
    st.write("The RTL has no intrinsic fixed clock frequency; cp is simply a clock input. The supplied self-checking testbenches and baseline timing constraint use a 10 ns period (100 MHz). Real maximum operating frequency must be determined after synthesis, placement, routing and static timing analysis on the target FPGA.")
    st.code("""# Baseline CPU123 timing constraint
create_clock -name cp -period 10.000 -waveform {0.000 5.000} [get_ports cp]""", language="tcl")
    st.write("A negative post-route WNS means the requested period is not met. Increasing only the constraint does not make the circuit physically faster. CPU123 includes unpipelined arithmetic/MAC and a combinational divider, so high clock-rate targets require microarchitectural changes.")

    st.markdown("## 17. Current RTL Limitations and Recommended Enhancements")
    st.dataframe([
        {"Area":"Memory depth","Current behavior / limitation":"Program/Data Memory are only 32 words physically despite 24-bit architectural addresses.","Recommended enhancement":"Map to BRAM/external memory and use full address decode."},
        {"Area":"Register count","Current behavior / limitation":"Current Register File size is 32 × 32.","Recommended enhancement":"Extend documented 32 registers as final ISA or add a second register bank if required."},
        {"Area":"External sample input","Current behavior / limitation":"No dedicated 32-bit ADC/sample-data input port.","Recommended enhancement":"Add memory-mapped ADC register, streaming input port or sample FIFO."},
        {"Area":"Analog numerical processing","Current behavior / limitation":"Analog RTL only emits control strobes.","Recommended enhancement":"Implement/connect external analog datapath and define its timing/handshake interface."},
        {"Area":"DSP output exposure","Current behavior / limitation":"DSP internal state is not top-level.","Recommended enhancement":"Expose debug/status ports only if required; otherwise keep encapsulated."},
        {"Area":"Immediate signed values","Current behavior / limitation":"24-bit immediate is zero-extended.","Recommended enhancement":"Add sign-extended DSP immediate format or use memory/register coefficients."},
        {"Area":"64-bit scaling","Current behavior / limitation":"ACCLOW/ACCHI are separate; barrel shifter is 32-bit.","Recommended enhancement":"Add 64-bit shift/extract/round/saturate instruction."},
        {"Area":"Saturation","Current behavior / limitation":"No saturating arithmetic.","Recommended enhancement":"Add clip/saturate modes for robust fixed-point filtering."},
        {"Area":"JEP parity","Current behavior / limitation":"Current branch uses reduction-XOR odd parity.","Recommended enhancement":"Rename/document as odd-parity branch or change condition if even parity is intended."},
        {"Area":"FIR coefficient traversal","Current behavior / limitation":"Only one circular pointer.","Recommended enhancement":"Add second AGU/coefficient pointer or indexed coefficient addressing."},
        {"Area":"Clock frequency","Current behavior / limitation":"Fmax not known from RTL alone.","Recommended enhancement":"Use post-route timing; pipeline MAC/divider as needed."},
    ], use_container_width=True, hide_index=True)

    st.markdown("## Appendix A. Complete Opcode Quick Reference")
    st.write("The values below are instruction prefix bytes [31:24]. Append the 24-bit operand field to form the complete 32-bit instruction. For groups 000 through 110, the Direct prefix is the base opcode, Register mode generally adds 0x20, Immediate adds 0x40, and Indirect adds 0x60, but only combinations listed as supported are executed by the current RTL.")
    st.markdown("### A.1 Digital base opcode rule")
    st.dataframe([
        {"Prefix range":"0x00–0x03","Group":"000 Arithmetic","Instructions":"ADD, SUB, MUL, DIV"},
        {"Prefix range":"0x04–0x07","Group":"001 Logical","Instructions":"AND, OR, NOT, XOR"},
        {"Prefix range":"0x08–0x0B","Group":"010 Transfer","Instructions":"LOADMV, STORE, IN, OUT"},
        {"Prefix range":"0x0C–0x0F","Group":"011 Manipulation","Instructions":"PUSH, POP, INR, DCR"},
        {"Prefix range":"0x10–0x13","Group":"100 Bitwise","Instructions":"SHL, SHR, RAL, RAR"},
        {"Prefix range":"0x14–0x17","Group":"101 Subroutine/control","Instructions":"CALL, RET, RST, JMP"},
        {"Prefix range":"0x18–0x1B","Group":"110 Conditional branch","Instructions":"JN, JC, JZ, JEP"},
        {"Prefix range":"0x1C–0x1F","Group":"111 DSP","Instructions":"MAC, Barrel, AGU, Loop/control"},
    ], use_container_width=True, hide_index=True)
    st.markdown("### A.2 Analog prefixes")
    st.dataframe([{"Operation":a,"Direct":b,"Immediate":c} for a,b,c,_ in analog], use_container_width=True, hide_index=True)
    st.markdown("### A.3 DSP prefixes")
    st.dataframe([
        {"Prefix":"0x1C","Meaning":"MAC Direct","Operand detail":"[23:0] direct D_MEM address"},
        {"Prefix":"0x3C","Meaning":"MAC Register","Operand detail":"[23:19] register select"},
        {"Prefix":"0x5C","Meaning":"MAC Immediate","Operand detail":"[23:0] zero-extended immediate"},
        {"Prefix":"0x7C","Meaning":"MAC Indirect","Operand detail":"[23:0] pointer address"},
        {"Prefix":"0x1D / 0x3D / 0x5D / 0x7D","Meaning":"Barrel LSL / LSR / ASR / ROR","Operand detail":"[4:0] shift amount"},
        {"Prefix":"0x1E","Meaning":"BITREV","Operand detail":"[4:0] width"},
        {"Prefix":"0x3E","Meaning":"CIRCBASE","Operand detail":"[23:0] base"},
        {"Prefix":"0x5E","Meaning":"CIRCLEN","Operand detail":"[23:0] length"},
        {"Prefix":"0x7E","Meaning":"CLOAD / CSTORE","Operand detail":"bit0 selects CLOAD=0, CSTORE=1"},
        {"Prefix":"0x1F / 0x3F / 0x5F","Meaning":"LOOPSTART / LOOPEND / LOOPCOUNT","Operand detail":"[23:0] start/end; [15:0] count"},
        {"Prefix":"0x7F","Meaning":"DSPCTRL","Operand detail":"[1:0]: ACCCLR, ACCLOW, ACCHI, LOOPCTRL"},
    ], use_container_width=True, hide_index=True)

    st.markdown("## Appendix B. Example FIR/IIR Pseudo-Programs")
    st.markdown("### B.1 Five-tap FIR")
    st.code("""// one-time initialization
CIRCBASE  #0
CIRCLEN   #5

// each new input sample is already in A
CSTORE
ACCCLR
CLOAD
MAC #1
CLOAD
MAC #4
CLOAD
MAC #6
CLOAD
MAC #4
CLOAD
MAC #1
ACCLOW
BARREL_ASR #4
// A/out1 = filtered sample""", language="text")
    st.markdown("### B.2 IIR biquad")
    st.code("""// R0=x[n-1], R1=x[n-2], R2=y[n-1], R3=y[n-2]
// R4=b0, R5=b1, R6=b2, R7=-a1, R8=-a2
// R9=temporary x[n], R10=temporary y[n]
STORE R9
ACCCLR
MAC R4
LOAD R0; MAC R5
LOAD R1; MAC R6
LOAD R2; MAC R7
LOAD R3; MAC R8
ACCLOW
BARREL_ASR #F
STORE R10
LOAD R9; STORE R1
LOAD R9; STORE R0
LOAD R10; STORE R3
LOAD R10; STORE R2
// A/out1 retains the filtered output produced by the barrel operation""", language="text")
    st.markdown("### B.3 Register-mode machine-word construction")
    st.write("For current 32-register addressing, register number Rn is encoded in instruction bits [23:19]. The following prefix examples are useful when constructing machine words manually:")
    st.code("""LOAD Rn  = 0x28000000 | (n << 19)
STORE Rn = 0x29000000 | (n << 19)
MAC Rn   = 0x3C000000 | (n << 19)

Example R4:
LOAD R4  = 0x28200000
STORE R4 = 0x29200000
MAC R4   = 0x3C200000""", language="text")

    st.markdown("## Conclusion")
    st.write("CPU123 combines a conventional multi-cycle Digital CPU core with explicit Analog-control instructions and an internal DSP extension. The present DSP hardware already supports the essential operations needed for FIR and low-order IIR filters: signed multiply-accumulate, sample history through circular Data Memory, state storage through the Register File, fixed-point scaling through the barrel shifter, and loop control. For production-quality signal processing, the most valuable next enhancements are an external sample interface, full memory implementation, signed-immediate support, a second address generator, 64-bit scale/round/saturate support and timing-driven pipelining.")

else:
    st.markdown('<div class="hero"><h1>⚡ CPU123 Python Compiler</h1><p>Write Python · inspect IR · compile · execute · download machine code and source</p></div>',unsafe_allow_html=True)
    left,right = st.columns([1.65,1])
    with left:
        st.subheader("📝 Python source editor")
        st.text_area("Python source",key="cpu123_source",height=300,label_visibility="collapsed")
    with right:
        st.subheader("📊 Source overview")
        try:
            tree=ast.parse(st.session_state.cpu123_source); nodes=sum(1 for _ in ast.walk(tree))
            st.success("Python syntax is valid")
        except SyntaxError as exc:
            nodes=0; st.error(f"Syntax error line {exc.lineno}: {exc.msg}")
        x,y=st.columns(2); x.metric("Lines",len(st.session_state.cpu123_source.splitlines())); y.metric("AST nodes",nodes)
        st.markdown("**Pipeline**")
        st.write("Python → CPU123 / Java / C++ code → VM output")
        st.caption("Java and C++ are translated directly from Python syntax.")
    st.subheader("⚡ Compiler controls")
    buttons=st.columns(5)
    if buttons[0].button("Compile CPU123",type="primary",use_container_width=True): action("compile")
    if buttons[1].button("Run CPU123",use_container_width=True): action("run")
    if buttons[2].button("Convert to Java",use_container_width=True): action("java")
    if buttons[3].button("Convert to C++",use_container_width=True): action("cpp")
    if buttons[4].button("Clear results",use_container_width=True): reset(); st.rerun()
    if st.session_state.cpu123_error:
        st.error(st.session_state.cpu123_error)
        with st.expander("Technical traceback"): st.code(st.session_state.cpu123_traceback)
    elif st.session_state.cpu123_status=="Executed": st.success("Program executed.")
    elif st.session_state.cpu123_status=="Compiled": st.success("CPU123 machine code generated.")
    st.divider()
    tabs=st.tabs(["🖥️ Execution Console","🔷 Intermediate Code","📜 CPU123 Assembly","🔢 Machine Code / HEX","☕ Python → Java","⚙️ Python → C++"])
    with tabs[0]:
        st.subheader("Program execution output")
        if st.session_state.cpu123_output:
            st.success("Execution result")
            st.code(st.session_state.cpu123_output)
            st.download_button("⬇ Download execution_output.txt",st.session_state.cpu123_output,file_name="cpu123_execution_output.txt",mime="text/plain")
            result=st.session_state.cpu123_execution
            c1,c2=st.columns(2)
            if getattr(result,"cycles",None) is not None: c1.metric("Cycles",result.cycles)
            if getattr(result,"instructions_executed",None) is not None: c2.metric("Instructions executed",result.instructions_executed)
        else: st.info("Click Run CPU123. Program output and VM results will appear here.")
    with tabs[1]:
        st.subheader("Intermediate Representation")
        value=st.session_state.cpu123_ir_text
        if value:
            st.code(value)
            st.download_button("⬇ Download intermediate_code.txt",value,file_name="cpu123_intermediate_code.txt",mime="text/plain")
        else: st.info("Compile or run the program to generate IR.")
    with tabs[2]:
        st.subheader("CPU123 Assembly")
        value=st.session_state.cpu123_assembly
        if value:
            st.code(value,language="asm")
            st.download_button("⬇ Download assembly_code.txt",value,file_name="cpu123_assembly_code.txt",mime="text/plain")
        else: st.info("Compile to generate assembly.")
    with tabs[3]:
        st.subheader("Machine code — HEX and binary")
        value = st.session_state.cpu123_hex
        build = st.session_state.cpu123_build
        image = getattr(build, "machine_code", None) if build is not None else None
        binary = getattr(build, "binary", None) if build is not None else None
        if binary is None and image is not None:
            binary = getattr(image, "data", None)

        if value:
            st.markdown("**Hexadecimal representation**")
            st.code(value, language="text")
            st.download_button(
                "⬇ Download machine_code_hex.txt",
                value,
                file_name="cpu123_machine_code_hex.txt",
                mime="text/plain",
            )
        else:
            st.info("Compile to generate hexadecimal machine code.")

        # Never render raw binary bytes as text: control bytes appear as
        # unreadable characters. Show a readable bit view instead.
        binary_bytes = None
        if isinstance(binary, (bytes, bytearray)):
            binary_bytes = bytes(binary)
        elif isinstance(binary, str):
            # If the backend exposes a textual hex dump, parse it.
            compact = binary.replace("0x", "").replace(",", " ").replace("\\n", " ")
            tokens = compact.split()
            try:
                if tokens and all(len(t) <= 2 and all(c in "0123456789abcdefABCDEF" for c in t) for t in tokens):
                    binary_bytes = bytes(int(t, 16) for t in tokens)
            except ValueError:
                binary_bytes = None

        if binary_bytes is not None:
            st.markdown("**Binary representation (8 bits per byte)**")
            byte_bits = [f"{byte:08b}" for byte in binary_bytes]
            st.code(" ".join(byte_bits) if byte_bits else "(empty binary)", language="text")

            # Download a human-readable binary representation as a text file.
            st.download_button(
                label="⬇ Download binary_code.txt",
                data=" ".join(byte_bits),
                file_name="binary_code.txt",
                mime="text/plain",
                key="download_binary_code_txt",
            )

            st.markdown("**24-bit instruction groups**")
            if len(binary_bytes) % 3 == 0 and binary_bytes:
                words = [
                    binary_bytes[i:i + 3]
                    for i in range(0, len(binary_bytes), 3)
                ]
                word_lines = [
                    f"{index:04d}: " + " ".join(f"{byte:08b}" for byte in word)
                    + "    HEX: " + "".join(f"{byte:02X}" for byte in word)
                    for index, word in enumerate(words)
                ]
                st.code("\\n".join(word_lines), language="text")
            elif binary_bytes:
                st.warning(
                    f"The binary image contains {len(binary_bytes)} bytes, "
                    "which is not divisible by 3. Showing byte-aligned bits above; "
                    "the data may include a header or use a different instruction layout."
                )

            st.download_button(
                "⬇ Download original CPU123 binary",
                data=binary_bytes,
                file_name="cpu123_program.cpu123",
                mime="application/octet-stream",
            )
        elif binary is not None:
            st.warning(
                "The backend returned binary data in an unsupported format. "
                "The raw value is not displayed as text to avoid unreadable characters."
            )

        stats = getattr(build, "stats", None) if build is not None else None
        if stats:
            with st.expander("Compilation statistics"):
                st.json(stats)
    with tabs[4]:
        st.subheader("Python → Java conversion")
        st.caption("Java source is translated directly from the Python syntax tree into standard Java. No project Java backend is used.")
        java_source = st.session_state.get("cpu123_java", "")
        if java_source:
            st.code(java_source, language="java")
            st.download_button(
                "⬇ Download converted Java code",
                java_source,
                file_name="CPU123Program.java",
                mime="text/x-java-source",
            )
        else:
            st.info("Write Python code, then click **Convert to Java**.")

    with tabs[5]:
        st.subheader("Python → C++ conversion")
        st.caption("C++17 source is translated directly from the Python syntax tree into standard Java. No project Java backend is used.")
        cpp_source = st.session_state.get("cpu123_cpp", "")
        if cpp_source:
            st.code(cpp_source, language="cpp")
            st.download_button(
                "⬇ Download converted C++ code",
                cpp_source,
                file_name="CPU123Program.cpp",
                mime="text/x-c++src",
            )
        else:
            st.info("Write Python code, then click **Convert to C++**.")
