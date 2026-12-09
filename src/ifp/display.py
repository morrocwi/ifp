"""Display rounding: outward, with a denominator budget. Exact values are never altered."""
from fractions import Fraction
from math import ceil, floor
from typing import Union
from .idm_core import Bounds, Exact, _q
from .quantity import Quantity
from .result import FLOAT_APPROX, Result


def _round_outward(x: Union[Exact, Bounds], denominator: int) -> Bounds:
    if type(denominator) is not int or denominator < 1:
        raise ValueError('positive integer denominator budget required')
    b = x if isinstance(x, Bounds) else Bounds(_q(x), _q(x))
    d = denominator
    return Bounds(Fraction(floor(b.lo * d), d), Fraction(ceil(b.hi * d), d))


def round_outward(x: Quantity, *, denominator: int) -> Result:
    """Round a quantity outward onto the grid ``k / denominator`` of its own unit.

    Parameters
    ----------
    x : Quantity
        Value to round; its unit, role and provenance carry over.
    denominator : int
        Positive integer denominator budget of the display grid
        (dimensionless; grid step is ``1 / denominator`` of the unit of ``x``).

    Returns
    -------
    Result
        ``[floor(lo*d)/d, ceil(hi*d)/d]`` as ``Bounds`` in the unit of ``x``;
        it always contains ``x``, so the display never claims more than the
        exact value supports. ``error`` is the width of the rounded interval
        (``None`` for a ``FLOAT_APPROX`` input).

    Raises
    ------
    ValueError
        If ``denominator`` is not a positive plain integer.
    TypeError
        If ``x`` is not a Quantity (a bare number has no unit to keep).

    Examples
    --------
    >>> from ifp import TICK
    >>> r = round_outward(Quantity('1/3', TICK, 'r', 'MEASURED', 'demo'), denominator=10)
    >>> (r.value, r.unit)
    (Bounds(lo=Fraction(3, 10), hi=Fraction(2, 5)), 'Tick')
    """
    if not isinstance(x, Quantity):
        raise TypeError('Quantity required: a bare number has no unit to keep')
    b = _round_outward(x.value, denominator)
    err = None if x.exactness == FLOAT_APPROX else b.width
    return Result(b, x.unit, err, 'OK', x.role, x.provenance, x.exactness, reader_id=x.reader_id)


def display(x: Union[Quantity, Result, Bounds, Exact], *, denominator: int) -> str:
    """Format a value for display, rounded outward.

    Parameters
    ----------
    x : Quantity or Result or Bounds or Fraction
        Value to show (unit: its own). A Quantity or Result contributes its
        unit and role.
    denominator : int
        Positive denominator budget (dimensionless), see :func:`round_outward`.

    Returns
    -------
    str
        Text such as ``'[3/10, 2/5] Tick (outward, den<=10)'``; the unit
        shown is that of ``x`` (none for a bare Bounds). A value with
        ``FLOAT_APPROX`` exactness is prefixed with ``~``. A HOLD result is
        shown as ``HOLD <reason>``.

    Raises
    ------
    ValueError
        If ``denominator`` is not a positive plain integer.
    TypeError
        If a Result holds a tuple value, which has no single interval.

    Examples
    --------
    >>> display(Bounds('1/3', '1/3'), denominator=10)
    '[3/10, 2/5] (outward, den<=10)'
    """
    unit = ''
    mark = ''
    raw: Union[Exact, Bounds]
    if isinstance(x, (Quantity, Result)):
        unit = ' ' + x.unit
        mark = '~' if x.exactness == FLOAT_APPROX else ''
        if isinstance(x, Result) and x.status == 'HOLD':
            return 'HOLD ' + x.reason
        inner = x.value
        if inner is None or isinstance(inner, tuple):
            raise TypeError('a single value or interval is required')
        raw = inner
    else:
        raw = x
    r = _round_outward(raw, denominator)
    return '%s[%s, %s]%s (outward, den<=%d)' % (mark, r.lo, r.hi, unit, denominator)
