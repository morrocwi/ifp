"""Native counting units: RD counts and clock windows; exact rationals.

Tick is a count of update steps, not a second. Blink (a complete
declared reader cycle) is a PROPOSAL unit.
"""
from dataclasses import dataclass
from fractions import Fraction
from typing import Hashable, Iterable, Tuple, Union
from .idm_core import Hold, _divide
from .quantity import RD, TICK, Quantity, Role
from .result import EXACT, Result


def rd_count(record_ids: Iterable[Hashable], *, reader_id: str, source: str,
             role: Union[Role, str] = 'MEASURED') -> Quantity:
    """Count declared distinct retained-record identities, not amplitudes.

    Parameters
    ----------
    record_ids : iterable of hashable
        Identities of retained records.
    reader_id : str
        Reader (clock) identity the count belongs to.
    source : str
        Provenance label.
    role : Role or str, optional
        Role of the count; default ``MEASURED``.

    Returns
    -------
    Quantity
        Number of identities, unit ``RD``, exact.

    Raises
    ------
    ValueError
        If two identities are equal, or a label is blank.

    Examples
    --------
    >>> rd_count(['a', 'b'], reader_id='r', source='demo').unit
    'RD'
    """
    ids = tuple(record_ids)
    if len(set(ids)) != len(ids):
        raise ValueError('record identities must be distinct')
    return Quantity(len(ids), RD, reader_id, role, source)


@dataclass(frozen=True)
class ClockWindow:
    """Declared matched event interval and complete-cycle reader counts.

    Parameters
    ----------
    interval : tuple
        Two distinct event endpoint identities.
    reader : str
        Reader (clock) identity.
    ticks : int
        Tick count in the window (unit ``Tick``).
    blinks : int
        Complete Blink count in the window (PROPOSAL unit).
    complete : bool
        True only if the window holds whole cycles.

    Raises
    ------
    ValueError
        On a malformed interval, a blank reader, or invalid counts.

    Examples
    --------
    >>> w = ClockWindow(('a', 'b'), 'r', 6, 2, True)
    >>> (w.ticks, w.blinks, w.complete)
    (6, 2, True)
    """
    interval: Tuple[str, str]
    reader: str
    ticks: int
    blinks: int
    complete: bool

    def __post_init__(self) -> None:
        """Validate the declared interval, reader and counts."""
        if not isinstance(self.interval, tuple) or len(self.interval)!=2 or self.interval[0]==self.interval[1] or not self.reader:
            raise ValueError('declare interval and reader')
        if any(type(n) is not int or n<0 for n in (self.ticks,self.blinks)) or type(self.complete) is not bool:
            raise ValueError('invalid counts')

    def ticks_per_blink(self) -> Quantity:
        """Return the ticks per Blink of a complete window.

        Returns
        -------
        Quantity
            ``ticks / blinks`` in unit ``Tick`` per Blink (a Blink is a pure
            count of cycles, so the native unit is ``Tick``), reader
            ``self.reader``, role ``MEASURED``, exact.

        Raises
        ------
        Hold
            ``INCOMPLETE_OR_ZERO_CLOCK_WINDOW`` if not complete or a count is zero.

        Examples
        --------
        >>> q = ClockWindow(('a', 'b'), 'r', 6, 2, True).ticks_per_blink()
        >>> (q.value, q.unit, q.reader_id)
        (Fraction(3, 1), 'Tick', 'r')
        """
        if not self.complete or not self.blinks or not self.ticks:
            raise Hold('INCOMPLETE_OR_ZERO_CLOCK_WINDOW')
        return Quantity(_divide(self.ticks, self.blinks), TICK, self.reader, 'MEASURED',
                        'ClockWindow.ticks_per_blink')


def blink_ratio(a: ClockWindow, b: ClockWindow) -> Result:
    """Count ratio of Blinks on declared matched endpoints.

    Not a physical clock proof. The two windows may belong to different
    readers: that is the point of a matched interval, so the readers are
    recorded in the provenance (``READER:...``) and the role is
    ``COMPARATOR``.

    Parameters
    ----------
    a, b : ClockWindow
        Complete windows over the same interval.

    Returns
    -------
    Result
        ``a.blinks / b.blinks``, unit ``1``, exact, role ``COMPARATOR``.

    Raises
    ------
    ValueError
        If the intervals differ.
    Hold
        If either window is incomplete or has a zero count.

    Examples
    --------
    >>> w = ('a', 'b')
    >>> blink_ratio(ClockWindow(w, 'r', 6, 3, True), ClockWindow(w, 'r', 4, 2, True)).value
    Fraction(3, 2)
    """
    if a.interval!=b.interval:
        raise ValueError('HOLD unmatched intervals')
    a.ticks_per_blink(); b.ticks_per_blink()
    prov = ('COMPARATOR:blink_ratio', 'READER:' + a.reader, 'READER:' + b.reader)
    return Result(_divide(a.blinks,b.blinks), '1', Fraction(0), 'OK', Role.COMPARATOR,
                  tuple(sorted(set(prov))), EXACT)
