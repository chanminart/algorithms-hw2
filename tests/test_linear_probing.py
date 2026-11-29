import unittest

from src.linear_probing import LinearProbingHashTable


class LinearProbingHashTableTests(unittest.TestCase):
    def test_search_counts_probes_and_wraps_from_last_slot_to_zero(self):
        table = LinearProbingHashTable(capacity=5, max_load=None)
        table.put("h", 1)
        table.put("m", 2)

        self.assertEqual(table.hash_key("h"), 4)
        self.assertEqual(table.hash_key("m"), 4)
        self.assertEqual(table.slots[4], ("h", 1))
        self.assertEqual(table.slots[0], ("m", 2))
        self.assertEqual(table.search("m"), (True, 2, 2))
        self.assertEqual(table.search("x"), (False, None, 2))

    def test_full_fixed_table_counts_every_probe_and_rejects_another_insert(self):
        table = LinearProbingHashTable(capacity=3, max_load=None)
        for key in ("a", "b", "c"):
            table.put(key, key)

        self.assertEqual(table.search("missing"), (False, None, 3))
        with self.assertRaises(OverflowError):
            table.put("another", "value")
        with self.assertRaises(KeyError):
            table.get("missing")

    def test_put_updates_existing_key_and_resize_preserves_values(self):
        table = LinearProbingHashTable(capacity=2)
        table.put("a", 1)
        table.put("a", 2)
        table.put("b", 3)

        self.assertEqual(table.get("a"), 2)
        self.assertEqual(table.get("b"), 3)
        self.assertEqual(table.size, 2)
        self.assertEqual(table.capacity, 4)


if __name__ == "__main__":
    unittest.main()
