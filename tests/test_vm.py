"""CPU123 virtual machine tests."""

import unittest

from backend.bytecode_generator import (
    BytecodeGenerator,
)

from backend.instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)

from cpu123.virtual_machine import (
    CPU123VirtualMachine,
    CPU123RuntimeError,
    CPU123Error,
)


class TestCPU123VirtualMachine(unittest.TestCase):

    def setUp(self):
        self.generator = BytecodeGenerator()

        self.vm = CPU123VirtualMachine()

    @staticmethod
    def create_instruction(
        opcode,
        *operands,
        result_type="UNKNOWN",
    ):
        return SelectedInstruction(
            opcode,
            tuple(operands),
            result_type,
        )

    def compile(self, instructions):
        return self.generator.generate(
            instructions
        )

    def execute(self, instructions):
        program = self.compile(instructions)

        return self.vm.run(
            program.to_bytes()
        )

    def test_vm_creation(self):
        vm = CPU123VirtualMachine()

        self.assertIsNotNone(vm)

    def test_empty_program(self):
        program = self.compile([])

        result = self.vm.run(program.to_bytes())

        self.assertTrue(result.halted)
        self.assertEqual(result.output, [])

    def test_halt_instruction(self):
        result = self.execute([
            self.create_instruction("HALT")
        ])

        self.assertTrue(result.halted)

    def test_nop_instruction(self):
        result = self.execute([
            self.create_instruction("NOP"),
            self.create_instruction("HALT"),
        ])

        self.assertTrue(result.halted)
        self.assertEqual(result.instructions_executed, 2)

    def test_load_constant(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(100, "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R0"],
            100
        )

    def test_register_move(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(50, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "MOV",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.reg("R0", "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R1"],
            50
        )

    def test_integer_addition(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(10, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.imm(20, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "ADD_I",
                MachineOperand.reg("R2", "INT"),
                MachineOperand.reg("R0", "INT"),
                MachineOperand.reg("R1", "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R2"],
            30
        )

    def test_integer_subtraction(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(30, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.imm(10, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "SUB_I",
                MachineOperand.reg("R2", "INT"),
                MachineOperand.reg("R0", "INT"),
                MachineOperand.reg("R1", "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R2"],
            20
        )

    def test_integer_multiplication(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(5, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.imm(6, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "MUL_I",
                MachineOperand.reg("R2", "INT"),
                MachineOperand.reg("R0", "INT"),
                MachineOperand.reg("R1", "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R2"],
            30
        )

    def test_float_addition(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "FLOAT"),
                MachineOperand.imm(1.5, "FLOAT"),
                result_type="FLOAT",
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R1", "FLOAT"),
                MachineOperand.imm(2.5, "FLOAT"),
                result_type="FLOAT",
            ),
            self.create_instruction(
                "ADD_F",
                MachineOperand.reg("R2", "FLOAT"),
                MachineOperand.reg("R0", "FLOAT"),
                MachineOperand.reg("R1", "FLOAT"),
                result_type="FLOAT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertAlmostEqual(
            result.registers["R2"],
            4.0
        )

    def test_print_integer(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(123, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "PRINT",
                MachineOperand.reg("R0", "INT"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.output,
            ["123"]
        )

    def test_print_float(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "FLOAT"),
                MachineOperand.imm(3.5, "FLOAT"),
                result_type="FLOAT",
            ),
            self.create_instruction(
                "PRINT",
                MachineOperand.reg("R0", "FLOAT"),
                result_type="FLOAT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.output,
            ["3.5"]
        )

    def test_print_boolean(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "BOOL"),
                MachineOperand.imm(True, "BOOL"),
                result_type="BOOL",
            ),
            self.create_instruction(
                "PRINT",
                MachineOperand.reg("R0", "BOOL"),
                result_type="BOOL",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.output,
            ["True"]
        )

    def test_variable_store_and_load(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(250, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "STORE_VAR",
                MachineOperand.symbol("counter"),
                MachineOperand.reg("R0", "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LOAD_VAR",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.symbol("counter"),
                result_type="INT",
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.variables["counter"],
            250
        )

        self.assertEqual(
            result.registers["R1"],
            250
        )

    def test_spill_load_and_store(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(999, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "STORE_SPILL",
                MachineOperand.imm(0, "INT"),
                MachineOperand.reg("R0", "INT"),
            ),
            self.create_instruction(
                "LOAD_SPILL",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.imm(0, "INT"),
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.stack[0],
            999
        )

        self.assertEqual(
            result.registers["R1"],
            999
        )

    def test_unconditional_jump(self):
        result = self.execute([
            self.create_instruction(
                "JUMP",
                MachineOperand.label("END"),
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(100, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LABEL",
                MachineOperand.label("END"),
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R0"],
            0
        )

    def test_conditional_jump_true(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "BOOL"),
                MachineOperand.imm(False, "BOOL"),
                result_type="BOOL",
            ),
            self.create_instruction(
                "JUMP_IF_FALSE",
                MachineOperand.reg("R0", "BOOL"),
                MachineOperand.label("END"),
            ),
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R1", "INT"),
                MachineOperand.imm(100, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "LABEL",
                MachineOperand.label("END"),
            ),
            self.create_instruction("HALT"),
        ])

        self.assertEqual(
            result.registers["R1"],
            0
        )

    def test_return_instruction(self):
        result = self.execute([
            self.create_instruction(
                "LOAD_CONST",
                MachineOperand.reg("R0", "INT"),
                MachineOperand.imm(42, "INT"),
                result_type="INT",
            ),
            self.create_instruction(
                "RETURN",
                MachineOperand.reg("R0", "INT"),
            ),
            self.create_instruction("HALT"),
        ])

        self.assertTrue(result.halted)
        self.assertEqual(result.return_value, 42)

    def test_invalid_executable_header(self):
        with self.assertRaises(CPU123Error):
            self.vm.run(b"INVALID")

    def test_execution_statistics(self):
        result = self.execute([
            self.create_instruction("NOP"),
            self.create_instruction("HALT"),
        ])

        self.assertGreaterEqual(
            result.cycles,
            1
        )

        self.assertEqual(
            result.instructions_executed,
            2
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)