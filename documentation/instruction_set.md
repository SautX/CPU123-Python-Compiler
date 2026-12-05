# CPU123 Instruction Set Architecture

## 1. Introduction

The CPU123 Instruction Set Architecture (ISA) defines the operations supported by the CPU123 processor.

Each instruction has a width of 24 bits.

Instruction format:

8-bit Opcode + 16-bit Operand

## 2. Instruction Categories

The instruction set is divided into:

1. Data Transfer Instructions
2. Arithmetic Instructions
3. Logical Instructions
4. Shift Instructions
5. Comparison Instructions
6. Branch Instructions
7. Memory Instructions
8. DSP Instructions
9. Control Instructions

## 3. Control Instructions

| Opcode | Instruction | Description    |
| ------ | ----------- | -------------- |
| 0x00   | NOP         | No operation   |
| 0x01   | HALT        | Stop execution |

## 4. Data Transfer Instructions

| Opcode | Instruction | Description          |
| ------ | ----------- | -------------------- |
| 0x02   | LOADI       | Load immediate value |
| 0x03   | MOV         | Move register data   |

## 5. Arithmetic Instructions

| Opcode | Instruction | Description |
| ------ | ----------- | ----------- |
| 0x10   | ADD         | Addition    |
| 0x11   | SUB         | Subtraction |

## 6. Logical Instructions

| Opcode | Instruction | Description |
| ------ | ----------- | ----------- |
| 0x12   | AND         | Bitwise AND |
| 0x13   | OR          | Bitwise OR  |
| 0x14   | XOR         | Bitwise XOR |

## 7. Shift Instructions

| Opcode | Instruction | Description         |
| ------ | ----------- | ------------------- |
| 0x15   | SHL         | Logical left shift  |
| 0x16   | SHR         | Logical right shift |

## 8. Memory Instructions

| Opcode | Instruction | Description            |
| ------ | ----------- | ---------------------- |
| 0x20   | LOAD        | Load data from memory  |
| 0x21   | STORE       | Store data into memory |

## 9. Branch Instructions

| Opcode | Instruction | Description                    |
| ------ | ----------- | ------------------------------ |
| 0x30   | JMP         | Unconditional jump             |
| 0x31   | BEQZ        | Branch if register equals zero |

## 10. DSP Instructions

| Opcode | Instruction | Description         |
| ------ | ----------- | ------------------- |
| 0x60   | MAC         | Multiply-Accumulate |

## 11. Register Architecture

CPU123 contains 16 general-purpose registers.

Register width: 32 bits.

Register names:

R0–R15

## 12. Instruction Execution

Every instruction is processed through:

1. Instruction Fetch
2. Instruction Decode
3. Operand Read
4. Execution
5. Write Back
6. Program Counter Update

## 13. Conclusion

The CPU123 ISA provides a basic instruction set for arithmetic, logical, memory, control-flow and DSP operations.

Note: This document describes the reference RTL subset. The complete software backend opcode table may contain additional instructions. The RTL and compiler must use matching opcode definitions before hardware execution.
