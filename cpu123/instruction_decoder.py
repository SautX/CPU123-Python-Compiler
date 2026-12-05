"""CPU123 instruction and executable-image decoder."""

from __future__ import annotations

from dataclasses import dataclass, field
import struct
from typing import Any

from .instruction_set import (
    INSTRUCTION_SIZE,
    Opcode,
    Instruction,
    unpack_instruction,
)

from .opcode_table import (
    get_opcode_spec,
    opcode_exists,
)


class InstructionDecoderError(RuntimeError):
    pass


@dataclass(frozen=True)
class DecodedInstruction:
    opcode: int
    operand: int
    address: int = 0

    @property
    def word(self) -> int:
        return (
            (self.opcode << 16)
            | self.operand
        )

    @property
    def hex(self) -> str:
        return f"{self.word:06X}"

    @property
    def mnemonic(self) -> str:
        try:
            return Opcode(self.opcode).name
        except ValueError:
            return f"UNKNOWN_{self.opcode:02X}"


@dataclass
class ExecutableImage:
    version: int
    instructions: list[DecodedInstruction]
    constants: list[tuple[str, Any]] = field(default_factory=list)
    symbols: list[str] = field(default_factory=list)

    @property
    def instruction_count(self) -> int:
        return len(self.instructions)

    @property
    def instruction_bytes(self) -> bytes:
        return b"".join(
            instruction.word.to_bytes(
                INSTRUCTION_SIZE,
                "big"
            )
            for instruction in self.instructions
        )


class InstructionDecoder:
    """Decode the CPU123 8-bit-opcode/16-bit-operand format."""

    MAGIC = b"CPU3"
    VERSION = 1
    HEADER_FORMAT = ">4sBHHH"
    HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

    def decode_instruction(
        self,
        data: bytes,
        address: int = 0
    ) -> DecodedInstruction:
        if len(data) != INSTRUCTION_SIZE:
            raise InstructionDecoderError(
                "Instruction must contain exactly 3 bytes"
            )

        opcode = data[0]
        operand = (data[1] << 8) | data[2]

        if not opcode_exists(opcode):
            raise InstructionDecoderError(
                f"Unknown opcode 0x{opcode:02X} "
                f"at instruction address {address}"
            )

        return DecodedInstruction(
            opcode=opcode,
            operand=operand,
            address=address,
        )

    def decode_word(
        self,
        word: int,
        address: int = 0
    ) -> DecodedInstruction:
        try:
            opcode, operand = unpack_instruction(word)
        except ValueError as exc:
            raise InstructionDecoderError(str(exc)) from exc

        if not opcode_exists(opcode):
            raise InstructionDecoderError(
                f"Unknown opcode 0x{opcode:02X}"
            )

        return DecodedInstruction(
            opcode,
            operand,
            address
        )

    def decode_stream(
        self,
        data: bytes
    ) -> list[DecodedInstruction]:
        """Decode a raw stream containing only 3-byte instructions."""

        if len(data) % INSTRUCTION_SIZE != 0:
            raise InstructionDecoderError(
                "Raw instruction data length must be divisible by 3"
            )

        instructions = []

        for offset in range(
            0,
            len(data),
            INSTRUCTION_SIZE
        ):
            address = offset // INSTRUCTION_SIZE

            instructions.append(
                self.decode_instruction(
                    data[
                        offset:
                        offset + INSTRUCTION_SIZE
                    ],
                    address
                )
            )

        return instructions

    @staticmethod
    def _read_exact(
        data: bytes,
        position: int,
        count: int,
        description: str
    ) -> tuple[bytes, int]:
        end = position + count

        if end > len(data):
            raise InstructionDecoderError(
                f"Unexpected end of executable while reading {description}"
            )

        return data[position:end], end

    def _decode_constant_pool(
        self,
        data: bytes,
        position: int,
        count: int
    ) -> tuple[list[tuple[str, Any]], int]:
        constants: list[tuple[str, Any]] = []

        for index in range(count):
            tag_data, position = self._read_exact(
                data,
                position,
                1,
                f"constant {index} type"
            )

            tag = tag_data[0]

            if tag == 1:
                raw, position = self._read_exact(
                    data,
                    position,
                    8,
                    f"constant {index} integer"
                )

                value = struct.unpack(">q", raw)[0]
                constants.append(("INT", value))

            elif tag == 2:
                raw, position = self._read_exact(
                    data,
                    position,
                    8,
                    f"constant {index} float"
                )

                value = struct.unpack(">d", raw)[0]
                constants.append(("FLOAT", value))

            elif tag == 3:
                raw, position = self._read_exact(
                    data,
                    position,
                    1,
                    f"constant {index} boolean"
                )

                if raw[0] not in (0, 1):
                    raise InstructionDecoderError(
                        f"Invalid boolean constant: {raw[0]}"
                    )

                constants.append(
                    ("BOOL", bool(raw[0]))
                )

            elif tag == 4:
                raw_length, position = self._read_exact(
                    data,
                    position,
                    2,
                    f"constant {index} string length"
                )

                length = struct.unpack(">H", raw_length)[0]

                raw_text, position = self._read_exact(
                    data,
                    position,
                    length,
                    f"constant {index} string"
                )

                try:
                    value = raw_text.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise InstructionDecoderError(
                        f"Invalid UTF-8 in constant {index}"
                    ) from exc

                constants.append(("STRING", value))

            else:
                raise InstructionDecoderError(
                    f"Unknown constant type tag: {tag}"
                )

        return constants, position

    def _decode_symbol_pool(
        self,
        data: bytes,
        position: int,
        count: int
    ) -> tuple[list[str], int]:
        symbols: list[str] = []

        for index in range(count):
            raw_length, position = self._read_exact(
                data,
                position,
                2,
                f"symbol {index} length"
            )

            length = struct.unpack(">H", raw_length)[0]

            raw_text, position = self._read_exact(
                data,
                position,
                length,
                f"symbol {index}"
            )

            try:
                symbols.append(raw_text.decode("utf-8"))
            except UnicodeDecodeError as exc:
                raise InstructionDecoderError(
                    f"Invalid UTF-8 in symbol {index}"
                ) from exc

        return symbols, position

    def decode_executable(
        self,
        data: bytes
    ) -> ExecutableImage:
        """Decode the complete CPU3 serialized executable image."""

        if len(data) < self.HEADER_SIZE:
            raise InstructionDecoderError(
                "Executable is smaller than the CPU123 header"
            )

        try:
            (
                magic,
                version,
                instruction_count,
                constant_count,
                symbol_count,
            ) = struct.unpack(
                self.HEADER_FORMAT,
                data[:self.HEADER_SIZE]
            )

        except struct.error as exc:
            raise InstructionDecoderError(
                "Invalid CPU123 executable header"
            ) from exc

        if magic != self.MAGIC:
            raise InstructionDecoderError(
                "Invalid CPU123 executable magic number"
            )

        if version != self.VERSION:
            raise InstructionDecoderError(
                f"Unsupported executable version: {version}"
            )

        position = self.HEADER_SIZE

        instruction_bytes_count = (
            instruction_count * INSTRUCTION_SIZE
        )

        raw_instructions, position = self._read_exact(
            data,
            position,
            instruction_bytes_count,
            "instruction section"
        )

        instructions = self.decode_stream(raw_instructions)

        constants, position = self._decode_constant_pool(
            data,
            position,
            constant_count
        )

        symbols, position = self._decode_symbol_pool(
            data,
            position,
            symbol_count
        )

        if position != len(data):
            raise InstructionDecoderError(
                f"Executable contains {len(data) - position} "
                "unexpected trailing bytes"
            )

        return ExecutableImage(
            version=version,
            instructions=instructions,
            constants=constants,
            symbols=symbols,
        )

    def decode(
        self,
        data: bytes
    ) -> list[DecodedInstruction] | ExecutableImage:
        """Automatically detect an executable image or raw instruction stream."""

        if data.startswith(self.MAGIC):
            return self.decode_executable(data)

        return self.decode_stream(data)

    def disassemble(
        self,
        instructions: list[DecodedInstruction]
    ) -> str:
        """Generate a basic CPU123 disassembly listing."""

        lines = []

        for instruction in instructions:
            try:
                spec = get_opcode_spec(instruction.opcode)
                description = spec.description
            except ValueError:
                description = "Unknown instruction"

            lines.append(
                f"{instruction.address:04X}: "
                f"{instruction.hex}  "
                f"{instruction.mnemonic:<16} "
                f"; {description}"
            )

        return "\n".join(lines) + (
            "\n" if lines else ""
        )


# Convenience alias.
CPU123InstructionDecoder = InstructionDecoder