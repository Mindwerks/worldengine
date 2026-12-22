try:
    import numba
except ImportError:  # there are no Numba wheels for Intel Macs, the loops are only slower without it
    numba = None  # type: ignore[assignment]


def compiled(function):
    if numba is None:
        return function
    try:
        return numba.njit(cache=True)(function)
    except RuntimeError:  # no writable directory for the cache
        return numba.njit(function)
