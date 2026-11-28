import unittest
from more_itertools import replace


class ReportedBehavior(unittest.TestCase):
    def test_false_predicate(self):
        self.assertEqual(list(replace([], lambda *args: False, [9], window_size=2)), [])

    def test_true_predicate(self):
        self.assertEqual(list(replace([], lambda *args: True, [9], window_size=2)), [])

    def test_predicate_not_called(self):
        calls = []
        list(replace(iter(()), lambda *args: calls.append(args), [9], window_size=3))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
