import unittest

from tests import context  # noqa: F401
from tests.fake_rhapi import FakeRHAPI
from racegow_essentials.actions import Actions, READY, RACING, DONE, STAGING
from racegow_essentials.texts import Texts


def make_lap(ts, deleted=False):
    return {'lap_time_stamp': ts, 'lap_time': 0, 'deleted': deleted, 'lap_number': 0}


class ActionsTest(unittest.TestCase):
    def setUp(self):
        self.api = FakeRHAPI()
        self.api.race.status = RACING
        self.api.race.pilots = {0: 0, 1: 7}
        self.api.race.laps_raw = [[], [make_lap(1000), make_lap(31000), make_lap(64000)]]
        self.now = 130.0
        self.actions = Actions(self.api, Texts(self.api), clock=lambda: self.now)

    def calls(self, name):
        return [c for c in self.api.race.calls if c[0] == name]

    def lap64000(self):
        return [l for l in self.api.race.laps_raw[1] if l['lap_time_stamp'] == 64000][0]

    def test_list_order(self):
        self.assertEqual([a['id'] for a in self.actions.list()],
                         ['start_race', 'stop_race', 'toggle_race', 'ignore_last_lap',
                          'undo_ignore_lap', 'announce_standings'])
        self.assertEqual(self.actions.list()[0]['label'], 'Start race')

    def test_start_when_ready(self):
        self.api.race.status = READY
        self.assertEqual(self.actions.execute('start_race'), 'Starting race')
        self.assertEqual(len(self.calls('stage')), 1)

    def test_start_when_running(self):
        self.assertEqual(self.actions.execute('start_race'), 'Race already running')
        self.assertEqual(self.calls('stage'), [])

    def test_start_when_staging(self):
        self.api.race.status = STAGING
        self.assertEqual(self.actions.execute('start_race'), 'Race already running')

    def test_start_when_done(self):
        self.api.race.status = DONE
        self.assertEqual(self.actions.execute('start_race'), 'Save or discard the last race first')
        self.assertEqual(self.calls('stage'), [])

    def test_start_refused_by_rotorhazard(self):
        self.api.race.status = READY
        self.api.race.stage_result = False
        self.assertEqual(self.actions.execute('start_race'), 'Race could not be started')
        self.assertEqual(len(self.calls('stage')), 1)

    def test_toggle_start_refused_by_rotorhazard(self):
        self.api.race.status = READY
        self.api.race.stage_result = False
        self.assertEqual(self.actions.execute('toggle_race'), 'Race could not be started')

    def test_start_refused_german(self):
        self.api.language = 'de'
        self.api.race.status = READY
        self.api.race.stage_result = False
        self.assertEqual(self.actions.execute('start_race'), 'Rennen konnte nicht gestartet werden')

    def test_start_when_done_without_laps(self):
        self.api.race.status = DONE
        self.api.race.any_laps_recorded = False
        self.assertEqual(self.actions.execute('start_race'), 'Starting race')
        self.assertEqual(len(self.calls('stage')), 1)

    def test_toggle_when_done_without_laps(self):
        self.api.race.status = DONE
        self.api.race.any_laps_recorded = False
        self.assertEqual(self.actions.execute('toggle_race'), 'Starting race')
        self.assertEqual(len(self.calls('stage')), 1)

    def test_start_done_without_laps_refused_by_rotorhazard(self):
        self.api.race.status = DONE
        self.api.race.any_laps_recorded = False
        self.api.race.stage_result = False
        self.assertEqual(self.actions.execute('start_race'), 'Race could not be started')

    def test_stop_when_staging(self):
        self.api.race.status = STAGING
        self.assertEqual(self.actions.execute('stop_race'), 'Race stopped')
        self.assertEqual(self.calls('stop'), [('stop', False)])

    def test_stop_when_ready(self):
        self.api.race.status = READY
        self.assertEqual(self.actions.execute('stop_race'), 'No race running')
        self.assertEqual(self.calls('stop'), [])

    def test_toggle_stops_when_racing(self):
        self.assertEqual(self.actions.execute('toggle_race'), 'Race stopped')
        self.assertEqual(self.calls('stop'), [('stop', False)])

    def test_toggle_starts_when_ready(self):
        self.api.race.status = READY
        self.assertEqual(self.actions.execute('toggle_race'), 'Starting race')
        self.assertEqual(len(self.calls('stage')), 1)

    def test_toggle_when_done(self):
        self.api.race.status = DONE
        self.assertEqual(self.actions.execute('toggle_race'), 'Save or discard the last race first')
        self.assertEqual(self.calls('stage'), [])
        self.assertEqual(self.calls('stop'), [])

    def test_german_reply(self):
        self.api.language = 'de'
        self.assertEqual(self.actions.execute('stop_race'), 'Rennen gestoppt')

    def test_ignore_last_lap(self):
        self.assertEqual(self.actions.execute('ignore_last_lap'), 'Lap 2 ignored')
        self.assertEqual(self.calls('laps_replace')[0][1], 1)
        self.assertTrue(self.lap64000()['deleted'])
        self.assertEqual(self.actions.undo_stack, [64000])

    def test_ignore_holeshot_only(self):
        self.api.race.laps_raw[1] = [make_lap(1000)]
        self.assertEqual(self.actions.execute('ignore_last_lap'), 'No lap to ignore')
        self.assertEqual(self.calls('laps_replace'), [])

    def test_ignore_two_pilots(self):
        self.api.race.pilots = {0: 3, 1: 7}
        self.assertEqual(self.actions.execute('ignore_last_lap'), 'No single pilot in this heat')
        self.assertEqual(self.calls('laps_replace'), [])

    def test_ignore_when_not_racing(self):
        self.api.race.status = DONE
        self.assertEqual(self.actions.execute('ignore_last_lap'), 'No race running')

    def test_undo_restores_lap(self):
        self.actions.execute('ignore_last_lap')
        self.assertEqual(self.actions.execute('undo_ignore_lap'), 'Lap 2 restored')
        self.assertFalse(self.lap64000()['deleted'])
        self.assertEqual(self.actions.undo_stack, [])

    def test_undo_empty(self):
        self.assertEqual(self.actions.execute('undo_ignore_lap'), 'Nothing to undo')

    def test_undo_lap_gone(self):
        self.actions.execute('ignore_last_lap')
        self.api.race.laps_raw[1] = [make_lap(1000), make_lap(31000)]
        self.assertEqual(self.actions.execute('undo_ignore_lap'), 'Nothing to undo')
        self.assertEqual(self.actions.undo_stack, [])

    def test_undo_after_new_lap(self):
        self.actions.execute('ignore_last_lap')
        self.api.race.laps_raw[1].append(make_lap(90000))
        self.assertEqual(self.actions.execute('undo_ignore_lap'), 'Lap 2 restored')
        counted = [l['lap_time_stamp'] for l in self.api.race.laps_raw[1] if not l['deleted']]
        self.assertIn(90000, counted)

    def test_on_race_start_clears_undo(self):
        self.actions.execute('ignore_last_lap')
        self.actions.on_race_start()
        self.assertEqual(self.actions.undo_stack, [])

    def set_standings(self, laps, unlimited):
        self.api.race.results = {'by_race_time': [
            {'pilot_id': 3, 'laps': 9, 'last_lap_raw': 1, 'fastest_lap_raw': 1},
            {'pilot_id': 7, 'laps': laps, 'last_lap_raw': 33000, 'fastest_lap_raw': 30000}]}
        self.api.race.unlimited_time = unlimited
        self.api.race.race_time_sec = 120
        self.api.race.start_time_internal = 100.0

    def test_standings_timed(self):
        self.set_standings(2, 0)
        self.assertEqual(self.actions.execute('announce_standings'),
                         '2 laps, last lap 33.00 seconds, best lap 30.00 seconds, 90 seconds remaining')

    def test_standings_unlimited(self):
        self.set_standings(2, 1)
        self.assertEqual(self.actions.execute('announce_standings'),
                         '2 laps, last lap 33.00 seconds, best lap 30.00 seconds')

    def test_standings_no_laps(self):
        self.set_standings(0, 0)
        self.assertEqual(self.actions.execute('announce_standings'),
                         'No laps yet, 90 seconds remaining')
        self.set_standings(0, 1)
        self.assertEqual(self.actions.execute('announce_standings'), 'No laps yet')

    def test_standings_pilot_missing_in_results(self):
        self.set_standings(2, 1)
        self.api.race.results = {'by_race_time': [
            {'pilot_id': 3, 'laps': 9, 'last_lap_raw': 1, 'fastest_lap_raw': 1}]}
        self.assertEqual(self.actions.execute('announce_standings'), 'No laps yet')

    def test_standings_missing_raw_values(self):
        self.set_standings(2, 1)
        self.api.race.results['by_race_time'][1]['last_lap_raw'] = None
        self.assertEqual(self.actions.execute('announce_standings'), 'No laps yet')
        self.set_standings(2, 1)
        del self.api.race.results['by_race_time'][1]['fastest_lap_raw']
        self.assertEqual(self.actions.execute('announce_standings'), 'No laps yet')

    def test_standings_format_values_unknown(self):
        self.set_standings(2, None)
        self.assertEqual(self.actions.execute('announce_standings'),
                         '2 laps, last lap 33.00 seconds, best lap 30.00 seconds')
        self.set_standings(2, 0)
        self.api.race.race_time_sec = None
        self.assertEqual(self.actions.execute('announce_standings'),
                         '2 laps, last lap 33.00 seconds, best lap 30.00 seconds')

    def test_standings_no_results(self):
        self.api.race.results = None
        self.assertEqual(self.actions.execute('announce_standings'), 'No laps yet')

    def test_standings_remaining_not_negative(self):
        self.set_standings(2, 0)
        self.now = 500.0
        self.assertTrue(self.actions.execute('announce_standings').endswith(', 0 seconds remaining'))

    def test_standings_not_racing(self):
        self.api.race.status = READY
        self.assertEqual(self.actions.execute('announce_standings'), 'No race running')

    def test_unknown_action(self):
        self.assertEqual(self.actions.execute('nope'), 'Unknown action')


if __name__ == '__main__':
    unittest.main()
