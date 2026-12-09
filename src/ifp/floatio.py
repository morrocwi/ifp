"""FLOAT adapter: the only door between IEEE floats and the exact core.

Floats are approximations. Everything that enters or leaves through this
module is labelled ``FLOAT_APPROX`` and the label survives arithmetic and
display. NaN and infinity are refused at both ends.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Tuple, Union
from .idm_core import Bounds, Hold
from .quantity import Quantity, Role, NativeDim
from .result import FLOAT_APPROX


def from_float(x: float, *, dim: NativeDim, reader_id: str, role: Union[Role, str],
               source: str) -> Quantity:
    """Wrap a float as a ``FLOAT_APPROX`` Quantity (its exact binary value).

    Parameters
    ----------
    x : float
        Finite float in the unit given by ``dim``. Booleans are refused.
    dim : NativeDim
        Native dimension of the value.
    reader_id : str
        Reader (clock) identity.
    role : Role or str
        Role of the value.
    source : str
        Provenance label.

    Returns
    -------
    Quantity
        Exact ``Fraction(x)`` marked ``exactness='FLOAT_APPROX'``.

    Raises
    ------
    TypeError
        If ``x`` is not a float.
    Hold
        ``NONFINITE_FLOAT`` for NaN or infinity.

    Examples
    --------
    >>> from_float(0.5, dim=NativeDim((0, 1, 0)), reader_id='r', role='MEASURED', source='s').exactness
    'FLOAT_APPROX'
    """
    if not isinstance(x, float):
        raise TypeError('float required; exact values go through Quantity directly')
    if not isfinite(x):
        raise Hold('NONFINITE_FLOAT', 'NaN and infinity are refused: %r' % (x,))
    return Quantity(Fraction(x), dim, reader_id, role, source, FLOAT_APPROX)


@dataclass(frozen=True)
class FloatValue:
    """A float readout of a Quantity, labelled approximate.

    Parameters
    ----------
    value : float
        Nearest float to the value (midpoint for bounds).
    unit : str
        Unit string of the value.
    role : Role
        Role of the source quantity.
    provenance : tuple of str
        Provenance of the source quantity.
    exactness : str
        Always ``'FLOAT_APPROX'``.
    reader_id : str
        Reader (clock) of the source quantity.

    Raises
    ------
    None
        A plain data holder; construction does not validate or raise.

    Examples
    --------
    >>> from ifp import Quantity, TICK
    >>> fv = to_float(Quantity('1/2', TICK, 'r', 'MEASURED', 'd'))
    >>> (fv.value, fv.unit, fv.exactness)
    (0.5, 'Tick', 'FLOAT_APPROX')
    """
    value: float
    unit: str
    role: Role
    provenance: Tuple[str, ...]
    exactness: str = FLOAT_APPROX
    reader_id: str = ''

    def __str__(self) -> str:
        return '~%r %s [%s, %s]' % (self.value, self.unit, self.role.value, self.exactness)


def to_float(q: Quantity) -> FloatValue:
    """Read a Quantity out as a labelled float.

    Parameters
    ----------
    q : Quantity
        Exact or approximate quantity.

    Returns
    -------
    FloatValue
        Float value (midpoint if bounds), unit, role, provenance, and
        ``exactness='FLOAT_APPROX'``.

    Raises
    ------
    TypeError
        If ``q`` is not a Quantity.
    Hold
        ``FLOAT_OVERFLOW`` if the value is outside the float range.

    Examples
    --------
    >>> q = Quantity('1/2', NativeDim((0, 1, 0)), 'r', 'MEASURED', 's')
    >>> (to_float(q).value, to_float(q).unit, to_float(q).exactness)
    (0.5, 'Tick', 'FLOAT_APPROX')
    """
    if not isinstance(q, Quantity):
        raise TypeError('Quantity required')
    v = q.value
    m = (v.lo + v.hi) / 2 if isinstance(v, Bounds) else v
    try:
        f = float(m)
    except OverflowError:
        raise Hold('FLOAT_OVERFLOW', 'value of %s is outside the float range' % q.unit) from None
    return FloatValue(f, q.unit, q.role, q.provenance, FLOAT_APPROX, q.reader_id)
