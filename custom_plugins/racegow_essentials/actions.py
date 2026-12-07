"""Headset actions with spoken replies (no RotorHazard imports)."""
import time
from dataclasses import dataclass
from typing import Callable

from .laps import find_pilot_seat, ignore_last_lap, restore_lap, counted_lap_number
from .records import format_seconds

# Mirrors RotorHazard's RHRace.RaceStatus
READY = 0
RACING = 1
DONE = 2
STAGING = 3

ALL_STATES = (READY, RACING, DONE, STAGING)


@dataclass
class Action:
    id: str
    label: str
    allowed: tuple
    run: Callable[[], str]


class Actions:
    def __init__(self, rhapi, texts, clock=time.monotonic):
        self._rhapi = rhapi
        self._texts = texts
        self._clock = clock
        self.undo_stack = []
        self._actions = [
            Action('start_race', 'Start race', (READY, DONE), self._start),
            Action('stop_race', 'Stop race', (RACING, STAGING), self._stop),
            Action('toggle_race', 'Start/stop race', ALL_STATES, self._toggle),
            Action('ignore_last_lap', 'Ignore last lap', (RACING,), self._ignore),
            Action('undo_ignore_lap', 'Undo ignore last lap', (RACING,), self._undo),
            Action('announce_standings', 'Announce standings', (RACING,), self._standings),
        ]
        self._by_id = {a.id: a for a in self._actions}

    def list(self):
        return [{'id': a.id, 'label': self._texts.tr(a.label)} for a in self._actions]

    def execute(self, action_id):
        action = self._by_id.get(action_id)
        if action is None:
            return self._texts.tr('Unknown action')
        status = self._rhapi.race.status
        if status not in action.allowed:
            return self._texts.tr(self._refusal(action_id, status))
        if action_id in ('start_race', 'toggle_race') and status == DONE                 and self._rhapi.race.any_laps_recorded:
            return self._texts.tr('Save or discard the last race first')
        return action.run()

    def on_race_start(self):
        self.undo_stack.clear()

    @staticmethod
    def _refusal(action_id, status):
        if action_id in ('start_race', 'toggle_race'):
            return 'Race already running'
        return 'No race running'

    def _start(self):
        if self._rhapi.race.stage() is False:
            return self._texts.tr('Race could not be started')
        return self._texts.tr('Starting race')

    def _stop(self):
        self._rhapi.race.stop(doSave=False)
        return self._texts.tr('Race stopped')

    def _toggle(self):
        if self._rhapi.race.status in (READY, DONE):
            return self._start()
        return self._stop()

    def _seat(self):
        return find_pilot_seat(self._rhapi.race.pilots)

    def _ignore(self):
        seat = self._seat()
        if seat is None:
            return self._texts.tr('No single pilot in this heat')
        laps = self._rhapi.race.laps_raw[seat]
        new_laps, ignored = ignore_last_lap(laps)
        if ignored is None:
            return self._texts.tr('No lap to ignore')
        stamp = ignored['lap_time_stamp']
        number = counted_lap_number(laps, stamp)
        self._rhapi.race.laps_replace(seat, new_laps)
        self.undo_stack.append(stamp)
        return self._texts.tr('Lap {} ignored').format(number)

    def _undo(self):
        seat = self._seat()
        if seat is None:
            return self._texts.tr('No single pilot in this heat')
        if not self.undo_stack:
            return self._texts.tr('Nothing to undo')
        stamp = self.undo_stack.pop()
        new_laps, restored = restore_lap(self._rhapi.race.laps_raw[seat], stamp)
        if restored is None:
            return self._texts.tr('Nothing to undo')
        self._rhapi.race.laps_replace(seat, new_laps)
        number = counted_lap_number(new_laps, stamp)
        return self._texts.tr('Lap {} restored').format(number)

    def _standings(self):
        seat = self._seat()
        if seat is None:
            return self._texts.tr('No single pilot in this heat')
        pilot_id = self._rhapi.race.pilots[seat]
        results = self._rhapi.race.results or {}
        entry = next((e for e in results.get('by_race_time', []) if e.get('pilot_id') == pilot_id), None)
        laps = entry.get('laps', 0) if entry else 0
        last = entry.get('last_lap_raw') if entry else None
        best = entry.get('fastest_lap_raw') if entry else None
        if laps and last is not None and best is not None:
            text = self._texts.tr('{} laps, last lap {} seconds, best lap {} seconds').format(
                laps, format_seconds(last), format_seconds(best))
        else:
            text = self._texts.tr('No laps yet')
        race = self._rhapi.race
        if race.unlimited_time is not None and not race.unlimited_time                 and race.race_time_sec is not None and race.start_time_internal is not None:
            elapsed = self._clock() - race.start_time_internal
            remaining = max(0, int(race.race_time_sec - elapsed))
            text += self._texts.tr(', {} seconds remaining').format(remaining)
        return text
