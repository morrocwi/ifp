"""Finite positive multiplicative SI adapter. No default constants or scale.

A :class:`Scale` is fitted from calibration anchors and is the door from
native quantities to a unit label (the clock-window door,
:meth:`ifp.dimensions.Mapping.convert`, applies the same checks). A scale is
always bound to one reader and declares one native dimension. The map is a
pure product ``value * scale``; there are no offset units (degC) and no
prefixed units (cm, km): a unit string outside the declared table is refused
with ``UNIT_NOT_DECLARED``.
"""
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple
from .idm_core import Bounds, Exact, _q, Hold
from .quantity import DimensionMismatch, NativeDim, Quantity, Role, ReaderMismatch
from .quantity import _label as _operand_label
from .result import Result, EXACT, FLOAT_APPROX


def _declared(unit: str) -> None:
    """Refuse a unit string that is not in the declared SI-label table."""
    from .dimensions import dimension
    dimension(unit)


@dataclass(frozen=True)
class Observation:
    """One calibration or validation anchor of a scale.

    Parameters
    ----------
    event : str
        Identity of the matched event (blank refused).
    source : str
        Provenance label (blank refused).
    context : str
        Mapping context the anchor belongs to.
    unit : str
        Target unit of ``observed``.
    native : Bounds
        Native value (native unit).
    observed : Bounds
        Observed value (target ``unit``).
    kind : str
        ``'MEASURED'``, ``'SIMULATED'`` or ``'COMPARATOR'``.
    role : str
        ``'CAL'`` (alias ``'CALIBRATION_INPUT'``) or ``'VALIDATE'``.
    native_dim : NativeDim, optional
        Native dimension of ``native``. Anchors fitted into one scale must
        agree on it.

    Raises
    ------
    ValueError
        If a label is blank, or ``kind`` or ``role`` is unknown.
    TypeError
        If ``native`` or ``observed`` is not a Bounds, or ``native_dim`` is
        neither None nor a NativeDim.
    Hold
        ``UNIT_NOT_DECLARED`` if ``unit`` is not a declared SI-label unit.

    Examples
    --------
    >>> o = Observation('e1', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 2), 'MEASURED', 'CAL')
    >>> o.role
    'CAL'
    """
    event: str
    source: str
    context: str
    unit: str
    native: Bounds
    observed: Bounds
    kind: str
    role: str
    native_dim: Optional[NativeDim] = None

    def __post_init__(self) -> None:
        for v in (self.event, self.source, self.context, self.unit):
            if type(v) is not str or not v.strip():
                raise ValueError('provenance required')
        _declared(self.unit)
        if self.native_dim is not None and not isinstance(self.native_dim, NativeDim):
            raise TypeError('native_dim must be a NativeDim or None')
        if self.kind not in ('MEASURED', 'SIMULATED', 'COMPARATOR'):
            raise ValueError('kind')
        if self.role == 'CALIBRATION_INPUT':
            object.__setattr__(self, 'role', 'CAL')
        if self.role not in ('CAL', 'VALIDATE'):
            raise ValueError('role')
        if not isinstance(self.native, Bounds) or not isinstance(self.observed, Bounds):
            raise TypeError('Bounds required')


@dataclass(frozen=True)
class Scale:
    """Interval scale from a native unit to a declared target unit.

    Parameters
    ----------
    context : str
        Mapping context the scale belongs to.
    unit : str
        Target unit.
    bounds : Bounds
        Admissible scale values (target unit per native unit); the lower
        bound must be positive.
    calibration : tuple of str
        Event identities of the calibration anchors (at least one; the
        anchors are ``CALIBRATION_INPUT`` rows, see :func:`fit`).
    kind : str
        ``'MEASURED'`` or ``'SIMULATED'``.
    reader : str
        Reader the scale is bound to (required, never blank: there is no
        unbound scale).
    native_dim : NativeDim, optional
        Native dimension this scale converts from. A scale that does not
        declare it converts nothing (``NATIVE_DIM_NOT_DECLARED``).

    Raises
    ------
    Hold
        ``UNIT_NOT_DECLARED`` if ``unit`` is not a declared SI-label unit;
        ``POINT_NOT_CONVERTIBLE`` if ``native_dim`` is a Tick point;
        ``INVALID_SCALE`` if the bounds are not positive or no calibration
        anchor is given; ``COMPARATOR_NOT_REFERENCE`` if ``kind`` is not
        ``'MEASURED'`` or ``'SIMULATED'``.
    TypeError
        If ``native_dim`` is neither None nor a NativeDim, or ``bounds`` is
        not a Bounds.
    ValueError
        If ``context``, ``reader`` or an anchor label is blank.

    Examples
    --------
    >>> Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED', 'r').unit
    's'
    """
    context: str
    unit: str
    bounds: Bounds
    calibration: Tuple[str, ...]
    kind: str
    reader: str
    native_dim: Optional[NativeDim] = None

    def __post_init__(self) -> None:
        _declared(self.unit)
        for name, x in (('context', self.context), ('reader', self.reader)):
            if type(x) is not str or not x.strip():
                raise ValueError('%s required' % name)
        if not isinstance(self.bounds, Bounds):
            raise TypeError('Bounds required')
        if self.bounds.lo <= 0:
            raise Hold('INVALID_SCALE', 'scale bounds to %s must be positive, got %s'
                       % (self.unit, self.bounds))
        if (not isinstance(self.calibration, tuple) or not self.calibration
                or any(type(e) is not str or not e.strip() for e in self.calibration)):
            raise Hold('INVALID_SCALE', 'scale to %s needs at least one calibration anchor' % self.unit)
        if self.kind not in ('MEASURED', 'SIMULATED'):
            raise Hold('COMPARATOR_NOT_REFERENCE',
                       'a scale is fitted from MEASURED or SIMULATED anchors, not %r' % (self.kind,))
        if self.native_dim is not None:
            if not isinstance(self.native_dim, NativeDim):
                raise TypeError('native_dim must be a NativeDim or None')
            if self.native_dim.point:
                raise Hold('POINT_NOT_CONVERTIBLE',
                           'a scale is a pure product and cannot convert a position (%s) to %s'
                           % (self.native_dim.label, self.unit))

    def convert(self, native: Quantity, *, context: str) -> Result:
        """Convert a native Quantity to this scale's unit.

        Parameters
        ----------
        native : Quantity
            Native value. Its dimension must equal ``self.native_dim``; a bare
            number or Bounds is refused because it has no native unit.
        context : str
            Must equal ``self.context``.

        Returns
        -------
        Result
            Value in ``self.unit`` (target unit per native unit times the
            native value). The role is always ``CALIBRATION_INPUT``: a
            converted value is a calibration result, never a prediction. The
            provenance keeps the quantity's labels and adds
            ``CALIBRATION_INPUT:scale:...``, ``SCALE:...`` and ``READER:...``
            labels; the exactness is the quantity's; ``reader_id`` is the
            scale's reader.

        Raises
        ------
        Hold
            ``CONTEXT_MISMATCH`` for a different context;
            ``NATIVE_DIM_NOT_DECLARED`` if the scale has no native dimension.
        DimensionMismatch
            If the quantity's dimension is not the scale's native dimension.
        ReaderMismatch
            If the quantity belongs to another reader than the scale.
        TypeError
            If ``native`` is not a Quantity.

        Examples
        --------
        >>> from ifp.quantity import TICK
        >>> s = Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r', native_dim=TICK)
        >>> r = s.convert(Quantity(1, TICK, 'r', 'PREDICTION', 'demo'), context='ctx')
        >>> (r.value, r.unit, r.role.value)
        (Bounds(lo=Fraction(2, 1), hi=Fraction(3, 1)), 's', 'CALIBRATION_INPUT')
        """
        if context != self.context:
            raise Hold('CONTEXT_MISMATCH', 'scale context %r, got %r' % (self.context, context))
        if not isinstance(native, Quantity):
            want = ('a Quantity in %s' % self.native_dim.label if self.native_dim is not None
                    else 'a Quantity (this scale declares no native unit)')
            raise TypeError('Quantity required: Scale.convert to %s needs %s, got %s'
                            % (self.unit, want, _operand_label(native)))
        if self.native_dim is None:
            raise Hold('NATIVE_DIM_NOT_DECLARED',
                       'the scale to %s declares no native unit, so a value in %s cannot be converted'
                       % (self.unit, native.unit))
        if native.dim != self.native_dim:
            raise DimensionMismatch('DIMENSION_MISMATCH',
                                    'the scale converts %s to %s, got a value in %s'
                                    % (self.native_dim.label, self.unit, native.unit))
        if native.reader_id != self.reader:
            raise ReaderMismatch('READER_MISMATCH', 'scale for reader %r applied to %s of reader %r'
                                 % (self.reader, native.unit, native.reader_id))
        v = native.value
        b = v if isinstance(v, Bounds) else Bounds(v, v)
        out = b * self.bounds
        events = ','.join(self.calibration)
        prov = tuple(sorted(set(native.provenance)
                            | {'SCALE:%s:%s' % (self.unit, events),
                               'CALIBRATION_INPUT:scale:%s:%s' % (self.unit, events),
                               'READER:' + self.reader}))
        exact = FLOAT_APPROX if native.exactness == FLOAT_APPROX else EXACT
        err = None if exact == FLOAT_APPROX else out.width
        return Result(out, self.unit, err, 'OK', Role.CALIBRATION_INPUT, prov, exact,
                      reader_id=native.reader_id)


def fit(rows: Iterable[Observation], *, kind: str, max_width: Exact, reader: str) -> Scale:
    """Intersect possible scales, not a fit to a theory. Input labels need audit.

    Parameters
    ----------
    rows : iterable of Observation
        Calibration anchors (role ``'CAL'``) of one context and unit.
    kind : str
        ``'MEASURED'`` or ``'SIMULATED'``; every row must have this kind.
    max_width : int or str or Fraction
        Largest accepted scale width (target unit per native unit).
    reader : str
        Reader to bind the scale to (required; there is no unbound scale).

    Returns
    -------
    Scale
        Intersection of the per-anchor scale intervals (unit: target unit
        per native unit).

    Raises
    ------
    ValueError
        If ``max_width`` is negative or ``reader`` is blank.
    Hold
        ``COMPARATOR_NOT_REFERENCE``, ``NO_CALIBRATION``,
        ``INVALID_CALIBRATION_KIND_OR_ROLE``, ``CONTEXT_OR_UNIT_MISMATCH``,
        ``NATIVE_DIM_MISMATCH``, ``DUPLICATE_EVENT``, ``NONPOSITIVE_ANCHOR``,
        ``INCONSISTENT_ANCHORS`` or ``SCALE_NOT_RESOLVED``.

    Examples
    --------
    >>> o = Observation('e1', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'CAL')
    >>> fit([o], kind='MEASURED', max_width=2, reader='r').bounds
    Bounds(lo=Fraction(2, 1), hi=Fraction(3, 1))
    """
    rows = tuple(rows)
    width = _q(max_width)
    if width < 0:
        raise ValueError('width')
    if kind not in ('MEASURED', 'SIMULATED'):
        raise Hold('COMPARATOR_NOT_REFERENCE')
    if not rows:
        raise Hold('NO_CALIBRATION')
    a = rows[0]
    ids = set()
    intervals = []
    for r in rows:
        if r.kind != kind or r.role != 'CAL':
            raise Hold('INVALID_CALIBRATION_KIND_OR_ROLE')
        if (r.context, r.unit) != (a.context, a.unit):
            raise Hold('CONTEXT_OR_UNIT_MISMATCH',
                       'row %r is in unit %r of context %r, the first row is in unit %r of context %r'
                       % (r.event, r.unit, r.context, a.unit, a.context))
        if r.native_dim != a.native_dim:
            raise Hold('NATIVE_DIM_MISMATCH',
                       'row %r has native unit %s, the first row has %s (target unit %s)'
                       % (r.event, _label(r.native_dim), _label(a.native_dim), a.unit))
        if r.event in ids:
            raise Hold('DUPLICATE_EVENT')
        ids.add(r.event)
        if r.native.lo <= 0 or r.observed.lo <= 0:
            raise Hold('NONPOSITIVE_ANCHOR')
        intervals.append(r.observed / r.native)
    lo = max(x.lo for x in intervals)
    hi = min(x.hi for x in intervals)
    if lo > hi:
        raise Hold('INCONSISTENT_ANCHORS')
    b = Bounds(lo, hi)
    if b.width > width:
        raise Hold('SCALE_NOT_RESOLVED')
    return Scale(a.context, a.unit, b, tuple(sorted(ids)), kind, reader, a.native_dim)


def _label(dim: Optional[NativeDim]) -> str:
    return 'undeclared' if dim is None else dim.label


@dataclass(frozen=True)
class Validation:
    """Verdict of :func:`validate` and the error enclosure it rests on.

    Parameters
    ----------
    verdict : str
        ``'PASS'``, ``'FAIL'`` or ``'HOLD'``.
    error : Result
        Bounds ``[lower, upper]`` on the absolute error, in the scale's
        target unit, role ``COMPARATOR``.

    Raises
    ------
    None
        A plain data holder; construction does not validate or raise.

    Examples
    --------
    >>> s = Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')
    >>> v = Observation('e2', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'VALIDATE')
    >>> r = validate(s, v, tolerance=1)
    >>> (r.verdict, r.unit)
    ('PASS', 's')
    """
    verdict: str
    error: Result

    @property
    def unit(self) -> str:
        """Unit of the error bounds.

        Returns
        -------
        str
            The scale's target unit.

        Raises
        ------
        None
            A pure view of ``error``; it never raises.

        Examples
        --------
        >>> s = Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')
        >>> v = Observation('e2', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'VALIDATE')
        >>> validate(s, v, tolerance=1).unit
        's'
        """
        return self.error.unit


def validate(scale: Scale, row: Observation, *, tolerance: Exact) -> Validation:
    """Worst/best absolute error over both declared intervals; overlap alone is not PASS.

    Parameters
    ----------
    scale : Scale
        Fitted scale.
    row : Observation
        Validation row (role ``'VALIDATE'``), not one of the calibration events.
    tolerance : int or str or Fraction
        Largest accepted absolute error (target unit).

    Returns
    -------
    Validation
        ``verdict`` ``'PASS'``, ``'FAIL'`` or ``'HOLD'``, and ``error``, a
        Result holding the bounds ``[lower, upper]`` on the absolute error
        (target unit).

    Raises
    ------
    ValueError
        If ``tolerance`` is negative.
    Hold
        ``INVALID_VALIDATION_KIND_OR_ROLE``, ``CAL_VALIDATION_REUSE``,
        ``CONTEXT_MISMATCH``, ``UNIT_MISMATCH`` or ``NATIVE_DIM_MISMATCH``.

    Examples
    --------
    >>> s = Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')
    >>> v = Observation('e2', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'VALIDATE')
    >>> validate(s, v, tolerance=1).verdict
    'PASS'
    """
    tol = _q(tolerance)
    if tol < 0:
        raise ValueError('tolerance')
    if row.kind != scale.kind or row.role != 'VALIDATE':
        raise Hold('INVALID_VALIDATION_KIND_OR_ROLE')
    if row.event in scale.calibration:
        raise Hold('CAL_VALIDATION_REUSE')
    if row.unit != scale.unit:
        raise Hold('UNIT_MISMATCH',
                   'validation row is in %r but the scale is to %r' % (row.unit, scale.unit))
    if row.context != scale.context:
        raise Hold('CONTEXT_MISMATCH', 'scale context %r, got %r' % (scale.context, row.context))
    if row.native_dim != scale.native_dim:
        raise Hold('NATIVE_DIM_MISMATCH',
                   'validation row has native unit %s, the scale converts %s (to %s)'
                   % (_label(row.native_dim), _label(scale.native_dim), scale.unit))
    p = row.native * scale.bounds
    m = row.observed
    lower = max(_q(0), p.lo - m.hi, m.lo - p.hi)
    upper = max(abs(p.lo - m.hi), abs(p.hi - m.lo))
    verdict = 'PASS' if upper <= tol else 'FAIL' if lower > tol else 'HOLD'
    err = Bounds(lower, upper)
    prov = ('COMPARATOR:validate:%s' % row.event,
            'SCALE:%s:%s' % (scale.unit, ','.join(scale.calibration)))
    return Validation(verdict, Result(err, scale.unit, err.width, 'OK', Role.COMPARATOR,
                                      tuple(sorted(prov)), EXACT, reader_id=scale.reader))
