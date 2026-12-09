"""IFP: exact rational arithmetic with native units, readers and roles.

Exact by default. A float enters only through :mod:`ifp.floatio` and stays
labelled ``FLOAT_APPROX``. A native value reaches an SI label only through a
declared scale (:meth:`ifp.si.Scale.convert`, or
:meth:`ifp.dimensions.Mapping.convert` for a clock window), which checks the
native unit and the reader.
Not a physical validation release; the public API may change before 1.0.

Examples
--------
>>> import ifp
>>> a = ifp.Quantity('1/2', ifp.TICK, 'clock-A', 'MEASURED', 'demo')
>>> (a + a).value
Fraction(1, 1)
"""
from . import idm_core, quantity, result, floatio, si, units, dimensions, landscape, physical_readouts
from . import io, signal, cone
from .idm_core import Hold, Bounds, sqrt_bounds
from .quantity import (Quantity, NativeDim, Role, DimensionMismatch, ReaderMismatch,
                       ONE, RD, TICK, TICK_POINT, HOP, hull, qmin, qmax, qsum, residual,
                       merge_roles)
from .result import Result
from .display import round_outward, display
from .floatio import from_float, to_float, FloatValue
from .landscape import Graph
from .si import Scale
from .io import read_csv, Series
from .signal import recurrence, analyze, hankel_decode
from .cone import in_cone, cone_product
from .verify import verify
__version__ = "0.1.0"

# Explicit public re-exports preserve the package API.
__all__ = ['idm_core', 'quantity', 'result', 'floatio', 'si', 'units',
           'dimensions', 'landscape', 'physical_readouts', 'io', 'signal', 'cone',
           'Hold', 'Bounds', 'sqrt_bounds',
           'Quantity', 'NativeDim', 'Role', 'DimensionMismatch', 'ReaderMismatch',
           'ONE', 'RD', 'TICK', 'TICK_POINT', 'HOP', 'hull', 'qmin', 'qmax', 'qsum', 'residual',
           'merge_roles', 'Result', 'round_outward', 'display', 'from_float', 'to_float',
           'FloatValue', 'Graph', 'Scale', 'read_csv', 'Series',
           'recurrence', 'analyze', 'hankel_decode', 'in_cone', 'cone_product',
           'verify', '__version__']
