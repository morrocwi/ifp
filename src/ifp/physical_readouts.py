"""Scoped physical readout dictionary. No automatic SI identification.

Only elapsed time has a bridge, and that bridge is a PROPOSAL. Every other
readout is HOLD with no source: mass, length, force, energy and the rest
are not derived here, and none is sourced from a borrowed route.
"""
from dataclasses import dataclass
from json import dumps
from types import MappingProxyType
from typing import Iterable, Mapping as MappingT, Optional, Tuple, Type, Union
from .dimensions import Mapping
from .idm_core import Bounds, Exact, Hold
from .quantity import ONE, Quantity, TICK, Role
from .result import Result
from .units import ClockWindow
from .si import Observation, Scale, Validation, validate

BLINK_COUNT = ONE
"""Native dimension of a Blink count: a pure count of complete declared cycles.

The Blink unit is a PROPOSAL label; the count itself has no native axis, so a
scale in seconds per Blink multiplies a dimensionless count.
"""

# Native name -> (target SI label, bridge status, source anchor or None).
READOUTS: MappingT[str, Tuple[str, str, Optional[str]]] = MappingProxyType({
    'clock.elapsed.complete-blinks': ('s','PROPOSAL','per-reader rate; matched-clock protocol'),
    'clock.tick-duration': ('s','HOLD',None),
    'geometry.transport-response': ('m','HOLD',None),
    'reader.internal-inertia': ('kg','HOLD',None),
    'reader.energy-ledger': ('J','HOLD',None),
    'reader.native-drive': ('N','HOLD',None),
    'geometry.source': ('Pa','HOLD',None),
    'wave.direction-change': ('rad','HOLD',None),
})

@dataclass(frozen=True)
class ClockProtocol:
    """Declare reader and protocol scope; elapsed time modeled by count times scale.

    Requires an externally certified complete matched window. No cycle detector.

    Parameters
    ----------
    reader : str
        Reader (clock) identity.
    scope : str
        Protocol scope label.

    Raises
    ------
    ValueError
        If ``reader`` or ``scope`` is blank.

    Examples
    --------
    >>> p = ClockProtocol('r', 'window-A')
    >>> (p.reader, p.scope)
    ('r', 'window-A')
    """
    reader: str
    scope: str

    def __post_init__(self) -> None:
        """Validate that reader and scope are non-blank strings."""
        if any(type(x) is not str or not x.strip() for x in (self.reader,self.scope)):
            raise ValueError('reader and protocol scope required')

    @property
    def mapping(self) -> Mapping:
        """Declared ``clock.elapsed.complete-blinks`` to seconds mapping.

        Returns
        -------
        Mapping
            Mapping whose target unit is ``s`` and whose native dimension is
            :data:`BLINK_COUNT`.

        Raises
        ------
        None
            The reader and scope were validated at construction.

        Examples
        --------
        >>> ClockProtocol('r', 'window-A').mapping.unit
        's'
        """
        name='clock.elapsed.complete-blinks'
        anchor = READOUTS[name][2]
        assert anchor is not None
        return Mapping(name,dumps([self.reader,self.scope],separators=(',',':')),'s',anchor,
                       native_dim=BLINK_COUNT)

    def _native(self, window: ClockWindow) -> Bounds:
        """Blink count of a complete window as ``Bounds`` (unit ``Blink``, PROPOSAL).

        Internal: the count has no declared native unit, so it is only handed
        to :meth:`Mapping.convert`, which carries the mapping's unit.
        """
        if not isinstance(window,ClockWindow):raise TypeError('ClockWindow required')
        if window.reader!=self.reader:raise Hold('CLOCK_READER_MISMATCH','protocol reader %r, window reader %r'%(self.reader,window.reader))
        if any(type(x) is not str or not x.strip() for x in window.interval):
            raise ValueError('canonical event endpoint IDs required')
        window.ticks_per_blink() # rejects incomplete or zero windows
        return Bounds(window.blinks,window.blinks)
    def ticks(self, window: ClockWindow, *, source: str, role: Union[Role, str]) -> Quantity:
        """Tick count of a complete window as a Quantity.

        Parameters
        ----------
        window : ClockWindow
            Complete window of this protocol's reader.
        source : str
            Provenance label.
        role : Role or str
            Role of the count.

        Returns
        -------
        Quantity
            ``window.ticks`` in unit ``Tick`` with ``reader_id=self.reader``.

        Raises
        ------
        Hold
            ``CLOCK_READER_MISMATCH`` for a window of another reader, or an
            incomplete window.

        Examples
        --------
        >>> p = ClockProtocol('r', 'scope')
        >>> q = p.ticks(ClockWindow(('a', 'b'), 'r', 6, 2, True), source='s', role='MEASURED')
        >>> (q.value, q.unit)
        (Fraction(6, 1), 'Tick')
        """
        self._native(window)
        return Quantity(window.ticks,TICK,self.reader,role,source)

    def observation(self, window: ClockWindow, elapsed: Bounds, *, source: str, kind: str,
                    role: str) -> Observation:
        """Build a calibration or validation ``Observation`` of elapsed seconds.

        Parameters
        ----------
        window : ClockWindow
            Complete window of this protocol's reader.
        elapsed : Bounds
            Observed elapsed time (unit ``s``), strictly positive.
        source : str
            Provenance label.
        kind : str
            ``'MEASURED'``, ``'SIMULATED'`` or ``'COMPARATOR'``.
        role : str
            ``'CAL'`` or ``'VALIDATE'``.

        Returns
        -------
        Observation
            Anchor of unit ``s``.

        Raises
        ------
        TypeError
            If ``elapsed`` is not a Bounds.
        Hold
            ``NONPOSITIVE_ELAPSED`` if the lower bound is not positive;
            ``CLOCK_READER_MISMATCH`` or ``INCOMPLETE_OR_ZERO_CLOCK_WINDOW``
            for a window that is not a complete one of this reader.

        Examples
        --------
        >>> p = ClockProtocol('r', 'scope')
        >>> w = ClockWindow(('a', 'b'), 'r', 6, 2, True)
        >>> p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL').unit
        's'
        """
        native=self._native(window)
        event=dumps(list(window.interval),separators=(',',':'))
        if not isinstance(elapsed,Bounds):raise TypeError('elapsed Bounds required')
        if elapsed.lo<=0:raise Hold('NONPOSITIVE_ELAPSED')
        return Observation(event,source,self.mapping.context,'s',native,elapsed,kind,role,BLINK_COUNT)

    def fit(self, rows: Iterable[Observation], *, kind: str, max_width: Exact) -> Scale:
        """Fit the seconds-per-Blink scale, bound to this protocol's reader.

        Parameters
        ----------
        rows : iterable of Observation
            Calibration anchors made by :meth:`observation`.
        kind : str
            ``'MEASURED'`` or ``'SIMULATED'``.
        max_width : int or str or Fraction
            Largest accepted scale width (unit ``s`` per ``Blink``).

        Returns
        -------
        Scale
            Scale in ``s`` per ``Blink``, bound to ``self.reader``.

        Raises
        ------
        Hold
            ``MAPPING_MISMATCH`` or any code of :func:`ifp.si.fit`.

        Examples
        --------
        >>> p = ClockProtocol('r', 'scope')
        >>> w = ClockWindow(('a', 'b'), 'r', 6, 2, True)
        >>> row = p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
        >>> p.fit([row], kind='MEASURED', max_width=1).bounds
        Bounds(lo=Fraction(3, 2), hi=Fraction(2, 1))
        """
        return self.mapping.fit(rows,kind=kind,max_width=max_width,reader=self.reader)

    def predict_elapsed(self, scale: Scale, window: ClockWindow, *, kind: str) -> Result:
        """Predicted elapsed seconds of a window (unit ``s``).

        Parameters
        ----------
        scale : Scale
            Scale fitted by :meth:`fit` (``s`` per ``Blink``).
        window : ClockWindow
            Complete window of this protocol's reader.
        kind : str
            ``'MEASURED'`` or ``'SIMULATED'``; must equal ``scale.kind``.

        Returns
        -------
        Result
            Elapsed time in ``s`` as ``Bounds``, role ``CALIBRATION_INPUT``
            (the scale is fitted from calibration anchors, so the value is a
            calibration result and is refused as a prediction).

        Raises
        ------
        Hold
            ``MAPPING_MISMATCH``, ``CALIBRATION_KIND_MISMATCH``,
            ``INVALID_SCALE``, ``CLOCK_READER_MISMATCH`` or
            ``INCOMPLETE_OR_ZERO_CLOCK_WINDOW``.

        Examples
        --------
        >>> p = ClockProtocol('r', 'scope')
        >>> w = ClockWindow(('a', 'b'), 'r', 6, 2, True)
        >>> row = p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
        >>> sc = p.fit([row], kind='MEASURED', max_width=1)
        >>> r = p.predict_elapsed(sc, w, kind='MEASURED')
        >>> (r.value, r.unit)
        (Bounds(lo=Fraction(3, 1), hi=Fraction(4, 1)), 's')
        """
        return self.mapping.convert(scale,self._native(window),kind=kind,reader_id=self.reader)

    def check(self, scale: Scale, window: ClockWindow, elapsed: Bounds, *, source: str,
              kind: str, tolerance: Exact) -> Validation:
        """Validate a prediction against an observed elapsed time; PASS, FAIL or HOLD.

        Parameters
        ----------
        scale : Scale
            Fitted scale (``s`` per ``Blink``).
        window : ClockWindow
            Validation window (not a calibration event).
        elapsed : Bounds
            Observed elapsed time (unit ``s``).
        source : str
            Provenance label.
        kind : str
            ``'MEASURED'`` or ``'SIMULATED'``.
        tolerance : int or str or Fraction
            Largest accepted absolute error (unit ``s``).

        Returns
        -------
        Validation
            ``verdict`` ``'PASS'``, ``'FAIL'`` or ``'HOLD'`` and ``error``, the
            error bounds as a Result (unit ``s``).

        Raises
        ------
        Hold
            Any code of :meth:`observation`, :meth:`predict_elapsed` or
            :func:`ifp.si.validate`.

        Examples
        --------
        >>> p = ClockProtocol('r', 'scope')
        >>> w = ClockWindow(('a', 'b'), 'r', 6, 2, True)
        >>> row = p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
        >>> sc = p.fit([row], kind='MEASURED', max_width=1)
        >>> w2 = ClockWindow(('c', 'd'), 'r', 6, 2, True)
        >>> p.check(sc, w2, Bounds(3, 4), source='s', kind='MEASURED', tolerance=1).verdict
        'PASS'
        """
        row=self.observation(window,elapsed,source=source,kind=kind,role='VALIDATE')
        self.mapping.convert(scale,row.native,kind=kind,reader_id=self.reader)
        return validate(scale,row,tolerance=tolerance)


def require_bridge(name: str) -> Type[ClockProtocol]:
    """Return :class:`ClockProtocol` if ``name`` has a PROPOSAL bridge, else HOLD.

    Parameters
    ----------
    name : str
        Native readout name.

    Returns
    -------
    type
        The :class:`ClockProtocol` class.

    Raises
    ------
    Hold
        ``PHYSICAL_BRIDGE_NOT_DERIVED`` for any readout other than elapsed time.

    Examples
    --------
    >>> require_bridge('clock.elapsed.complete-blinks') is ClockProtocol
    True
    """
    if name not in READOUTS or READOUTS[name][1]!='PROPOSAL':
        raise Hold('PHYSICAL_BRIDGE_NOT_DERIVED','readout %r has no bridge (status HOLD)'%(name,))
    return ClockProtocol
