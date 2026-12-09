"""Exact rational core: Hold and interval Bounds. No silent widening.

Everything here is exact over the rationals. Floats, booleans, NaN and
infinity are refused at the door; see :mod:`ifp.floatio` for the one
labelled float adapter. The unit-free helpers ``_q`` and ``_divide`` are
private: a public value always travels with a unit, as a
:class:`~ifp.quantity.Quantity` or a :class:`~ifp.result.Result`.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import isqrt
from typing import TYPE_CHECKING, Optional, Union

if TYPE_CHECKING:
    from .quantity import Quantity, Role
    from .result import Result

Exact = Union[int, str, Fraction]
"""Exact dimensionless input: an int, a rational string or a Fraction."""


class Hold(ValueError):
    """Refusal with a machine-readable code.

    Parameters
    ----------
    code : str
        Short upper-case reason code.
    detail : str, optional
        Human-readable explanation naming the operands and the operation.

    Attributes
    ----------
    code : str
        The reason code.
    detail : str
        The explanation, empty if none was given.

    Raises
    ------
    None
        Building a Hold does not raise; it is the exception that the
        library raises (a subclass of ``ValueError``).

    Examples
    --------
    >>> str(Hold('ZERO_DENOMINATOR', 'x / 0'))
    'HOLD ZERO_DENOMINATOR: x / 0'
    """

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__('HOLD ' + code + (': ' + detail if detail else ''))


def _q(x: Exact) -> Fraction:
    """Convert an int, rational string or Fraction to an exact Fraction.

    Parameters
    ----------
    x : int or str or Fraction
        Dimensionless exact number. Floats and booleans are refused.

    Returns
    -------
    Fraction
        The exact value (unit ``1``).

    Raises
    ------
    TypeError
        If ``x`` is a float, bool, None or any other type.
    Hold
        ``ZERO_DENOMINATOR`` for a string with a zero denominator;
        ``NOT_AN_EXACT_NUMBER`` for a string that is not a rational
        (``'nan'``, ``'inf'``, text).

    Examples
    --------
    >>> _q('1/3') + _q(1)
    Fraction(4, 3)
    """
    if type(x) not in (int, str, Fraction):
        raise TypeError('use int, rational string or Fraction')
    try:
        return Fraction(x)
    except ZeroDivisionError as exc:
        raise Hold('ZERO_DENOMINATOR', 'rational string %r has a zero denominator' % (x,)) from exc
    except ValueError as exc:
        raise Hold('NOT_AN_EXACT_NUMBER',
                   '%r is not an exact rational (NaN, infinity and text are refused)' % (x,)) from exc


def _divide(a: Exact, b: Exact) -> Fraction:
    """Exact quotient ``a / b``; refuses division by zero.

    Parameters
    ----------
    a, b : int or str or Fraction
        Dividend and divisor (dimensionless, unit ``1``).

    Returns
    -------
    Fraction
        ``a / b`` (unit ``1``).

    Raises
    ------
    TypeError
        If an argument is not an exact number.
    Hold
        ``INDETERMINATE_0_OVER_0`` if both are zero, ``ZERO_DENOMINATOR`` if
        only ``b`` is zero.

    Examples
    --------
    >>> _divide(1, 3)
    Fraction(1, 3)
    """
    x, y = _q(a), _q(b)
    if y == 0:
        raise Hold('INDETERMINATE_0_OVER_0' if x == 0 else 'ZERO_DENOMINATOR')
    return x / y


@dataclass(frozen=True, init=False)
class Bounds:
    """Closed rational interval ``[lo, hi]``; the true value lies inside.

    Parameters
    ----------
    lo, hi : int or str or Fraction
        End points (same unit, caller's). Must satisfy ``lo <= hi``.

    Raises
    ------
    TypeError
        If an end point is not an exact number.
    ValueError
        If the bounds are reversed.

    Examples
    --------
    >>> Bounds(1, 2) + Bounds('1/2', 1)
    Bounds(lo=Fraction(3, 2), hi=Fraction(3, 1))
    """
    lo: Fraction
    hi: Fraction

    def __init__(self, lo: Exact, hi: Exact) -> None:
        a, b = _q(lo), _q(hi)
        if a > b:
            raise ValueError('reversed bounds')
        object.__setattr__(self, 'lo', a)
        object.__setattr__(self, 'hi', b)

    @property
    def width(self) -> Fraction:
        """Width ``hi - lo`` of the interval (same unit as the bounds).

        Returns
        -------
        Fraction
            ``hi - lo``.

        Raises
        ------
        None
            Exact subtraction of two Fractions; it never raises.

        Examples
        --------
        >>> Bounds(1, 3).width
        Fraction(2, 1)
        """
        return self.hi - self.lo

    @property
    def sign(self) -> Optional[int]:
        """Sign of the interval if it is certain.

        Returns
        -------
        int or None
            ``1``, ``-1`` or ``0`` if the sign is certain, else ``None`` (no unit).

        Raises
        ------
        None
            Pure comparison of the two end points; it never raises.

        Examples
        --------
        >>> Bounds(1, 2).sign
        1
        """
        if self.lo > 0:
            return 1
        if self.hi < 0:
            return -1
        if self.lo == self.hi == 0:
            return 0
        return None

    def __add__(self, b: 'Bounds') -> 'Bounds':
        """Interval sum: ``[lo+b.lo, hi+b.hi]``."""
        return Bounds(self.lo + b.lo, self.hi + b.hi)

    def __sub__(self, b: 'Bounds') -> 'Bounds':
        """Interval difference: ``[lo-b.hi, hi-b.lo]``."""
        return Bounds(self.lo - b.hi, self.hi - b.lo)

    def __neg__(self) -> 'Bounds':
        """Interval negation: ``[-hi, -lo]``."""
        return Bounds(-self.hi, -self.lo)

    def contains(self, x: Exact) -> bool:
        """Return True if the exact rational ``x`` lies in ``[lo, hi]``.

        Parameters
        ----------
        x : int, str or Fraction
            Exact rational, in the same unit as the bounds.

        Returns
        -------
        bool
            Membership (no unit).

        Raises
        ------
        Hold
            If ``x`` is not an exact rational (for example a float).

        Examples
        --------
        >>> Bounds(1, 2).contains(1)
        True
        """
        return self.lo <= _q(x) <= self.hi

    def __mul__(self, b: 'Bounds') -> 'Bounds':
        """Interval product: min and max of the four end-point products."""
        v = [a * c for a in (self.lo, self.hi) for c in (b.lo, b.hi)]
        return Bounds(min(v), max(v))

    def __truediv__(self, b: 'Bounds') -> 'Bounds':
        """Interval quotient; ``Hold ZERO_IN_DENOMINATOR_BOUNDS`` if ``0`` is in ``b``."""
        if b.lo <= 0 <= b.hi:
            raise Hold('ZERO_IN_DENOMINATOR_BOUNDS')
        return self * Bounds(1 / b.hi, 1 / b.lo)


def _certify_root(lo: Fraction, hi: Fraction, v: Fraction) -> Bounds:
    """Return ``Bounds(lo, hi)`` if ``lo**2 <= v < hi**2``, else raise."""
    if not lo * lo <= v < hi * hi:
        raise ArithmeticError('root certificate failed: %s**2 <= %s < %s**2 does not hold' % (lo, v, hi))
    return Bounds(lo, hi)


def _sqrt_core(v: Fraction, digits: int) -> Bounds:
    a, b = isqrt(v.numerator), isqrt(v.denominator)
    if a * a == v.numerator and b * b == v.denominator:
        return Bounds(Fraction(a, b), Fraction(a, b))
    s = 10 ** digits
    k = isqrt(v.numerator * s * s // v.denominator)
    return _certify_root(Fraction(k, s), Fraction(k + 1, s), v)


def sqrt_bounds(x: Union[Exact, 'Quantity'], *, digits: int,
                role: Union['Role', str] = 'MEASURED') -> 'Result':
    """Certified rational bounds on a square root (integer certificate).

    An exact rational square stays a point; otherwise the bounds are
    ``[k/10**digits, (k+1)/10**digits]`` with ``lo**2 <= x < hi**2`` checked.

    Parameters
    ----------
    x : int or str or Fraction or Quantity
        Non-negative radicand. A bare exact number is dimensionless (unit
        ``1``); a :class:`~ifp.quantity.Quantity` must hold an exact point and
        have only even native exponents, so that the root has a whole-number
        unit.
    digits : int
        Decimal digit budget, ``0 <= digits <= 10000``.
    role : Role or str, optional
        Role of a bare ``x`` (ignored for a Quantity, which has its own).

    Returns
    -------
    Result
        Enclosure of ``sqrt(x)`` as ``Bounds`` in the unit of ``x`` halved
        (``Tick^2`` gives ``Tick``); ``error`` is the enclosure width. The
        result keeps the ``reader_id`` of a Quantity ``x``.

    Raises
    ------
    TypeError
        If ``x`` is not an exact number or a Quantity.
    ValueError
        If ``digits`` is not an int in ``[0, 10000]``.
    Hold
        ``NEGATIVE_RADICAND_REAL_READOUT`` if ``x < 0``; ``UNIT_NOT_SQUARE``
        if a native exponent is odd; ``SQRT_OF_INTERVAL`` for an interval
        Quantity.

    Examples
    --------
    >>> sqrt_bounds(2, digits=2).value
    Bounds(lo=Fraction(141, 100), hi=Fraction(71, 50))
    >>> sqrt_bounds('9/4', digits=2).unit
    '1'
    """
    from .quantity import NativeDim, Quantity, Role
    from .result import FLOAT_APPROX, Result
    if type(digits) is not int or not 0 <= digits <= 10000:
        raise ValueError('finite digit budget')
    if isinstance(x, Quantity):
        xv = x.value
        if isinstance(xv, Bounds):
            raise Hold('SQRT_OF_INTERVAL', 'square root of the interval value %s %s is not supported' % (xv, x.unit))
        if x.dim.point or any(e % 2 for e in x.dim.powers):
            raise Hold('UNIT_NOT_SQUARE',
                       'cannot take the square root of a value in %s: every native exponent must be even' % x.unit)
        if xv < 0:
            raise Hold('NEGATIVE_RADICAND_REAL_READOUT', 'square root of %s %s is not a real readout' % (xv, x.unit))
        unit = NativeDim(tuple(e // 2 for e in x.dim.powers)).label
        b = _sqrt_core(xv, digits)
        return Result(b, unit, None if x.exactness == FLOAT_APPROX else b.width, 'OK', x.role,
                      x.provenance, x.exactness, reader_id=x.reader_id)
    v = _q(x)
    if v < 0:
        raise Hold('NEGATIVE_RADICAND_REAL_READOUT', 'square root of %s (unit 1) is not a real readout' % (v,))
    b = _sqrt_core(v, digits)
    r = Role.parse(role)
    return Result(b, '1', b.width, 'OK', r, (r.value + ':sqrt_bounds',))
