from backend.instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)

from java_backend import JavaCodeGenerator


instructions = [
    SelectedInstruction(
        "LOAD_CONST",
        (
            MachineOperand.reg("R0", "INT"),
            MachineOperand.imm(10, "INT"),
        ),
        "INT"
    ),
    SelectedInstruction(
        "LOAD_CONST",
        (
            MachineOperand.reg("R1", "INT"),
            MachineOperand.imm(20, "INT"),
        ),
        "INT"
    ),
    SelectedInstruction(
        "ADD_I",
        (
            MachineOperand.reg("R2", "INT"),
            MachineOperand.reg("R0", "INT"),
            MachineOperand.reg("R1", "INT"),
        ),
        "INT"
    ),
    SelectedInstruction(
        "PRINT",
        (
            MachineOperand.reg("R2", "INT"),
        ),
        "INT"
    ),
    SelectedInstruction("HALT"),
]

generator = JavaCodeGenerator(
    class_name="CPU123Program"
)

java_path = generator.generate_file(
    instructions,
    output_path="output/CPU123Program.java"
)

print("Java source generated:", java_path)