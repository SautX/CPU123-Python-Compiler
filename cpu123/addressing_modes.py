"""CPU123 instruction addressing modes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AddressingMode(Enum):
    IMPLIED = "implied"
    REGISTER = "register"
    REGISTER_REGISTER = "register_register"
    REGISTER_REGISTER_REGISTER = "register_register_register"
    REGISTER_CONSTANT = "register_constant"
    REGISTER_SYMBOL = "register_symbol"
    REGISTER_STACK = "register_stack"
    ABSOLUTE = "absolute"
    REGISTER_ABSOLUTE = "register_absolute"


@dataclass(frozen=True)
class DecodedOperands:
    rd: int | None = None
    rs1: int | None = None
    rs2: int | None = None
    index: int | None = None
    address: int | None = None


class AddressingModes:
    REGISTER_COUNT = 16

    @staticmethod
    def validate_register(register: int) -> int:
        register = int(register)

        if not 0 <= register < AddressingModes.REGISTER_COUNT:
            raise ValueError(
                f"Invalid CPU123 register: R{register}"
            )

        return register

    @staticmethod
    def decode_three_registers(
        operand: int
    ) -> DecodedOperands:
        value = int(operand) & 0xFFFF

        rd = (value >> 12) & 0xF
        rs1 = (value >> 8) & 0xF
        rs2 = (value >> 4) & 0xF

        return DecodedOperands(
            rd=rd,
            rs1=rs1,
            rs2=rs2,
        )

    @staticmethod
    def decode_two_registers(
        operand: int
    ) -> DecodedOperands:
        value = int(operand) & 0xFFFF

        rd = (value >> 12) & 0xF
        rs = (value >> 8) & 0xF

        return DecodedOperands(
            rd=rd,
            rs1=rs,
        )

    @staticmethod
    def decode_register_index(
        operand: int
    ) -> DecodedOperands:
        value = int(operand) & 0xFFFF

        register = (value >> 12) & 0xF
        index = value & 0x0FFF

        return DecodedOperands(
            rd=register,
            index=index,
        )

    @staticmethod
    def decode_register_address(
        operand: int
    ) -> DecodedOperands:
        value = int(operand) & 0xFFFF

        register = (value >> 12) & 0xF
        address = value & 0x0FFF

        return DecodedOperands(
            rd=register,
            address=address,
        )

    @staticmethod
    def decode_register_only(
        operand: int
    ) -> DecodedOperands:
        value = int(operand) & 0xFFFF

        return DecodedOperands(
            rd=(value >> 12) & 0xF
        )

    @staticmethod
    def decode_absolute_address(
        operand: int
    ) -> DecodedOperands:
        return DecodedOperands(
            address=int(operand) & 0xFFFF
        )

    @staticmethod
    def encode_three_registers(
        rd: int,
        rs1: int,
        rs2: int,
    ) -> int:
        rd = AddressingModes.validate_register(rd)
        rs1 = AddressingModes.validate_register(rs1)
        rs2 = AddressingModes.validate_register(rs2)

        return (
            (rd << 12)
            | (rs1 << 8)
            | (rs2 << 4)
        )

    @staticmethod
    def encode_two_registers(
        rd: int,
        rs: int,
    ) -> int:
        rd = AddressingModes.validate_register(rd)
        rs = AddressingModes.validate_register(rs)

        return (rd << 12) | (rs << 8)

    @staticmethod
    def encode_register_index(
        register: int,
        index: int,
    ) -> int:
        register = AddressingModes.validate_register(register)
        index = int(index)

        if not 0 <= index <= 0x0FFF:
            raise ValueError(
                "Register pool/stack index must fit in 12 bits"
            )

        return (register << 12) | index

    @staticmethod
    def encode_register_address(
        register: int,
        address: int,
    ) -> int:
        register = AddressingModes.validate_register(register)
        address = int(address)

        if not 0 <= address <= 0x0FFF:
            raise ValueError(
                "Conditional branch address must fit in 12 bits"
            )

        return (register << 12) | address

    @staticmethod
    def encode_absolute_address(address: int) -> int:
        address = int(address)

        if not 0 <= address <= 0xFFFF:
            raise ValueError(
                "Absolute address must fit in 16 bits"
            )

        return address