# CPU123 DSP Architecture

## 1. Introduction

The CPU123 DSP subsystem is designed to support digital signal-processing operations.

DSP functionality is useful for:

- Digital filters
- Signal processing
- Audio processing
- Mathematical computation
- Multiply-Accumulate operations

## 2. DSP Architecture

The reference DSP unit contains:

1. Multiplier
2. Accumulator
3. Control signals
4. Input data registers

## 3. Multiply Unit

The multiplier accepts two signed 32-bit input values.

It produces a signed 64-bit product.

Mathematical operation:

Product = A × B

## 4. Accumulator

The accumulator stores a 64-bit result.

It supports:

- Accumulation
- Synchronous clearing
- MAC operations

## 5. Multiply-Accumulate Operation

The MAC operation performs:

ACC = ACC + (A × B)

Example:

A = 6
B = 7
ACC = 0

After MAC:

ACC = 42

## 6. DSP Instruction

Reference opcode:

0x60 = MAC

The control unit activates the DSP unit when this opcode is decoded.

## 7. FIR Filter Extension

A Finite Impulse Response (FIR) filter can be implemented using:

- Input sample buffer
- Coefficient memory
- Multiplier
- Accumulator

Mathematical representation:

y[n] = Σ h[k] × x[n-k]

## 8. IIR Filter Extension

An Infinite Impulse Response (IIR) filter uses feedback.

General representation:

y[n] = Σ b[k]x[n-k] - Σ a[k]y[n-k]

## 9. Future DSP Extensions

Possible future improvements:

- FIR hardware accelerator
- IIR hardware accelerator
- Circular buffer
- Fixed-point arithmetic
- Saturation arithmetic
- Rounding support
- Parallel MAC units
- Coefficient memory

## 10. Conclusion

The CPU123 DSP subsystem provides a starting point for integrating digital signal-processing capabilities into the custom processor architecture.w
