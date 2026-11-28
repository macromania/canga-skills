import unittest

from src.reports.export import to_csv


class ToCsv(unittest.TestCase):
    def test_renders_header_and_rows(self):
        self.assertEqual(to_csv([{"name": "a", "total": 1}]), "name,total\na,1\n")
