"""CPU123 backend instruction encoder tests."""

import unittest

from backend.bytecode_generator import (
    BytecodeGenerator,
    BytecodeProgram,
    BytecodeGenerationError,
    CPU123Opcode,
)

from backend.instruction_encoder import (
    InstructionEncoder,
    InstructionEncodingError,
)

from backend.label_resolver import (
    LabelResolver,
    LabelResolutionError,
)

from backend.hex_generator import (
    HexGenerator,
    HexGenerationError,
)

from backend.machine_code_generator import (
    MachineCodeGenerator,
)

from backend.instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)


class TestInstructionEncoder(unittest.TestCase):

    def setUp(self):
        self.encoder = InstructionEncoder()

    def test_instruction_width(self):
        encoded = self.encoder.encode_bytes(
            CPU123Opcode.HALT,
            0
        )

        self.assertEqual(len(encoded), 3)

    def test_halt_encoding(self):
        encoded = self.encoder.encode_bytes(
            CPU123Opcode.HALT,
            0
        )

        self.assertEqual(
            encoded,
            bytes([0x01, 0x00, 0x00])
        )

    def test_nop_encoding(self):
        encoded = self.encoder.encode_bytes(
            CPU123Opcode.NOP,
            0
        )

        self.assertEqual(
            encoded,
            bytes([0x00, 0x00, 0x00])
        )

    def test_three_register_word(self):
        operand = (
            (2 << 12)
            | (1 << 8)
            | (3 << 4)
        )

        word = self.encoder.encode_word(
            CPU123Opcode.ADD_I,
            operand
        )

        self.assertEqual(
            word,
            0x102130
        )

    def test_word_decoding(self):
        opcode, operand = self.encoder.decode_word(
            0x102130
        )

        self.assertEqual(opcode, 0x10)
        self.assertEqual(operand, 0x2130)

    def test_round_trip(self):
        original = 0x12ABCD

        opcode, operand = self.encoder.decode_word(original)

        result = self.encoder.encode_word(
            opcode,
            operand
        )

        self.assertEqual(original, result)

    def test_invalid_opcode(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                0x100,
                0
            )

    def test_invalid_operand(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                CPU123Opcode.HALT,
                0x10000
            )

    def test_decode_invalid_stream(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.decode_bytes(
                bytes([0x01, 0x02])
            )

    def test_label_resolution(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (MachineOperand.label("END"),)
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (MachineOperand.label("END"),)
            ),
            SelectedInstruction("HALT"),
        ]

        result = LabelResolver().resolve(instructions)

        self.assertEqual(result.labels["END"], 2)

    def test_duplicate_label(self):
        instructions = [
            SelectedInstruction(
                "LABEL",
                (MachineOperand.label("START"),)
            ),
            SelectedInstruction(
                "LABEL",
                (MachineOperand.label("START"),)
            ),
        ]

        with self.assertRaises(LabelResolutionError):
            LabelResolver().resolve(instructions)

    def test_undefined_label(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (MachineOperand.label("MISSING"),)
            )
        ]

        with self.assertRaises(LabelResolutionError):
            LabelResolver().resolve(instructions)

    def test_bytecode_generation(self):
        instructions = [
            SelectedInstruction("HALT")
        ]

        program = self.encoder.encode_program(instructions)

        self.assertIsInstance(program, BytecodeProgram)

        self.assertEqual(
            program.instructions[0].opcode,
            int(CPU123Opcode.HALT)
        )

    def test_constant_pool_generation(self):
        instructions = [
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.imm(123, "INT"),
                ),
                "INT",
            ),
            SelectedInstruction("HALT"),
        ]

        program = BytecodeGenerator().generate(instructions)

        self.assertIn(
            ("INT", 123),
            program.constants
        )

    def test_invalid_branch_encoding(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (MachineOperand.label("UNKNOWN"),)
            )
        ]

        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_program(instructions)

    def test_raw_program_bytes(self):
        instructions = [
            SelectedInstruction("NOP"),
            SelectedInstruction("HALT"),
        ]

        raw = self.encoder.encode_program_bytes(instructions)

        self.assertEqual(
            raw,
            bytes([
                0x00, 0x00, 0x00,
                0x01, 0x00, 0x00,
            ])
        )

    def test_executable_image(self):
        instructions = [
            SelectedInstruction("HALT")
        ]

        image = self.encoder.encode_executable(instructions)

        self.assertTrue(
            image.startswith(b"CPU3")
        )

    def test_machine_code_generation(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        image = MachineCodeGenerator().generate(program)

        self.assertGreater(image.size_bytes, 0)

    def test_hex_generation(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        result = HexGenerator().generate(program)

        self.assertIn("010000", result)

    def test_hex_generation_from_bytes(self):
        raw = bytes([0x01, 0x00, 0x00])

        result = HexGenerator().generate(raw)

        self.assertIn("010000", result)

    def test_invalid_hex_input(self):
        with self.assertRaises(HexGenerationError):
            HexGenerator().generate("invalid input")


if __name__ == "__main__":
    unittest.main(verbosity=2)