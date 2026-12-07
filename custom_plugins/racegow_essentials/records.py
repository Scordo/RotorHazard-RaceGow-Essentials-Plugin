"""Consecutive-laps record tracking. Pure Python, no RotorHazard imports."""


def best_consecutive(leaderboard, pilot_id, count):
    """Return the pilot's best consecutive time (ms) for `count` laps, or None."""
    if not leaderboard:
        return None
    for entry in leaderboard.get('by_consecutives') or []:
        if entry.get('pilot_id') == pilot_id:
            if entry.get('consecutives_base') == count and entry.get('consecutives_raw'):
                return entry['consecutives_raw']
            return None
    return None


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
