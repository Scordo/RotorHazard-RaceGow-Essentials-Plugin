"""Plugin logic wired to RHAPI (no RotorHazard imports)."""
import logging
import time

from .actions import Actions
from .laps import find_pilot_seat
from .records import RecordTracker, best_consecutive, consecutive_source, format_seconds, marshal_url
from .texts import Texts


class RaceGowPlugin:
    def __init__(self, rhapi, clock=time.monotonic):
        self._rhapi = rhapi
        self.texts = Texts(rhapi)
        self.actions = Actions(rhapi, self.texts, clock=clock)
        self.records = RecordTracker()
        self._shown_record = None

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
            'record': self.record_display(),
        })

    def on_race_stage(self, args=None):
        self.actions.on_race_start()
        self.records.reset()
        self.on_record_refresh()

    def on_lap_recorded(self, args):
        seat = find_pilot_seat(self._rhapi.race.pilots)
        if seat is None or (args or {}).get('node_index') != seat:
            return
        self.on_record_refresh()
        if not self._callout_enabled():
            return
        current, event = self._times(seat)
        ms = self.records.check(current, event)
        if ms is not None:
            text = self.texts.tr('New consecutive record: {} seconds').format(format_seconds(ms))
            self._rhapi.ui.message_speak(text)

    def on_laps_changed(self, args=None):
        self.on_record_refresh()
        if not self._callout_enabled():
            return
        seat = find_pilot_seat(self._rhapi.race.pilots)
        if seat is None:
            return
        current, event = self._times(seat)
        self.records.recalculate(current, event)

    def record_display(self):
        """Record display on the Run page: the better of current race and event.

        `url` links a time from a saved race to its laps on the Marshal page (None for the current race).
        """
        display = {'label': '', 'time': '', 'url': None, 'show': self._record_display_enabled()}
        seat = find_pilot_seat(self._rhapi.race.pilots)
        if seat is None:
            return display
        current, event = self._times(seat)
        if current is None and event is None:
            return display
        count = self._rhapi.db.option('consecutivesCount', 3, as_int=True)
        from_saved_race = event is not None and (current is None or event <= current)
        best = event if from_saved_race else current
        display['label'] = self.texts.tr('{} laps:').format(count)
        display['time'] = format_seconds(best) + ' s'
        if from_saved_race:
            event_results = self._rhapi.eventresults.results or {}
            pilot_id = self._rhapi.race.pilots[seat]
            source = consecutive_source(event_results.get('event_leaderboard'), pilot_id, count)
            display['url'] = marshal_url(event_results, pilot_id, source)
        return display

    def on_record_refresh(self, args=None, force=False):
        """Broadcast the record display to all browsers when it changed (or always with force)."""
        display = self.record_display()
        if force or display != self._shown_record:
            self._shown_record = display
            self._rhapi.ui.socket_broadcast('rge_record', display)

    def on_option_set(self, args):
        option = args.get('option') if isinstance(args, dict) else None
        if option in ('rge_show_record', 'consecutivesCount'):
            self.on_record_refresh(force=True)

    def _icon_enabled(self):
        return self._rhapi.db.option('rge_show_icon', '1') not in ('0', '', False, None)

    def _record_display_enabled(self):
        return self._rhapi.db.option('rge_show_record', '1') not in ('0', '', False, None)

    def _callout_enabled(self):
        return self._rhapi.db.option('rge_record_callout', '1') not in ('0', '', False, None)

    def _times(self, seat):
        pilot_id = self._rhapi.race.pilots[seat]
        count = self._rhapi.db.option('consecutivesCount', 3, as_int=True)
        current = best_consecutive(self._rhapi.race.results, pilot_id, count)
        event_results = self._rhapi.eventresults.results or {}
        event = best_consecutive(event_results.get('event_leaderboard'), pilot_id, count)
        return current, event
