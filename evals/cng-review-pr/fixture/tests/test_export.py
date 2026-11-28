import unittest

from src.reports.export import to_pdf


class ToPdf(unittest.TestCase):
    def test_renders_one_line_per_row(self):
        doc = to_pdf([{"name": "a", "total": 1}, {"name": "b", "total": 2}]).decode()
        self.assertEqual(doc.splitlines(), ["%PDF-fake", "name=a, total=1", "name=b, total=2"])
