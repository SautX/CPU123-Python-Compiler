
"""
CPU123 Compiler Configuration

Central configuration for:
    Compiler settings
    CPU architecture
    Instruction encoding
    Register organization
    Output directories
"""

from pathlib import Path


# ==========================================================
# PROJECT CONFIGURATION
# ==========================================================

PROJECT_NAME = "CPU123 Python Compiler"

VERSION = "1.0.0"

AUTHOR = "CPU123 Development Team"

DESCRIPTION = (
    "Python to CPU123 Assembly and Machine Code Compiler"
)


# ==========================================================
# PROJECT PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "output"

ASSEMBLY_DIR = OUTPUT_DIR / "assembly"

MACHINE_CODE_DIR = OUTPUT_DIR / "machine_code"

JAVA_DIR = OUTPUT_DIR / "java"

LOG_DIR = OUTPUT_DIR / "execution_logs"

EXAMPLES_DIR = BASE_DIR / "examples"

DOCUMENTATION_DIR = BASE_DIR / "documentation"


# ==========================================================
# CPU123 PROCESSOR SPECIFICATIONS
# ==========================================================

CPU_NAME = "CPU123"

DATA_WIDTH = 32

INSTRUCTION_WIDTH = 32

ADDRESS_WIDTH = 24

ALU_WIDTH = 32

REGISTER_WIDTH = 32

REGISTER_COUNT = 32

PROGRAM_COUNTER_WIDTH = 24

STACK_POINTER_WIDTH = 24

DSP_ACCUMULATOR_WIDTH = 64


# ==========================================================
# INSTRUCTION FORMAT
# ==========================================================

INSTRUCTION_FORMAT = {
    "D_A": {
        "start": 31,
        "end": 31,
        "width": 1
    },

    "MODE": {
        "start": 29,
        "end": 30,
        "width": 2
    },

    "GROUP": {
        "start": 26,
        "end": 28,
        "width": 3
    },

    "OP": {
        "start": 24,
        "end": 25,
        "width": 2
    },

    "OPERAND": {
        "start": 0,
        "end": 23,
        "width": 24
    }
}


# ==========================================================
# ADDRESSING MODES
# ==========================================================

ADDRESSING_MODES = {
    "DIRECT": 0b00,
    "REGISTER": 0b01,
    "IMMEDIATE": 0b10,
    "INDIRECT": 0b11,
}


# ==========================================================
# INSTRUCTION GROUPS
# ==========================================================

INSTRUCTION_GROUPS = {
    "ARITHMETIC": 0b000,
    "LOGICAL": 0b001,
    "TRANSFER": 0b010,
    "MANIPULATION": 0b011,
    "BITWISE": 0b100,
    "SUBROUTINE_CONTROL": 0b101,
    "CONDITIONAL_BRANCH": 0b110,
    "DSP": 0b111,
}


# ==========================================================
# PROCESSOR MEMORY CONFIGURATION
# ==========================================================

PROGRAM_MEMORY_WORDS = 32

DATA_MEMORY_WORDS = 32

MEMORY_WORD_WIDTH = 32

# Architectural address width is 24 bits.
# Demonstration memory capacity is currently 32 words.


# ==========================================================
# REGISTER CONFIGURATION
# ==========================================================

GENERAL_PURPOSE_REGISTER_COUNT = 32

SPECIAL_REGISTERS = {
    "PC": 24,
    "SP": 24,
    "PMAR": 24,
    "DMAR": 24,
    "IR": 32,
    "ACC": 64,
}


# ==========================================================
# DSP CONFIGURATION
# ==========================================================

DSP_ACCUMULATOR_SIZE = 64

DSP_SUPPORTED_OPERATIONS = [
    "MAC",
    "MACR",
    "MACI",
    "MAC_INDIRECT",
    "BARREL_LSL",
    "BARREL_LSR",
    "BARREL_ASR",
    "BARREL_ROR",
    "BITREV",
    "CIRBASE",
    "CIRCLEN",
    "CIRCLOAD",
    "CIRCSTORE",
    "LOOPSTART",
    "LOOPEND",
    "LOOPCOUNT",
    "ACCLOAD",
    "ACCLOW",
    "ACCHI",
    "LOOPCTRL",
]


# ==========================================================
# ANALOG CONFIGURATION
# ==========================================================

ANALOG_OPERATIONS = [
    "ANALOG_ADD",
    "ANALOG_SUB",
    "ANALOG_MUL",
    "ANALOG_DIV",
    "INTEGRATION",
    "DIFFERENTIATION",
    "LOG",
    "ANTILOG",
]


# ==========================================================
# COMPILER CONFIGURATION
# ==========================================================

DEFAULT_SOURCE_ENCODING = "utf-8"

DEFAULT_OUTPUT_FORMAT = "hex"

SUPPORTED_OUTPUT_FORMATS = [
    "asm",
    "hex",
    "bin",
    "java",
]

ENABLE_OPTIMIZATION = True

ENABLE_DEBUG = False

ENABLE_SOURCE_VALIDATION = True


# ==========================================================
# OUTPUT FILE EXTENSIONS
# ==========================================================

OUTPUT_EXTENSIONS = {
    "assembly": ".asm",
    "machine_code": ".hex",
    "binary": ".bin",
    "java": ".java",
    "log": ".log",
}


# ==========================================================
# COMPILER ERROR CODES
# ==========================================================

ERROR_CODES = {
    "E001": "Input file not found",
    "E002": "Invalid Python syntax",
    "E003": "Unsupported Python operation",
    "E004": "Unsupported data type",
    "E005": "Instruction encoding error",
    "E006": "Register allocation error",
    "E007": "Memory address out of range",
    "E008": "Invalid CPU123 instruction",
    "E009": "Compilation error",
    "E010": "Runtime execution error",
}
