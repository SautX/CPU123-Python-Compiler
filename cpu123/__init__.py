"""CPU123 processor architecture package."""

from .instruction_set import (
    Opcode,
    Instruction,
    InstructionFormat,
    INSTRUCTION_BITS,
    OPCODE_BITS,
    OPERAND_BITS,
    INSTRUCTION_SIZE,
    REGISTER_COUNT,
    pack_instruction,
    unpack_instruction,
)

from .opcode_table import (
    OpcodeSpec,
    OPCODE_TABLE,
    get_opcode_spec,
    get_opcode_by_name,
    opcode_exists,
    list_opcodes,
    print_opcode_table,
)

from .addressing_modes import (
    AddressingMode,
    AddressingModes,
    DecodedOperands,
)

from .registers import (
    RegisterFile,
    RegisterError,
    Registers,
)

from .memory import (
    Memory,
    MemoryErrorCPU123,
    CPU123Memory,
)

from .flags import (
    Flag,
    FlagsRegister,
    CPUFlags,
)

from .alu import (
    ALU,
    ALUError,
    CPU123ALU,
)

from .control_unit import (
    ControlUnit,
    ControlUnitError,
    ControlState,
    CPU123ControlUnit,
)

from .instruction_decoder import (
    InstructionDecoder,
    InstructionDecoderError,
    DecodedInstruction,
    ExecutableImage,
    CPU123InstructionDecoder,
)

from .virtual_machine import (
    CPU123VirtualMachine,
    VirtualMachine,
    CPU123Error,
    CPU123RuntimeError,
    ExecutionResult,
)

__all__ = [
    "Opcode",
    "Instruction",
    "InstructionFormat",
    "INSTRUCTION_BITS",
    "OPCODE_BITS",
    "OPERAND_BITS",
    "INSTRUCTION_SIZE",
    "REGISTER_COUNT",
    "pack_instruction",
    "unpack_instruction",

    "OpcodeSpec",
    "OPCODE_TABLE",
    "get_opcode_spec",
    "get_opcode_by_name",
    "opcode_exists",
    "list_opcodes",
    "print_opcode_table",

    "AddressingMode",
    "AddressingModes",
    "DecodedOperands",

    "RegisterFile",
    "RegisterError",
    "Registers",

    "Memory",
    "MemoryErrorCPU123",
    "CPU123Memory",

    "Flag",
    "FlagsRegister",
    "CPUFlags",

    "ALU",
    "ALUError",
    "CPU123ALU",

    "ControlUnit",
    "ControlUnitError",
    "ControlState",
    "CPU123ControlUnit",

    "InstructionDecoder",
    "InstructionDecoderError",
    "DecodedInstruction",
    "ExecutableImage",
    "CPU123InstructionDecoder",

    "CPU123VirtualMachine",
    "VirtualMachine",
    "CPU123Error",
    "CPU123RuntimeError",
    "ExecutionResult",
]