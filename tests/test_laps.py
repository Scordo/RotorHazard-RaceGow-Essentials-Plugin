import unittest

from tests import context  # noqa: F401
from racegow_essentials.laps import (
    find_pilot_seat, recompute_lap_times, ignore_last_lap, restore_lap, counted_lap_number)


def lap(ts, deleted=False):
    return {'lap_time_stamp': ts, 'lap_time': 0, 'source': 2, 'deleted': deleted, 'lap_number': 0}


class TestLaps(unittest.TestCase):
    def test_find_pilot_seat_single(self):
        self.assertEqual(find_pilot_seat({0: None, 1: 7, 2: 0}), 1)

    def test_find_pilot_seat_none(self):
        self.assertIsNone(find_pilot_seat({0: None, 1: 0}))

    def test_find_pilot_seat_several(self):
        self.assertIsNone(find_pilot_seat({0: 3, 1: 7}))

    def test_recompute_lap_times(self):
        laps = recompute_lap_times([lap(1000), lap(21000, deleted=True), lap(31000), lap(64000)])
        self.assertEqual([l['lap_time'] for l in laps], [1000, 0, 30000, 33000])

    def test_ignore_last_lap(self):
        new, ignored = ignore_last_lap([lap(1000), lap(31000), lap(64000)])
        self.assertEqual(ignored['lap_time_stamp'], 64000)
        self.assertEqual([l['deleted'] for l in new], [False, False, True])

    def test_ignore_skips_already_deleted(self):
        new, ignored = ignore_last_lap([lap(1000), lap(31000), lap(64000, deleted=True)])
        self.assertEqual(ignored['lap_time_stamp'], 31000)

    def test_ignore_never_holeshot(self):
        laps = [lap(1000), lap(5000, deleted=True)]
        new, ignored = ignore_last_lap(laps)
        self.assertIsNone(ignored)
        self.assertEqual(new, laps)

    def test_ignore_does_not_mutate_input(self):
        laps = [lap(1000), lap(31000)]
        ignore_last_lap(laps)
        self.assertIs(laps[1]['deleted'], False)

    def test_restore_lap(self):
        new, restored = restore_lap([lap(1000), lap(31000), lap(64000, deleted=True)], 64000)
        self.assertEqual(restored['lap_time_stamp'], 64000)
        self.assertIs(new[2]['deleted'], False)
        self.assertEqual(new[2]['lap_time'], 33000)

    def test_restore_unknown_stamp(self):
        laps = [lap(1000), lap(31000)]
        self.assertEqual(restore_lap(laps, 99999), (laps, None))

    def test_counted_lap_number(self):
        laps = [lap(1000), lap(21000, deleted=True), lap(31000), lap(64000)]
        self.assertEqual(counted_lap_number(laps, 64000), 2)


if __name__ == '__main__':
    unittest.main()
