import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable
from src.shortener import URLShortener


class URLShortenerTableSelectionTests(unittest.TestCase):
    def test_shortener_behaves_the_same_with_both_table_implementations(self):
        for table_type in (HashTable, LinearProbingHashTable):
            with self.subTest(table_type=table_type.__name__):
                shortener = URLShortener(table_type)
                url = "https://example.com/a"

                self.assertEqual(shortener.shorten(url), "0")
                self.assertEqual(shortener.shorten(url), "0")
                self.assertEqual(shortener.shorten("https://example.com/b"), "1")
                self.assertEqual(shortener.expand("0"), url)


if __name__ == "__main__":
    unittest.main()
