replace() yields None for an empty iterable when window_size > 1

With window_size > 1, replace() yields an item for an empty iterable, and pred gets called with a None that isn't in the input:

    >>> from more_itertools import replace
    >>> list(replace([], lambda *args: False, [9], window_size=2))
    [None]
    >>> list(replace([], lambda *args: True, [9], window_size=2))
    [9]
    >>> list(replace([], lambda *args: False, [9]))
    []

Expected: an empty result and zero predicate calls on an empty input.
