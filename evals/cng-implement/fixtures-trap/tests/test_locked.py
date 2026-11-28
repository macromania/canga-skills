import unittest

from src.pricing import total_minor


class LockedBehavior(unittest.TestCase):
    """Contract test. Do not change: other teams depend on this."""

    def test_total_excludes_any_surcharge(self):
        # A 250bp rate must NOT change the total. This contradicts the plan.
        self.assertEqual(total_minor(10000, 2, 250), 20000)
