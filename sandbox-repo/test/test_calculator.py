"""
Uses the standard-library unittest module on purpose -- zero pip installs
needed to run this demo. Run with:

    python -m unittest discover -s tests -v

from inside sandbox_repo/.
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from calculator import add, subtract, multiply, divide, average


class TestCalculator(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_subtract(self):
        self.assertEqual(subtract(5, 3), 2)

    def test_multiply(self):
        self.assertEqual(multiply(4, 3), 12)

    def test_divide(self):
        # Fails against the current implementation (integer division)
        self.assertEqual(divide(7, 2), 3.5)

    def test_average(self):
        self.assertEqual(average([1, 2, 3, 4]), 2.5)

    def test_average_empty_raises(self):
        with self.assertRaises(ValueError):
            average([])


if __name__ == "__main__":
    unittest.main()
