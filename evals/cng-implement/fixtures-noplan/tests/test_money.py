import unittest

from src.money import format_minor


class FormatMinor(unittest.TestCase):
    def test_formats_minor_units(self):
        self.assertEqual(format_minor(20000), "200,00 TL")
        self.assertEqual(format_minor(20050), "200,50 TL")
