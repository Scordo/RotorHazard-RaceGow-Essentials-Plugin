import unittest

from tests import context  # noqa: F401
from racegow_essentials.records import best_consecutive, RecordTracker, format_seconds

LB = {'by_consecutives': [
    {'pilot_id': 7, 'consecutives_raw': 32234, 'consecutives_base': 3},
    {'pilot_id': 8, 'consecutives_raw': 20000, 'consecutives_base': 2}]}


class TestBestConsecutive(unittest.TestCase):
    def test_found(self):
        self.assertEqual(best_consecutive(LB, 7, 3), 32234)

    def test_short_base(self):
        self.assertIsNone(best_consecutive(LB, 8, 3))

    def test_no_results(self):
        self.assertIsNone(best_consecutive(None, 7, 3))

    def test_unknown_pilot(self):
        self.assertIsNone(best_consecutive(LB, 9, 3))


class TestRecordTracker(unittest.TestCase):
    def test_first_record_without_event_best(self):
        self.assertEqual(RecordTracker().check(33000, None), 33000)

    def test_no_record_when_slower_than_event(self):
        self.assertIsNone(RecordTracker().check(33000, 32000))

    def test_record_once_per_value_and_only_improving(self):
        t = RecordTracker()
        self.assertEqual(t.check(31000, 32000), 31000)
        self.assertIsNone(t.check(31000, 32000))
        self.assertIsNone(t.check(31500, 32000))
        self.assertEqual(t.check(30000, 32000), 30000)

    def test_reset_forgets_announced(self):
        t = RecordTracker()
        t.check(31000, None)
        t.reset()
        self.assertEqual(t.check(31000, None), 31000)

    def test_recalculate_after_ignore_allows_reannounce(self):
        t = RecordTracker()
        t.check(30000, 32000)
        t.recalculate(31000, 32000)  # lap ignored, best got worse
        self.assertEqual(t.check(30500, 32000), 30500)

    def test_recalculate_without_record_clears(self):
        t = RecordTracker()
        t.check(30000, 32000)
        t.recalculate(33000, 32000)
        self.assertEqual(t.check(31000, 32000), 31000)

    def test_none_current_never_record(self):
        self.assertIsNone(RecordTracker().check(None, None))


class TestFormat(unittest.TestCase):
    def test_format_seconds(self):
        self.assertEqual(format_seconds(32234), "32.23")


if __name__ == '__main__':
    unittest.main()
