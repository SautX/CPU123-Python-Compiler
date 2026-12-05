"""CPU123 compiler backend package."""
from .instruction_selector import (
    InstructionSelectionError,
    InstructionSelector,
    MachineOperand,
    SelectedInstruction,
    instruction_defs_uses,
)
from .register_allocator import (
    AllocationResult,
    LiveInterval,
    RegisterAllocationError,
    RegisterAllocator,
)
from .instruction_scheduler import InstructionScheduler, SchedulingResult
from .bytecode_generator import (
    BytecodeGenerationError,
    BytecodeGenerator,
    BytecodeInstruction,
    BytecodeProgram,
    CPU123Opcode,
)
from .machine_code_generator import (
    MachineCodeGenerationError,
    MachineCodeGenerator,
    MachineCodeImage,
)
from .cpu123_codegen import (
    CPU123Codegen,
    CPU123CodegenError,
    CPU123CodegenResult,
    CPU123CodeGenerator,
)
from .assembly_generator import AssemblyGenerationError, AssemblyGenerator
from .backend_optimizer import BackendOptimizationResult, BackendOptimizer
from .hex_generator import (
    HexGenerator,
    HexGenerationError,
    generate_cpu123_hex,
)

from .instruction_encoder import (
    InstructionEncoder,
    InstructionEncodingError,
    EncodedInstruction,
    encode_cpu123_instruction,
)

from .label_resolver import (
    LabelResolver,
    LabelResolutionError,
    LabelResolutionResult,
    resolve_labels,
)

__all__ = [
    "InstructionSelectionError", "InstructionSelector", "MachineOperand",
    "SelectedInstruction", "instruction_defs_uses", "AllocationResult",
    "LiveInterval", "RegisterAllocationError", "RegisterAllocator",
    "InstructionScheduler", "SchedulingResult", "BytecodeGenerationError",
    "BytecodeGenerator", "BytecodeInstruction", "BytecodeProgram",
    "CPU123Opcode", "MachineCodeGenerationError", "MachineCodeGenerator",
    "MachineCodeImage", "CPU123Codegen", "CPU123CodegenError",
    "CPU123CodegenResult", "CPU123CodeGenerator", "AssemblyGenerationError",
    "AssemblyGenerator", "BackendOptimizationResult", "BackendOptimizer",
]