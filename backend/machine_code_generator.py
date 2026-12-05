"""Final CPU123 machine-image generation from encoded bytecode."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bytecode_generator import BytecodeProgram


class MachineCodeGenerationError(RuntimeError):
    pass


@dataclass
class MachineCodeImage:
    data: bytes
    bytecode: BytecodeProgram

    @property
    def instruction_words(self) -> list[int]:
        return [
            item.word
            for item in self.bytecode.instructions
        ]

    @property
    def instruction_hex(self) -> list[str]:
        return [
            item.hex
            for item in self.bytecode.instructions
        ]

    @property
    def hex_dump(self) -> str:
        return self.bytecode.to_hex()

    @property
    def size_bytes(self) -> int:
        return len(self.data)

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(self.data)
        return target

    def save_hex(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)

        target.write_text(
            self.hex_dump + "\n",
            encoding="utf-8"
        )

        return target


class MachineCodeGenerator:
    """Wrap the 24-bit instruction stream in a CPU123 executable image."""

    def generate(
        self,
        bytecode: BytecodeProgram
    ) -> MachineCodeImage:
        if not isinstance(bytecode, BytecodeProgram):
            raise TypeError(
                "MachineCodeGenerator.generate expects a BytecodeProgram"
            )

        try:
            data = bytecode.to_bytes()

        except Exception as exc:
            raise MachineCodeGenerationError(
                f"Could not serialize CPU123 image: {exc}"
            ) from exc

        return MachineCodeImage(
            data=data,
            bytecode=bytecode
        )

    def generate_bytes(
        self,
        bytecode: BytecodeProgram
    ) -> bytes:
        return self.generate(bytecode).data

    compile = generate