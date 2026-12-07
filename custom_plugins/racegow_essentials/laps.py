"""Pure lap helpers (no RotorHazard imports). Times are in milliseconds."""
import copy


def find_pilot_seat(seat_pilots):
    """Return the one seat with a pilot assigned, or None if there are none or several."""
    seats = [seat for seat, pilot_id in seat_pilots.items() if pilot_id]
    return seats[0] if len(seats) == 1 else None


def recompute_lap_times(laps):
    """Return a copy sorted by time stamp with lap_time recomputed (as the Marshal page does)."""
    result = sorted(copy.deepcopy(laps), key=lambda l: l['lap_time_stamp'])
    previous = None
    for item in result:
        if item['deleted']:
            item['lap_time'] = 0
        else:
            ts = item['lap_time_stamp']
            item['lap_time'] = ts if previous is None else ts - previous
            previous = ts
    return result


def ignore_last_lap(laps):
    """Mark the last counted lap deleted, never the holeshot. Returns (new_laps, ignored_lap)."""
    new_laps = recompute_lap_times(laps)
    counted = [l for l in new_laps if not l['deleted']]
    if len(counted) < 2:
        return copy.deepcopy(laps), None
    target = counted[-1]
    target['deleted'] = True
    return recompute_lap_times(new_laps), _find(new_laps, target['lap_time_stamp'], True)


def restore_lap(laps, lap_time_stamp):
    """Clear 'deleted' on the deleted lap with this time stamp. Returns (new_laps, restored_lap)."""
    if not any(l['deleted'] and l['lap_time_stamp'] == lap_time_stamp for l in laps):
        return laps, None
    new_laps = copy.deepcopy(laps)
    for item in new_laps:
        if item['deleted'] and item['lap_time_stamp'] == lap_time_stamp:
            item['deleted'] = False
            break
    new_laps = recompute_lap_times(new_laps)
    return new_laps, _find(new_laps, lap_time_stamp, False)


def counted_lap_number(laps, lap_time_stamp):
    """Lap number as on the Run page (holeshot = 0) of the counted lap with this time stamp."""
    counted = [l for l in recompute_lap_times(laps) if not l['deleted']]
    for number, item in enumerate(counted):
        if item['lap_time_stamp'] == lap_time_stamp:
            return number
    raise ValueError('no counted lap with time stamp {}'.format(lap_time_stamp))


def _find(laps, lap_time_stamp, deleted):
    for item in laps:
        if item['lap_time_stamp'] == lap_time_stamp and item['deleted'] == deleted:
            return item
    return None
