# CPU123 Compiler Design

## 1. Introduction

The CPU123 Python Compiler is a custom compiler designed to translate supported Python-like source programs into CPU123 machine instructions.

The compiler contains multiple stages that transform source code into executable machine code.

## 2. Compiler Architecture

The compilation pipeline consists of:

1. Lexical Analysis
2. Syntax Analysis
3. Semantic Analysis
4. Intermediate Representation Generation
5. Code Optimization
6. Instruction Selection
7. Register Allocation
8. Instruction Scheduling
9. Bytecode Generation
10. Machine Code Generation
11. Assembly Generation
12. Java Code Generation

## 3. Lexical Analysis

The lexer converts source code into tokens.

Examples:

- Keywords
- Identifiers
- Operators
- Constants
- Numbers
- Strings
- Symbols

## 4. Syntax Analysis

The parser analyzes tokens and generates an Abstract Syntax Tree (AST).

It checks the grammatical structure of the source program.

## 5. Semantic Analysis

Semantic analysis checks:

- Variable declarations
- Type compatibility
- Identifier usage
- Expression validity
- Supported language operations

## 6. Intermediate Representation

The Intermediate Representation (IR) provides a platform-independent representation of the program.

It separates the frontend from the CPU123 backend.

## 7. Code Optimization

The optimizer improves the intermediate representation.

Optimization techniques include:

- Constant Folding
- Dead Code Elimination
- Strength Reduction
- Basic Block Optimization

## 8. Instruction Selection

Instruction selection converts intermediate operations into CPU123 instructions.

Examples:

- Addition → ADD
- Subtraction → SUB
- Multiplication → MUL
- Logical AND → AND

The actual opcode mapping must follow the CPU123 instruction-set definition.

## 9. Register Allocation

Register allocation assigns virtual registers to physical CPU123 registers.

Physical register range:

R0–R15

Spilling may be used when physical registers are insufficient.

## 10. Bytecode Generation

The bytecode generator creates CPU123 instructions.

Instruction format:

8-bit Opcode + 16-bit Operand

Total instruction width:

24 bits

## 11. Machine Code Generation

The machine-code generator converts encoded instructions into binary machine code.

Output formats include:

- .cpu123
- .hex

The .cpu123 file contains the serialized executable format produced by the compiler.

## 12. Assembly Generation

The assembly generator produces readable CPU123 assembly instructions.

Example:

LOAD_CONST R0, CONST_0
PRINT_INT R0
HALT

## 13. Java Backend

The Java backend translates supported intermediate instructions into Java source code.

Generated Java programs can be compiled and executed using a Java development environment.

## 14. Compiler Output

The compiler generates:

- Assembly files
- CPU123 binary files
- Hexadecimal machine code
- Java source files
- Execution logs

## 15. Conclusion

The CPU123 compiler provides a modular compiler architecture that connects high-level programming concepts with a custom processor instruction set.
