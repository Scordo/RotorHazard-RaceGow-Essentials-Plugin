"""Plugin logic wired to RHAPI (no RotorHazard imports)."""
import logging
import time

from .actions import Actions
from .laps import find_pilot_seat
from .records import RecordTracker, best_consecutive, format_seconds
from .texts import Texts


class RaceGowPlugin:
    def __init__(self, rhapi, clock=time.monotonic):
        self._rhapi = rhapi
        self.texts = Texts(rhapi)
        self.actions = Actions(rhapi, self.texts, clock=clock)
        self.records = RecordTracker()

    def on_action(self, data):
        action = data.get('action') if isinstance(data, dict) else None
        if not isinstance(action, str):
            action = None
        try:
            text = self.actions.execute(action)
        except Exception:
            logging.getLogger(__name__).exception('Action %r failed', action)
            text = self.texts.tr('Action failed')
        self._rhapi.ui.socket_send('rge_speak', {'text': text})

    def on_actions_get(self, data=None):
        self._rhapi.ui.socket_send('rge_actions', {
            'actions': self.actions.list(),
            'texts': self.texts.ui_texts(),
            'show_icon': self._icon_enabled(),
        })

    def on_race_stage(self, args=None):
        self.actions.on_race_start()
        self.records.reset()

    def on_lap_recorded(self, args):
        if not self._callout_enabled():
            return
        seat = find_pilot_seat(self._rhapi.race.pilots)
        if seat is None or (args or {}).get('node_index') != seat:
            return
        current, event = self._times(seat)
        ms = self.records.check(current, event)
        if ms is not None:
            text = self.texts.tr('New consecutive record: {} seconds').format(format_seconds(ms))
            self._rhapi.ui.message_speak(text)

    def on_laps_changed(self, args=None):
        if not self._callout_enabled():
            return
        seat = find_pilot_seat(self._rhapi.race.pilots)
        if seat is None:
            return
        current, event = self._times(seat)
        self.records.recalculate(current, event)

    def _icon_enabled(self):
        return self._rhapi.db.option('rge_show_icon', '1') not in ('0', '', False, None)

    def _callout_enabled(self):
        return self._rhapi.db.option('rge_record_callout', '1') not in ('0', '', False, None)

    def _times(self, seat):
        pilot_id = self._rhapi.race.pilots[seat]
        count = self._rhapi.db.option('consecutivesCount', 3, as_int=True)
        current = best_consecutive(self._rhapi.race.results, pilot_id, count)
        event_results = self._rhapi.eventresults.results or {}
        event = best_consecutive(event_results.get('event_leaderboard'), pilot_id, count)
        return current, event
