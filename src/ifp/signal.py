"""Exact recurrence discovery over the rationals; never a fit.

* :func:`recurrence`: Berlekamp-Massey over Q on a :class:`~ifp.io.Series`.
* :func:`hankel_decode`: NG2 Hankel-Krylov decode (symmetric subcase only).
* :func:`analyze`: the typed :class:`~ifp.result.Result` front door.

Roots are reported only as the minimal polynomial. No logarithm, exponential
or rate is ever computed from a root.
"""
from dataclasses import dataclass
from fractions import Fraction
from typing import List, Optional, Sequence, Tuple, Union
from .idm_core import Exact, Hold, _q
from .io import Series
from .quantity import Role
from .result import EXACT, Result
from ._cite import NG2_CITATION  # noqa: F401  (re-exported for callers)

ALGORITHM = 'berlekamp-massey-Q'
ALGORITHM_VERSION = '1'

Vec = Tuple[Fraction, ...]
Mat = Tuple[Tuple[Fraction, ...], ...]

SHORT_SERIES = 10
"""Record count below which a failed uniqueness test is called "insufficient".

This is a **declared choice**, not a derived value. Berlekamp-Massey needs
``N >= 2L + 1`` records to fix a recurrence of order ``L`` uniquely. When that
test fails, a short series cannot tell "not enough data" from "not
recurrent", so :func:`recurrence` reports ``INSUFFICIENT_RECORDS`` below
``SHORT_SERIES`` records and ``NO_EXACT_RECURRENCE`` at or above it. The
number 10 is a presentation threshold chosen by the authors; no theorem
fixes it, and changing it changes only which HOLD code is reported, never
whether the recurrence is accepted. Unit: records (a count, unit ``1``).
"""


@dataclass(frozen=True)
class Recurrence:
    """Outcome of :func:`recurrence`.

    Parameters
    ----------
    status : str
        ``'OK'`` or ``'HOLD'``.
    reason : str
        Hold code (``INSUFFICIENT_RECORDS`` or ``NO_EXACT_RECURRENCE``);
        empty when OK.
    length : int or None
        Linear complexity L (order of the recurrence); ``None`` on HOLD.
    connection : tuple of Fraction or None
        ``(1, c1, ..., cL)`` with ``s[n] + c1*s[n-1] + ... + cL*s[n-L] = 0``.
    char_poly : tuple of Fraction or None
        Monic characteristic polynomial ``t^L + c1 t^(L-1) + ... + cL``,
        coefficients from degree 0 up (dimensionless, per step).
    companion : tuple of tuple of Fraction or None
        L x L companion matrix of ``char_poly``.
    n_records : int
        Number of records examined.
    reader_id : str, optional
        Reader of the series the recurrence was found on.
    role : Role, optional
        Role of the records.
    provenance : tuple of str, optional
        ``ROLE:source`` label of the records, plus the algorithm.
    unit : str, optional
        ``'1'``: the coefficients are dimensionless, per step of the series.
    exactness : str, optional
        ``'EXACT'``: every number is a Fraction.

    Raises
    ------
    None
        A plain data holder; construction does not validate or raise.

    Examples
    --------
    >>> s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> r = recurrence(s)
    >>> (r.status, r.length, r.connection, r.unit)
    ('OK', 1, (Fraction(1, 1), Fraction(-2, 1)), '1')
    """
    status: str
    reason: str
    length: Optional[int]
    connection: Optional[Vec]
    char_poly: Optional[Vec]
    companion: Optional[Mat]
    n_records: int
    reader_id: str = ''
    role: Role = Role.MEASURED
    provenance: Tuple[str, ...] = ()
    unit: str = '1'
    exactness: str = EXACT


def _bm(s: Sequence[Fraction]) -> Tuple[List[Fraction], int]:
    """Berlekamp-Massey over Q: return (C, L), C = [1, c1, ..., cL]."""
    C, B = [Fraction(1)], [Fraction(1)]
    L, m, b = 0, 1, Fraction(1)
    for n, sn in enumerate(s):
        d = sn
        for i in range(1, L + 1):
            d += C[i] * s[n - i]
        if d == 0:
            m += 1
            continue
        T = list(C)
        k = d / b
        if len(C) < len(B) + m:
            C = C + [Fraction(0)] * (len(B) + m - len(C))
        for i, bi in enumerate(B):
            C[i + m] -= k * bi
        if 2 * L <= n:
            L, B, b, m = n + 1 - L, T, d, 1
        else:
            m += 1
    C = (C + [Fraction(0)] * (L + 1))[:L + 1]
    return C, L


def _companion(c: Sequence[Fraction]) -> Mat:
    d = len(c)
    return tuple(tuple(Fraction(1) if i == j + 1 else (-c[i] if j == d - 1 else Fraction(0))
                       for j in range(d)) for i in range(d))


def recurrence(series: Series) -> Recurrence:
    """Find the minimal exact linear recurrence of a series (never a fit).

    Parameters
    ----------
    series : Series
        Exact records (unit: ``series.value_unit``); the recurrence
        coefficients are dimensionless, per step of ``series.time_unit``.

    Returns
    -------
    Recurrence
        ``status='OK'`` with the connection polynomial, order L, monic
        characteristic polynomial and companion matrix; or ``status='HOLD'``
        with reason ``INSUFFICIENT_RECORDS`` (uniqueness needs N >= 2L+1,
        one extra record to confirm) or ``NO_EXACT_RECURRENCE`` (L >= N/2:
        noise, or not exactly recurrent). Below ``SHORT_SERIES`` records a
        failed test is called ``INSUFFICIENT_RECORDS``; at or above it,
        ``NO_EXACT_RECURRENCE``.

    Raises
    ------
    TypeError
        If ``series`` is not a Series.

    Examples
    --------
    >>> s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> recurrence(s).char_poly
    (Fraction(-2, 1), Fraction(1, 1))
    """
    if not isinstance(series, Series):
        raise TypeError('Series required')
    s = list(series.values)
    n = len(s)
    C, L = _bm(s)
    prov = series.provenance + ('ALGORITHM:%s v%s' % (ALGORITHM, ALGORITHM_VERSION),)
    if n < 2 * L + 1:
        reason = 'INSUFFICIENT_RECORDS' if n < SHORT_SERIES else 'NO_EXACT_RECURRENCE'
        return Recurrence('HOLD', reason, None, None, None, None, n,
                          series.reader_id, series.role, prov)
    char = tuple(reversed(C))
    comp: Mat = _companion(char[:-1]) if L else ()
    return Recurrence('OK', '', L, tuple(C), char, comp, n, series.reader_id, series.role, prov)


@dataclass(frozen=True)
class HankelDecode:
    """Outcome of :func:`hankel_decode`.

    Parameters
    ----------
    dimension : int
        Krylov dimension d (rank of the leading Hankel block).
    char_poly : tuple of Fraction
        Monic minimal polynomial, degree 0 up (``(1,)`` when d = 0).
    companion : tuple of tuple of Fraction
        The d x d companion matrix.
    gram : tuple of tuple of Fraction
        The d x d Hankel (Gram) block.
    role : Role, optional
        Role of the records the decode came from.

    Raises
    ------
    None
        A plain data holder; construction does not validate or raise.

    Examples
    --------
    >>> h = hankel_decode([1, 1, 2, 5, 14, 42, 132, 428], 4)
    >>> (h.dimension, h.gram[0], h.unit)
    (4, (Fraction(1, 1), Fraction(1, 1), Fraction(2, 1), Fraction(5, 1)), '1')
    """
    dimension: int
    char_poly: Vec
    companion: Mat
    gram: Mat
    role: Role = Role.MEASURED

    @property
    def unit(self) -> str:
        """Unit of the polynomial coefficients and the Gram block.

        Returns
        -------
        str
            Always ``'1'``: the minimal polynomial is dimensionless per step.

        Raises
        ------
        None
            A constant; it never raises.

        Examples
        --------
        >>> hankel_decode([1, 0, 1, 0], 2).unit
        '1'
        """
        return '1'

    @property
    def exactness(self) -> str:
        """Exactness of the decode.

        Returns
        -------
        str
            Always ``'EXACT'``: every number is a Fraction.

        Raises
        ------
        None
            A constant; it never raises.

        Examples
        --------
        >>> hankel_decode([1, 0, 1, 0], 2).exactness
        'EXACT'
        """
        return EXACT

    @property
    def provenance(self) -> Tuple[str, ...]:
        """Provenance label of the decode.

        Returns
        -------
        tuple of str
            ``('ROLE:hankel_decode',)`` with the role of the records.

        Raises
        ------
        None
            A pure view of ``role``; it never raises.

        Examples
        --------
        >>> hankel_decode([1, 0, 1, 0], 2).provenance
        ('MEASURED:hankel_decode',)
        """
        return (self.role.value + ':hankel_decode',)

    def result(self) -> Result:
        """Return the monic minimal polynomial as a typed Result.

        Returns
        -------
        Result
            ``char_poly`` in unit ``1``, exact (error ``0``), with the role of
            the records.

        Raises
        ------
        None
            The fields were built by :func:`hankel_decode`; it never raises.

        Examples
        --------
        >>> hankel_decode([1, 0, 1, 0], 2).result().value
        (Fraction(-1, 1), Fraction(0, 1), Fraction(1, 1))
        """
        return Result(self.char_poly, self.unit, Fraction(0), 'OK', self.role,
                      self.provenance, self.exactness)


def _tr(a: Mat) -> Mat:
    return tuple(zip(*a))


def _dot(a: Sequence[Fraction], b: Sequence[Fraction]) -> Fraction:
    return sum((u * v for u, v in zip(a, b)), Fraction(0))


def _mm(a: Mat, b: Mat) -> Mat:
    return tuple(tuple(_dot(r, c) for c in _tr(b)) for r in a)


def _solve(a: Mat, b: Vec) -> Vec:
    n = len(a)
    w = [list(r) + [v] for r, v in zip(a, b)]
    for j in range(n):
        k = next((k for k in range(j, n) if w[k][j]), None)
        if k is None:  # pragma: no cover (callers pass a nonsingular block)
            raise Hold('SINGULAR_BLOCK', 'Gram block is singular')
        w[j], w[k] = w[k], w[j]
        p = w[j][j]
        w[j] = [v / p for v in w[j]]
        for k in range(n):
            if k != j:
                p = w[k][j]
                w[k] = [u - p * v for u, v in zip(w[k], w[j])]
    return tuple(r[-1] for r in w)


def _det(a: Mat) -> Fraction:
    n = len(a)
    w = [list(r) for r in a]
    p = Fraction(1)
    for j in range(n):
        k = next((k for k in range(j, n) if w[k][j]), None)
        if k is None:
            return Fraction(0)
        if k != j:
            w[k], w[j] = w[j], w[k]
            p = -p
        v = w[j][j]
        p *= v
        for k in range(j + 1, n):
            s = w[k][j] / v
            w[k] = [u - s * t for u, t in zip(w[k], w[j])]
    return p


def hankel_decode(records: Sequence[Exact], n: int, *,
                  role: Union[Role, str] = 'MEASURED') -> HankelDecode:
    """Decode the Krylov dimension and minimal polynomial from moments.

    An independent implementation of the Hankel-Krylov moment decode that the
    NG2 paper describes (see ``ifp._cite.NG2_CITATION``); IFP does not verify
    NG2's claims. VALID ONLY for records
    ``m_k = x^T A^k x`` with A symmetric (the symmetric/moment subcase):
    the decode relies on the Hankel block being a Gram matrix, and it stops
    at the first singular leading minor. For a general recurrent series use
    :func:`recurrence`, which has neither restriction.

    Parameters
    ----------
    records : sequence of int or str or Fraction
        At least ``2n`` exact moments (unit: caller's). Floats refused.
    n : int
        Ambient dimension of A (positive).
    role : Role or str, optional
        Role of the records; default ``MEASURED``.

    Returns
    -------
    HankelDecode
        Dimension d, monic minimal polynomial (degree 0 up), companion
        matrix and Gram block; its ``unit`` is ``'1'`` and ``result()`` gives
        the polynomial as a typed Result.

    Raises
    ------
    TypeError
        If a record is a float or other non-exact type.
    ValueError
        If ``n`` is not a positive int.
    Hold
        ``INSUFFICIENT_RECORDS`` if fewer than ``2n`` records;
        ``RECORDS_NOT_RECURRENT`` if some record beyond the Krylov block
        breaks the decoded recurrence (the records are not symmetric
        moments).

    Examples
    --------
    >>> hankel_decode([1, 1, 2, 5, 14, 42, 132, 428], 4).char_poly[:2]
    (Fraction(0, 1), Fraction(-4, 1))
    """
    if type(n) is not int or n < 1:
        raise ValueError('n must be a positive int')
    t = tuple(_q(x) for x in records)
    r0 = Role.parse(role)
    if len(t) < 2 * n:
        raise Hold('INSUFFICIENT_RECORDS', 'need %d records, got %d' % (2 * n, len(t)))
    d = 0
    for r in range(1, n + 1):
        g = tuple(tuple(t[i + j] for j in range(r)) for i in range(r))
        if not _det(g):
            break
        d = r
    if not d:
        return HankelDecode(0, (Fraction(1),), (), (), r0)
    g = tuple(tuple(t[i + j] for j in range(d)) for i in range(d))
    h = tuple(tuple(t[i + j + 1] for j in range(d)) for i in range(d))
    c = _solve(g, tuple(-t[i + d] for i in range(d)))
    comp = _companion(c)
    # Algebraically implied by the solve above; kept as a self-check.
    if not (_mm(g, comp) == h == _mm(_tr(comp), g)):  # pragma: no cover
        raise Hold('GRAM_SELF_ADJOINTNESS', 'Gram block is not self-adjoint')
    for k in range(d, len(t)):
        if t[k] + sum((c[i] * t[k - d + i] for i in range(d)), Fraction(0)) != 0:
            raise Hold('RECORDS_NOT_RECURRENT',
                       'record %d breaks the decoded recurrence: not symmetric moments' % k)
    return HankelDecode(d, tuple(c) + (Fraction(1),), comp, g, r0)


def analyze(series: Series, *, arithmetic: str = 'exact', verify: bool = True) -> Result:
    """Characteristic polynomial of a series, as a typed Result.

    Parameters
    ----------
    series : Series
        Exact records (unit: ``series.value_unit``).
    arithmetic : str, optional
        Only ``'exact'`` (Fractions) is supported.
    verify : bool, optional
        Replay the recurrence over all records with
        :func:`ifp.verify.verify` before answering (default True).

    Returns
    -------
    Result
        ``value`` is the monic characteristic polynomial as a tuple of exact
        Fractions, degree 0 up; ``unit`` is ``'1'`` (coefficients of the
        per-step shift, one step = ``series.dt`` of ``series.time_unit``,
        recorded in provenance); ``error`` is 0; ``status`` OK, or HOLD with
        the reason of :func:`recurrence`. Roots are not computed; the
        minimal polynomial is the report.

    Raises
    ------
    TypeError
        If ``series`` is not a Series.
    ValueError
        If ``arithmetic`` is not ``'exact'``.
    Hold
        ``VERIFY_FAILED`` if the independent replay disagrees.

    Examples
    --------
    >>> s = Series((0, 1, 2, 5, 12, 29, 70), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    >>> analyze(s).value
    (Fraction(-1, 1), Fraction(-2, 1), Fraction(1, 1))
    """
    if not isinstance(series, Series):
        raise TypeError('Series required')
    if arithmetic != 'exact':
        raise ValueError("only arithmetic='exact' is supported")
    base = series.provenance + ('ALGORITHM:%s v%s' % (ALGORITHM, ALGORITHM_VERSION),
                                'STEP:per %s' % series.time_unit)
    rec = recurrence(series)
    if rec.status == 'HOLD':
        return Result.hold(rec.reason, unit='1', role=series.role, provenance=base,
                           reader_id=series.reader_id)
    res = Result(rec.char_poly, '1', Fraction(0), 'OK', series.role, base,
                 reader_id=series.reader_id)
    if verify:
        from .verify import verify as _verify
        try:
            receipt = _verify(res, series)
        except Hold as exc:
            raise Hold('VERIFY_FAILED', str(exc)) from exc
        res = Result(rec.char_poly, '1', Fraction(0), 'OK', series.role,
                     base + ('RECEIPT:' + receipt.input_hash[:16],),
                     reader_id=series.reader_id)
    return res
