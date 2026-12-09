"""Finite graph and weighted retained Laplacian (retained Laplacian, graph and weights)."""
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from typing import Iterable, List, Sequence, Set, Tuple, Union

from .idm_core import Exact, Hold, _q
from .quantity import Role
from .result import EXACT, Result

Edge = Tuple[int, int, Fraction]


@dataclass(frozen=True)
class Graph:
    """Finite weighted graph with canonical edges ``(i, j, w)``, ``i < j``.

    Parameters
    ----------
    n : int
        Node count (positive).
    edges : tuple of (int, int, Fraction)
        Distinct canonical edges with positive exact weights (weights may be
        given as int, str or Fraction and are coerced).

    Raises
    ------
    ValueError
        If ``n`` is not positive or an edge is not canonical, repeated or
        has a non-positive weight.

    Examples
    --------
    >>> Graph(2, ((0, 1, 1),)).edges
    ((0, 1, Fraction(1, 1)),)
    """
    n: int
    edges: Tuple[Edge, ...]

    def __post_init__(self) -> None:
        if type(self.n) is not int or self.n < 1:
            raise ValueError("positive finite node count required")
        seen: Set[Tuple[int, int]] = set()
        out: List[Edge] = []
        for i, j, w0 in self.edges:
            if type(i) is not int or type(j) is not int or not 0 <= i < j < self.n or (i,j) in seen:
                raise ValueError("distinct canonical edges required")
            w = _q(w0)
            if w <= 0:
                raise ValueError("positive weights required")
            seen.add((i,j))
            out.append((i,j,w))
        object.__setattr__(self, "edges", tuple(sorted(out)))

def cubic(shape: Sequence[int], *, periodic: bool) -> Graph:
    """Declared simple cubic carrier; no physical distance calibration.

    Parameters
    ----------
    shape : sequence of int
        Node counts along the three axes (each at least 1, or 3 if periodic).
    periodic : bool
        Wrap the axes around.

    Returns
    -------
    Graph
        Unit-weight nearest-neighbour graph (weights dimensionless, ``1``).

    Raises
    ------
    ValueError
        If ``shape`` is not three valid counts.
    TypeError
        If ``periodic`` is not a bool.

    Examples
    --------
    >>> cubic((2, 1, 1), periodic=False).edges
    ((0, 1, Fraction(1, 1)),)
    """
    shape = tuple(shape)
    if len(shape) != 3 or any(type(s) is not int or s < (3 if periodic else 1) for s in shape):
        raise ValueError("invalid three-axis shape")
    if type(periodic) is not bool:
        raise TypeError("periodic must be bool")
    nodes = list(product(*(range(s) for s in shape)))
    index = {p:i for i,p in enumerate(nodes)}
    edges: Set[Tuple[int, int, int]] = set()
    for i,p in enumerate(nodes):
        for a,s in enumerate(shape):
            if p[a]+1 == s and not periodic:
                continue
            q = list(p)
            q[a] = (q[a]+1) % s
            j = index[tuple(q)]
            if i != j:
                lo, hi = sorted((i, j))
                edges.add((lo, hi, 1))
    return Graph(len(nodes), tuple((i, j, Fraction(w)) for i, j, w in sorted(edges)))


def _vector(g: Graph, x: Iterable[Exact]) -> Tuple[Fraction, ...]:
    v = tuple(map(_q, x))
    if len(v) != g.n:
        raise ValueError("node vector length mismatch")
    return v


def laplacian(g: Graph, x: Iterable[Exact], *, unit: str = '1',
              role: Union[Role, str] = 'MEASURED', reader_id: str = '') -> Result:
    """Weighted graph Laplacian applied to a node vector.

    Parameters
    ----------
    g : Graph
        The graph (weights dimensionless).
    x : iterable of int or str or Fraction
        Node values, in ``unit``.
    unit : str, optional
        Unit of the node values and of the result; default ``'1'``.
    role : Role or str, optional
        Role of the node values; default ``MEASURED``.
    reader_id : str, optional
        Reader of the node values; required if ``unit`` contains ``Tick`` or
        has a time exponent (``s``, ``Hz``, ``m/s``, ...).

    Returns
    -------
    Result
        ``(L x)_i = sum_j w_ij (x_i - x_j)`` as a tuple of Fractions in
        ``unit``, exact (error ``0``).

    Raises
    ------
    ValueError
        If the length is not ``g.n``, or ``unit`` contains ``Tick`` or a time
        exponent and ``reader_id`` is blank.
    TypeError
        If an entry is a float or other non-exact type.
    Hold
        ``UNIT_NOT_DECLARED`` for an unknown ``unit``;
        ``POINT_ARITHMETIC`` for ``unit='Tick[point]'`` (a difference of
        positions is a duration, not a position).

    Examples
    --------
    >>> r = laplacian(Graph(2, ((0, 1, 1),)), (3, 1), unit='s', reader_id='clock-A')
    >>> (r.value, r.unit)
    ((Fraction(2, 1), Fraction(-2, 1)), 's')
    """
    if unit == 'Tick[point]':
        raise Hold('POINT_ARITHMETIC',
                   'a Laplacian is a sum of differences, which is a duration; label the node values '
                   'Tick, not Tick[point]')
    xs = _vector(g, x)
    y = [_q(0)] * g.n
    for i,j,w in g.edges:
        d = w*(xs[i]-xs[j])
        y[i] += d
        y[j] -= d
    r = Role.parse(role)
    return Result(tuple(y), unit, Fraction(0), 'OK', r, (r.value + ':laplacian',), EXACT,
                  reader_id=reader_id)
