"""Cone membership and cone product, exact over the rationals.

Declared on the finite readout of a reader: for a position ``x`` (Hop), an
elapsed count ``t`` (Tick) and a rational squared speed ``v2`` (Hop^2/Tick^2),
the point is in the cone when ``x^2 <= v2 * t^2``. No square root is taken,
because ``v2`` is the declared quantity.

The two objects are the cone relation (membership) and the cone product
``Q_v = v2 * t^2 - x^2``, a finite diagnostic. No Coq theorem about the cone
ships in this package; the Coq files cover only rational interval soundness and
feasibility (see the README).

The kappa rescaling, the factor Gamma_R and the observer transforms are
PROPOSAL and are not implemented here.
"""
from fractions import Fraction
from .idm_core import Bounds, Hold
from .quantity import Quantity, DimensionMismatch, ReaderMismatch, HOP, TICK
from .result import Result, FLOAT_APPROX

__all__ = ['in_cone', 'cone_product']

_V2 = (HOP * HOP) / (TICK * TICK)
_HOP2 = HOP * HOP


def _check(x: Quantity, t: Quantity, v2: Quantity) -> None:
    for name, q, dim in (('x', x, HOP), ('t', t, TICK), ('v2', v2, _V2)):
        if not isinstance(q, Quantity):
            raise TypeError('bare number refused for %s: expected a Quantity in %s, got a bare %s (no unit)'
                            % (name, dim.label, type(q).__name__))
        if q.dim != dim:
            raise DimensionMismatch('DIMENSION_MISMATCH',
                                    '%s must be in %s, got %s' % (name, dim.label, q.unit))
    if not (x.reader_id == t.reader_id == v2.reader_id):
        raise ReaderMismatch('READER_MISMATCH',
                             'x, t and v2 must share one reader, got %r, %r, %r'
                             % (x.reader_id, t.reader_id, v2.reader_id))
    v = v2.value
    if (v.lo if isinstance(v, Bounds) else v) < 0:
        raise Hold('NEGATIVE_SQUARED_SPEED',
                   'v2 = %s %s may be negative: a squared speed is not below zero' % (v, v2.unit))


def cone_product(x: Quantity, t: Quantity, v2: Quantity) -> Quantity:
    """Cone product ``Q_v = v2 * t**2 - x**2``.

    Parameters
    ----------
    x : Quantity
        Position, unit Hop.
    t : Quantity
        Elapsed count, unit Tick.
    v2 : Quantity
        Squared speed, unit Hop^2/Tick^2 (exact rational, no square root).

    Returns
    -------
    Quantity
        ``Q_v`` in unit Hop^2, same reader; role and provenance merged from
        the operands (a calibration input taints the result).

    Raises
    ------
    TypeError
        If an argument is not a Quantity.
    DimensionMismatch
        If an argument has the wrong unit.
    ReaderMismatch
        If the readers differ.
    Hold
        ``NEGATIVE_SQUARED_SPEED`` if ``v2`` is, or may be, below zero.

    Examples
    --------
    >>> from ifp import Quantity, HOP, TICK
    >>> x = Quantity(3, HOP, 'A', 'PREDICTION', 'demo')
    >>> t = Quantity(2, TICK, 'A', 'PREDICTION', 'demo')
    >>> v2 = Quantity(4, HOP * HOP / (TICK * TICK), 'A', 'PREDICTION', 'demo')
    >>> cone_product(x, t, v2).value
    Fraction(7, 1)
    """
    _check(x, t, v2)
    return v2 * (t * t) - x * x


def in_cone(x: Quantity, t: Quantity, v2: Quantity) -> Result:
    """Test cone membership ``x**2 <= v2 * t**2`` (equality is inside).

    Parameters
    ----------
    x : Quantity
        Position, unit Hop.
    t : Quantity
        Elapsed count, unit Tick.
    v2 : Quantity
        Squared speed, unit Hop^2/Tick^2 (exact rational, no square root).

    Returns
    -------
    Result
        Unit ``1``; value ``1`` if inside (or on the boundary), ``0`` if
        outside. The exactness is that of the inputs: exact (error ``0``)
        only if every input is exact, ``FLOAT_APPROX`` (error ``None``) as
        soon as one input came through :func:`ifp.floatio.from_float`.

    Raises
    ------
    TypeError
        If an argument is not a Quantity.
    DimensionMismatch
        If an argument has the wrong unit.
    ReaderMismatch
        If the readers differ.
    Hold
        ``OVERLAPPING_BOUNDS`` if interval inputs leave the test undecided;
        ``NEGATIVE_SQUARED_SPEED`` if ``v2`` is, or may be, below zero.

    Examples
    --------
    >>> from ifp import Quantity, HOP, TICK
    >>> v2 = Quantity(1, HOP * HOP / (TICK * TICK), 'A', 'PREDICTION', 'demo')
    >>> t = Quantity(5, TICK, 'A', 'PREDICTION', 'demo')
    >>> in_cone(Quantity(5, HOP, 'A', 'PREDICTION', 'demo'), t, v2).value
    Fraction(1, 1)
    """
    _check(x, t, v2)
    lhs = x * x
    rhs = v2 * (t * t)
    inside = lhs <= rhs          # Hold on overlapping enclosures
    q = rhs - lhs
    err = None if q.exactness == FLOAT_APPROX else Fraction(0)
    return Result(Fraction(1 if inside else 0), '1', err, 'OK', q.role, q.provenance, q.exactness,
                  reader_id=q.reader_id)
