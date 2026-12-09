"""Typed result: value, unit, error, status, role, provenance.

Every public computation that yields a number reports it as a
:class:`Result`, never as a bare ``Fraction``, ``float`` or array.
"""
from dataclasses import dataclass
from fractions import Fraction
from typing import TYPE_CHECKING, Tuple, Union
from .idm_core import Bounds

if TYPE_CHECKING:
    from .quantity import Role

EXACT = 'EXACT'
FLOAT_APPROX = 'FLOAT_APPROX'
EXACTNESS = (EXACT, FLOAT_APPROX)
STATUSES = ('OK', 'HOLD')
_TIME_AXIS = 2  # index of 's' in dimensions.BASE_ORDER

ResultValue = Union[Fraction, Bounds, Tuple[Fraction, ...], None]
"""Value of a :class:`Result`: a Fraction, Bounds, a tuple of Fractions or None."""


@dataclass(frozen=True, init=False)
class Result:
    """Outcome of a computation, with its unit and its limits.

    Parameters
    ----------
    value : Fraction or Bounds or tuple of Fraction or None
        The value in ``unit``; ``None`` exactly when ``status == 'HOLD'``.
    unit : str
        Unit string of the value (``'1'`` if dimensionless).
    error : Fraction or None
        Width of the enclosure (``0`` for an exact point); ``None`` when no
        bound is available (HOLD, or ``FLOAT_APPROX``).
    status : str
        ``'OK'`` or ``'HOLD'``.
    role : Role or str
        Role of the value (see :class:`ifp.quantity.Role`).
    provenance : tuple of str
        ``ROLE:source`` labels (and scale labels) that fed the value.
    exactness : str
        ``'EXACT'`` or ``'FLOAT_APPROX'``.
    reason : str
        For a HOLD, the reason code; empty otherwise.
    reader_id : str, optional
        Reader (clock) the value belongs to. Required, non-blank, when
        ``unit`` contains the native axis ``Tick`` or is an SI unit with a
        nonzero time exponent (``s``, ``Hz``, ``Bq``, ``m/s``, ``N``, ...);
        ``''`` otherwise.

    Raises
    ------
    ValueError
        If ``status`` and ``value`` are inconsistent, a label is unknown, or
        a unit that contains ``Tick`` or a time exponent has no ``reader_id``.
    TypeError
        If ``error`` is neither a Fraction nor None, or ``reader_id`` is not
        a string.
    Hold
        ``UNIT_NOT_DECLARED`` if ``unit`` is neither a declared SI label nor
        a native unit string.

    Examples
    --------
    >>> r = Result.hold('NO_ANCHOR', unit='s', role='PREDICTION', reader_id='clock-A')
    >>> (r.status, r.value)
    ('HOLD', None)
    """
    value: ResultValue
    unit: str
    error: Union[Fraction, None]
    status: str
    role: 'Role'
    provenance: Tuple[str, ...]
    exactness: str
    reason: str
    reader_id: str

    def __init__(self, value: ResultValue, unit: str, error: Union[Fraction, None],
                 status: str, role: 'Union[Role, str]',
                 provenance: Tuple[str, ...] = (), exactness: str = EXACT,
                 reason: str = '', reader_id: str = '') -> None:
        if status not in STATUSES:
            raise ValueError('status must be OK or HOLD')
        if exactness not in EXACTNESS:
            raise ValueError('exactness must be EXACT or FLOAT_APPROX')
        if type(unit) is not str or not unit:
            raise ValueError('unit required')
        if (status == 'OK') == (value is None):
            raise ValueError('OK needs a value; HOLD must have none')
        if error is not None and not isinstance(error, Fraction):
            raise TypeError('error must be a Fraction or None')
        if type(reader_id) is not str:
            raise TypeError('reader_id must be a string')
        from .dimensions import UNITS
        from .quantity import NativeDim, Role
        if unit not in UNITS:
            nd = NativeDim.parse(unit)  # raises Hold UNIT_NOT_DECLARED, naming the unit
            if nd.powers[1] != 0 and not reader_id.strip():
                raise ValueError('a result in %s needs the reader_id of its clock' % unit)
        elif UNITS[unit].powers[_TIME_AXIS] != 0 and not reader_id.strip():
            raise ValueError('a result in %s has a time exponent and needs the reader_id of its clock'
                             % unit)
        object.__setattr__(self, 'reader_id', reader_id)
        object.__setattr__(self, 'value', value)
        object.__setattr__(self, 'unit', unit)
        object.__setattr__(self, 'error', error)
        object.__setattr__(self, 'status', status)
        object.__setattr__(self, 'role', Role.parse(role))
        object.__setattr__(self, 'provenance', tuple(provenance))
        object.__setattr__(self, 'exactness', exactness)
        object.__setattr__(self, 'reason', reason)

    @classmethod
    def hold(cls, code: str, *, unit: str, role: 'Union[Role, str]',
             provenance: Tuple[str, ...] = (), reader_id: str = '') -> 'Result':
        """Build a HOLD result.

        Parameters
        ----------
        code : str
            Reason code.
        unit : str
            Unit the value would have had.
        role : Role or str
            Role the value would have had.
        provenance : tuple of str, optional
            Labels of the inputs.
        reader_id : str, optional
            Reader the value would have belonged to (needed for a unit that
            contains ``Tick`` or has a time exponent).

        Returns
        -------
        Result
            ``status='HOLD'``, ``value=None``, ``error=None``; its ``unit`` is
            the unit given.

        Raises
        ------
        ValueError
            If ``unit`` is blank, or contains ``Tick`` or a time exponent and
            ``reader_id`` is blank.
        Hold
            ``UNKNOWN_ROLE`` for an undeclared role.

        Examples
        --------
        >>> Result.hold('NO_DATA', unit='Tick', role='MEASURED', reader_id='r').reason
        'NO_DATA'
        """
        return cls(None, unit, None, 'HOLD', role, provenance, EXACT, code, reader_id)

    def __str__(self) -> str:
        if self.status == 'HOLD':
            return 'HOLD %s [%s]' % (self.reason, self.unit)
        mark = '~' if self.exactness == FLOAT_APPROX else ''
        return '%s%s %s [%s, %s]' % (mark, self.value, self.unit, self.role.value, self.exactness)
