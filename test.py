import math
import unittest

from main import calculate_pi


class TestCalculatePi(unittest.TestCase):
    def test_default_is_five_digits(self):
        self.assertEqual(calculate_pi(), 3.14159)

    def test_explicit_five_digits(self):
        self.assertEqual(calculate_pi(5), 3.14159)

    def test_matches_math_pi_rounded(self):
        self.assertEqual(calculate_pi(5), round(math.pi, 5))

    def test_other_precisions(self):
        self.assertEqual(calculate_pi(0), 3.0)
        self.assertEqual(calculate_pi(2), 3.14)
        self.assertEqual(calculate_pi(10), 3.1415926536)

    def test_negative_digits_raises(self):
        with self.assertRaises(ValueError):
            calculate_pi(-1)


if __name__ == "__main__":
    unittest.main()
