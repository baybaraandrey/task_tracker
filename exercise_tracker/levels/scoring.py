"""Practice scale v1. Keep the versioned parameters immutable for historical awards."""
from bisect import bisect_left, bisect_right
from itertools import accumulate

VERSION = "practice-v1"
CAP = 1000
THRESHOLDS = tuple(round(99900 * (i / 999) ** 1.20) for i in range(CAP))
assert len(THRESHOLDS) == CAP and THRESHOLDS[0] == 0 and THRESHOLDS[-1] == 99900
assert all(a < b for a, b in zip(THRESHOLDS, THRESHOLDS[1:]))


def level(xp):
    return bisect_right(THRESHOLDS, max(0, xp))


def position(xp):
    current = level(xp)
    if current == CAP:
        return CAP
    base = THRESHOLDS[current - 1]
    return current + (max(0, xp) - base) / (THRESHOLDS[current] - base)


def targets(xp, earned, planned):
    """Index each threshold in a single ordered sequence of awards.

    A solve crossing a boundary contributes to both adjacent intervals.
    """
    history = list(accumulate(earned))
    future = list(accumulate(planned, initial=xp))
    assert sum(earned) == xp
    totals = history + future[1:]
    result = []
    for i, threshold in enumerate(THRESHOLDS):
        gap = max(0, threshold - xp)
        first = bisect_right(totals, THRESHOLDS[i-1]) if i else 0
        stop = min(len(totals), bisect_left(totals, threshold) + 1) if i else 0
        result.append(dict(xp=threshold, gap=gap, first=first, stop=stop,
                           count=bisect_left(future, threshold) if threshold <= future[-1] else None,
                           short=max(0, threshold - future[-1])))
    return result
