"""Independent re-check of a recurrence result (different code path).

The computation uses Berlekamp-Massey discrepancies. This module instead
replays the characteristic polynomial as a sliding-window inner product over
every window of the records and demands an exact zero residual.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from .idm_core import Hold
from .io import Series
from .result import Result

ALGORITHM = 'recurrence-replay'
ALGORITHM_VERSION = '1'


@dataclass(frozen=True)
class Receipt:
    """Evidence that a result was re-checked.

    Parameters
    ----------
    input_hash : str
        SHA-256 hex of the canonical series (records, time base, units).
    algorithm : str
        Name of the checking algorithm.
    algorithm_version : str
        Version of the checking algorithm.
    result_hash : str
        SHA-256 hex of the checked result value and unit.
    windows : int
        Number of windows replayed (residuals checked, all exactly 0).

    Raises
    ------
    None
        A plain data holder; construction does not validate or raise.

    Examples
    --------
    >>> from ifp.signal import analyze
    >>> s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> rc = verify(analyze(s, verify=False), s)
    >>> (rc.algorithm, rc.algorithm_version, rc.windows)
    ('recurrence-replay', '1', 4)
    """
    input_hash: str
    algorithm: str
    algorithm_version: str
    result_hash: str
    windows: int


def _h(text: str) -> str:
    return sha256(text.encode('utf-8')).hexdigest()


def series_hash(series: Series) -> str:
    """SHA-256 hex of the canonical text form of a series.

    Parameters
    ----------
    series : Series
        Records in ``series.value_unit``.

    Returns
    -------
    str
        64 hex characters.

    Raises
    ------
    TypeError
        If ``series`` is not a Series.

    Examples
    --------
    >>> s = Series((1, 2), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> len(series_hash(s))
    64
    """
    if not isinstance(series, Series):
        raise TypeError('Series required')
    vals = ','.join('%d/%d' % (v.numerator, v.denominator) for v in series.values)
    head = '|'.join((str(series.t0), str(series.dt), series.time_unit,
                     series.value_unit, series.reader_id, series.role.value))
    return _h(head + '|' + vals)


def verify(result: Result, series: Series) -> Receipt:
    """Replay a characteristic polynomial over every record; residual must be 0.

    Parameters
    ----------
    result : Result
        An OK result from :func:`ifp.signal.analyze`; ``value`` is the monic
        polynomial (tuple of Fractions, degree 0 up).
    series : Series
        The records the result claims to describe.

    Returns
    -------
    Receipt
        Hash of the input, algorithm and version, hash of the result, and the
        number of windows replayed.

    Raises
    ------
    TypeError
        If the arguments have the wrong types.
    Hold
        ``CANNOT_VERIFY_HOLD`` for a HOLD result; ``BAD_POLYNOMIAL`` if the
        value is not a monic polynomial; ``UNDERDETERMINED`` if fewer than
        ``2L+1`` records; ``RESIDUAL_NONZERO`` if any window is not exactly 0.

    Examples
    --------
    >>> from ifp.signal import analyze
    >>> s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> verify(analyze(s, verify=False), s).windows
    4
    """
    if not isinstance(result, Result) or not isinstance(series, Series):
        raise TypeError('Result and Series required')
    if result.status != 'OK':
        raise Hold('CANNOT_VERIFY_HOLD', 'result is a HOLD: %s' % result.reason)
    p = result.value
    if (not isinstance(p, tuple) or not p or not all(isinstance(x, Fraction) for x in p)
            or p[-1] != 1):
        raise Hold('BAD_POLYNOMIAL', 'monic polynomial of Fractions required')
    L = len(p) - 1
    vals = series.values
    if len(vals) < 2 * L + 1:
        raise Hold('UNDERDETERMINED', 'need at least %d records, got %d' % (2 * L + 1, len(vals)))
    windows = 0
    for start in range(len(vals) - L):
        window = vals[start:start + L + 1]
        residual = sum((a * b for a, b in zip(p, window)), Fraction(0))
        if residual != 0:
            raise Hold('RESIDUAL_NONZERO', 'window at record %d has residual %s' % (start, residual))
        windows += 1
    rh = _h('|'.join('%d/%d' % (c.numerator, c.denominator) for c in p) + '|' + result.unit)
    return Receipt(series_hash(series), ALGORITHM, ALGORITHM_VERSION, rh, windows)
