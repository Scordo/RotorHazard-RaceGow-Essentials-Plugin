import unittest

from tests import context  # noqa: F401
from tests.fake_rhapi import FakeRHAPI
from racegow_essentials.actions import RACING
from racegow_essentials.plugin import RaceGowPlugin


def results(pilot_id, raw, base=3):
    return {'by_consecutives': [
        {'pilot_id': pilot_id, 'consecutives_raw': raw, 'consecutives_base': base}]}


class PluginTest(unittest.TestCase):
    def setUp(self):
        self.api = FakeRHAPI()
        self.api.race.status = RACING
        self.api.race.pilots = {0: 0, 1: 7}
        self.api.options = {'rge_record_callout': '1', 'consecutivesCount': '3'}
        self.api.race.results = results(7, 31000)
        self.api.eventresults.results = {'event_leaderboard': results(7, 32000)}
        self.plugin = RaceGowPlugin(self.api)
        self.args = {'node_index': 1, 'pilot_id': 7}

    def test_action_reply_goes_to_sender(self):
        self.plugin.on_action({'action': 'stop_race'})
        self.assertEqual(self.api.ui.sent, [('rge_speak', {'text': 'Race stopped'})])

    def test_action_non_dict_data(self):
        for data in (None, 'stop_race', ['x'], 5):
            self.api.ui.sent.clear()
            self.plugin.on_action(data)
            self.assertEqual(self.api.ui.sent, [('rge_speak', {'text': 'Unknown action'})])

    def test_action_non_string_action(self):
        self.plugin.on_action({'action': ['stop_race']})
        self.assertEqual(self.api.ui.sent, [('rge_speak', {'text': 'Unknown action'})])

    def test_action_execute_raises(self):
        def boom(action_id):
            raise RuntimeError('boom')
        self.plugin.actions.execute = boom
        with self.assertLogs('racegow_essentials.plugin', level='ERROR'):
            self.plugin.on_action({'action': 'stop_race'})
        self.assertEqual(self.api.ui.sent, [('rge_speak', {'text': 'Action failed'})])

    def test_action_failed_german(self):
        self.api.language = 'de'
        self.plugin.actions.execute = lambda action_id: 1 / 0
        with self.assertLogs('racegow_essentials.plugin', level='ERROR'):
            self.plugin.on_action({'action': 'stop_race'})
        self.assertEqual(self.api.ui.sent, [('rge_speak', {'text': 'Aktion fehlgeschlagen'})])

    def test_actions_get_lists_six(self):
        self.plugin.on_actions_get()
        message, data = self.api.ui.sent[0]
        self.assertEqual(message, 'rge_actions')
        self.assertEqual(len(data['actions']), 6)
        self.assertTrue(all(set(a) == {'id', 'label'} for a in data['actions']))
        self.assertEqual(len(data['texts']), 16)
        self.assertIs(data['show_icon'], True)

    def test_show_icon_default_on_when_option_missing(self):
        del self.api.options['rge_record_callout']
        self.plugin.on_actions_get()
        self.assertIs(self.api.ui.sent[0][1]['show_icon'], True)

    def test_show_icon_off_by_option(self):
        for value in ('0', '', None):
            self.api.ui.sent.clear()
            self.api.options['rge_show_icon'] = value
            self.plugin.on_actions_get()
            self.assertIs(self.api.ui.sent[0][1]['show_icon'], False, value)

    def test_show_icon_on_by_option(self):
        self.api.options['rge_show_icon'] = '1'
        self.plugin.on_actions_get()
        self.assertIs(self.api.ui.sent[0][1]['show_icon'], True)


    def test_record_announced(self):
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken, ['New consecutive record: 31.00 seconds'])

    def test_record_announced_german(self):
        self.api.language = 'de'
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken,
                         ['Neuer Rekord aufeinanderfolgende Runden: 31.00 Sekunden'])

    def test_record_first_in_event(self):
        self.api.eventresults.results = {'event_leaderboard': None}
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(len(self.api.ui.spoken), 1)

    def test_record_without_event_results(self):
        self.api.eventresults.results = None
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(len(self.api.ui.spoken), 1)

    def test_record_off_by_option(self):
        self.api.options['rge_record_callout'] = '0'
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken, [])

    def test_record_other_seat_ignored(self):
        self.plugin.on_lap_recorded({'node_index': 0, 'pilot_id': 7})
        self.assertEqual(self.api.ui.spoken, [])

    def test_record_not_full_window(self):
        self.api.race.results = results(7, 31000, base=2)
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken, [])

    def test_stage_resets_tracker(self):
        self.plugin.on_lap_recorded(self.args)
        self.plugin.on_race_stage()
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(len(self.api.ui.spoken), 2)

    def test_same_record_not_announced_twice(self):
        self.plugin.on_lap_recorded(self.args)
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(len(self.api.ui.spoken), 1)

    def test_laps_changed_recalculates(self):
        self.api.race.results = results(7, 30000)
        self.plugin.on_lap_recorded(self.args)
        self.api.race.results = results(7, 31000)
        self.plugin.on_laps_changed()
        self.api.race.results = results(7, 30500)
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken, [
            'New consecutive record: 30.00 seconds',
            'New consecutive record: 30.50 seconds'])


if __name__ == '__main__':
    unittest.main()
