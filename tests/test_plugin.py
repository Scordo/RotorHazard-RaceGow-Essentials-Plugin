import unittest

from tests import context  # noqa: F401
from tests.fake_rhapi import FakeRHAPI
from racegow_essentials.actions import RACING
from racegow_essentials.plugin import RaceGowPlugin


def results(pilot_id, raw, base=3, source=None):
    entry = {'pilot_id': pilot_id, 'consecutives_raw': raw, 'consecutives_base': base}
    if source is not None:
        entry['consecutives_source'] = source
    return {'by_consecutives': [entry]}


SOURCE = {'heat': 4, 'round': 2, 'displayname': 'Heat 4', 'lap_start': 3, 'lap_end': 5}
EVENT_HEATS = {4: {'rounds': [{'id': 2, 'nodes': [{'pilot_id': 7, 'laps': []}],
                               'leaderboard': {'meta': {'start_behavior': 0}}}]}}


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

    # ---- record display ------------------------------------------------

    def test_display_shows_better_of_race_and_event(self):
        self.assertEqual(self.plugin.record_display(),
                         {'label': '3 laps:', 'time': '31.00 s', 'url': None, 'show': True})

    def test_display_event_value_when_race_slower(self):
        self.api.race.results = results(7, 33000)
        self.assertEqual(self.plugin.record_display()['time'], '32.00 s')

    def test_display_event_value_when_race_empty(self):
        self.api.race.results = None
        self.assertEqual(self.plugin.record_display()['time'], '32.00 s')

    def test_display_without_event_results(self):
        self.api.eventresults.results = None
        self.assertEqual(self.plugin.record_display()['time'], '31.00 s')

    def test_display_german(self):
        self.api.language = 'de'
        self.assertEqual(self.plugin.record_display()['label'], '3 Runden:')

    def test_display_uses_consecutives_count(self):
        self.api.options['consecutivesCount'] = '2'
        self.api.race.results = results(7, 21000, base=2)
        self.api.eventresults.results = None
        display = self.plugin.record_display()
        self.assertEqual((display['label'], display['time']), ('2 laps:', '21.00 s'))

    def test_display_empty_without_value(self):
        self.api.race.results = None
        self.api.eventresults.results = None
        self.assertEqual(self.plugin.record_display(), {'label': '', 'time': '', 'url': None, 'show': True})

    def test_display_empty_without_single_pilot(self):
        for pilots in ({}, {0: 0, 1: 0}, {0: 7, 1: 8}):
            self.api.race.pilots = pilots
            self.assertEqual(self.plugin.record_display()['time'], '', pilots)

    def test_display_hidden_by_option(self):
        for value in ('0', '', None):
            self.api.options['rge_show_record'] = value
            self.assertIs(self.plugin.record_display()['show'], False, value)

    def test_display_default_on_when_option_missing(self):
        self.assertIs(self.plugin.record_display()['show'], True)

    def test_actions_get_carries_record(self):
        self.plugin.on_actions_get()
        self.assertEqual(self.api.ui.sent[0][1]['record']['time'], '31.00 s')

    def test_lap_broadcasts_record_once(self):
        self.plugin.on_lap_recorded(self.args)
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.broadcast, [('rge_record', {
            'label': '3 laps:', 'time': '31.00 s', 'url': None, 'show': True})])

    def test_lap_broadcasts_new_record(self):
        self.plugin.on_lap_recorded(self.args)
        self.api.race.results = results(7, 30000)
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual([d['time'] for _, d in self.api.ui.broadcast], ['31.00 s', '30.00 s'])

    def test_lap_broadcasts_with_callout_off(self):
        self.api.options['rge_record_callout'] = '0'
        self.plugin.on_lap_recorded(self.args)
        self.assertEqual(self.api.ui.spoken, [])
        self.assertEqual(len(self.api.ui.broadcast), 1)

    def test_laps_changed_broadcasts_lost_record(self):
        self.plugin.on_lap_recorded(self.args)
        self.api.race.results = results(7, 34000)
        self.plugin.on_laps_changed()
        self.assertEqual(self.api.ui.broadcast[-1][1]['time'], '32.00 s')

    def test_refresh_after_clear_shows_event_value(self):
        self.plugin.on_lap_recorded(self.args)
        self.api.race.results = None
        self.plugin.on_record_refresh()
        self.assertEqual(self.api.ui.broadcast[-1][1]['time'], '32.00 s')

    def test_refresh_without_single_pilot_broadcasts_empty(self):
        self.plugin.on_lap_recorded(self.args)
        self.api.race.pilots = {}
        self.plugin.on_record_refresh()
        self.assertEqual(self.api.ui.broadcast[-1][1]['time'], '')

    def test_stage_refreshes_display(self):
        self.api.race.results = None
        self.plugin.on_race_stage()
        self.assertEqual([d['time'] for _, d in self.api.ui.broadcast], ['32.00 s'])

    def test_option_set_broadcasts_always(self):
        self.plugin.on_record_refresh()
        for option in ('rge_show_record', 'consecutivesCount'):
            self.plugin.on_option_set({'option': option, 'value': '1'})
        self.assertEqual(len(self.api.ui.broadcast), 3)

    def test_option_set_hides_display(self):
        self.api.options['rge_show_record'] = '0'
        self.plugin.on_option_set({'option': 'rge_show_record', 'value': '0'})
        self.assertIs(self.api.ui.broadcast[-1][1]['show'], False)

    def test_display_links_saved_race_to_marshal(self):
        self.api.race.results = results(7, 33000)
        self.api.eventresults.results = {'event_leaderboard': results(7, 32000, source=SOURCE),
                                         'heats': EVENT_HEATS}
        self.assertEqual(self.plugin.record_display()['url'], '/marshal?heat=4&round=2&pilot=7&lap=3&count=3')

    def test_display_links_saved_race_when_race_empty(self):
        self.api.race.results = None
        self.api.eventresults.results = {'event_leaderboard': results(7, 32000, source=SOURCE),
                                         'heats': EVENT_HEATS}
        self.assertEqual(self.plugin.record_display()['url'], '/marshal?heat=4&round=2&pilot=7&lap=3&count=3')

    def test_display_saved_race_tie_links_saved_race(self):
        self.api.race.results = results(7, 32000)
        self.api.eventresults.results = {'event_leaderboard': results(7, 32000, source=SOURCE),
                                         'heats': EVENT_HEATS}
        self.assertIsNotNone(self.plugin.record_display()['url'])

    def test_display_current_race_no_link(self):
        self.api.eventresults.results = {'event_leaderboard': results(7, 32000, source=SOURCE),
                                         'heats': EVENT_HEATS}
        self.assertIsNone(self.plugin.record_display()['url'])

    def test_display_saved_race_without_source_no_link(self):
        self.api.race.results = None
        self.assertIsNone(self.plugin.record_display()['url'])

    def test_other_option_ignored(self):
        self.plugin.on_option_set({'option': 'something', 'value': '1'})
        self.plugin.on_option_set(None)
        self.assertEqual(self.api.ui.broadcast, [])


if __name__ == '__main__':
    unittest.main()
