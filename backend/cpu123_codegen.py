"""End-to-end CPU123 backend orchestration."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .assembly_generator import AssemblyGenerator
from .backend_optimizer import (
    BackendOptimizer,
    BackendOptimizationResult,
)
from .bytecode_generator import (
    BytecodeGenerator,
    BytecodeProgram,
)
from .instruction_scheduler import (
    InstructionScheduler,
    SchedulingResult,
)
from .instruction_selector import (
    InstructionSelector,
    SelectedInstruction,
)
from .machine_code_generator import (
    MachineCodeGenerator,
    MachineCodeImage,
)
from .register_allocator import (
    AllocationResult,
    RegisterAllocator,
)


class CPU123CodegenError(RuntimeError):
    pass


@dataclass
class CPU123CodegenResult:
    selected_instructions: list[SelectedInstruction]
    optimized_instructions: list[SelectedInstruction]
    scheduled_instructions: list[SelectedInstruction]
    allocation: AllocationResult
    assembly: str
    bytecode: BytecodeProgram
    machine_code: MachineCodeImage
    optimization: BackendOptimizationResult
    scheduling: SchedulingResult
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def binary(self) -> bytes:
        return self.machine_code.data

    @property
    def hex_dump(self) -> str:
        return self.machine_code.hex_dump

    def write_files(
        self,
        output_dir: str | Path = "output",
        basename: str = "program"
    ) -> dict[str, Path]:
        directory = Path(output_dir)
        directory.mkdir(parents=True, exist_ok=True)

        asm_path = directory / f"{basename}.asm"
        bin_path = directory / f"{basename}.cpu123"
        hex_path = directory / f"{basename}.hex"

        asm_path.write_text(
            self.assembly,
            encoding="utf-8"
        )

        self.machine_code.save(bin_path)
        self.machine_code.save_hex(hex_path)

        return {
            "assembly": asm_path,
            "binary": bin_path,
            "hex": hex_path,
        }


class CPU123CodeGenerator:
    """Run selection, optimization, scheduling, allocation and encoding."""

    def __init__(
        self,
        register_count: int = 8,
        scratch_registers: int = 3,
        strict_selection: bool = True,
        enable_optimization: bool = True,
        enable_scheduling: bool = True,
    ) -> None:
        self.selector = InstructionSelector(
            strict=strict_selection
        )

        self.optimizer = BackendOptimizer()
        self.scheduler = InstructionScheduler()

        self.allocator = RegisterAllocator(
            register_count,
            scratch_registers
        )

        self.assembly_generator = AssemblyGenerator()
        self.bytecode_generator = BytecodeGenerator()
        self.machine_code_generator = MachineCodeGenerator()

        self.enable_optimization = enable_optimization
        self.enable_scheduling = enable_scheduling

    def generate(
        self,
        ir_program: Any
    ) -> CPU123CodegenResult:
        try:
            # Stage 1: IR to selected CPU123 instructions.
            selected = self.selector.select(ir_program)

            # Stage 2: Backend optimization.
            if self.enable_optimization:
                optimization = self.optimizer.optimize(
                    selected,
                    with_stats=True
                )
            else:
                optimization = BackendOptimizationResult(
                    list(selected)
                )

            optimized = list(optimization.instructions)

            # Stage 3: Instruction scheduling.
            if self.enable_scheduling:
                scheduling = self.scheduler.schedule(
                    optimized,
                    with_stats=True
                )
            else:
                scheduling = SchedulingResult(
                    list(optimized),
                    0,
                    0
                )

            scheduled = list(scheduling.instructions)

            # Stage 4: Physical register allocation.
            allocation = self.allocator.allocate(scheduled)

            # Stage 5: Final conservative optimization.
            allocated_optimized = self.optimizer.optimize(
                allocation.instructions
            )

            # Stage 6: Assembly generation.
            assembly = self.assembly_generator.generate(
                allocated_optimized,
                allocation.frame_size,
                self.allocator.register_count
            )

            # Stage 7: Bytecode generation.
            bytecode = self.bytecode_generator.generate(
                allocated_optimized
            )

            # Stage 8: Machine-code image generation.
            machine_code = self.machine_code_generator.generate(
                bytecode
            )

            stats = {
                "ir_selected_instructions": len(selected),
                "after_backend_optimization": len(optimized),
                "after_scheduling": len(scheduled),
                "after_register_allocation": len(
                    allocated_optimized
                ),
                "machine_instructions": len(
                    bytecode.instructions
                ),
                "machine_image_bytes": machine_code.size_bytes,
                "constant_pool_entries": len(bytecode.constants),
                "symbol_pool_entries": len(bytecode.symbols),
                "frame_slots": allocation.frame_size,
                "register_allocation": dict(allocation.stats),
                "backend_optimization_changes": (
                    optimization.total_changes
                ),
                "scheduled_blocks": scheduling.scheduled_blocks,
            }

            return CPU123CodegenResult(
                selected_instructions=selected,
                optimized_instructions=optimized,
                scheduled_instructions=scheduled,
                allocation=allocation,
                assembly=assembly,
                bytecode=bytecode,
                machine_code=machine_code,
                optimization=optimization,
                scheduling=scheduling,
                stats=stats,
            )

        except Exception as exc:
            if isinstance(exc, CPU123CodegenError):
                raise

            raise CPU123CodegenError(
                f"CPU123 code generation failed: {exc}"
            ) from exc

    def compile(
        self,
        ir_program: Any,
        output_dir: str | Path | None = None,
        basename: str = "program"
    ) -> CPU123CodegenResult:
        result = self.generate(ir_program)

        if output_dir is not None:
            result.write_files(
                output_dir,
                basename
            )

        return result

    def generate_from_ir(
        self,
        ir_program: Any
    ) -> CPU123CodegenResult:
        return self.generate(ir_program)


CPU123Codegen = CPU123CodeGenerator