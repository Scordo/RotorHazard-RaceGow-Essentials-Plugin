"""Consecutive-laps record tracking. Pure Python, no RotorHazard imports."""
from urllib.parse import urlencode


def _consecutive_entry(leaderboard, pilot_id, count):
    """The pilot's `by_consecutives` entry if it covers a full window of `count` laps, or None."""
    if not leaderboard:
        return None
    for entry in leaderboard.get('by_consecutives') or []:
        if entry.get('pilot_id') == pilot_id:
            if entry.get('consecutives_base') == count and entry.get('consecutives_raw'):
                return entry
            return None
    return None


def best_consecutive(leaderboard, pilot_id, count):
    """Return the pilot's best consecutive time (ms) for `count` laps, or None."""
    entry = _consecutive_entry(leaderboard, pilot_id, count)
    return entry['consecutives_raw'] if entry else None


def consecutive_source(leaderboard, pilot_id, count):
    """Return RotorHazard's `consecutives_source` (heat, round, lap_start, lap_end) for that time, or None."""
    entry = _consecutive_entry(leaderboard, pilot_id, count)
    return (entry.get('consecutives_source') or None) if entry else None


def _saved_race(event_results, heat_id, round_id, pilot_id):
    """The saved race (round entry) of the event results that has the pilot, or None."""
    heats = (event_results or {}).get('heats') or {}
    heat = heats.get(heat_id) or heats.get(str(heat_id))
    for race in (heat or {}).get('rounds') or []:
        if str(race.get('id')) == str(round_id):
            if any(node.get('pilot_id') == pilot_id for node in race.get('nodes') or []):
                return race
            return None
    return None


def marshal_url(event_results, pilot_id, source):
    """Marshal page deep link to the laps of a saved consecutive time, built like RotorHazard's Results page.

    `lap` is the race's crossing index (non-deleted, from 0): with a holeshot start the first crossing is
    the start, with the 'first lap' start behavior (1) it is lap 1. Links to the race only when the race
    or the lap range is unknown. None without heat and round.
    """
    if not source or not source.get('heat') or not source.get('round'):
        return None
    params = {'heat': source['heat'], 'round': source['round'], 'pilot': pilot_id}
    race = _saved_race(event_results, source['heat'], source['round'], pilot_id)
    lap_start, lap_end = source.get('lap_start'), source.get('lap_end')
    if race and lap_start:
        meta = (race.get('leaderboard') or {}).get('meta') or {}
        offset = 0 if meta.get('start_behavior') == 1 else 1
        params['lap'] = offset + lap_start - 1
        count = (lap_end or lap_start) - lap_start + 1
        if count > 1:
            params['count'] = count
    return '/marshal?' + urlencode(params)


def _is_record(current_ms, event_best_ms):
    return current_ms is not None and (event_best_ms is None or current_ms < event_best_ms)


class RecordTracker:
    def __init__(self):
        self._announced = None

    def reset(self):
        self._announced = None

    def check(self, current_ms, event_best_ms):
        if not _is_record(current_ms, event_best_ms):
            return None
        if self._announced is not None and current_ms >= self._announced:
            return None
        self._announced = current_ms
        return current_ms

    def recalculate(self, current_ms, event_best_ms):
        self._announced = current_ms if _is_record(current_ms, event_best_ms) else None


def format_seconds(ms):
    return f"{ms / 1000:.2f}"
