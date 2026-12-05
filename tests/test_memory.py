"""CPU123 memory subsystem tests."""

import unittest

from cpu123.memory import (
    Memory,
    MemoryErrorCPU123,
)


class TestCPU123Memory(unittest.TestCase):

    def setUp(self):
        self.memory = Memory(1024)

    def test_memory_creation(self):
        self.assertEqual(
            self.memory.size,
            1024
        )

    def test_initial_memory_value(self):
        self.assertEqual(
            self.memory.read(0),
            0
        )

    def test_memory_write(self):
        self.memory.write(10, 100)

        self.assertEqual(
            self.memory.read(10),
            100
        )

    def test_memory_overwrite(self):
        self.memory.write(10, 100)
        self.memory.write(10, 200)

        self.assertEqual(
            self.memory.read(10),
            200
        )

    def test_multiple_memory_locations(self):
        for address in range(10):
            self.memory.write(
                address,
                address * 10
            )

        for address in range(10):
            self.assertEqual(
                self.memory.read(address),
                address * 10
            )

    def test_memory_boundary_first(self):
        self.memory.write(0, 123)

        self.assertEqual(
            self.memory.read(0),
            123
        )

    def test_memory_boundary_last(self):
        self.memory.write(1023, 456)

        self.assertEqual(
            self.memory.read(1023),
            456
        )

    def test_invalid_negative_address(self):
        with self.assertRaises(MemoryErrorCPU123):
            self.memory.read(-1)

    def test_invalid_high_address(self):
        with self.assertRaises(MemoryErrorCPU123):
            self.memory.read(1024)

    def test_write_invalid_address(self):
        with self.assertRaises(MemoryErrorCPU123):
            self.memory.write(1024, 100)

    # Named variables

    def test_variable_write(self):
        self.memory.write_variable("counter", 10)

        self.assertEqual(
            self.memory.read_variable("counter"),
            10
        )

    def test_variable_update(self):
        self.memory.write_variable("counter", 10)
        self.memory.write_variable("counter", 20)

        self.assertEqual(
            self.memory.read_variable("counter"),
            20
        )

    def test_multiple_variables(self):
        self.memory.write_variable("a", 10)
        self.memory.write_variable("b", 20)

        self.assertEqual(
            self.memory.read_variable("a"),
            10
        )

        self.assertEqual(
            self.memory.read_variable("b"),
            20
        )

    def test_uninitialized_variable(self):
        self.assertEqual(
            self.memory.read_variable("unknown"),
            0
        )

    def test_delete_variable(self):
        self.memory.write_variable("x", 100)

        self.memory.delete_variable("x")

        self.assertNotIn(
            "x",
            self.memory.dump_variables()
        )

    def test_variable_snapshot(self):
        self.memory.write_variable("x", 10)

        snapshot = self.memory.dump_variables()

        self.assertEqual(
            snapshot["x"],
            10
        )

    # Stack

    def test_stack_write(self):
        self.memory.write_stack(0, 100)

        self.assertEqual(
            self.memory.read_stack(0),
            100
        )

    def test_stack_update(self):
        self.memory.write_stack(0, 100)
        self.memory.write_stack(0, 200)

        self.assertEqual(
            self.memory.read_stack(0),
            200
        )

    def test_multiple_stack_slots(self):
        self.memory.write_stack(0, 10)
        self.memory.write_stack(1, 20)
        self.memory.write_stack(2, 30)

        self.assertEqual(
            self.memory.read_stack(0),
            10
        )

        self.assertEqual(
            self.memory.read_stack(1),
            20
        )

        self.assertEqual(
            self.memory.read_stack(2),
            30
        )

    def test_uninitialized_stack_slot(self):
        self.assertEqual(
            self.memory.read_stack(100),
            0
        )

    def test_invalid_negative_stack_slot(self):
        with self.assertRaises(MemoryErrorCPU123):
            self.memory.read_stack(-1)

    def test_invalid_stack_slot(self):
        with self.assertRaises(MemoryErrorCPU123):
            self.memory.read_stack(4096)

    def test_stack_dump(self):
        self.memory.write_stack(0, 10)
        self.memory.write_stack(1, 20)

        snapshot = self.memory.dump_stack()

        self.assertEqual(snapshot[0], 10)
        self.assertEqual(snapshot[1], 20)

    def test_clear_stack(self):
        self.memory.write_stack(0, 100)

        self.memory.clear_stack()

        self.assertEqual(
            self.memory.read_stack(0),
            0
        )

    # Reset and dump

    def test_memory_reset(self):
        self.memory.write(5, 100)
        self.memory.write_variable("x", 200)
        self.memory.write_stack(0, 300)

        self.memory.reset()

        self.assertEqual(self.memory.read(5), 0)
        self.assertEqual(self.memory.read_variable("x"), 0)
        self.assertEqual(self.memory.read_stack(0), 0)

    def test_memory_dump(self):
        self.memory.write(0, 10)
        self.memory.write(1, 20)
        self.memory.write(2, 30)

        result = self.memory.dump_data(0, 3)

        self.assertEqual(
            result,
            [10, 20, 30]
        )

    def test_invalid_memory_size(self):
        with self.assertRaises(ValueError):
            Memory(0)


if __name__ == "__main__":
    unittest.main(verbosity=2)