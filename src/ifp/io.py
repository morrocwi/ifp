"""Exact CSV input: every number is parsed from its text lexeme.

No float is ever built. A decimal lexeme such as ``0.1`` becomes the exact
rational ``1/10``. NaN, infinity, exponents and other garbage are refused
with a :class:`~ifp.idm_core.Hold`.
"""
import csv
import os
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, List, Tuple, Union
from .idm_core import Exact, Hold, _q
from .quantity import TICK, NativeDim, Quantity, Role

_LEXEME = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z')
_NONFINITE = re.compile(r'[+-]?(?:nan|inf|infinity)\Z', re.IGNORECASE)
_EXPONENT = re.compile(r'[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)[eE][+-]?[0-9]*\Z')


def parse_lexeme(text: str, *, dim: NativeDim, reader_id: str,
                 role: Union[Role, str] = Role.MEASURED, source: str = 'parse_lexeme') -> Quantity:
    """Parse a decimal text lexeme straight into an exact Quantity.

    Parameters
    ----------
    text : str
        Plain decimal such as ``'12'``, ``'-0.125'`` or ``'.5'``; surrounding
        blanks are ignored.
    dim : NativeDim
        Native dimension the text is declared to be in.
    reader_id : str
        Reader (clock) identity of the value.
    role : Role or str, optional
        Role of the value; default ``MEASURED``.
    source : str, optional
        Provenance label.

    Returns
    -------
    Quantity
        The exact value in ``dim``, exact, never a float.

    Raises
    ------
    TypeError
        If ``text`` is not a ``str`` (floats are never accepted).
    Hold
        ``NONFINITE_LEXEME`` for NaN or infinity, ``EXPONENT_LEXEME`` for
        exponent notation, ``BAD_LEXEME`` for anything else.
    ValueError
        If ``reader_id`` or ``source`` is blank.

    Examples
    --------
    >>> q = parse_lexeme('0.1', dim=TICK, reader_id='r')
    >>> (q.value, q.unit)
    (Fraction(1, 10), 'Tick')
    """
    return Quantity(_lexeme(text), dim, reader_id, role, source)


def _lexeme(text: str) -> Fraction:
    if type(text) is not str:
        raise TypeError('text lexeme required; floats are never accepted')
    s = text.strip()
    if _NONFINITE.match(s):
        raise Hold('NONFINITE_LEXEME', 'NaN and infinity are refused: %r' % (text,))
    if _EXPONENT.match(s):
        raise Hold('EXPONENT_LEXEME', 'exponent notation is refused: %r' % (text,))
    if not _LEXEME.match(s):
        raise Hold('BAD_LEXEME', 'not a plain decimal: %r' % (text,))
    return Fraction(s)


@dataclass(frozen=True, init=False)
class Series:
    """Exact records on a uniform time base.

    Parameters
    ----------
    values : tuple of Fraction
        Records, in ``value_unit``. Coerced to exact
        rationals (floats refused).
    t0 : Fraction
        Time of the first record, in ``time_unit``.
    dt : Fraction
        Positive step between records, in ``time_unit``.
    time_unit : str
        Unit of time: ``'Tick'`` or ``'s'``; any other unit is refused.
    value_unit : str
        Native unit of the records, e.g. ``'RD'`` or ``'1'``.
    reader_id : str
        Reader (clock) identity.
    role : Role or str
        Role of the records.
    source : str
        Provenance label.

    Raises
    ------
    ValueError
        If ``dt`` is not positive, no record is given, or a label is blank.
    Hold
        ``UNIT_NOT_DECLARED`` for an unknown unit string; ``UNIT_NOT_TIME``
        if ``time_unit`` is a declared unit that is not ``Tick`` or ``s``.

    Examples
    --------
    >>> s = Series((1, 2, 4), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> (len(s), s.values[2])
    (3, Fraction(4, 1))
    """
    values: Tuple[Fraction, ...]
    t0: Fraction
    dt: Fraction
    time_unit: str
    value_unit: str
    reader_id: str
    role: Role
    source: str

    def __init__(self, values: Iterable[Exact], t0: Exact, dt: Exact, time_unit: str,
                 value_unit: str, reader_id: str, role: Union[Role, str], source: str) -> None:
        vals = tuple(_q(v) for v in values)
        if not vals:
            raise ValueError('at least one record required')
        t0q, dtq = _q(t0), _q(dt)
        if dtq <= 0:
            raise ValueError('dt must be positive')
        if time_unit != 's' and NativeDim.parse(time_unit) != TICK:
            raise Hold('UNIT_NOT_TIME',
                       'time unit %r is not a time base: use Tick or s' % (time_unit,))
        NativeDim.parse(value_unit)
        for name, x in (('reader_id', reader_id), ('source', source)):
            if type(x) is not str or not x.strip():
                raise ValueError('%s required' % name)
        object.__setattr__(self, 'values', vals)
        object.__setattr__(self, 't0', t0q)
        object.__setattr__(self, 'dt', dtq)
        object.__setattr__(self, 'time_unit', time_unit)
        object.__setattr__(self, 'value_unit', value_unit)
        object.__setattr__(self, 'reader_id', reader_id)
        object.__setattr__(self, 'role', Role.parse(role))
        object.__setattr__(self, 'source', source)

    def __len__(self) -> int:
        return len(self.values)

    @property
    def provenance(self) -> Tuple[str, ...]:
        """Provenance label of the records.

        Returns
        -------
        tuple of str
            ``ROLE:source`` label of the records (no unit).

        Raises
        ------
        None
            A pure view of validated fields; it never raises.

        Examples
        --------
        >>> Series((1, 2), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo').provenance
        ('MEASURED:demo',)
        """
        return (self.role.value + ':' + self.source,)


def read_csv(path: Union[str, 'os.PathLike[str]'], *, time_col: str, value_col: str,
             time_unit: str, value_unit: str, reader_id: str,
             role: Union[Role, str] = Role.MEASURED) -> Series:
    """Read two columns of a CSV file into an exact :class:`Series`.

    Parameters
    ----------
    path : str or path-like
        CSV file with a header row.
    time_col, value_col : str
        Header names of the time and value columns.
    time_unit : str
        Native unit of the time column (e.g. ``'Tick'``).
    value_unit : str
        Native unit of the value column (e.g. ``'RD'`` or ``'1'``).
    reader_id : str
        Reader (clock) identity.
    role : Role or str, optional
        Role of the records; default ``MEASURED``.

    Returns
    -------
    Series
        Exact records with the declared time base (unit ``time_unit``).

    Raises
    ------
    Hold
        ``MISSING_COLUMN``; ``EMPTY_SERIES``; ``TOO_FEW_ROWS`` (fewer than
        two rows); ``NONUNIFORM_TIME`` (steps differ or are not positive);
        ``NONFINITE_LEXEME``, ``EXPONENT_LEXEME`` or ``BAD_LEXEME`` for a bad
        number.

    Examples
    --------
    >>> import os, tempfile
    >>> d = tempfile.mkdtemp(); p = os.path.join(d, 'a.csv')
    >>> _ = open(p, 'w').write('t,x\\n0,1\\n1,0.5\\n2,0.25\\n')
    >>> read_csv(p, time_col='t', value_col='x', time_unit='Tick',
    ...          value_unit='1', reader_id='r').values[1]
    Fraction(1, 2)
    """
    with open(path, newline='', encoding='utf-8') as fh:
        rd = csv.DictReader(fh)
        names = rd.fieldnames or []
        for c in (time_col, value_col):
            if c not in names:
                raise Hold('MISSING_COLUMN', 'column %r not in header %r' % (c, names))
        times: List[Fraction] = []
        vals: List[Fraction] = []
        for row in rd:
            times.append(_lexeme(row[time_col]))
            vals.append(_lexeme(row[value_col]))
    if not times:
        raise Hold('EMPTY_SERIES', 'no data rows')
    if len(times) < 2:
        raise Hold('TOO_FEW_ROWS', 'a time base needs at least two rows')
    dt = times[1] - times[0]
    if dt <= 0 or any(b - a != dt for a, b in zip(times, times[1:])):
        raise Hold('NONUNIFORM_TIME', 'time steps are not one positive constant')
    return Series(tuple(vals), times[0], dt, time_unit, value_unit, reader_id,
                  role, 'csv:' + str(time_col) + ',' + str(value_col))
