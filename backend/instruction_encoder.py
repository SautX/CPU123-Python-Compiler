"""CPU123 24-bit instruction encoder."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .bytecode_generator import (
    BytecodeGenerator,
    BytecodeInstruction,
    BytecodeProgram,
    CPU123Opcode,
)

from .instruction_selector import SelectedInstruction
from .label_resolver import (
    LabelResolver,
    LabelResolutionError,
)


class InstructionEncodingError(RuntimeError):
    """Raised when an instruction cannot be encoded."""


@dataclass
class EncodedInstruction:
    opcode: int
    operand: int
    word: int
    encoded_bytes: bytes
    mnemonic: str = ""

    @property
    def hex(self) -> str:
        return f"{self.word:06X}"


class InstructionEncoder:
    """Encode CPU123 instructions into 24-bit machine words."""

    INSTRUCTION_BITS = 24
    OPCODE_BITS = 8
    OPERAND_BITS = 16

    INSTRUCTION_BYTES = 3

    MAX_OPCODE = 0xFF
    MAX_OPERAND = 0xFFFF
    MAX_WORD = 0xFFFFFF

    def __init__(self) -> None:
        self.label_resolver = LabelResolver()
        self.bytecode_generator = BytecodeGenerator()

    @staticmethod
    def _opcode_value(opcode: int | str | CPU123Opcode) -> int:
        if isinstance(opcode, CPU123Opcode):
            value = int(opcode)

        elif isinstance(opcode, str):
            try:
                value = int(CPU123Opcode[opcode.upper()])
            except KeyError as exc:
                raise InstructionEncodingError(
                    f"Unknown CPU123 opcode: {opcode}"
                ) from exc

        else:
            value = int(opcode)

        if not 0 <= value <= 0xFF:
            raise InstructionEncodingError(
                f"Opcode must fit in 8 bits: {value}"
            )

        return value

    @staticmethod
    def _operand_value(operand: int) -> int:
        value = int(operand)

        if not 0 <= value <= 0xFFFF:
            raise InstructionEncodingError(
                f"Operand must fit in 16 bits: {value}"
            )

        return value

    def encode_word(
        self,
        opcode: int | str | CPU123Opcode,
        operand: int = 0,
    ) -> int:
        """Combine an 8-bit opcode and 16-bit operand."""
        opcode_value = self._opcode_value(opcode)
        operand_value = self._operand_value(operand)

        word = (
            (opcode_value << 16)
            | operand_value
        )

        if not 0 <= word <= self.MAX_WORD:
            raise InstructionEncodingError(
                "Encoded instruction exceeds 24 bits"
            )

        return word

    def encode_instruction(
        self,
        opcode: int | str | CPU123Opcode,
        operand: int = 0,
        mnemonic: str = "",
    ) -> EncodedInstruction:
        """Encode one raw CPU123 instruction."""
        word = self.encode_word(opcode, operand)

        encoded_bytes = word.to_bytes(
            self.INSTRUCTION_BYTES,
            byteorder="big",
            signed=False,
        )

        return EncodedInstruction(
            opcode=self._opcode_value(opcode),
            operand=self._operand_value(operand),
            word=word,
            encoded_bytes=encoded_bytes,
            mnemonic=mnemonic,
        )

    def encode_bytes(
        self,
        opcode: int | str | CPU123Opcode,
        operand: int = 0,
    ) -> bytes:
        """Return exactly three bytes for one instruction."""
        return self.encode_instruction(
            opcode,
            operand
        ).encoded_bytes

    def decode_word(
        self,
        word: int,
    ) -> tuple[int, int]:
        """Decode a 24-bit word into opcode and operand."""
        value = int(word)

        if not 0 <= value <= self.MAX_WORD:
            raise InstructionEncodingError(
                f"Invalid 24-bit word: {value}"
            )

        opcode = (value >> 16) & 0xFF
        operand = value & 0xFFFF

        return opcode, operand

    def decode_bytes(
        self,
        data: bytes,
    ) -> list[tuple[int, int]]:
        """Decode a raw instruction stream."""
        if len(data) % self.INSTRUCTION_BYTES != 0:
            raise InstructionEncodingError(
                "Instruction data length must be divisible by 3"
            )

        decoded = []

        for offset in range(
            0,
            len(data),
            self.INSTRUCTION_BYTES,
        ):
            word = int.from_bytes(
                data[
                    offset:
                    offset + self.INSTRUCTION_BYTES
                ],
                byteorder="big",
                signed=False,
            )

            decoded.append(
                self.decode_word(word)
            )

        return decoded

    def encode_program(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> BytecodeProgram:
        """Encode a complete selected-instruction program.

        Label validation is performed before bytecode generation.
        Constant pools, symbol pools and branch addresses are handled
        by the shared BytecodeGenerator.
        """
        source = list(instructions)

        try:
            self.label_resolver.resolve(source)

        except LabelResolutionError as exc:
            raise InstructionEncodingError(
                f"Label resolution failed: {exc}"
            ) from exc

        try:
            return self.bytecode_generator.generate(source)

        except Exception as exc:
            raise InstructionEncodingError(
                f"Program encoding failed: {exc}"
            ) from exc

    def encode_program_bytes(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> bytes:
        """Return the raw 3-byte-per-instruction stream."""
        program = self.encode_program(instructions)

        return program.instruction_bytes()

    def encode_executable(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> bytes:
        """Return the complete serialized CPU123 executable image."""
        program = self.encode_program(instructions)

        return program.to_bytes()

    def compile(
        self,
        instructions: Iterable[SelectedInstruction],
    ) -> BytecodeProgram:
        return self.encode_program(instructions)


# Convenient standalone function.
def encode_cpu123_instruction(
    opcode: int | str | CPU123Opcode,
    operand: int = 0,
) -> bytes:
    return InstructionEncoder().encode_bytes(
        opcode,
        operand
    )