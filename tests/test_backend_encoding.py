
"""Comprehensive tests for the CPU123 backend encoding system.

Tests:
1. 24-bit instruction encoding and decoding
2. Opcode and operand validation
3. Label resolution and branch validation
4. Bytecode generation
5. Constant and symbol pools
6. Machine-code image generation
7. Hexadecimal generation
8. Raw binary decoding
9. Error handling
"""

import struct
import unittest

from backend.bytecode_generator import (
    BytecodeGenerator,
    BytecodeInstruction,
    BytecodeProgram,
    CPU123Opcode,
    BytecodeGenerationError,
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
    MachineCodeGenerationError,
)

from backend.instruction_selector import (
    MachineOperand,
    SelectedInstruction,
)


class TestCPU123InstructionEncoding(unittest.TestCase):
    """Tests for the 24-bit CPU123 instruction format."""

    def setUp(self):
        self.encoder = InstructionEncoder()

    def test_encode_halt_instruction(self):
        word = self.encoder.encode_word(
            CPU123Opcode.HALT,
            0
        )

        self.assertEqual(word, 0x010000)

    def test_encode_nop_instruction(self):
        word = self.encoder.encode_word(
            CPU123Opcode.NOP,
            0
        )

        self.assertEqual(word, 0x000000)

    def test_encode_add_instruction(self):
        word = self.encoder.encode_word(
            CPU123Opcode.ADD_I,
            0x0120
        )

        self.assertEqual(word, 0x100120)

    def test_encode_instruction_bytes(self):
        encoded = self.encoder.encode_bytes(
            CPU123Opcode.HALT,
            0
        )

        self.assertEqual(
            encoded,
            bytes([0x01, 0x00, 0x00])
        )

        self.assertEqual(len(encoded), 3)

    def test_instruction_byte_order(self):
        encoded = self.encoder.encode_bytes(
            0x12,
            0xABCD
        )

        self.assertEqual(
            encoded,
            bytes([0x12, 0xAB, 0xCD])
        )

    def test_encode_instruction_object(self):
        encoded = self.encoder.encode_instruction(
            CPU123Opcode.HALT,
            0,
            "HALT"
        )

        self.assertEqual(encoded.opcode, 0x01)
        self.assertEqual(encoded.operand, 0)
        self.assertEqual(encoded.word, 0x010000)
        self.assertEqual(encoded.hex, "010000")
        self.assertEqual(
            encoded.encoded_bytes,
            bytes([0x01, 0x00, 0x00])
        )

    def test_decode_instruction_word(self):
        opcode, operand = self.encoder.decode_word(
            0x12ABCD
        )

        self.assertEqual(opcode, 0x12)
        self.assertEqual(operand, 0xABCD)

    def test_encode_decode_round_trip(self):
        original_opcode = CPU123Opcode.ADD_I
        original_operand = 0x1230

        encoded = self.encoder.encode_word(
            original_opcode,
            original_operand
        )

        decoded_opcode, decoded_operand = (
            self.encoder.decode_word(encoded)
        )

        self.assertEqual(
            decoded_opcode,
            int(original_opcode)
        )

        self.assertEqual(
            decoded_operand,
            original_operand
        )

    def test_decode_multiple_instructions(self):
        data = bytes([
            0x01, 0x00, 0x00,
            0x10, 0x12, 0x30,
            0x50, 0x20, 0x00,
        ])

        decoded = self.encoder.decode_bytes(data)

        self.assertEqual(len(decoded), 3)

        self.assertEqual(
            decoded[0],
            (0x01, 0x0000)
        )

        self.assertEqual(
            decoded[1],
            (0x10, 0x1230)
        )

        self.assertEqual(
            decoded[2],
            (0x50, 0x2000)
        )

    def test_opcode_string_encoding(self):
        word = self.encoder.encode_word(
            "HALT",
            0
        )

        self.assertEqual(word, 0x010000)

    def test_opcode_integer_encoding(self):
        word = self.encoder.encode_word(
            0x01,
            0
        )

        self.assertEqual(word, 0x010000)

    def test_invalid_opcode_string(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                "INVALID_OPCODE",
                0
            )

    def test_opcode_out_of_range(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                0x100,
                0
            )

    def test_negative_opcode(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                -1,
                0
            )

    def test_operand_out_of_range(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                CPU123Opcode.HALT,
                0x10000
            )

    def test_negative_operand(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.encode_word(
                CPU123Opcode.HALT,
                -1
            )

    def test_invalid_word_decoding(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.decode_word(0x1000000)

    def test_negative_word_decoding(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.decode_word(-1)

    def test_invalid_byte_stream_length(self):
        with self.assertRaises(InstructionEncodingError):
            self.encoder.decode_bytes(
                bytes([0x01, 0x00])
            )


class TestBytecodeInstruction(unittest.TestCase):
    """Tests for individual bytecode instruction objects."""

    def test_instruction_encode(self):
        instruction = BytecodeInstruction(
            opcode=0x01,
            operand=0,
            mnemonic="HALT",
            address=0
        )

        self.assertEqual(
            instruction.encode(),
            bytes([0x01, 0x00, 0x00])
        )

    def test_instruction_word(self):
        instruction = BytecodeInstruction(
            opcode=0x12,
            operand=0xABCD
        )

        self.assertEqual(
            instruction.word,
            0x12ABCD
        )

    def test_instruction_hex(self):
        instruction = BytecodeInstruction(
            opcode=0x12,
            operand=0xABCD
        )

        self.assertEqual(
            instruction.hex,
            "12ABCD"
        )

    def test_invalid_instruction_opcode(self):
        instruction = BytecodeInstruction(
            opcode=0x100,
            operand=0
        )

        with self.assertRaises(BytecodeGenerationError):
            instruction.encode()

    def test_invalid_instruction_operand(self):
        instruction = BytecodeInstruction(
            opcode=0x01,
            operand=0x10000
        )

        with self.assertRaises(BytecodeGenerationError):
            instruction.encode()


class TestLabelResolution(unittest.TestCase):
    """Tests for CPU123 labels and jump destinations."""

    def setUp(self):
        self.resolver = LabelResolver()

    def test_resolve_single_label(self):
        instructions = [
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("START"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        result = self.resolver.resolve(instructions)

        self.assertEqual(
            result.labels["START"],
            1
        )

        self.assertEqual(
            result.instruction_count,
            2
        )

    def test_resolve_jump_target(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        result = self.resolver.resolve(instructions)

        self.assertEqual(
            result.labels["END"],
            2
        )

    def test_resolve_conditional_jump(self):
        instructions = [
            SelectedInstruction(
                "JUMP_IF_FALSE",
                (
                    MachineOperand.reg("R0", "BOOL"),
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        result = self.resolver.resolve(instructions)

        self.assertEqual(
            result.labels["END"],
            2
        )

    def test_undefined_label(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("MISSING"),
                )
            )
        ]

        with self.assertRaises(LabelResolutionError):
            self.resolver.resolve(instructions)

    def test_duplicate_label(self):
        instructions = [
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("START"),
                )
            ),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("START"),
                )
            ),
        ]

        with self.assertRaises(LabelResolutionError):
            self.resolver.resolve(instructions)

    def test_label_without_operand(self):
        instructions = [
            SelectedInstruction("LABEL")
        ]

        with self.assertRaises(LabelResolutionError):
            self.resolver.resolve(instructions)

    def test_jump_without_target(self):
        instructions = [
            SelectedInstruction("JUMP")
        ]

        with self.assertRaises(LabelResolutionError):
            self.resolver.resolve(instructions)

    def test_invalid_jump_target_kind(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.reg("R0"),
                )
            )
        ]

        with self.assertRaises(LabelResolutionError):
            self.resolver.resolve(instructions)

    def test_remove_label_instructions(self):
        instructions = [
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("START"),
                )
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        result = self.resolver.remove_label_instructions(
            instructions
        )

        self.assertEqual(
            [item.opcode for item in result],
            ["NOP", "HALT"]
        )

    def test_validate_valid_program(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        self.assertTrue(
            self.resolver.validate(instructions)
        )

    def test_get_label_address(self):
        instructions = [
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        result = self.resolver.resolve(instructions)

        self.assertEqual(
            self.resolver.get_label_address(
                "END",
                result
            ),
            1
        )

    def test_unknown_label_address(self):
        result = self.resolver.resolve([])

        with self.assertRaises(LabelResolutionError):
            result.get_address("UNKNOWN")


class TestBytecodeGeneration(unittest.TestCase):
    """Tests for the CPU123 bytecode generator."""

    def setUp(self):
        self.generator = BytecodeGenerator()

    @staticmethod
    def arithmetic_program():
        return [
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

    def test_generate_arithmetic_program(self):
        program = self.generator.generate(
            self.arithmetic_program()
        )

        self.assertIsInstance(
            program,
            BytecodeProgram
        )

        self.assertEqual(
            len(program.instructions),
            5
        )

    def test_generate_opcode_values(self):
        program = self.generator.generate(
            self.arithmetic_program()
        )

        opcodes = [
            item.opcode
            for item in program.instructions
        ]

        self.assertEqual(
            opcodes[0],
            int(CPU123Opcode.LOAD_CONST)
        )

        self.assertEqual(
            opcodes[2],
            int(CPU123Opcode.ADD_I)
        )

        self.assertEqual(
            opcodes[3],
            int(CPU123Opcode.PRINT_INT)
        )

        self.assertEqual(
            opcodes[4],
            int(CPU123Opcode.HALT)
        )

    def test_constant_pool(self):
        program = self.generator.generate(
            self.arithmetic_program()
        )

        self.assertEqual(
            program.constants,
            [
                ("INT", 10),
                ("INT", 20),
            ]
        )

    def test_constant_deduplication(self):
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
                    MachineOperand.imm(10, "INT"),
                ),
                "INT"
            ),
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            len(program.constants),
            1
        )

    def test_float_constant(self):
        instructions = [
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "FLOAT"),
                    MachineOperand.imm(3.14, "FLOAT"),
                ),
                "FLOAT"
            )
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            program.constants,
            [("FLOAT", 3.14)]
        )

    def test_boolean_constant(self):
        instructions = [
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "BOOL"),
                    MachineOperand.imm(True, "BOOL"),
                ),
                "BOOL"
            )
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            program.constants,
            [("BOOL", True)]
        )

    def test_symbol_pool(self):
        instructions = [
            SelectedInstruction(
                "LOAD_VAR",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.symbol("counter"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "STORE_VAR",
                (
                    MachineOperand.symbol("counter"),
                    MachineOperand.reg("R0", "INT"),
                ),
                "INT"
            ),
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            program.symbols,
            ["counter"]
        )

    def test_branch_encoding(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            len(program.instructions),
            3
        )

        self.assertEqual(
            program.instructions[0].operand,
            2
        )

    def test_conditional_branch_encoding(self):
        instructions = [
            SelectedInstruction(
                "JUMP_IF_FALSE",
                (
                    MachineOperand.reg("R0", "BOOL"),
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        program = self.generator.generate(instructions)

        self.assertEqual(
            program.instructions[0].opcode,
            int(CPU123Opcode.JUMP_IF_FALSE)
        )

        self.assertEqual(
            program.instructions[0].operand,
            0x0001
        )

    def test_undefined_branch_rejected(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("UNKNOWN"),
                )
            )
        ]

        with self.assertRaises(BytecodeGenerationError):
            self.generator.generate(instructions)

    def test_instruction_stream_size(self):
        program = self.generator.generate(
            self.arithmetic_program()
        )

        data = program.instruction_bytes()

        self.assertEqual(
            len(data),
            len(program.instructions) * 3
        )

    def test_empty_program(self):
        program = self.generator.generate([])

        self.assertEqual(
            len(program.instructions),
            0
        )

        self.assertEqual(
            program.instruction_bytes(),
            b""
        )


class TestBytecodeSerialization(unittest.TestCase):
    """Tests for complete executable image serialization."""

    def setUp(self):
        self.generator = BytecodeGenerator()

    def test_serialized_image_magic(self):
        instructions = [
            SelectedInstruction("HALT")
        ]

        program = self.generator.generate(instructions)
        image = program.to_bytes()

        self.assertTrue(
            image.startswith(b"CPU3")
        )

    def test_serialized_image_header(self):
        program = self.generator.generate([
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.imm(100, "INT"),
                ),
                "INT"
            ),
            SelectedInstruction("HALT"),
        ])

        image = program.to_bytes()

        header = struct.unpack(
            ">4sBHHH",
            image[:11]
        )

        magic, version, instruction_count, constant_count, symbol_count = header

        self.assertEqual(magic, b"CPU3")
        self.assertEqual(version, 1)
        self.assertEqual(instruction_count, 2)
        self.assertEqual(constant_count, 1)
        self.assertEqual(symbol_count, 0)

    def test_serialized_instruction_data(self):
        program = self.generator.generate([
            SelectedInstruction("HALT")
        ])

        image = program.to_bytes()

        instruction_data = image[11:14]

        self.assertEqual(
            instruction_data,
            bytes([0x01, 0x00, 0x00])
        )

    def test_integer_constant_serialization(self):
        program = self.generator.generate([
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "INT"),
                    MachineOperand.imm(123, "INT"),
                ),
                "INT"
            )
        ])

        image = program.to_bytes()

        self.assertGreater(
            len(image),
            11 + 3
        )

    def test_float_constant_serialization(self):
        program = self.generator.generate([
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "FLOAT"),
                    MachineOperand.imm(1.25, "FLOAT"),
                ),
                "FLOAT"
            )
        ])

        image = program.to_bytes()

        self.assertGreater(
            len(image),
            11 + 3
        )

    def test_string_constant_serialization(self):
        program = self.generator.generate([
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R0", "STRING"),
                    MachineOperand.imm("CPU123", "STRING"),
                ),
                "STRING"
            )
        ])

        image = program.to_bytes()

        self.assertIn(
            b"CPU123",
            image
        )


class TestMachineCodeGeneration(unittest.TestCase):
    """Tests for machine-code image creation."""

    def setUp(self):
        self.bytecode_generator = BytecodeGenerator()
        self.machine_generator = MachineCodeGenerator()

    def test_generate_machine_code(self):
        program = self.bytecode_generator.generate([
            SelectedInstruction("HALT")
        ])

        image = self.machine_generator.generate(program)

        self.assertEqual(
            image.data[:4],
            b"CPU3"
        )

    def test_machine_code_size(self):
        program = self.bytecode_generator.generate([
            SelectedInstruction("NOP"),
            SelectedInstruction("HALT"),
        ])

        image = self.machine_generator.generate(program)

        self.assertGreaterEqual(
            image.size_bytes,
            11 + 2 * 3
        )

    def test_machine_code_hex_dump(self):
        program = self.bytecode_generator.generate([
            SelectedInstruction("HALT")
        ])

        image = self.machine_generator.generate(program)

        self.assertIn(
            "010000",
            image.hex_dump
        )

    def test_instruction_words(self):
        program = self.bytecode_generator.generate([
            SelectedInstruction("HALT")
        ])

        image = self.machine_generator.generate(program)

        self.assertEqual(
            image.instruction_words,
            [0x010000]
        )

    def test_instruction_hex_list(self):
        program = self.bytecode_generator.generate([
            SelectedInstruction("HALT")
        ])

        image = self.machine_generator.generate(program)

        self.assertEqual(
            image.instruction_hex,
            ["010000"]
        )

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            self.machine_generator.generate(
                b"not a bytecode program"
            )


class TestHexGeneration(unittest.TestCase):
    """Tests for readable CPU123 hexadecimal output."""

    def setUp(self):
        self.hex_generator = HexGenerator()

    def test_generate_from_bytecode(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        result = self.hex_generator.generate(program)

        self.assertIn(
            "010000",
            result
        )

    def test_generate_plain_hex(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("NOP"),
            SelectedInstruction("HALT"),
        ])

        result = self.hex_generator.generate_plain_hex(
            program
        )

        self.assertEqual(
            result,
            "000000 010000"
        )

    def test_generate_from_raw_bytes(self):
        data = bytes([
            0x01, 0x00, 0x00,
            0x10, 0x12, 0x30,
        ])

        result = self.hex_generator.generate(data)

        self.assertIn("0000:", result)
        self.assertIn("010000", result)
        self.assertIn("0001:", result)
        self.assertIn("101230", result)

    def test_generate_from_machine_image(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        machine_image = MachineCodeGenerator().generate(
            program
        )

        result = self.hex_generator.generate(
            machine_image
        )

        self.assertIn(
            "010000",
            result
        )

    def test_generate_from_serialized_image(self):
        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        raw_image = program.to_bytes()

        result = self.hex_generator.generate(
            raw_image
        )

        self.assertIn(
            "010000",
            result
        )

    def test_generate_instruction_list(self):
        instructions = [
            BytecodeInstruction(
                0x01,
                0,
                "HALT",
                0
            ),
            BytecodeInstruction(
                0x00,
                0,
                "NOP",
                1
            ),
        ]

        result = self.hex_generator.generate(
            instructions
        )

        self.assertEqual(len(result.strip().splitlines()), 2)

    def test_generate_lowercase(self):
        generator = HexGenerator(
            uppercase=False
        )

        instruction = BytecodeInstruction(
            0xAB,
            0xCDEF,
            "TEST",
            0
        )

        result = generator.generate([
            instruction
        ])

        self.assertIn(
            "abcdef",
            result
        )

    def test_hide_address(self):
        generator = HexGenerator(
            show_address=False
        )

        instruction = BytecodeInstruction(
            0x01,
            0,
            "HALT",
            0
        )

        result = generator.generate([
            instruction
        ])

        self.assertNotIn(
            "0000:",
            result
        )

        self.assertIn(
            "010000",
            result
        )

    def test_hide_mnemonic(self):
        generator = HexGenerator(
            show_mnemonic=False
        )

        instruction = BytecodeInstruction(
            0x01,
            0,
            "HALT",
            0
        )

        result = generator.generate([
            instruction
        ])

        self.assertNotIn(
            "; HALT",
            result
        )

    def test_generate_raw_image_hex(self):
        data = bytes([
            0x01,
            0xAB,
            0xCD,
        ])

        result = self.hex_generator.generate_raw_image_hex(
            data
        )

        self.assertEqual(
            result,
            "01 AB CD"
        )

    def test_invalid_raw_byte_length(self):
        with self.assertRaises(HexGenerationError):
            self.hex_generator.generate(
                bytes([0x01, 0x02])
            )

    def test_empty_instruction_list(self):
        result = self.hex_generator.generate([])

        self.assertEqual(result, "")


class TestCPU123Integration(unittest.TestCase):
    """Integration tests connecting the encoding components."""

    def setUp(self):
        self.encoder = InstructionEncoder()
        self.resolver = LabelResolver()
        self.hex_generator = HexGenerator()
        self.bytecode_generator = BytecodeGenerator()
        self.machine_generator = MachineCodeGenerator()

    def test_complete_arithmetic_pipeline(self):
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

        # Generate bytecode.
        bytecode = self.bytecode_generator.generate(
            instructions
        )

        # Generate machine-code image.
        image = self.machine_generator.generate(
            bytecode
        )

        # Generate readable hex.
        hex_output = self.hex_generator.generate(
            image
        )

        self.assertEqual(
            len(bytecode.instructions),
            5
        )

        self.assertGreater(
            len(image.data),
            0
        )

        self.assertIn(
            "010000",
            hex_output
        )

    def test_complete_branch_pipeline(self):
        instructions = [
            SelectedInstruction(
                "JUMP_IF_FALSE",
                (
                    MachineOperand.reg("R0", "BOOL"),
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction(
                "LOAD_CONST",
                (
                    MachineOperand.reg("R1", "INT"),
                    MachineOperand.imm(100, "INT"),
                ),
                "INT"
            ),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("END"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        # Resolve labels.
        result = self.resolver.resolve(instructions)

        self.assertEqual(
            result.labels["END"],
            2
        )

        # Encode the complete program.
        bytecode = self.encoder.encode_program(
            instructions
        )

        self.assertEqual(
            bytecode.instructions[0].opcode,
            int(CPU123Opcode.JUMP_IF_FALSE)
        )

        # Convert to hexadecimal.
        hex_output = self.hex_generator.generate(
            bytecode
        )

        self.assertIn(
            "410002",
            hex_output
        )

    def test_instruction_encoder_program_bytes(self):
        instructions = [
            SelectedInstruction("NOP"),
            SelectedInstruction("HALT"),
        ]

        raw = self.encoder.encode_program_bytes(
            instructions
        )

        self.assertEqual(
            len(raw),
            6
        )

        self.assertEqual(
            raw,
            bytes([
                0x00, 0x00, 0x00,
                0x01, 0x00, 0x00,
            ])
        )

    def test_complete_executable_encoding(self):
        instructions = [
            SelectedInstruction("NOP"),
            SelectedInstruction("HALT"),
        ]

        executable = self.encoder.encode_executable(
            instructions
        )

        self.assertTrue(
            executable.startswith(b"CPU3")
        )

    def test_label_and_machine_address_consistency(self):
        instructions = [
            SelectedInstruction(
                "JUMP",
                (
                    MachineOperand.label("TARGET"),
                )
            ),
            SelectedInstruction("NOP"),
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("TARGET"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        label_data = self.resolver.resolve(
            instructions
        )

        bytecode = self.encoder.encode_program(
            instructions
        )

        self.assertEqual(
            label_data.labels["TARGET"],
            bytecode.instructions[0].operand
        )

    def test_opcode_table_values_fit_eight_bits(self):
        for opcode in CPU123Opcode:
            self.assertGreaterEqual(int(opcode), 0)
            self.assertLessEqual(int(opcode), 0xFF)


class TestStandaloneEncodingFunctions(unittest.TestCase):
    """Tests for convenience helper functions."""

    def test_standalone_encoder(self):
        from backend.instruction_encoder import (
            encode_cpu123_instruction,
        )

        data = encode_cpu123_instruction(
            CPU123Opcode.HALT,
            0
        )

        self.assertEqual(
            data,
            bytes([0x01, 0x00, 0x00])
        )

    def test_standalone_hex_generator(self):
        from backend.hex_generator import (
            generate_cpu123_hex,
        )

        program = BytecodeGenerator().generate([
            SelectedInstruction("HALT")
        ])

        result = generate_cpu123_hex(program)

        self.assertIn(
            "010000",
            result
        )

    def test_standalone_label_resolver(self):
        from backend.label_resolver import (
            resolve_labels,
        )

        instructions = [
            SelectedInstruction(
                "LABEL",
                (
                    MachineOperand.label("START"),
                )
            ),
            SelectedInstruction("HALT"),
        ]

        labels = resolve_labels(instructions)

        self.assertEqual(
            labels["START"],
            0
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
