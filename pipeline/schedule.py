"""
Decides *when* each clip should go live, based on how many clips you have
for the day.

Strategy:
    1 clip  -> evening slot only (best single-slot engagement window)
    2 clips -> morning + evening
    3 clips -> morning + afternoon + evening
    4+ clips -> spread evenly across the posting window (default 9am-9pm)

All times are in the LOCAL timezone of the machine running this script.
If a slot's time has already passed today, that clip gets scheduled for
the same slot tomorrow instead.
"""

from datetime import datetime, timedelta, time as dtime

# Default slot times used for the 1-3 clip cases
MORNING = dtime(9, 0)
AFTERNOON = dtime(13, 0)
EVENING = dtime(19, 0)

SLOT_PRESETS = {
    1: [EVENING],
    2: [MORNING, EVENING],
    3: [MORNING, AFTERNOON, EVENING],
}

# Used when there are more than 3 clips: spread evenly between these hours
SPREAD_START_HOUR = 9
SPREAD_END_HOUR = 21


def _spread_slots(n: int) -> list:
    """Evenly spreads n slots across SPREAD_START_HOUR..SPREAD_END_HOUR."""
    if n == 1:
        return [dtime(SPREAD_START_HOUR, 0)]
    span_minutes = (SPREAD_END_HOUR - SPREAD_START_HOUR) * 60
    step = span_minutes / (n - 1)
    slots = []
    for i in range(n):
        total_minutes = int(SPREAD_START_HOUR * 60 + step * i)
        slots.append(dtime(total_minutes // 60, total_minutes % 60))
    return slots


def build_schedule(num_clips: int, start_from: datetime | None = None) -> list:
    """
    Returns a list of `num_clips` datetimes (soonest first), following the
    strategy above. If num_clips > slots-per-day, extra clips roll onto
    following days using the same slot pattern.
    """
    now = start_from or datetime.now()

    if num_clips <= 3:
        day_slots = SLOT_PRESETS[num_clips]
    else:
        day_slots = _spread_slots(4)  # cap daily spread at 4/day

    # Generate slots day by day, in chronological order, skipping any that
    # have already passed today — until we have enough. This avoids the
    # earlier bug where a "rolled to tomorrow" slot could collide with
    # tomorrow's own slot at the same time.
    schedule = []
    day_offset = 0
    while len(schedule) < num_clips:
        for slot_time in day_slots:
            candidate = datetime.combine(now.date() + timedelta(days=day_offset), slot_time)
            if candidate > now:
                schedule.append(candidate)
        day_offset += 1

    return sorted(schedule)[:num_clips]


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for dt in build_schedule(n):
        print(dt.strftime("%A %Y-%m-%d %I:%M %p"))
