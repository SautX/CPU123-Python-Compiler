import unittest

from cpu123 import (
    Opcode,
    ALU,
    RegisterFile,
    Memory,
    FlagsRegister,
    InstructionDecoder,
    CPU123VirtualMachine,
)


class TestCPU123(unittest.TestCase):

    def test_instruction_format(self):
        word = (
            (int(Opcode.HALT) << 16)
            | 0
        )

        self.assertEqual(word, 0x010000)

    def test_registers(self):
        registers = RegisterFile()

        registers.write("R1", 100)

        self.assertEqual(
            registers.read("R1"),
            100
        )

    def test_memory(self):
        memory = Memory(1024)

        memory.write_variable("counter", 25)

        self.assertEqual(
            memory.read_variable("counter"),
            25
        )

    def test_stack(self):
        memory = Memory()

        memory.write_stack(0, 500)

        self.assertEqual(
            memory.read_stack(0),
            500
        )

    def test_alu_addition(self):
        alu = ALU()

        result = alu.execute(
            Opcode.ADD_I,
            10,
            20
        )

        self.assertEqual(result, 30)

    def test_alu_subtraction(self):
        alu = ALU()

        self.assertEqual(
            alu.execute(
                Opcode.SUB_I,
                30,
                10
            ),
            20
        )

    def test_alu_multiplication(self):
        alu = ALU()

        self.assertEqual(
            alu.execute(
                Opcode.MUL_I,
                5,
                6
            ),
            30
        )

    def test_alu_division(self):
        alu = ALU()

        self.assertEqual(
            alu.execute(
                Opcode.DIV_I,
                20,
                4
            ),
            5
        )

    def test_alu_float(self):
        alu = ALU()

        self.assertAlmostEqual(
            alu.execute(
                Opcode.ADD_F,
                1.5,
                2.5
            ),
            4.0
        )

    def test_alu_comparison(self):
        alu = ALU()

        self.assertTrue(
            alu.execute(
                Opcode.CMP_GT,
                20,
                10
            )
        )

    def test_flags(self):
        flags = FlagsRegister()

        flags.update_result(0)

        self.assertTrue(flags.zero)
        self.assertFalse(flags.negative)

        flags.update_result(-10)

        self.assertFalse(flags.zero)
        self.assertTrue(flags.negative)

    def test_instruction_decoder(self):
        decoder = InstructionDecoder()

        data = bytes([
            0x01,
            0x00,
            0x00
        ])

        instruction = decoder.decode_instruction(data)

        self.assertEqual(
            instruction.mnemonic,
            "HALT"
        )

    def test_complete_vm(self):
        # LOAD_CONST R0, constant[0]
        # PRINT_INT R0
        # HALT

        from backend.bytecode_generator import BytecodeGenerator
        from backend.instruction_selector import (
            MachineOperand,
            SelectedInstruction,
        )

        selected = [
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.imm(123, "INT"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "PRINT",
                (
                    MachineOperand.reg("R0", "INT"),
                ),
                "INT"
            ),
            SelectedInstruction("HALT"),
        ]

        bytecode = BytecodeGenerator().generate(selected)
        executable = bytecode.to_bytes()

        vm = CPU123VirtualMachine()

        result = vm.run(executable)

        self.assertTrue(result.halted)
        self.assertEqual(result.output, ["123"])
        self.assertEqual(result.instructions_executed, 3)

    def test_vm_arithmetic(self):
        from backend.bytecode_generator import BytecodeGenerator
        from backend.instruction_selector import (
            MachineOperand,
            SelectedInstruction,
        )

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

        bytecode = BytecodeGenerator().generate(instructions)

        vm = CPU123VirtualMachine()
        result = vm.run(bytecode.to_bytes())

        self.assertEqual(result.output, ["30"])
        self.assertEqual(result.registers["R2"], 30)


if __name__ == "__main__":
    unittest.main(verbosity=2)