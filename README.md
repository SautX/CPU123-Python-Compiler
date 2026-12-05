# CPU123 Python Compiler

A custom Python-to-CPU123 compiler designed to translate Python source code into CPU123 Assembly Language and 32-bit hexadecimal machine code.

The project follows the CPU123 processor architecture, instruction set, addressing modes, execution model, Analog Control Extension and DSP Extension.

## Project Overview

CPU123 Python Compiler is a custom compiler project consisting of:

- Python source code analysis
- Lexical and syntax analysis
- Abstract Syntax Tree generation
- Semantic analysis and type checking
- Intermediate Representation (IR)
- Code optimization
- CPU123 instruction selection
- Register allocation
- Assembly code generation
- 32-bit machine code encoding
- Hexadecimal output generation
- CPU123 virtual machine simulation
- FIR and IIR DSP operations
- Analog instruction control
- Optional Java source code generation

## Processor Specifications

| Parameter         | Specification                         |
| ----------------- | ------------------------------------- |
| Processor         | CPU123                                |
| CPU Architecture  | 32-bit                                |
| Instruction Width | 32-bit                                |
| Address Width     | 24-bit                                |
| ALU               | 32-bit                                |
| Register File     | 32 x 32-bit                           |
| DSP Accumulator   | 64-bit                                |
| Execution Model   | Multi-cycle FSM                       |
| Addressing Modes  | Direct, Register, Immediate, Indirect |
| DSP Operations    | MAC, FIR, IIR                         |

## Compiler Architecture

Python Source Code
|
v
Lexical Analysis
|
v
Syntax Analysis
|
v
AST Generation
|
v
Semantic Analysis
|
v
Intermediate Representation
|
v
Code Optimization
|
v
CPU123 Instruction Selection
|
v
Register Allocation
|
v
Assembly Generation
|
v
32-bit Instruction Encoding
|
v
Hexadecimal Machine Code

## Technology Stack

- Python 3.11+
- Python AST
- NumPy
- Matplotlib
- Pytest
- Java
- Verilog
- Xilinx Vivado
- Git and GitHub

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/CPU123-Python-Compiler.git
cd CPU123-Python-Compiler
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Check the compiler version:

```bash
python main.py --version
```

Display help:

```bash
python main.py --help
```

Validate Python source syntax:

```bash
python main.py --check examples/hello.py
```

Compile a Python program (after backend implementation):

```bash
python main.py --compile examples/hello.py
```

## Example Python Input

```python
a = 10
b = 20
c = a + b
print(c)
```

## Expected Compiler Output

```asm
LOAD R1, #10
LOAD R2, #20
ADD R1, R2
OUT R1
HALT
```

The final hexadecimal instructions will be generated according to the CPU123 instruction encoding.

## Project Development Stages

1. Project configuration
2. Compiler frontend
3. Intermediate representation
4. Code optimization
5. CPU123 backend
6. Machine code generation
7. CPU123 virtual machine
8. DSP and Analog extensions
9. Java backend
10. GUI development
11. Verification and FPGA integration

## Project Status

Initial project foundation.

Compiler frontend, backend, instruction encoding and execution modules are developed incrementally.

## License

MIT License
