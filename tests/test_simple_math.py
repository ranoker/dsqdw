import unittest

from tools.simple_math import simple_math


class SimpleMathTests(unittest.TestCase):
    def test_arithmetic_expression(self):
        self.assertEqual(simple_math("2 + 3 * 4"), r"\(2 + 3 * 4 = 14\)")

    def test_power_and_parentheses(self):
        self.assertEqual(simple_math("(2 + 3)^2"), r"\((2 + 3)**2 = 25\)")

    def test_supported_function(self):
        self.assertEqual(simple_math("sqrt(81)"), r"\(sqrt(81) = 9.0\)")

    def test_natural_language_is_not_intercepted(self):
        self.assertIsNone(simple_math("Explain why silicon is used in chips."))

    def test_arbitrary_code_is_rejected(self):
        self.assertIsNone(simple_math("__import__('os').system('whoami')"))

    def test_division_by_zero_is_not_returned(self):
        self.assertIsNone(simple_math("1 / 0"))


if __name__ == "__main__":
    unittest.main()
