import unittest

from tests import context  # noqa: F401
from racegow_essentials.records import (best_consecutive, consecutive_source, marshal_url,
                                        RecordTracker, format_seconds)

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


SOURCE = {'heat': 4, 'round': 2, 'displayname': 'Heat 4', 'lap_start': 3, 'lap_end': 5}


def event_results(start_behavior=0, heat_key=4, round_id=2, pilot_id=7):
    return {'heats': {heat_key: {'rounds': [
        {'id': 1, 'nodes': [], 'leaderboard': {'meta': {'start_behavior': 0}}},
        {'id': round_id, 'nodes': [{'pilot_id': pilot_id, 'laps': []}],
         'leaderboard': {'meta': {'start_behavior': start_behavior}}}]}}}


class TestConsecutiveSource(unittest.TestCase):
    def test_found(self):
        lb = {'by_consecutives': [dict(LB['by_consecutives'][0], consecutives_source=SOURCE)]}
        self.assertEqual(consecutive_source(lb, 7, 3), SOURCE)

    def test_short_base(self):
        lb = {'by_consecutives': [dict(LB['by_consecutives'][1], consecutives_source=SOURCE)]}
        self.assertIsNone(consecutive_source(lb, 8, 3))

    def test_missing_source(self):
        self.assertIsNone(consecutive_source(LB, 7, 3))

    def test_no_results(self):
        self.assertIsNone(consecutive_source(None, 7, 3))


class TestMarshalUrl(unittest.TestCase):
    def test_holeshot_start(self):
        # holeshot: crossing 0 is the start, lap 3 is crossing 3
        self.assertEqual(marshal_url(event_results(0), 7, SOURCE),
                         '/marshal?heat=4&round=2&pilot=7&lap=3&count=3')

    def test_first_lap_start(self):
        # 'first lap' start behavior: the first crossing is lap 1, lap 3 is crossing 2
        self.assertEqual(marshal_url(event_results(1), 7, SOURCE),
                         '/marshal?heat=4&round=2&pilot=7&lap=2&count=3')

    def test_single_lap_no_count(self):
        source = dict(SOURCE, lap_start=2, lap_end=2)
        self.assertEqual(marshal_url(event_results(0), 7, source), '/marshal?heat=4&round=2&pilot=7&lap=2')

    def test_string_heat_key(self):
        self.assertEqual(marshal_url(event_results(0, heat_key='4'), 7, SOURCE),
                         '/marshal?heat=4&round=2&pilot=7&lap=3&count=3')

    def test_race_not_in_results_links_race_only(self):
        for results in (None, {}, {'heats': {}}, event_results(0, round_id=9), event_results(0, pilot_id=8)):
            self.assertEqual(marshal_url(results, 7, SOURCE), '/marshal?heat=4&round=2&pilot=7', results)

    def test_without_lap_range_links_race_only(self):
        source = {'heat': 4, 'round': 2}
        self.assertEqual(marshal_url(event_results(0), 7, source), '/marshal?heat=4&round=2&pilot=7')

    def test_without_heat_or_round(self):
        for source in (None, {}, {'heat': 4}, {'round': 2}, {'heat': None, 'round': 2}):
            self.assertIsNone(marshal_url(event_results(0), 7, source), source)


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
