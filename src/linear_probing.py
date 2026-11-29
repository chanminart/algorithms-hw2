"""A string-keyed hash table using linear probing and Horner hashing."""

from collections.abc import Iterator
from math import isfinite
from typing import Generic, TypeVar

V = TypeVar("V")


class LinearProbingHashTable(Generic[V]):
    """Store values in an open-addressed table using linear probing."""

    def __init__(
        self,
        capacity: int = 8,
        *,
        auto_resize: bool = True,
        max_load: float | None = 0.75,
    ):
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise TypeError("capacity must be an integer")
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if not isinstance(auto_resize, bool):
            raise TypeError("auto_resize must be a bool")
        if max_load is not None:
            if isinstance(max_load, bool) or not isinstance(max_load, (int, float)):
                raise TypeError("max_load must be a positive number or None")
            if max_load <= 0 or (
                isinstance(max_load, float) and not isfinite(max_load)
            ):
                raise ValueError("max_load must be a positive finite number or None")

        self.capacity = capacity
        self.max_load = max_load if auto_resize else None
        self.auto_resize = self.max_load is not None
        self.size = 0
        self.slots: list[tuple[str, V] | None] = [None] * capacity

    @property
    def load_factor(self) -> float:
        return self.size / self.capacity

    def hash_steps(self, key: str) -> tuple[tuple[str, int, int], ...]:
        """Return (character, prior hash, updated hash) for each key character."""
        self._validate_key(key)
        current = 0
        steps = []
        for character in key:
            previous = current
            current = (31 * current + ord(character)) % self.capacity
            steps.append((character, previous, current))
        return tuple(steps)

    def hash_key(self, key: str) -> int:
        """Return the initial slot produced by the specified Horner hash."""
        steps = self.hash_steps(key)
        return steps[-1][2] if steps else 0

    def search(self, key: str) -> tuple[bool, V | None, int]:
        """Return whether a key exists, its value, and slots examined."""
        index, probes = self._find_index(key)
        if index is None:
            return False, None, probes
        entry = self.slots[index]
        if entry is None:
            raise RuntimeError("located key has no stored value")
        return True, entry[1], probes

    def get(self, key: str) -> V:
        """Return a value, raising KeyError when the key is absent."""
        index, _ = self._find_index(key)
        if index is None:
            raise KeyError(key)
        entry = self.slots[index]
        if entry is None:
            raise RuntimeError("located key has no stored value")
        return entry[1]

    def put(self, key: str, value: V) -> None:
        """Insert or replace a value for a string key."""
        self._validate_key(key)
        start = self.hash_key(key)
        for probe in range(self.capacity):
            index = (start + probe) % self.capacity
            entry = self.slots[index]
            if entry is not None and entry[0] == key:
                self.slots[index] = (key, value)
                return
            if entry is None:
                self.slots[index] = (key, value)
                self.size += 1
                if self.max_load is not None and self.load_factor > self.max_load:
                    self._resize()
                return

        if self.max_load is None:
            raise OverflowError("hash table is full")
        self._resize()
        self.put(key, value)

    def items(self) -> Iterator[tuple[str, V]]:
        """Iterate over key/value pairs in slot order."""
        for entry in self.slots:
            if entry is not None:
                yield entry

    def _find_index(self, key: str) -> tuple[int | None, int]:
        self._validate_key(key)
        start = self.hash_key(key)
        for probes in range(1, self.capacity + 1):
            index = (start + probes - 1) % self.capacity
            entry = self.slots[index]
            if entry is None:
                return None, probes
            if entry[0] == key:
                return index, probes
        return None, self.capacity

    def _resize(self) -> None:
        old_slots = self.slots
        self.capacity *= 2
        self.slots = [None] * self.capacity
        for entry in old_slots:
            if entry is not None:
                self._insert_without_resize(entry)

    def _insert_without_resize(self, entry: tuple[str, V]) -> None:
        key = entry[0]
        start = self.hash_key(key)
        for probe in range(self.capacity):
            index = (start + probe) % self.capacity
            if self.slots[index] is None:
                self.slots[index] = entry
                return
        raise RuntimeError("resized hash table has no empty slot")

    @staticmethod
    def _validate_key(key: str) -> None:
        if not isinstance(key, str):
            raise TypeError("key must be a string")
