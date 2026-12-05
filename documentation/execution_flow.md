# CPU123 Execution Flow

## 1. Introduction

The CPU123 execution flow describes how the processor fetches, decodes and executes instructions.

The reference hardware uses a simple single-cycle execution model for its implemented instruction subset.

## 2. Execution Stages

The main execution stages are:

1. Instruction Fetch
2. Instruction Decode
3. Register Read
4. Instruction Execution
5. Memory Access
6. Register Write Back
7. Program Counter Update

## 3. Instruction Fetch

The Program Counter provides the address of the next instruction.

Instruction memory returns the corresponding 24-bit instruction.

## 4. Instruction Decode

The control unit extracts:

- Opcode
- Operand

The opcode determines which operation must be performed.

## 5. Register Read

The register file provides the required source operands.

CPU123 contains 16 registers:

R0–R15

Each register is 32 bits wide.

## 6. Instruction Execution

The ALU or DSP unit performs the requested operation.

Examples:

ADD:
R3 = R1 + R2

SUB:
R3 = R1 - R2

AND:
R3 = R1 & R2

MAC:
ACC = ACC + (R1 × R2)

## 7. Memory Access

LOAD instructions read data from memory.

STORE instructions write register data into memory.

## 8. Register Write Back

The calculated result is stored in the destination register when register write enable is active.

## 9. Program Counter Update

Normally:

PC = PC + 1

For branch and jump instructions, the PC is updated using the branch target.

## 10. HALT Operation

The HALT instruction stops further instruction execution.

## 11. Complete Execution Flow

Instruction Memory
|
v
Instruction Fetch
|
v
Instruction Decode
|
v
Register Read
|
v
ALU / DSP Execution
|
v
Memory Access
|
v
Register Write Back
|
v
Program Counter Update
|
v
Next Instruction

## 12. Conclusion

The CPU123 execution architecture provides a structured method for processing instructions and controlling the processor datapath.
