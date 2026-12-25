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


def targets(awards):
    """Map each level interval to the credits it contains, including partial awards."""
    history = list(accumulate(awards))
    xp = history[-1] if history else 0
    result = []
    for i, threshold in enumerate(THRESHOLDS):
        first = bisect_right(history, THRESHOLDS[i-1]) if i else 0
        stop = min(len(history), bisect_left(history, threshold) + 1) if i else 0
        result.append(dict(xp=threshold, gap=max(0, threshold - xp), first=first, stop=stop))
    return result
