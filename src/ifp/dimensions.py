"""SI label algebra (target labels only) and scoped calibration; not a physics law.

These are labels for the output of :meth:`ifp.si.Scale.convert`. Native
quantities use :class:`ifp.quantity.NativeDim`, never these.

A :class:`Dimension` is the seven SI base exponents plus a semantic signature
(``tags``). Several SI units share one set of base exponents but are different
quantities: ``rad`` and ``sr`` (both ``1``), ``Hz`` (cycles per second) and
``Bq`` (decays per second). Their tags keep them apart, so ``rad`` is not
``sr``, ``1`` is neither, and ``Hz`` is not ``Bq``. Torque (``N*m``) still has
the base exponents of energy (``J``); this module checks dimensions only and
never asserts that two equal dimensions are the same physical quantity. Prefixed
units (``cm``, ``km``) and offset units (``degC``) are not in the table and are
refused with ``UNIT_NOT_DECLARED``.
"""
from dataclasses import dataclass
from json import dumps
from types import MappingProxyType
from typing import TYPE_CHECKING, Dict, Iterable, Mapping as MappingT, Optional, Tuple
from .idm_core import Bounds, Exact, Hold
from .quantity import DimensionMismatch, NativeDim, ReaderMismatch
from . import si

if TYPE_CHECKING:
    from .result import Result

BASE_ORDER = ('kg', 'm', 's', 'A', 'K', 'mol', 'cd')
Tags = Tuple[Tuple[str, int], ...]


def _tags(items: Iterable[Tuple[str, int]]) -> Tags:
    acc: Dict[str, int] = {}
    for name, e in items:
        acc[name] = acc.get(name, 0) + e
    return tuple(sorted((n, e) for n, e in acc.items() if e))


@dataclass(frozen=True)
class Dimension:
    """Exponents over the seven SI base labels (``BASE_ORDER``) and a signature.

    Parameters
    ----------
    powers : tuple of int
        Seven integer exponents (booleans refused).
    tags : tuple of (str, int), optional
        Semantic signature, for example ``(('angle', 1),)`` for ``rad``.
        Normalised: zero exponents dropped, sorted. Default: none.

    Raises
    ------
    ValueError
        If ``powers`` is not seven plain integers.

    Examples
    --------
    >>> (UNITS['m'] / UNITS['s']) == UNITS['m/s']
    True
    >>> UNITS['rad'] == UNITS['sr']
    False
    """
    powers: Tuple[int, ...]
    tags: Tags = ()

    def __post_init__(self) -> None:
        p = tuple(self.powers)
        if len(p) != 7 or any(type(x) is not int for x in p):
            raise ValueError('seven integer exponents required')
        object.__setattr__(self, 'powers', p)
        object.__setattr__(self, 'tags', _tags(self.tags))

    def __mul__(self, other: 'Dimension') -> 'Dimension':
        """Product dimension (exponents add, signatures add)."""
        return Dimension(tuple(a + b for a, b in zip(self.powers, other.powers)),
                         self.tags + other.tags)

    def __pow__(self, exponent: int) -> 'Dimension':
        """Integer power (exponents and signature exponents scale)."""
        if type(exponent) is not int:
            raise TypeError('integer exponent required')
        return Dimension(tuple(exponent * a for a in self.powers),
                         tuple((n, exponent * e) for n, e in self.tags))

    def __truediv__(self, other: 'Dimension') -> 'Dimension':
        """Quotient dimension (exponents subtract)."""
        return self * other ** (-1)


ONE = Dimension((0,) * 7)
M, L, T, I, H, N, C = (Dimension(tuple(int(i == j) for i in range(7))) for j in range(7))
UNITS: MappingT[str, Dimension] = MappingProxyType({
    '1': ONE,
    'rad': Dimension(ONE.powers, (('angle', 1),)),
    'sr': Dimension(ONE.powers, (('solid_angle', 1),)),
    'kg': M, 'm': L, 's': T, 'A': I, 'K': H, 'mol': N, 'cd': C,
    'm/s': L / T, 'm/s^2': L / T ** 2,
    'Hz': Dimension((T ** (-1)).powers, (('cycle', 1),)),
    'Bq': Dimension((T ** (-1)).powers, (('decay', 1),)),
    'kg*m/s': M * L / T, 'N': M * L / T ** 2, 'J': M * L ** 2 / T ** 2,
    'J*s': M * L ** 2 / T, 'W': M * L ** 2 / T ** 3, 'Pa': M / L / T ** 2,
    'C': I * T, 'V': M * L ** 2 / T ** 3 / I,
})


def dimension(unit: str) -> Dimension:
    """Look up the SI-label dimension of a declared unit string.

    Parameters
    ----------
    unit : str
        Declared unit string such as ``'m/s'``.

    Returns
    -------
    Dimension
        Exponents over ``BASE_ORDER`` (unit table entry).

    Raises
    ------
    Hold
        ``UNIT_NOT_DECLARED`` for a string not in ``UNITS``; never guessed.

    Examples
    --------
    >>> dimension('Hz') == dimension('Bq')
    False
    """
    if type(unit) is not str or unit not in UNITS:
        raise Hold('UNIT_NOT_DECLARED',
                   'unit %r is not declared; declared units: %s' % (unit, ', '.join(UNITS)))
    return UNITS[unit]


def require_product(target: str, factors: Iterable[Tuple[str, int]]) -> Dimension:
    """Check dimension consistency only; never assert physical equivalence.

    Parameters
    ----------
    target : str
        Declared unit the product must have.
    factors : iterable of (str, int)
        ``(unit, integer exponent)`` pairs.

    Returns
    -------
    Dimension
        Dimension of the product, equal to that of ``target``.

    Raises
    ------
    Hold
        ``UNIT_NOT_DECLARED`` for an unknown unit, ``DIMENSION_MISMATCH`` if
        the product differs from ``target``.

    Examples
    --------
    >>> require_product('N', [('kg', 1), ('m/s^2', 1)]) == dimension('N')
    True
    """
    result = ONE
    shown = []
    for unit, exponent in factors:
        result = result * dimension(unit) ** exponent
        shown.append('%s^%d' % (unit, exponent))
    if result != dimension(target):
        raise Hold('DIMENSION_MISMATCH',
                   'the product %s does not have the dimension of %s'
                   % (' * '.join(shown) or '1', target))
    return result


@dataclass(frozen=True)
class Mapping:
    """Scoped mapping from a native readout to a declared target unit.

    Parameters
    ----------
    readout : str
        Native readout name.
    scope : str
        Declared scope label.
    unit : str
        Declared target unit (a key of ``UNITS``).
    parent : str
        Source anchor label.
    native_dim : NativeDim, optional
        Native dimension of the values this mapping converts. A mapping that
        does not declare it converts nothing (``NATIVE_DIM_NOT_DECLARED``).

    Raises
    ------
    ValueError
        If a field is blank or not a string.
    TypeError
        If ``native_dim`` is neither None nor a NativeDim.
    Hold
        ``UNIT_NOT_DECLARED`` for an unknown unit.

    Examples
    --------
    >>> Mapping('r', 'scope', 's', 'p').unit
    's'
    """
    readout: str
    scope: str
    unit: str
    parent: str
    native_dim: Optional[NativeDim] = None

    def __post_init__(self) -> None:
        for x in (self.readout, self.scope, self.unit, self.parent):
            if type(x) is not str or not x.strip():
                raise ValueError('explicit mapping required')
        dimension(self.unit)
        if self.native_dim is not None and not isinstance(self.native_dim, NativeDim):
            raise TypeError('native_dim must be a NativeDim or None')

    @property
    def context(self) -> str:
        """JSON text binding readout identity, scope and parent.

        Returns
        -------
        str
            Compact JSON list ``[readout, scope, parent]`` (no unit).

        Raises
        ------
        None
            A pure view of validated fields; it never raises.

        Examples
        --------
        >>> Mapping('cycle-duration', 'window-A', 's', 'p').context
        '["cycle-duration","window-A","p"]'
        """
        # Bind both native readout identity and declared scope without delimiter alias.
        return dumps([self.readout, self.scope, self.parent], separators=(',', ':'), ensure_ascii=True)

    def fit(self, rows: Iterable['si.Observation'], *, kind: str, max_width: Exact,
            reader: str) -> 'si.Scale':
        """Fit a Scale from calibration observations of this mapping.

        Parameters
        ----------
        rows : iterable of Observation
            Calibration rows of this mapping's context, unit and native
            dimension.
        kind : str
            ``'MEASURED'`` or ``'SIMULATED'``.
        max_width : int or str or Fraction
            Largest accepted scale width (unit: target unit per native unit).
        reader : str
            Reader the scale is bound to (required).

        Returns
        -------
        Scale
            Intersection scale, unit ``self.unit`` per native unit.

        Raises
        ------
        Hold
            ``MAPPING_MISMATCH`` for a row of another context or unit,
            ``NATIVE_DIM_MISMATCH`` for a row of another native dimension,
            plus the codes of :func:`ifp.si.fit`.

        Examples
        --------
        >>> m = Mapping('r', 'scope', 's', 'p')
        >>> o = si.Observation('e1', 'src', m.context, 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'CAL')
        >>> m.fit([o], kind='MEASURED', max_width=2, reader='r').bounds
        Bounds(lo=Fraction(2, 1), hi=Fraction(3, 1))
        """
        rows = tuple(rows)
        bad = [r for r in rows if (r.context, r.unit) != (self.context, self.unit)]
        if bad:
            raise Hold('MAPPING_MISMATCH',
                       'mapping %s is in unit %r, but row %r is in unit %r or another context'
                       % (self.readout, self.unit, bad[0].event, bad[0].unit))
        odd = [r for r in rows if r.native_dim != self.native_dim]
        if odd:
            raise Hold('NATIVE_DIM_MISMATCH',
                       'mapping %s converts %s to %s, but row %r has native unit %s'
                       % (self.readout, _label(self.native_dim), self.unit, odd[0].event,
                          _label(odd[0].native_dim)))
        return si.fit(rows, kind=kind, max_width=max_width, reader=reader)

    def convert(self, scale: 'si.Scale', native: Bounds, *, kind: str, reader_id: str) -> 'Result':
        """Convert a native Bounds with a Scale of this mapping.

        Parameters
        ----------
        scale : Scale
            Scale of this mapping's context, unit and native dimension.
        native : Bounds
            Native value of the readout this mapping declares, in
            ``self.native_dim`` (the mapping, not the number, carries the
            native unit).
        kind : str
            ``'MEASURED'`` or ``'SIMULATED'``; must equal ``scale.kind``.
        reader_id : str
            Reader the native value belongs to; must equal ``scale.reader``.

        Returns
        -------
        Result
            Value in ``self.unit`` with role ``CALIBRATION_INPUT`` (a converted
            value is a calibration result, never a prediction), error equal to
            the enclosure width, ``reader_id`` as given, and provenance naming
            the readout, the scale and the reader.

        Raises
        ------
        TypeError
            If ``scale`` is not a Scale or ``native`` is not a Bounds.
        Hold
            ``MAPPING_MISMATCH``, ``CALIBRATION_KIND_MISMATCH``,
            ``INVALID_SCALE`` or ``NATIVE_DIM_NOT_DECLARED`` (the mapping or
            the scale declares no native dimension).
        DimensionMismatch
            If the scale converts another native dimension than the mapping.
        ReaderMismatch
            If ``reader_id`` is not the scale's reader.

        Examples
        --------
        >>> count = NativeDim((0, 0, 0))
        >>> m = Mapping('r', 'scope', 's', 'p', native_dim=count)
        >>> o = si.Observation('e1', 'src', m.context, 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'CAL', count)
        >>> sc = m.fit([o], kind='MEASURED', max_width=2, reader='clk')
        >>> m.convert(sc, Bounds(2, 2), kind='MEASURED', reader_id='clk').value
        Bounds(lo=Fraction(4, 1), hi=Fraction(6, 1))
        """
        from .quantity import Role
        from .result import EXACT, Result
        if not isinstance(scale, si.Scale):
            raise TypeError('Scale required')
        if not isinstance(native, Bounds):
            raise TypeError('Bounds required')
        if (scale.context, scale.unit) != (self.context, self.unit):
            raise Hold('MAPPING_MISMATCH',
                       'mapping is %s in unit %r, scale is for another context or unit %r'
                       % (self.readout, self.unit, scale.unit))
        if kind not in ('MEASURED', 'SIMULATED') or scale.kind != kind:
            raise Hold('CALIBRATION_KIND_MISMATCH',
                       'conversion to %s asked for kind %r, scale kind is %r' % (self.unit, kind, scale.kind))
        if scale.bounds.lo <= 0 or not scale.calibration:
            raise Hold('INVALID_SCALE', 'scale to %s needs positive bounds and a calibration anchor' % self.unit)
        if self.native_dim is None or scale.native_dim is None:
            raise Hold('NATIVE_DIM_NOT_DECLARED',
                       'mapping %s (native unit %s) and its scale (native unit %s) must both declare '
                       'the native unit before a value can be converted to %s'
                       % (self.readout, _label(self.native_dim), _label(scale.native_dim), self.unit))
        if scale.native_dim != self.native_dim:
            raise DimensionMismatch('DIMENSION_MISMATCH',
                                    'mapping %s converts %s to %s, the scale converts %s'
                                    % (self.readout, self.native_dim.label, self.unit,
                                       scale.native_dim.label))
        if reader_id != scale.reader:
            raise ReaderMismatch('READER_MISMATCH', 'scale for reader %r applied to a value of reader %r'
                                 % (scale.reader, reader_id))
        out = native * scale.bounds
        prov = ('CALIBRATION_INPUT:' + self.readout,
                'SCALE:%s:%s' % (scale.unit, ','.join(scale.calibration)),
                'READER:' + reader_id)
        return Result(out, self.unit, out.width, 'OK', Role.CALIBRATION_INPUT, tuple(sorted(prov)),
                      EXACT, reader_id=reader_id)


def _label(dim: Optional[NativeDim]) -> str:
    return 'undeclared' if dim is None else dim.label
