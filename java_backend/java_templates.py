"""Java source templates for the CPU123 compiler."""

from __future__ import annotations

import re
from dataclasses import dataclass


class JavaTemplateError(ValueError):
    """Raised when a Java template cannot be rendered."""


def sanitize_java_identifier(name: str) -> str:
    """Convert a string into a valid Java identifier."""
    value = re.sub(r"[^A-Za-z0-9_$]", "_", str(name))

    if not value:
        value = "CPU123Program"

    if value[0].isdigit():
        value = "_" + value

    keywords = {
        "abstract", "assert", "boolean", "break", "byte",
        "case", "catch", "char", "class", "const",
        "continue", "default", "do", "double", "else",
        "enum", "extends", "final", "finally", "float",
        "for", "goto", "if", "implements", "import",
        "instanceof", "int", "interface", "long", "native",
        "new", "package", "private", "protected", "public",
        "return", "short", "static", "strictfp", "super",
        "switch", "synchronized", "this", "throw", "throws",
        "transient", "try", "void", "volatile", "while",
        "true", "false", "null", "_",
    }

    if value in keywords:
        value += "_"

    return value


@dataclass
class JavaTemplateConfig:
    class_name: str = "Program"
    package_name: str | None = None
    include_main: bool = True
    include_comments: bool = True


JAVA_RUNTIME_HELPERS = r'''
    private static double number(Object value) {
        if (value == null) return 0.0;
        if (value instanceof Boolean) return (Boolean) value ? 1.0 : 0.0;
        if (value instanceof Number) return ((Number) value).doubleValue();
        if (value instanceof String) return Double.parseDouble((String) value);
        throw new IllegalArgumentException("Cannot convert value to number: " + value);
    }

    private static long integer(Object value) {
        if (value == null) return 0L;
        if (value instanceof Boolean) return (Boolean) value ? 1L : 0L;
        if (value instanceof Number) return ((Number) value).longValue();
        if (value instanceof String) return Long.parseLong((String) value);
        throw new IllegalArgumentException("Cannot convert value to integer: " + value);
    }

    private static boolean isFloating(Object a, Object b) {
        return a instanceof Float || a instanceof Double || b instanceof Float || b instanceof Double;
    }

    private static Object add(Object a, Object b) {
        if (a instanceof String || b instanceof String) return String.valueOf(a) + String.valueOf(b);
        if (isFloating(a, b)) return number(a) + number(b);
        return integer(a) + integer(b);
    }

    private static Object sub(Object a, Object b) {
        if (isFloating(a, b)) return number(a) - number(b);
        return integer(a) - integer(b);
    }

    private static Object mul(Object a, Object b) {
        if (isFloating(a, b)) return number(a) * number(b);
        return integer(a) * integer(b);
    }

    private static Object div(Object a, Object b) {
        double divisor = number(b);
        if (divisor == 0.0) throw new ArithmeticException("Division by zero");
        return number(a) / divisor;
    }

    private static Object integerDiv(Object a, Object b) {
        long divisor = integer(b);
        if (divisor == 0L) throw new ArithmeticException("Division by zero");
        return integer(a) / divisor;
    }

    private static Object floorDiv(Object a, Object b) {
        if (isFloating(a, b)) {
            double divisor = number(b);
            if (divisor == 0.0) throw new ArithmeticException("Division by zero");
            return Math.floor(number(a) / divisor);
        }
        long divisor = integer(b);
        if (divisor == 0L) throw new ArithmeticException("Division by zero");
        return Math.floorDiv(integer(a), divisor);
    }

    private static Object mod(Object a, Object b) {
        if (isFloating(a, b)) {
            double divisor = number(b);
            if (divisor == 0.0) throw new ArithmeticException("Modulo by zero");
            double result = number(a) % divisor;
            if (result != 0.0 && ((result < 0.0) != (divisor < 0.0))) result += divisor;
            return result;
        }
        long left = integer(a), right = integer(b);
        if (right == 0L) throw new ArithmeticException("Modulo by zero");
        long result = left % right;
        if (result != 0L && ((result < 0L) != (right < 0L))) result += right;
        return result;
    }

    private static Object power(Object a, Object b) {
        return Math.pow(number(a), number(b));
    }

    private static Object negate(Object value) {
        if (value instanceof Float || value instanceof Double) return -number(value);
        return -integer(value);
    }

    private static Object positive(Object value) {
        if (value instanceof Float || value instanceof Double) return number(value);
        return integer(value);
    }

    private static boolean truth(Object value) {
        if (value == null) return false;
        if (value instanceof Boolean) return (Boolean) value;
        if (value instanceof Number) return number(value) != 0.0;
        if (value instanceof String) return !((String) value).isEmpty();
        return true;
    }

    private static Object logicalAnd(Object a, Object b) {
        return truth(a) && truth(b);
    }

    private static Object logicalOr(Object a, Object b) {
        return truth(a) || truth(b);
    }

    private static Object logicalNot(Object value) {
        return !truth(value);
    }

    private static boolean equal(Object a, Object b) {
        if (a instanceof Number && b instanceof Number) {
            return Double.compare(number(a), number(b)) == 0;
        }
        return java.util.Objects.equals(a, b);
    }

    private static Object cmpEq(Object a, Object b) {
        return equal(a, b);
    }

    private static Object cmpNe(Object a, Object b) {
        return !equal(a, b);
    }

    private static Object cmpLt(Object a, Object b) {
        if (a instanceof String && b instanceof String) {
            return ((String) a).compareTo((String) b) < 0;
        }
        return number(a) < number(b);
    }

    private static Object cmpLe(Object a, Object b) {
        if (a instanceof String && b instanceof String) {
            return ((String) a).compareTo((String) b) <= 0;
        }
        return number(a) <= number(b);
    }

    private static Object cmpGt(Object a, Object b) {
        if (a instanceof String && b instanceof String) {
            return ((String) a).compareTo((String) b) > 0;
        }
        return number(a) > number(b);
    }

    private static Object cmpGe(Object a, Object b) {
        if (a instanceof String && b instanceof String) {
            return ((String) a).compareTo((String) b) >= 0;
        }
        return number(a) >= number(b);
    }

    private static Object bitAnd(Object a, Object b) {
        return integer(a) & integer(b);
    }

    private static Object bitOr(Object a, Object b) {
        return integer(a) | integer(b);
    }

    private static Object bitXor(Object a, Object b) {
        return integer(a) ^ integer(b);
    }

    private static Object bitNot(Object value) {
        return ~integer(value);
    }

    private static Object shiftLeft(Object a, Object b) {
        long shift = integer(b);
        if (shift < 0 || shift > 63) {
            throw new IllegalArgumentException("Invalid shift amount");
        }
        return integer(a) << (int) shift;
    }

    private static Object shiftRight(Object a, Object b) {
        long shift = integer(b);
        if (shift < 0 || shift > 63) {
            throw new IllegalArgumentException("Invalid shift amount");
        }
        return integer(a) >> (int) shift;
    }

    private static Object intToFloat(Object value) {
        return (double) integer(value);
    }

    private static Object floatToInt(Object value) {
        return (long) number(value);
    }

    private static Object printValue(Object value) {
        System.out.println(value);
        return value;
    }
'''


class JavaTemplates:
    """Render a complete Java program from generated switch cases."""

    @staticmethod
    def render(
        case_blocks: str,
        instruction_count: int,
        config: JavaTemplateConfig | None = None,
    ) -> str:

        config = config or JavaTemplateConfig()

        class_name = sanitize_java_identifier(config.class_name)

        lines: list[str] = []

        if config.package_name:
            parts = config.package_name.split(".")

            if not all(
                sanitize_java_identifier(part) == part
                for part in parts
            ):
                raise JavaTemplateError(
                    "Package name contains an invalid Java identifier"
                )

            lines.extend([
                f"package {config.package_name};",
                "",
            ])

        lines.extend([
            "import java.util.HashMap;",
            "import java.util.Map;",
            "",
            f"public final class {class_name} {{",
            "",
            f"    private {class_name}() {{",
            "    }",
            "",
            JAVA_RUNTIME_HELPERS,
            "",
            "    public static Object run() {",
            "        Map<String, Object> values = new HashMap<>();",
            "        int pc = 0;",
            "",
            f"        while (pc >= 0 && pc < {instruction_count}) {{",
            "            switch (pc) {",
            case_blocks,
            "                default:",
            f"                    pc = {instruction_count};",
            "                    break;",
            "            }",
            "        }",
            "",
            "        return null;",
            "    }",
        ])

        if config.include_main:
            lines.extend([
                "",
                "    public static void main(String[] args) {",
                "        try {",
                "            run();",
                "        } catch (RuntimeException error) {",
                '            System.err.println("CPU123 execution error: " + error.getMessage());',
                "            throw error;",
                "        }",
                "    }",
            ])

        lines.extend([
            "",
            "}",
            "",
        ])

        return "\n".join(lines)

    @staticmethod
    def render_case(index: int, body: str) -> str:

        indented_body = "\n".join(
            "                    " + line
            for line in body.splitlines()
        )

        if not indented_body.strip():
            indented_body = "                    // No operation"

        return (
            f"                case {index}: {{\n"
            f"{indented_body}\n"
            f"                    break;\n"
            f"                }}"
        )