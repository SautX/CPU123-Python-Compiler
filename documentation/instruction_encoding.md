# CPU123 Instruction Encoding

## 1. Introduction

CPU123 uses a fixed-width 24-bit instruction format.

Every instruction consists of:

- 8-bit Opcode
- 16-bit Operand

Total:

24 bits

## 2. Instruction Format

+----------------+----------------------+
| Opcode (8 bit) | Operand (16 bit) |
+----------------+----------------------+

Bit positions:

23 16 15 0
+----------------+--------------------+
| OPCODE | OPERAND |
+----------------+--------------------+

## 3. Opcode Field

The opcode field identifies the operation to be executed.

Examples:

0x00 = NOP
0x01 = HALT
0x02 = LOADI
0x10 = ADD
0x11 = SUB
0x12 = AND
0x13 = OR
0x14 = XOR
0x20 = LOAD
0x21 = STORE
0x30 = JMP
0x31 = BEQZ
0x60 = MAC

## 4. Three-Register Encoding

For register-register ALU operations:

operand[3:0] = Destination Register
operand[7:4] = Source Register 1
operand[11:8] = Source Register 2
operand[15:12] = Reserved

Example:

ADD R3, R1, R2

Destination = R3
Source 1 = R1
Source 2 = R2

## 5. Immediate Encoding

LOADI uses:

operand[3:0] = Destination Register
operand[15:4] = Signed 12-bit Immediate

Example:

LOADI R1, 5

Immediate = 5
Destination = R1

## 6. Branch Encoding

JMP uses a signed 16-bit displacement.

BEQZ uses:

operand[3:0] = Register
operand[15:4] = Signed 12-bit displacement

Branch displacements are measured in instruction words in the reference RTL.

## 7. Byte Order

When exporting raw 24-bit instruction bytes, the reference format uses big-endian byte order.

Example:

Instruction:

0x020051

Bytes:

02 00 51

## 8. Binary Representation

Example:

0x020051

Binary:

00000010 00000000 01010001

## 9. CPU123 Binary File

The .cpu123 file is a serialized executable format.

It may contain:

- File header
- Instruction count
- Constant information
- Symbol information
- Instruction data

Therefore, the complete .cpu123 file should not be treated as a flat instruction stream without parsing its container structure.

## 10. Conclusion

The CPU123 instruction encoding provides a compact fixed-width representation for processor instructions.
