"""Travel time shared by the field's wind, tree crowns and the lightweight meadow."""

from math import sin


def wind_time(now):
    # Integrate two slow changes of pace. Speed stays between 55% and 145%
    # without accumulating frame deltas or jumping when a map is loaded.
    return now + .64 * sin(.48 * now) + .12 * sin(1.19 * now)
