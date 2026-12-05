"""CPU123 DSP circular sample buffer."""

from __future__ import annotations

from typing import Generic, TypeVar


T = TypeVar("T")


class CircularBufferError(RuntimeError):
    """Circular buffer operation error."""


class CircularBuffer(Generic[T]):
    """Fixed-capacity circular buffer.

    Delay convention:
        read_delay(0) -> most recently written sample
        read_delay(1) -> previous sample
        read_delay(2) -> two samples ago

    Unavailable historical samples return the configured default value.
    """

    def __init__(
        self,
        capacity: int,
        default_value: T = 0,
    ) -> None:
        capacity = int(capacity)

        if capacity <= 0:
            raise ValueError(
                "Circular buffer capacity must be positive"
            )

        if capacity > 65536:
            raise ValueError(
                "Circular buffer capacity is too large"
            )

        self.capacity = capacity
        self.default_value = default_value

        self.buffer: list[T] = [
            default_value for _ in range(capacity)
        ]

        # Index where the next sample will be written.
        self.write_index = 0

        self.count = 0
        self.total_writes = 0

    def write(self, value: T) -> None:
        """Write a sample and advance the circular pointer."""

        self.buffer[self.write_index] = value

        self.write_index = (
            self.write_index + 1
        ) % self.capacity

        self.count = min(
            self.count + 1,
            self.capacity
        )

        self.total_writes += 1

    def append(self, value: T) -> None:
        self.write(value)

    def read_delay(self, delay: int = 0) -> T:
        """Read a sample relative to the newest sample."""

        delay = int(delay)

        if delay < 0:
            raise CircularBufferError(
                "Delay cannot be negative"
            )

        if delay >= self.count:
            return self.default_value

        index = (
            self.write_index - 1 - delay
        ) % self.capacity

        return self.buffer[index]

    def read_index(self, index: int) -> T:
        """Read an absolute physical buffer location."""

        index = int(index)

        if not 0 <= index < self.capacity:
            raise CircularBufferError(
                f"Buffer index out of range: {index}"
            )

        return self.buffer[index]

    def latest(self) -> T:
        return self.read_delay(0)

    def oldest(self) -> T:
        if self.count == 0:
            return self.default_value

        return self.read_delay(self.count - 1)

    def history(self) -> list[T]:
        """Return samples from newest to oldest."""

        return [
            self.read_delay(delay)
            for delay in range(self.count)
        ]

    def chronological(self) -> list[T]:
        """Return samples from oldest to newest."""

        return list(reversed(self.history()))

    def is_empty(self) -> bool:
        return self.count == 0

    def is_full(self) -> bool:
        return self.count == self.capacity

    def clear(self) -> None:
        """Clear the buffer and reset the write pointer."""

        self.buffer = [
            self.default_value
            for _ in range(self.capacity)
        ]

        self.write_index = 0
        self.count = 0

    def reset(self) -> None:
        self.clear()
        self.total_writes = 0

    def resize(self, new_capacity: int) -> None:
        """Resize while keeping the newest available samples."""

        new_capacity = int(new_capacity)

        if new_capacity <= 0:
            raise ValueError(
                "New capacity must be positive"
            )

        previous = self.history()

        self.capacity = new_capacity

        self.buffer = [
            self.default_value
            for _ in range(new_capacity)
        ]

        self.write_index = 0
        self.count = 0

        # Preserve recent samples, oldest to newest.
        for value in reversed(previous[:new_capacity]):
            self.write(value)

    def snapshot(self) -> dict:
        return {
            "capacity": self.capacity,
            "count": self.count,
            "write_index": self.write_index,
            "total_writes": self.total_writes,
            "history_newest_first": self.history(),
        }

    def __len__(self) -> int:
        return self.count

    def __iter__(self):
        return iter(self.chronological())

    def __repr__(self) -> str:
        return (
            f"CircularBuffer(capacity={self.capacity}, "
            f"history={self.history()})"
        )


DSPCircularBuffer = CircularBuffer