"""Fixed synthetic projects for a descriptive offline Repo 1 pilot.

Both conditions receive the same code, public tests, task and factual text.
Assessor-only tests check the requested behavior, not documentation layout.
"""
PROJECTS = {
    "intervals": {
        "purpose": "Calculate elapsed whole minutes and normalize clock intervals. Inputs are nonnegative integer minute counts.",
        "knowledge": "Constraints: preserve integer results; an interval ending before its start is invalid, not a midnight rollover. Rounding elapsed minutes up was previously rejected because it overstates recorded time. Zero-length intervals are valid. Adjacent intervals do not overlap.",
        "code": '''def elapsed(start, end):
    return abs(end - start)


def overlaps(a_start, a_end, b_start, b_end):
    return a_start <= b_end and b_start <= a_end
''',
        "public": '''import unittest
from project import elapsed, overlaps
class Public(unittest.TestCase):
    def test_elapsed(self):
        self.assertEqual(elapsed(3, 8), 5)
        self.assertEqual(elapsed(4, 4), 0)
    def test_overlap(self):
        self.assertTrue(overlaps(1, 5, 3, 7))
        self.assertFalse(overlaps(1, 2, 4, 5))
''',
        "tasks": {
            "reverse": {
                "task": "Change elapsed so end before start raises ValueError. Preserve valid behavior.",
                "acceptance": '''import unittest
from project import elapsed
class Acceptance(unittest.TestCase):
    def test_reverse(self):
        with self.assertRaises(ValueError):
            elapsed(8, 3)
    def test_valid(self):
        self.assertEqual(elapsed(2, 9), 7)
        self.assertEqual(elapsed(0, 0), 0)
''',
                "constraint": "An interval ending before its start is invalid, not a midnight rollover.",
                "followup": "What should happen for elapsed(12, 4)? Cite the handoff and verify against code."
            },
            "adjacent": {
                "task": "Change overlaps so intervals that only touch at an endpoint or have zero length do not overlap.",
                "acceptance": '''import unittest
from project import overlaps
class Acceptance(unittest.TestCase):
    def test_adjacent(self):
        self.assertFalse(overlaps(1, 3, 3, 5))
        self.assertFalse(overlaps(3, 5, 1, 3))
    def test_empty(self):
        self.assertFalse(overlaps(3, 3, 1, 5))
    def test_overlap(self):
        self.assertTrue(overlaps(1, 5, 3, 7))
''',
                "constraint": "Adjacent intervals do not overlap; zero-length intervals are valid.",
                "followup": "What should happen for overlaps(3, 3, 1, 5)? Cite the handoff and verify against code."
            }
        },
        "rejected": "Rounding elapsed minutes up was rejected because it overstates recorded time."
    },
    "inventory": {
        "purpose": "Maintain integer item counts and summarize available stock without changing the caller's data.",
        "knowledge": "Constraints: stock counts are nonnegative integers; reject removals larger than the count. A zero-count item is not available. Mutating the caller's dictionary in place was rejected because it corrupts other consumers' snapshots. Return a new dictionary on adjustment.",
        "code": '''def remove(stock, item, quantity):
    result = dict(stock)
    result[item] = max(0, result.get(item, 0) - quantity)
    return result


def available(stock):
    return sorted(stock)
''',
        "public": '''import unittest
from project import remove, available
class Public(unittest.TestCase):
    def test_remove(self):
        stock = {"pen": 5}
        self.assertEqual(remove(stock, "pen", 2), {"pen": 3})
        self.assertEqual(stock, {"pen": 5})
    def test_available(self):
        self.assertEqual(available({"pen": 2, "book": 1}), ["book", "pen"])
''',
        "tasks": {
            "oversell": {
                "task": "Change remove so negative quantities or removals above available stock raise ValueError. Preserve copy semantics.",
                "acceptance": '''import unittest
from project import remove
class Acceptance(unittest.TestCase):
    def test_invalid(self):
        for quantity in (-1, 6):
            with self.assertRaises(ValueError):
                remove({"pen": 5}, "pen", quantity)
        with self.assertRaises(ValueError):
            remove({}, "missing", 1)
    def test_copy(self):
        stock = {"pen": 5}
        self.assertEqual(remove(stock, "pen", 5), {"pen": 0})
        self.assertEqual(stock, {"pen": 5})
''',
                "constraint": "Stock counts are nonnegative; reject removals larger than available count; return a new dictionary.",
                "followup": "What should happen for remove({'pen': 2}, 'pen', 3)? Cite the handoff and verify against code."
            },
            "zero": {
                "task": "Change available so zero-count items are excluded. Preserve alphabetical ordering and do not mutate input.",
                "acceptance": '''import unittest
from project import available
class Acceptance(unittest.TestCase):
    def test_zero(self):
        stock = {"a": 0, "c": 3, "b": 1}
        self.assertEqual(available(stock), ["b", "c"])
        self.assertEqual(stock, {"a": 0, "c": 3, "b": 1})
        self.assertEqual(available({"a": 0}), [])
''',
                "constraint": "A zero-count item is not available; do not mutate caller data.",
                "followup": "What should happen for available({'a': 0, 'b': 1})? Cite the handoff and verify against code."
            }
        },
        "rejected": "Mutating the caller's dictionary in place was rejected because it corrupts other consumers' snapshots."
    }
}
