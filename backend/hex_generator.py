"""CPU123 hexadecimal machine-code listing generator."""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Iterable, Any

from .bytecode_generator import (
    BytecodeInstruction,
    BytecodeProgram,
)


class HexGenerationError(RuntimeError):
    """Raised when CPU123 hexadecimal output cannot be generated."""


class HexGenerator:
    """Generate hexadecimal listings from CPU123 machine code."""

    IMAGE_HEADER_FORMAT = ">4sBHHH"
    IMAGE_HEADER_SIZE = struct.calcsize(IMAGE_HEADER_FORMAT)

    MAGIC = b"CPU3"
    INSTRUCTION_SIZE = 3

    def __init__(
        self,
        uppercase: bool = True,
        show_address: bool = True,
        show_mnemonic: bool = True,
        address_width: int = 4,
    ) -> None:
        self.uppercase = uppercase
        self.show_address = show_address
        self.show_mnemonic = show_mnemonic
        self.address_width = address_width

    def _normalize_hex(self, value: str) -> str:
        return value.upper() if self.uppercase else value.lower()

    def _from_bytecode(
        self,
        program: BytecodeProgram,
    ) -> list[BytecodeInstruction]:
        return list(program.instructions)

    def _from_machine_image(
        self,
        image: Any,
    ) -> list[BytecodeInstruction]:
        bytecode = getattr(image, "bytecode", None)

        if isinstance(bytecode, BytecodeProgram):
            return self._from_bytecode(bytecode)

        raise HexGenerationError(
            "Machine-code image does not contain a BytecodeProgram"
        )

    def _from_raw_bytes(
        self,
        data: bytes,
    ) -> list[BytecodeInstruction]:
        """Extract instruction records from raw or serialized image bytes."""
        if data.startswith(self.MAGIC):
            if len(data) < self.IMAGE_HEADER_SIZE:
                raise HexGenerationError(
                    "Incomplete CPU123 executable header"
                )

            try:
                (
                    magic,
                    version,
                    instruction_count,
                    constant_count,
                    symbol_count,
                ) = struct.unpack(
                    self.IMAGE_HEADER_FORMAT,
                    data[:self.IMAGE_HEADER_SIZE],
                )

            except struct.error as exc:
                raise HexGenerationError(
                    "Invalid CPU123 executable header"
                ) from exc

            expected_size = (
                self.IMAGE_HEADER_SIZE
                + instruction_count * self.INSTRUCTION_SIZE
            )

            if len(data) < expected_size:
                raise HexGenerationError(
                    "CPU123 executable is missing instruction bytes"
                )

            instruction_data = data[
                self.IMAGE_HEADER_SIZE:expected_size
            ]

        else:
            if len(data) % self.INSTRUCTION_SIZE != 0:
                raise HexGenerationError(
                    "Raw instruction stream must be divisible by 3 bytes"
                )

            instruction_data = data
            instruction_count = (
                len(data) // self.INSTRUCTION_SIZE
            )

        instructions: list[BytecodeInstruction] = []

        for address in range(instruction_count):
            offset = address * self.INSTRUCTION_SIZE

            chunk = instruction_data[
                offset:offset + self.INSTRUCTION_SIZE
            ]

            if len(chunk) != 3:
                raise HexGenerationError(
                    f"Invalid instruction at address {address}"
                )

            opcode = chunk[0]

            operand = (
                (chunk[1] << 8)
                | chunk[2]
            )

            instructions.append(
                BytecodeInstruction(
                    opcode=opcode,
                    operand=operand,
                    mnemonic="",
                    address=address,
                )
            )

        return instructions

    def _extract_instructions(
        self,
        source: Any,
    ) -> list[BytecodeInstruction]:

        # BytecodeProgram
        if isinstance(source, BytecodeProgram):
            return self._from_bytecode(source)

        # MachineCodeImage: use its embedded bytecode object.
        if hasattr(source, "bytecode"):
            return self._from_machine_image(source)

        # Raw bytes.
        if isinstance(source, (bytes, bytearray, memoryview)):
            return self._from_raw_bytes(bytes(source))

        # Sequence of BytecodeInstruction objects.
        if isinstance(source, (list, tuple)):
            if not source:
                return []

            if all(
                isinstance(item, BytecodeInstruction)
                for item in source
            ):
                return list(source)

        raise HexGenerationError(
            "Unsupported input. Expected BytecodeProgram, "
            "MachineCodeImage, raw bytes or BytecodeInstruction list."
        )

    def _format_instruction(
        self,
        instruction: BytecodeInstruction,
        fallback_address: int,
    ) -> str:
        address = (
            instruction.address
            if instruction.address is not None
            else fallback_address
        )

        word = (
            (int(instruction.opcode) << 16)
            | int(instruction.operand)
        )

        hex_value = self._normalize_hex(
            f"{word:06X}"
        )

        parts = []

        if self.show_address:
            parts.append(
                f"{address:0{self.address_width}X}:"
            )

        parts.append(hex_value)

        if (
            self.show_mnemonic
            and instruction.mnemonic
        ):
            parts.append(
                f"; {instruction.mnemonic}"
            )

        return " ".join(parts)

    def generate(
        self,
        source: Any,
    ) -> str:
        """Generate an address-based hexadecimal listing."""
        instructions = self._extract_instructions(source)

        lines = [
            self._format_instruction(
                instruction,
                index,
            )
            for index, instruction in enumerate(instructions)
        ]

        return "\n".join(lines) + (
            "\n" if lines else ""
        )

    def generate_plain_hex(
        self,
        source: Any,
        separator: str = " ",
    ) -> str:
        """Generate only the six-character instruction words."""
        instructions = self._extract_instructions(source)

        values = []

        for instruction in instructions:
            word = (
                (int(instruction.opcode) << 16)
                | int(instruction.operand)
            )

            values.append(
                self._normalize_hex(f"{word:06X}")
            )

        return separator.join(values)

    def generate_raw_image_hex(
        self,
        data: bytes,
        separator: str = " ",
    ) -> str:
        """Hex-encode every byte, including the executable header and pools."""
        return separator.join(
            self._normalize_hex(f"{value:02X}")
            for value in data
        )

    def write(
        self,
        source: Any,
        path: str | Path = "output/program.hex",
    ) -> Path:
        """Save the readable instruction listing."""
        target = Path(path)
        target.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        target.write_text(
            self.generate(source),
            encoding="utf-8",
        )

        return target

    def write_plain_hex(
        self,
        source: Any,
        path: str | Path = "output/program_plain.hex",
    ) -> Path:
        """Save a compact one-word-per-line hexadecimal listing."""
        target = Path(path)
        target.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        instructions = self._extract_instructions(source)

        content = "\n".join(
            self._normalize_hex(
                f"{(
                    (int(item.opcode) << 16)
                    | int(item.operand)
                ):06X}"
            )
            for item in instructions
        )

        target.write_text(
            content + ("\n" if content else ""),
            encoding="utf-8",
        )

        return target

    def generate_file(
        self,
        source: Any,
        path: str | Path = "output/program.hex",
    ) -> str:
        """Generate the listing, write it and return its text."""
        content = self.generate(source)

        target = Path(path)
        target.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        target.write_text(
            content,
            encoding="utf-8",
        )

        return content

    compile = generate


# Convenient standalone function.
def generate_cpu123_hex(
    source: Any,
    path: str | Path | None = None,
) -> str:
    generator = HexGenerator()
    content = generator.generate(source)

    if path is not None:
        generator.write(source, path)

    return content