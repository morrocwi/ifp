"""Quantity: an exact value with a native dimension, a reader and a role.

A :class:`Quantity` never holds a bare number. It carries

* ``value``: an exact ``Fraction`` or an interval :class:`~ifp.idm_core.Bounds`,
* ``dim``: a :class:`NativeDim` over the native axes ``RD``, ``Tick``, ``Hop``,
* ``reader_id``: the identity of the reader (clock) the value belongs to,
* ``role``: one of :class:`Role`,
* ``provenance``: the sorted set of ``ROLE:source`` labels that fed the value.

Addition, subtraction, equality and comparison refuse a dimension or reader
mismatch with a :class:`Hold`. A value whose provenance contains a
``CALIBRATION_INPUT`` can never be used as a ``PREDICTION``.

Native axes: ``RD`` counts distinct retained-record identities; ``Tick`` is a
count of update steps (a duration, not a second); :data:`TICK_POINT` is a
position in that sequence. ``Hop`` is a PROPOSAL axis
(unregistered PROPOSAL), as is the derived unit Blink (a complete
declared reader cycle). Nothing here is an SI unit; a native value reaches an
SI label only through a declared scale (:meth:`ifp.si.Scale.convert`, or
:meth:`ifp.dimensions.Mapping.convert` for a clock window), which checks the
native unit and the reader.
"""
import inspect
import numbers
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction
from typing import Any, Dict, Iterable, List, Optional, Tuple, TypeGuard, Union
from .idm_core import _q, Bounds, Exact, Hold, _divide
from .result import Result, EXACT, FLOAT_APPROX, EXACTNESS

AXES = ('RD', 'Tick', 'Hop')
Value = Union[Fraction, Bounds]
"""Value of a Quantity: an exact Fraction or a rational interval."""


class DimensionMismatch(Hold):
    """Raised when two quantities of different native dimension are combined.

    Parameters
    ----------
    code : str
        Hold reason code.
    detail : str, optional
        Human-readable detail.

    Raises
    ------
    None
        Building the exception does not raise; the arithmetic raises it.

    Examples
    --------
    >>> try:
    ...     Quantity(1, TICK, 'r', 'MEASURED', 'd') + Quantity(1, HOP, 'r', 'MEASURED', 'd')
    ... except DimensionMismatch as e:
    ...     print(e)
    HOLD DIMENSION_MISMATCH: cannot apply + to Tick and Hop
    """


class ReaderMismatch(Hold):
    """Raised when two quantities of different readers are combined.

    Parameters
    ----------
    code : str
        Hold reason code.
    detail : str, optional
        Human-readable detail.

    Raises
    ------
    None
        Building the exception does not raise; the arithmetic raises it.

    Examples
    --------
    >>> try:
    ...     Quantity(1, TICK, 'r', 'MEASURED', 'd') + Quantity(1, TICK, 'q', 'MEASURED', 'd')
    ... except ReaderMismatch as e:
    ...     print(e)
    HOLD READER_MISMATCH: cannot apply + to Tick of reader 'r' and Tick of reader 'q'
    """


@dataclass(frozen=True)
class NativeDim:
    """Integer exponents over the native axes ``(RD, Tick, Hop)``.

    A ``Tick`` count is a duration (a difference). A position in the update
    sequence is a different quantity, :data:`TICK_POINT` (``point=True``):
    point minus point is a duration, point plus duration is a point, and
    point plus point, a point times anything, or a negated point is refused.

    Parameters
    ----------
    powers : tuple of int
        Exactly three integer exponents, in the order of :data:`AXES`.
        Booleans are refused.
    point : bool, optional
        True for a position on the ``Tick`` axis (needs ``powers == (0, 1, 0)``).

    Raises
    ------
    ValueError
        If ``powers`` does not hold exactly three plain integers, or ``point``
        is set on any axis other than ``Tick`` to the first power.

    Examples
    --------
    >>> (TICK * TICK).label
    'Tick^2'
    >>> NativeDim.parse('RD*Tick^-1') == RD / TICK
    True
    >>> TICK_POINT == TICK
    False
    """
    powers: Tuple[int, ...]
    point: bool = False

    def __post_init__(self) -> None:
        p = tuple(self.powers)
        if len(p) != 3 or any(type(x) is not int for x in p):
            raise ValueError('three integer exponents required')
        if type(self.point) is not bool or (self.point and p != (0, 1, 0)):
            raise ValueError('only the first power of Tick can be a point')
        object.__setattr__(self, 'powers', p)

    def _no_point(self, other: 'NativeDim', op: str) -> None:
        if self.point or other.point:
            who = self.label if other is self else '%s and %s' % (self.label, other.label)
            raise Hold('POINT_ARITHMETIC',
                       'cannot apply %s to %s: a point on the Tick axis has no product or power'
                       % (op, who))

    def __mul__(self, other: 'NativeDim') -> 'NativeDim':
        """Return the product dimension (exponents add)."""
        if not isinstance(other, NativeDim):
            raise TypeError('cannot apply * to %s and %r: a NativeDim is required' % (self.label, other))
        self._no_point(other, '*')
        return NativeDim(tuple(a + b for a, b in zip(self.powers, other.powers)))

    def __truediv__(self, other: 'NativeDim') -> 'NativeDim':
        """Return the quotient dimension (exponents subtract)."""
        if not isinstance(other, NativeDim):
            raise TypeError('cannot apply / to %s and %r: a NativeDim is required' % (self.label, other))
        self._no_point(other, '/')
        return NativeDim(tuple(a - b for a, b in zip(self.powers, other.powers)))

    def __pow__(self, exponent: int) -> 'NativeDim':
        """Return the dimension raised to an integer power."""
        if type(exponent) is not int:
            raise TypeError('cannot apply ** to %s: an integer exponent is required, got %r'
                            % (self.label, exponent))
        self._no_point(self, '**')
        return NativeDim(tuple(exponent * a for a in self.powers))

    @property
    def label(self) -> str:
        """Canonical unit string, ``'1'`` for the dimensionless case.

        Returns
        -------
        str
            Unit string such as ``'RD*Tick^-1'``; ``'Tick[point]'`` for
            :data:`TICK_POINT`.

        Raises
        ------
        None
            A pure view of validated exponents; it never raises.

        Examples
        --------
        >>> (RD / TICK).label
        'RD*Tick^-1'
        >>> TICK_POINT.label
        'Tick[point]'
        """
        if self.point:
            return 'Tick[point]'
        parts: List[str] = []
        for name, e in zip(AXES, self.powers):
            if e == 1:
                parts.append(name)
            elif e != 0:
                parts.append('%s^%d' % (name, e))
        return '*'.join(parts) if parts else '1'

    @classmethod
    def parse(cls, text: str) -> 'NativeDim':
        """Parse a unit string such as ``'RD*Tick^-1'``.

        Parameters
        ----------
        text : str
            Unit string, ``'1'`` or factors joined by ``*``.

        Returns
        -------
        NativeDim
            The parsed dimension.

        Raises
        ------
        Hold
            ``UNIT_NOT_DECLARED`` for an unknown or malformed unit string;
            units are never guessed.

        Examples
        --------
        >>> NativeDim.parse('Tick^2') == TICK * TICK
        True
        """
        if type(text) is not str or not text:
            raise Hold('UNIT_NOT_DECLARED', 'unit string required, got %r' % (text,))
        if text == '1':
            return ONE
        if text == 'Tick[point]':
            return TICK_POINT
        p = [0, 0, 0]
        for f in text.split('*'):
            name, sep, e = f.partition('^')
            if name not in AXES:
                raise Hold('UNIT_NOT_DECLARED', 'unknown unit %r' % (text,))
            if sep:
                try:
                    k = int(e)
                except ValueError:
                    raise Hold('UNIT_NOT_DECLARED', 'bad exponent in %r' % (text,)) from None
                if str(k) != e:
                    raise Hold('UNIT_NOT_DECLARED', 'bad exponent in %r' % (text,))
            else:
                k = 1
            p[AXES.index(name)] += k
        return cls(tuple(p))


ONE = NativeDim((0, 0, 0))
RD = NativeDim((1, 0, 0))
TICK = NativeDim((0, 1, 0))
HOP = NativeDim((0, 0, 1))  # PROPOSAL axis, unregistered
TICK_POINT = NativeDim((0, 1, 0), True)  # a position in the update sequence, not a duration


class Role(Enum):
    """What a value is, as evidence.

    ``MEASURED`` is observed data, ``CALIBRATION_INPUT`` (alias ``CAL``) is a
    value used to fix a scale, ``PREDICTION`` is a value derived before seeing
    the reference, ``COMPARATOR`` is an outside value or a difference between
    values of different roles.

    Parameters
    ----------
    value : str
        Enum member value; use the named members or :meth:`parse`.

    Raises
    ------
    ValueError
        If ``value`` is not the value of a member (use :meth:`parse` for a
        typed ``Hold``).

    Examples
    --------
    >>> Role.PREDICTION.value
    'PREDICTION'
    >>> Role.parse('CAL') is Role.CALIBRATION_INPUT
    True
    """
    MEASURED = 'MEASURED'
    CALIBRATION_INPUT = 'CALIBRATION_INPUT'
    PREDICTION = 'PREDICTION'
    COMPARATOR = 'COMPARATOR'

    @classmethod
    def parse(cls, x: object) -> 'Role':
        """Return the :class:`Role` for a Role, its name, or the alias ``'CAL'``.

        Parameters
        ----------
        x : Role or str
            A Role, a role name, or ``'CAL'``.

        Returns
        -------
        Role
            The role (no unit).

        Raises
        ------
        Hold
            ``UNKNOWN_ROLE`` for anything else.

        Examples
        --------
        >>> Role.parse('CAL') is Role.CALIBRATION_INPUT
        True
        """
        if isinstance(x, cls):
            return x
        if x == 'CAL':
            return cls.CALIBRATION_INPUT
        if type(x) is str and x in cls.__members__:
            return cls[x]
        raise Hold('UNKNOWN_ROLE', 'unknown role %r' % (x,))


# The generated signature of an Enum class differs between Python 3.11 and
# 3.13 (``(*values)`` against ``(value)``). A fixed signature keeps the
# documented ``Parameters`` section true on every supported version.
setattr(Role, '__signature__', inspect.Signature(
    [inspect.Parameter('value', inspect.Parameter.POSITIONAL_OR_KEYWORD)]))


def merge_roles(a: Role, b: Role) -> Role:
    """Role of a value built from operands of roles ``a`` and ``b``.

    Parameters
    ----------
    a, b : Role
        Operand roles (no unit).

    Returns
    -------
    Role
        ``a`` if equal; ``CALIBRATION_INPUT`` if either is one (calibration
        taints); otherwise ``COMPARATOR``.

    Raises
    ------
    None
        Pure comparison of two Roles; it never raises.

    Examples
    --------
    >>> merge_roles(Role.MEASURED, Role.CALIBRATION_INPUT) is Role.CALIBRATION_INPUT
    True
    """
    if a is b:
        return a
    if Role.CALIBRATION_INPUT in (a, b):
        return Role.CALIBRATION_INPUT
    return Role.COMPARATOR


_CAL_PREFIX = Role.CALIBRATION_INPUT.value + ':'
_HASH = hash('ifp.quantity.Quantity')

# (operator, left is a point, right is a point) -> dimension of the result.
_AFFINE: Dict[Tuple[str, bool, bool], NativeDim] = {
    ('+', True, False): TICK_POINT,   # point + duration = point
    ('+', False, True): TICK_POINT,   # duration + point = point
    ('-', True, True): TICK,          # point - point = duration
    ('-', True, False): TICK_POINT,   # point - duration = point
}


def _bounds(v: Value) -> Bounds:
    return v if isinstance(v, Bounds) else Bounds(v, v)


def _is_scalar(x: object) -> TypeGuard[Union[int, Fraction]]:
    return type(x) in (int, Fraction)


def _pow_bounds(b: Bounds, n: int) -> Bounds:
    if n < 0:
        return Bounds(1, 1) / _pow_bounds(b, -n)
    out = Bounds(1, 1)
    for _ in range(n):
        out = out * b
    return out


def _exact_scalar(x: object) -> TypeGuard[numbers.Integral]:
    """An exact integer scalar: an int or a NumPy integer (not a bool, float or array)."""
    return isinstance(x, numbers.Integral) and not isinstance(x, bool)


def _label(x: object) -> str:
    """Name an operand for a message: its unit, or that it has none."""
    if isinstance(x, Quantity):
        return x.unit
    return 'a bare %s (no unit)' % type(x).__name__


def _bare(op: str, left: object, right: object, hint: str) -> TypeError:
    return TypeError('bare number refused for %s: cannot apply %s to %s and %s; %s'
                     % (op, op, _label(left), _label(right), hint))


def _unary(op: str, q: 'Quantity', hint: str) -> TypeError:
    return TypeError('cannot apply %s to %s: %s' % (op, q.unit, hint))


_REMAINDER = ('remainder and floor division are not defined for a Quantity '
              '(divide with / by a Quantity or an exact scalar)')
_MATRIX = 'matrix multiplication is not defined for a Quantity'
_BITWISE = 'bitwise and shift operators are not defined for a Quantity'
_MODULO = ('a modulus is not defined for a Quantity '
           '(use q ** n with an int n and no modulus)')


def _binary(op: str, left: object, right: object, why: str = _REMAINDER) -> TypeError:
    return TypeError('cannot apply %s to %s and %s: %s' % (op, _label(left), _label(right), why))


def _numpy_refusal(what: str, operands: object) -> TypeError:
    """Message for a NumPy entry point: the function and the units of its Quantity operands."""
    items = operands if isinstance(operands, (tuple, list)) else (operands,)
    units = ' and '.join(x.unit for x in items if isinstance(x, Quantity))
    return TypeError('cannot apply %s to %s: a Quantity is not a bare number; only multiplication '
                     'or division by an exact integer scalar is defined' % (what, units))


_NOT_NUMBER = ('a Quantity is not a bare number; read .value (an exact Fraction) '
               'and name the unit yourself if you need the number')


@dataclass(frozen=True, init=False, eq=False)
class Quantity:
    """Exact value with native dimension, reader, role and provenance.

    ``==`` compares values, but only between quantities of the same dimension,
    reader and role; anything else raises (it never answers ``False``), the
    same as ``+`` and ``<``. Two intervals are equal only if both are the same
    single point, unequal only if they are disjoint; any overlap raises
    ``OVERLAPPING_BOUNDS``, like ``<``. ``source``, ``provenance`` and
    ``exactness`` are labels, not part of the comparison.

    ``hash`` is one constant, so that it agrees with ``==`` (equal values give
    equal hashes) and every set or dict probe reaches ``==``: a lookup of a
    quantity of another dimension, reader or role raises instead of silently
    missing. A Quantity is therefore a poor dictionary key; key a dictionary
    on ``(value, unit)`` instead.

    Parameters
    ----------
    value : int or str or Fraction or Bounds
        Exact value (unit given by ``dim``). Floats, bools, NaN and inf are
        refused with ``TypeError``.
    dim : NativeDim
        Native dimension; use :data:`ONE` for a dimensionless value.
    reader_id : str
        Identity of the reader or clock the value belongs to.
    role : Role or str
        One of the roles; ``'CAL'`` is accepted for ``CALIBRATION_INPUT``.
    source : str
        Label of where the value came from (recorded in ``provenance``).
    exactness : str, optional
        ``'EXACT'`` (default) or ``'FLOAT_APPROX'``; the latter is set only
        by :func:`ifp.floatio.from_float`.
    provenance : tuple of str, optional
        Set by arithmetic; defaults to ``('ROLE:source',)``.

    Raises
    ------
    TypeError
        If ``value`` is not an exact number or ``dim`` is not a NativeDim.
    ValueError
        If ``reader_id`` or ``source`` is blank, or ``exactness`` unknown.
    Hold
        ``UNKNOWN_ROLE`` for a role that is not declared.

    Examples
    --------
    >>> a = Quantity('1/2', TICK, 'clock-A', 'PREDICTION', 'demo')
    >>> (a + a).value
    Fraction(1, 1)
    >>> (a + a).unit
    'Tick'
    """
    value: Value
    dim: NativeDim
    reader_id: str
    role: Role
    source: str
    exactness: str
    provenance: Tuple[str, ...]

    def __init__(self, value: Union[Exact, Bounds], dim: NativeDim, reader_id: str,
                 role: Union[Role, str], source: str, exactness: str = EXACT,
                 provenance: Tuple[str, ...] = ()) -> None:
        v: Value = value if isinstance(value, Bounds) else _q(value)
        if not isinstance(dim, NativeDim):
            raise TypeError("NativeDim required: pass a NativeDim such as ifp.TICK or "
                            "NativeDim.parse('Tick'), got %s" % type(dim).__name__)
        for name, x in (('reader_id', reader_id), ('source', source)):
            if type(x) is not str or not x.strip():
                raise ValueError('%s required' % name)
        if exactness not in EXACTNESS:
            raise ValueError('exactness must be EXACT or FLOAT_APPROX')
        r = Role.parse(role)
        prov = tuple(sorted(set(provenance))) if provenance else (r.value + ':' + source,)
        object.__setattr__(self, 'value', v)
        object.__setattr__(self, 'dim', dim)
        object.__setattr__(self, 'reader_id', reader_id)
        object.__setattr__(self, 'role', r)
        object.__setattr__(self, 'source', source)
        object.__setattr__(self, 'exactness', exactness)
        object.__setattr__(self, 'provenance', prov)

    # --- views -----------------------------------------------------------
    @property
    def unit(self) -> str:
        """Native unit string of ``dim``.

        Returns
        -------
        str
            Unit string, ``'1'`` if dimensionless.

        Raises
        ------
        None
            A pure view of ``dim``; it never raises.

        Examples
        --------
        >>> Quantity(1, TICK, 'r', 'MEASURED', 'd').unit
        'Tick'
        """
        return self.dim.label

    @property
    def calibration_tainted(self) -> bool:
        """True if the role or any provenance label is CALIBRATION_INPUT.

        Returns
        -------
        bool
            Taint flag (no unit).

        Raises
        ------
        None
            A pure view of role and provenance; it never raises.

        Examples
        --------
        >>> Quantity(1, TICK, 'r', 'MEASURED', 'd').calibration_tainted
        False
        """
        return self.role is Role.CALIBRATION_INPUT or any(
            p.startswith(_CAL_PREFIX) for p in self.provenance)

    def __str__(self) -> str:
        mark = '~' if self.exactness == FLOAT_APPROX else ''
        return '%s%s %s [%s, %s]' % (mark, self.value, self.unit, self.role.value, self.reader_id)

    def result(self) -> Result:
        """Return the value as a :class:`~ifp.result.Result`.

        Returns
        -------
        Result
            ``status='OK'``; ``error`` is the enclosure width (``0`` for an
            exact point, ``None`` for ``FLOAT_APPROX``); ``unit`` is the
            native unit string; ``reader_id`` is the quantity's reader.

        Raises
        ------
        None
            Every field was validated when the Quantity was built.

        Examples
        --------
        >>> Quantity(1, TICK, 'r', 'MEASURED', 'd').result().error
        Fraction(0, 1)
        """
        v = self.value
        err: Optional[Fraction]
        if self.exactness == FLOAT_APPROX:
            err = None
        elif isinstance(v, Bounds):
            err = v.width
        else:
            err = Fraction(0)
        return Result(v, self.unit, err, 'OK', self.role, self.provenance, self.exactness,
                      reader_id=self.reader_id)

    def as_prediction(self) -> 'Quantity':
        """Return ``self`` if it may be used where a PREDICTION is required.

        Returns
        -------
        Quantity
            ``self``, unchanged.

        Raises
        ------
        Hold
            ``CALIBRATION_INPUT_NOT_PREDICTION`` if the value is or contains a
            calibration input; ``ROLE_NOT_PREDICTION`` for any other role.

        Examples
        --------
        >>> q = Quantity(1, TICK, 'r', 'PREDICTION', 'd')
        >>> q.as_prediction() is q
        True
        """
        if self.calibration_tainted:
            raise Hold('CALIBRATION_INPUT_NOT_PREDICTION',
                       'value %s carries CALIBRATION_INPUT in provenance %s; it cannot be scored as a prediction'
                       % (self, self.provenance))
        if self.role is not Role.PREDICTION:
            raise Hold('ROLE_NOT_PREDICTION',
                       'value of %s has role %s, a PREDICTION is required' % (self.unit, self.role.value))
        return self

    # --- guards ----------------------------------------------------------
    def _same_reader(self, other: 'Quantity', op: str) -> None:
        if self.reader_id != other.reader_id:
            raise ReaderMismatch('READER_MISMATCH',
                                 'cannot apply %s to %s of reader %r and %s of reader %r'
                                 % (op, self.unit, self.reader_id, other.unit, other.reader_id))

    def _peer(self, other: object, op: str) -> 'Quantity':
        if not isinstance(other, Quantity):
            raise _bare(op, self, other, 'a Quantity with a unit is required')
        if self.dim != other.dim:
            raise DimensionMismatch('DIMENSION_MISMATCH',
                                    'cannot apply %s to %s and %s' % (op, self.unit, other.unit))
        self._same_reader(other, op)
        return other

    def _no_point(self, other: object, op: str) -> None:
        if self.dim.point or (isinstance(other, Quantity) and other.dim.point):
            who = self.unit if other is self else '%s and %s' % (self.unit, _label(other))
            raise Hold('POINT_ARITHMETIC',
                       'cannot apply %s to %s: only a duration can be scaled, '
                       'multiplied, divided or negated' % (op, who))

    def _affine(self, other: object, op: str) -> 'Quantity':
        """Check an add or subtract that involves a Tick point; return the peer."""
        if not isinstance(other, Quantity):
            raise _bare(op, self, other, 'a Quantity with a unit is required')
        a, b = self.dim, other.dim
        both_tick = (a.point or a == TICK) and (b.point or b == TICK)
        out = _AFFINE.get((op, a.point, b.point)) if both_tick else None
        if out is None:
            raise DimensionMismatch('DIMENSION_MISMATCH',
                                    'cannot apply %s to %s and %s' % (op, self.unit, other.unit))
        self._same_reader(other, op)
        return other

    def __eq__(self, other: object) -> bool:
        """Value equality; raises on a mismatch or on overlapping intervals."""
        q = self._peer(other, '==')
        if self.role is not q.role:
            raise Hold('ROLE_MISMATCH', 'cannot apply == to %s of role %s and %s of role %s'
                       % (self.unit, self.role.value, q.unit, q.role.value))
        a, b = _bounds(self.value), _bounds(q.value)
        if a.hi < b.lo or b.hi < a.lo:
            return False
        if a.lo == a.hi == b.lo == b.hi:
            return True
        raise Hold('OVERLAPPING_BOUNDS', 'cannot decide %s == %s: the enclosures overlap'
                   % (self, q))

    def __hash__(self) -> int:
        return _HASH

    def _make(self, value: Value, dim: NativeDim, o: 'Quantity',
              reader: Optional[str] = None) -> 'Quantity':
        exact = FLOAT_APPROX if FLOAT_APPROX in (self.exactness, o.exactness) else EXACT
        prov = tuple(sorted(set(self.provenance) | set(o.provenance)))
        role = merge_roles(self.role, o.role)
        if any(p.startswith(_CAL_PREFIX) for p in prov):
            role = Role.CALIBRATION_INPUT
        return Quantity(value, dim, reader or self.reader_id, role,
                        self.source, exact, prov)

    # --- arithmetic ------------------------------------------------------
    def __add__(self, other: object) -> 'Quantity':
        """Sum of two quantities of equal dimension and reader (point plus duration is a point)."""
        if self.dim.point or (isinstance(other, Quantity) and other.dim.point):
            q = self._affine(other, '+')
            dim = _AFFINE[('+', self.dim.point, q.dim.point)]
        else:
            q = self._peer(other, '+')
            dim = self.dim
        a, b = self.value, q.value
        v: Value
        if isinstance(a, Fraction) and isinstance(b, Fraction):
            v = a + b
        else:
            v = _bounds(a) + _bounds(b)
        return self._make(v, dim, q)

    def __sub__(self, other: object) -> 'Quantity':
        """Difference of two quantities of equal dimension and reader (point minus point is a duration)."""
        if self.dim.point or (isinstance(other, Quantity) and other.dim.point):
            q = self._affine(other, '-')
            dim = _AFFINE[('-', self.dim.point, q.dim.point)]
        else:
            q = self._peer(other, '-')
            dim = self.dim
        a, b = self.value, q.value
        v: Value
        if isinstance(a, Fraction) and isinstance(b, Fraction):
            v = a - b
        else:
            v = _bounds(a) - _bounds(b)
        return self._make(v, dim, q)

    def __neg__(self) -> 'Quantity':
        """Negation; role and provenance are kept."""
        self._no_point(self, '-')
        return self._make(-self.value, self.dim, self)

    def __mul__(self, other: object) -> 'Quantity':
        """Product with a Quantity (dimensions add) or an exact int/Fraction scalar."""
        self._no_point(other, '*')
        if _is_scalar(other):
            k = _q(other)
            sv = self.value
            sp: Value = sv * Bounds(k, k) if isinstance(sv, Bounds) else sv * k
            return self._make(sp, self.dim, self)
        if not isinstance(other, Quantity):
            raise _bare('*', self, other, 'use a Quantity or an exact int/Fraction scalar')
        reader = self._product_reader(other, '*')
        a, b = self.value, other.value
        v: Value
        if isinstance(a, Fraction) and isinstance(b, Fraction):
            v = a * b
        else:
            v = _bounds(a) * _bounds(b)
        return self._make(v, self.dim * other.dim, other, reader)

    __rmul__ = __mul__

    def __radd__(self, other: object) -> 'Quantity':
        """Refuse ``bare + Quantity`` (and ``sum``, which starts from ``0``): use :func:`qsum`."""
        raise _bare('+', other, self, 'a Quantity with a unit is required (use qsum to add a list)')

    def __rsub__(self, other: object) -> 'Quantity':
        """Refuse ``bare - Quantity``."""
        raise _bare('-', other, self, 'a Quantity with a unit is required')

    def __rtruediv__(self, other: object) -> 'Quantity':
        """Refuse ``bare / Quantity``."""
        raise _bare('/', other, self, 'divide a Quantity by a Quantity or an exact scalar, '
                    'and write an inverse as a Quantity of the inverse unit')

    def __rpow__(self, other: object, modulo: object = None) -> 'Quantity':
        """Refuse ``base ** Quantity``."""
        if modulo is not None:
            raise _binary('pow', other, self, _MODULO)
        raise _bare('**', other, self, 'an exponent must be an int, not a Quantity')

    def __abs__(self) -> 'Quantity':
        """Refuse ``abs``: it is not defined for a Quantity."""
        raise TypeError('cannot apply abs to %s: not supported for a Quantity' % self.unit)

    # Python number protocols that would drop the unit are refused, each with a
    # message that names the operation and the unit: the remainder and floor
    # division family, rounding, conversion to int, float or complex (which also
    # covers ``math.*`` and NumPy), unary plus and invert, format specs, and the
    # truth value. ``q * 2``, ``q / 2``, ``q ** 2`` and unary minus keep the unit
    # and are supported.
    def __mod__(self, other: object) -> 'Quantity':
        """Refuse ``q % x``."""
        raise _binary('%', self, other)

    def __rmod__(self, other: object) -> 'Quantity':
        """Refuse ``x % q``."""
        raise _binary('%', other, self)

    def __floordiv__(self, other: object) -> 'Quantity':
        """Refuse ``q // x``."""
        raise _binary('//', self, other)

    def __rfloordiv__(self, other: object) -> 'Quantity':
        """Refuse ``x // q``."""
        raise _binary('//', other, self)

    def __divmod__(self, other: object) -> Tuple['Quantity', 'Quantity']:
        """Refuse ``divmod(q, x)``."""
        raise _binary('divmod', self, other)

    def __rdivmod__(self, other: object) -> Tuple['Quantity', 'Quantity']:
        """Refuse ``divmod(x, q)``."""
        raise _binary('divmod', other, self)

    def __matmul__(self, other: object) -> 'Quantity':
        """Refuse ``q @ x``."""
        raise _binary('@', self, other, _MATRIX)

    def __rmatmul__(self, other: object) -> 'Quantity':
        """Refuse ``x @ q``."""
        raise _binary('@', other, self, _MATRIX)

    def __and__(self, other: object) -> 'Quantity':
        """Refuse ``q & x``."""
        raise _binary('&', self, other, _BITWISE)

    def __rand__(self, other: object) -> 'Quantity':
        """Refuse ``x & q``."""
        raise _binary('&', other, self, _BITWISE)

    def __or__(self, other: object) -> 'Quantity':
        """Refuse ``q | x``."""
        raise _binary('|', self, other, _BITWISE)

    def __ror__(self, other: object) -> 'Quantity':
        """Refuse ``x | q``."""
        raise _binary('|', other, self, _BITWISE)

    def __xor__(self, other: object) -> 'Quantity':
        """Refuse ``q ^ x``."""
        raise _binary('^', self, other, _BITWISE)

    def __rxor__(self, other: object) -> 'Quantity':
        """Refuse ``x ^ q``."""
        raise _binary('^', other, self, _BITWISE)

    def __lshift__(self, other: object) -> 'Quantity':
        """Refuse ``q << x``."""
        raise _binary('<<', self, other, _BITWISE)

    def __rlshift__(self, other: object) -> 'Quantity':
        """Refuse ``x << q``."""
        raise _binary('<<', other, self, _BITWISE)

    def __rshift__(self, other: object) -> 'Quantity':
        """Refuse ``q >> x``."""
        raise _binary('>>', self, other, _BITWISE)

    def __rrshift__(self, other: object) -> 'Quantity':
        """Refuse ``x >> q``."""
        raise _binary('>>', other, self, _BITWISE)

    def __array_ufunc__(self, ufunc: Any, method: str, *inputs: object, **kwargs: object) -> object:
        """Refuse every NumPy ufunc, naming it and the units.

        The one exception is ``multiply`` of a Quantity by an exact integer
        scalar (``np.int64(2) * q``) and ``true_divide`` of a Quantity by one;
        these keep the unit, exactly like ``q * 2`` and ``q / 2``.
        """
        name = str(getattr(ufunc, '__name__', ufunc))
        if method == '__call__' and not kwargs and len(inputs) == 2:
            a, b = inputs
            if name == 'multiply':
                if a is self and _exact_scalar(b):
                    return self * int(b)
                if b is self and _exact_scalar(a):
                    return int(a) * self
            if name in ('divide', 'true_divide') and a is self and _exact_scalar(b):
                return self / int(b)
        raise _numpy_refusal('numpy ' + name + ('' if method == '__call__' else '.' + method), inputs)

    def __array_function__(self, func: Any, types: object, args: object, kwargs: object) -> object:
        """Refuse every NumPy array function (``np.sum(q)``, ``np.round(q)``, ``np.dot(q, q)``)."""
        raise _numpy_refusal('numpy ' + str(getattr(func, '__name__', func)), args)

    def __round__(self, ndigits: Optional[int] = None) -> int:
        """Refuse ``round(q)``: rounding would drop the unit."""
        raise _unary('round', self, 'rounding is not defined for a Quantity; use '
                     'ifp.display.round_outward for an outward-rounded value')

    def __trunc__(self) -> int:
        """Refuse ``math.trunc(q)``."""
        raise _unary('math.trunc', self, _NOT_NUMBER)

    def __floor__(self) -> int:
        """Refuse ``math.floor(q)``."""
        raise _unary('math.floor', self, _NOT_NUMBER)

    def __ceil__(self) -> int:
        """Refuse ``math.ceil(q)``."""
        raise _unary('math.ceil', self, _NOT_NUMBER)

    def __int__(self) -> int:
        """Refuse ``int(q)``."""
        raise _unary('int', self, _NOT_NUMBER)

    def __float__(self) -> float:
        """Refuse ``float(q)``, ``math.*(q)`` and NumPy conversion."""
        raise _unary('float', self, _NOT_NUMBER)

    def __complex__(self) -> complex:
        """Refuse conversion to a complex number."""
        raise _unary('complex', self, _NOT_NUMBER)

    def __index__(self) -> int:
        """Refuse use as an index or ``operator.index(q)``."""
        raise _unary('index', self, _NOT_NUMBER)

    def __pos__(self) -> 'Quantity':
        """Refuse unary plus."""
        raise _unary('unary +', self, 'not supported for a Quantity (it would change nothing)')

    def __invert__(self) -> 'Quantity':
        """Refuse ``~q``."""
        raise _unary('~', self, 'bitwise invert is not defined for a Quantity')

    def __bool__(self) -> bool:
        """Refuse a truth value: ``bool(0 Tick)`` must not silently be true."""
        raise _unary('bool', self, 'a Quantity has no truth value; compare it with a Quantity '
                     'of the same unit, for example q == Quantity(0, ...)')

    def __format__(self, spec: str) -> str:
        """Format as ``str``; a format spec would drop the unit and is refused."""
        if spec:
            raise _unary('format spec %r' % spec, self,
                         'a Quantity is formatted with an empty spec only; use str(q)')
        return str(self)

    def __truediv__(self, other: object) -> 'Quantity':
        """Quotient with a Quantity (dimensions subtract) or an exact scalar."""
        self._no_point(other, '/')
        if _is_scalar(other):
            k = _q(other)
            if k == 0:
                raise Hold('ZERO_DENOMINATOR', 'division of %s by zero' % self)
            sv = self.value
            sp: Value = sv * Bounds(1 / k, 1 / k) if isinstance(sv, Bounds) else sv / k
            return self._make(sp, self.dim, self)
        if not isinstance(other, Quantity):
            raise _bare('/', self, other, 'use a Quantity or an exact int/Fraction scalar')
        reader = self._product_reader(other, '/')
        a, b = self.value, other.value
        v: Value
        if isinstance(a, Fraction) and isinstance(b, Fraction):
            v = _divide(a, b)
        else:
            v = _bounds(a) / _bounds(b)
        return self._make(v, self.dim / other.dim, other, reader)

    def __pow__(self, n: int, modulo: object = None) -> 'Quantity':
        """Integer power; the dimension exponents scale by ``n``."""
        if modulo is not None:
            raise _binary('pow', self, n, _MODULO)
        if type(n) is not int:
            raise TypeError('cannot apply ** to %s: an integer exponent is required, got %r'
                            % (self.unit, n))
        self._no_point(self, '**')
        v = self.value
        out: Value
        if isinstance(v, Bounds):
            out = _pow_bounds(v, n)
        elif n < 0:
            out = _divide(1, v) ** (-n)
        else:
            out = v ** n
        return self._make(out, self.dim ** n, self)

    def _product_reader(self, other: 'Quantity', op: str) -> str:
        # A dimensionless value belongs to its reader like any other: it never
        # carries another reader's value across (no laundering through ONE).
        self._same_reader(other, op)
        return self.reader_id

    # --- order -----------------------------------------------------------
    def _cmp(self, other: object, op: str, strict: bool,
             shown: Optional[Tuple['Quantity', 'Quantity']] = None) -> bool:
        q = self._peer(other, op)
        a, b = _bounds(self.value), _bounds(q.value)
        if strict:
            if a.hi < b.lo:
                return True
            if a.lo >= b.hi:
                return False
        else:
            if a.hi <= b.lo:
                return True
            if a.lo > b.hi:
                return False
        left, right = shown if shown is not None else (self, q)
        raise Hold('OVERLAPPING_BOUNDS', 'cannot decide %s %s %s: the enclosures overlap'
                   % (left, op, right))

    def __lt__(self, other: object) -> bool:
        """Strict order; ``Hold`` if the enclosures overlap."""
        return self._cmp(other, '<', True)

    def __le__(self, other: object) -> bool:
        """Non-strict order; ``Hold`` if the enclosures overlap."""
        return self._cmp(other, '<=', False)

    def __gt__(self, other: object) -> bool:
        """Strict order (reverse of ``<``)."""
        q = self._peer(other, '>')
        return q._cmp(self, '>', True, (self, q))

    def __ge__(self, other: object) -> bool:
        """Non-strict order (reverse of ``<=``)."""
        q = self._peer(other, '>=')
        return q._cmp(self, '>=', False, (self, q))


def _bare_item(index: int, item: object) -> TypeError:
    return TypeError('bare number refused for qsum: item %d is %s; a Quantity with a unit is required'
                     % (index, _label(item)))


def _both(a: object, b: object, op: str) -> None:
    for x in (a, b):
        if not isinstance(x, Quantity):
            raise _bare(op, a, b, 'a Quantity with a unit is required')


def hull(a: Quantity, b: Quantity) -> Quantity:
    """Interval hull of two quantities of equal dimension and reader.

    Parameters
    ----------
    a, b : Quantity
        Operands with the same ``dim`` and ``reader_id``.

    Returns
    -------
    Quantity
        Bounds ``[min(lo), max(hi)]`` in the common unit; role by
        :func:`merge_roles`, provenance the union.

    Raises
    ------
    DimensionMismatch, ReaderMismatch
        If the operands differ in dimension or reader.
    TypeError
        If an operand is a bare number.

    Examples
    --------
    >>> a = Quantity(1, TICK, 'r', 'MEASURED', 's')
    >>> b = Quantity(3, TICK, 'r', 'MEASURED', 's')
    >>> (hull(a, b).value.lo, hull(a, b).value.hi, hull(a, b).unit)
    (Fraction(1, 1), Fraction(3, 1), 'Tick')
    """
    _both(a, b, 'hull')
    a._peer(b, 'hull')
    x, y = _bounds(a.value), _bounds(b.value)
    return a._make(Bounds(min(x.lo, y.lo), max(x.hi, y.hi)), a.dim, b)


def qmin(a: Quantity, b: Quantity) -> Quantity:
    """Smaller of two comparable quantities (``Hold`` if the enclosures overlap).

    Parameters
    ----------
    a, b : Quantity
        Operands of equal dimension and reader.

    Returns
    -------
    Quantity
        The smaller operand's value, in the common unit. Role, provenance
        and exactness are merged from both operands (as for :func:`hull`), so
        a calibration input in either operand taints the result.

    Raises
    ------
    TypeError
        If an operand is not a Quantity.
    DimensionMismatch, ReaderMismatch
        On a mismatch.
    Hold
        ``OVERLAPPING_BOUNDS`` if the order cannot be decided.

    Examples
    --------
    >>> a = Quantity(1, TICK, 'r', 'MEASURED', 's')
    >>> b = Quantity(3, TICK, 'r', 'MEASURED', 's')
    >>> qmin(a, b).value
    Fraction(1, 1)
    """
    _both(a, b, 'qmin')
    pick = a if a < b or a.value == b.value else b
    return a._make(pick.value, a.dim, b)


def qmax(a: Quantity, b: Quantity) -> Quantity:
    """Larger of two comparable quantities (``Hold`` if the enclosures overlap).

    Parameters
    ----------
    a, b : Quantity
        Operands of equal dimension and reader.

    Returns
    -------
    Quantity
        The larger operand's value, in the common unit. Role, provenance and
        exactness are merged from both operands (as for :func:`hull`).

    Raises
    ------
    TypeError
        If an operand is not a Quantity.
    DimensionMismatch, ReaderMismatch
        On a mismatch.
    Hold
        ``OVERLAPPING_BOUNDS`` if the order cannot be decided.

    Examples
    --------
    >>> a = Quantity(1, TICK, 'r', 'MEASURED', 's')
    >>> b = Quantity(3, TICK, 'r', 'MEASURED', 's')
    >>> qmax(a, b).value
    Fraction(3, 1)
    """
    _both(a, b, 'qmax')
    pick = b if a < b or a.value == b.value else a
    return a._make(pick.value, a.dim, b)


def qsum(items: Iterable[Quantity]) -> Quantity:
    """Sum of one or more quantities of equal dimension and reader.

    Parameters
    ----------
    items : iterable of Quantity
        At least one element; a bare ``0`` start value is not accepted.

    Returns
    -------
    Quantity
        The sum, in the common unit.

    Raises
    ------
    ValueError
        If ``items`` is empty.
    TypeError
        If any item is not a Quantity (a bare number or a string has no unit).
    DimensionMismatch, ReaderMismatch
        On any mismatch.

    Examples
    --------
    >>> a = Quantity(1, TICK, 'r', 'MEASURED', 's')
    >>> qsum([a, a, a]).value
    Fraction(3, 1)
    """
    it = iter(items)
    try:
        total = next(it)
    except StopIteration:
        raise ValueError('at least one Quantity required (the unit of an empty sum is unknown)') from None
    if not isinstance(total, Quantity):
        raise _bare_item(0, total)
    for i, x in enumerate(it, 1):
        if not isinstance(x, Quantity):
            raise _bare_item(i, x)
        total = total + x
    return total


def residual(prediction: Quantity, reference: Quantity) -> Quantity:
    """Score a prediction against a reference: ``reference - prediction``.

    Parameters
    ----------
    prediction : Quantity
        Must satisfy :meth:`Quantity.as_prediction`.
    reference : Quantity
        Same dimension and reader as ``prediction``.

    Returns
    -------
    Quantity
        The difference, in the common unit, role ``COMPARATOR``.

    Raises
    ------
    Hold
        ``CALIBRATION_INPUT_NOT_PREDICTION`` or ``ROLE_NOT_PREDICTION`` if the
        prediction is not a clean prediction; dimension or reader mismatch.

    Examples
    --------
    >>> p = Quantity(3, TICK, 'r', 'PREDICTION', 's')
    >>> m = Quantity(5, TICK, 'r', 'MEASURED', 's')
    >>> (residual(p, m).value, residual(p, m).unit)
    (Fraction(2, 1), 'Tick')
    """
    prediction.as_prediction()
    return reference - prediction
