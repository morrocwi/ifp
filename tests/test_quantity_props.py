"""Hypothesis property tests for Quantity arithmetic and the dimension, reader and role guards.

Core laws run at N_CORE examples, the rest at N_REST. Run with
``--hypothesis-show-statistics`` to count generated cases.
"""
import itertools
import os
from fractions import Fraction as F

import pytest
from hypothesis import given, settings, strategies as st

from ifp import (Quantity, NativeDim, Role, Bounds, Hold, DimensionMismatch, ReaderMismatch,
                 ONE, hull, qsum, residual, round_outward, from_float, to_float)
from ifp.si import Scale

N_CORE = int(os.environ.get("IFP_PROP_EXAMPLES", "10000"))
N_REST = int(os.environ.get("IFP_PROP_EXAMPLES", "1000"))
CORE = settings(max_examples=N_CORE, deadline=None)
REST = settings(max_examples=N_REST, deadline=None)

exps = st.integers(-4, 4)
dims = st.builds(lambda a, b, c: NativeDim((a, b, c)), exps, exps, exps)
fracs = st.fractions(min_value=-200, max_value=200, max_denominator=40)
nz = fracs.filter(lambda x: x != 0)
readers = st.sampled_from(['A', 'B', 'C'])
roles = st.sampled_from(list(Role))
srcs = st.sampled_from(['s1', 's2', 's3'])


@st.composite
def bounds(draw):
    a, b = draw(fracs), draw(fracs)
    return Bounds(min(a, b), max(a, b))


@st.composite
def quantities(draw, dim=None, reader=None, role=None, wide=True):
    d = dim if dim is not None else draw(dims)
    r = reader if reader is not None else draw(readers)
    v = draw(st.one_of(fracs, bounds())) if wide else draw(fracs)
    return Quantity(v, d, r, role if role is not None else draw(roles), draw(srcs))


def point_in(b, t):
    return b.lo + t * (b.hi - b.lo)


unit_t = st.fractions(min_value=0, max_value=1, max_denominator=20)


# --- dimension algebra ------------------------------------------------------
@CORE
@given(dims, dims, dims)
def test_dim_mul_associative_commutative(a, b, c):
    assert (a * b) * c == a * (b * c)
    assert a * b == b * a


@CORE
@given(dims, dims)
def test_dim_closure_and_inverse(a, b):
    assert isinstance(a * b, NativeDim) and isinstance(a / b, NativeDim)
    assert a / a == ONE
    assert (a * b) / b == a
    assert a * ONE == a


@CORE
@given(dims, dims, st.integers(-5, 5))
def test_dim_power_laws(a, b, n):
    assert (a * b) ** n == a ** n * b ** n
    assert (a ** n).powers == tuple(n * x for x in a.powers)
    assert a ** 0 == ONE


@CORE
@given(dims)
def test_unit_parse_format_roundtrip(d):
    assert NativeDim.parse(d.label) == d


@CORE
@given(dims, dims, st.integers(-3, 3))
def test_unit_roundtrip_products_and_powers(a, b, n):
    d = (a * b) ** n
    assert NativeDim.parse(d.label) == d


# --- add / sub require equal dimension and reader ---------------------------
@CORE
@given(quantities(), quantities())
def test_add_requires_equal_dimension_and_reader(x, y):
    for op in (lambda a, b: a + b, lambda a, b: a - b, lambda a, b: a < b,
               lambda a, b: a <= b, lambda a, b: a > b, lambda a, b: a >= b, hull):
        if x.dim != y.dim:
            with pytest.raises(DimensionMismatch):
                op(x, y)
        elif x.reader_id != y.reader_id:
            with pytest.raises(ReaderMismatch):
                op(x, y)


@CORE
@given(quantities(wide=False), quantities(wide=False))
def test_same_dim_reader_add_is_exact(x, y):
    y = Quantity(y.value, x.dim, x.reader_id, y.role, 's9')
    s = x + y
    assert s.value == x.value + y.value
    assert s.dim == x.dim and s.reader_id == x.reader_id
    assert (x - y).value == x.value - y.value
    assert (x + y).value == (y + x).value
    assert (x - x).value == 0


@CORE
@given(quantities(), quantities())
def test_mixed_dim_error_names_both_units(x, y):
    if x.dim != y.dim:
        with pytest.raises(DimensionMismatch) as e:
            x + y
        assert x.unit in str(e.value) and y.unit in str(e.value) and '+' in str(e.value)


@CORE
@given(quantities(wide=False), quantities(wide=False), quantities(wide=False))
def test_mul_dimension_and_value(x, y, z):
    y = Quantity(y.value, y.dim, x.reader_id, y.role, 'sy')
    z = Quantity(z.value, z.dim, x.reader_id, z.role, 'sz')
    p = x * y
    assert p.dim == x.dim * y.dim and p.value == x.value * y.value
    assert ((x * y) * z).dim == (x * (y * z)).dim
    assert ((x * y) * z).value == (x * (y * z)).value
    if y.value != 0:
        d = x / y
        assert d.dim == x.dim / y.dim and d.value == x.value / y.value
        assert (d * y).value == x.value


@CORE
@given(quantities(wide=False), st.integers(-3, 3))
def test_pow_dimension_and_value(x, n):
    if x.value == 0 and n < 0:
        with pytest.raises(Hold):
            x ** n
        return
    r = x ** n
    assert r.dim == x.dim ** n
    assert r.value == x.value ** n


# --- interval enclosure (G3.4) -----------------------------------------------
@CORE
@given(bounds(), bounds(), unit_t, unit_t)
def test_interval_ops_enclose_exact(a, b, s, t):
    x, y = point_in(a, s), point_in(b, t)
    d = ONE
    qa = Quantity(a, d, 'A', 'PREDICTION', 'a')
    qb = Quantity(b, d, 'A', 'PREDICTION', 'b')
    assert (qa + qb).value.contains(x + y)
    assert (qa - qb).value.contains(x - y)
    assert (qa * qb).value.contains(x * y)
    assert (-qa).value.contains(-x)
    assert hull(qa, qb).value.contains(x) and hull(qa, qb).value.contains(y)
    if not b.lo <= 0 <= b.hi:
        assert (qa / qb).value.contains(x / y)
        assert (qb ** -1).value.contains(1 / y)


@CORE
@given(bounds(), unit_t, st.integers(-3, 3))
def test_interval_power_encloses_exact(a, s, n):
    x = point_in(a, s)
    qa = Quantity(a, ONE, 'A', 'PREDICTION', 'a')
    if (n < 0 and a.lo <= 0 <= a.hi):
        with pytest.raises(Hold):
            qa ** n
        return
    assert (qa ** n).value.contains(x ** n)


@CORE
@given(bounds(), bounds())
def test_hull_is_smallest_enclosure(a, b):
    h = hull(Quantity(a, ONE, 'A', 'PREDICTION', 'a'), Quantity(b, ONE, 'A', 'PREDICTION', 'b')).value
    assert h.lo == min(a.lo, b.lo) and h.hi == max(a.hi, b.hi)


# --- comparisons agree with Fractions ----------------------------------------
@CORE
@given(fracs, fracs)
def test_point_order_matches_fractions(a, b):
    x, y = (Quantity(v, ONE, 'A', 'PREDICTION', 's') for v in (a, b))
    assert (x < y) == (a < b)
    assert (x <= y) == (a <= b)
    assert (x > y) == (a > b)
    assert (x >= y) == (a >= b)


@CORE
@given(bounds(), bounds())
def test_interval_order_is_sound_or_hold(a, b):
    x, y = (Quantity(v, ONE, 'A', 'PREDICTION', 's') for v in (a, b))
    try:
        r = x < y
    except Hold as e:
        assert e.code == 'OVERLAPPING_BOUNDS'
        assert not (a.hi < b.lo) and not (a.lo >= b.hi)
        return
    assert r == (a.hi < b.lo)


# --- roles and provenance (G2.8) ---------------------------------------------
@CORE
@given(quantities(), quantities())
def test_calibration_provenance_survives_arithmetic(x, y):
    y = Quantity(y.value, x.dim, x.reader_id, y.role, 'sy')
    cal = Quantity(x.value, x.dim, x.reader_id, Role.CALIBRATION_INPUT, 'anchor')
    for r in (cal + y, y + cal, cal - y, -cal, hull(cal, y), qsum([y, cal]), cal * 1, cal / 1, cal ** 1):
        assert r.calibration_tainted
        assert r.role is Role.CALIBRATION_INPUT
        assert 'CALIBRATION_INPUT:anchor' in r.provenance
        with pytest.raises(Hold) as e:
            r.as_prediction()
        assert e.value.code == 'CALIBRATION_INPUT_NOT_PREDICTION'


@CORE
@given(quantities(dim=ONE), quantities(dim=ONE))
def test_calibration_taint_through_product(x, y):
    cal = Quantity(F(1), ONE, y.reader_id, Role.CALIBRATION_INPUT, 'anchor')
    for r in (cal * y, y * cal, y * y * cal):
        assert r.calibration_tainted


@CORE
@given(quantities(role=Role.CALIBRATION_INPUT), quantities(dim=None))
def test_residual_refuses_calibration_input(cal, ref):
    with pytest.raises(Hold):
        residual(cal, ref)


@CORE
@given(quantities(wide=False, role=Role.PREDICTION), quantities(wide=False, role=Role.PREDICTION))
def test_clean_predictions_stay_predictions(x, y):
    y = Quantity(y.value, x.dim, x.reader_id, Role.PREDICTION, 'sy')
    r = x + y
    assert r.as_prediction() is r
    assert not r.calibration_tainted


@CORE
@given(roles, roles)
def test_merge_roles_laws(a, b):
    from ifp import merge_roles
    assert merge_roles(a, b) is merge_roles(b, a)
    assert merge_roles(a, a) is a
    if Role.CALIBRATION_INPUT in (a, b):
        assert merge_roles(a, b) is Role.CALIBRATION_INPUT


# --- clocks / readers (G2.7) -------------------------------------------------
@CORE
@given(quantities(dim=NativeDim((0, 1, 0))), quantities(dim=NativeDim((0, 1, 0))))
def test_clocks_never_mix(x, y):
    if x.reader_id != y.reader_id:
        for op in (lambda a, b: a + b, lambda a, b: a - b, lambda a, b: a * b, lambda a, b: a / b,
                   lambda a, b: a < b, hull, lambda a, b: qsum([a, b])):
            with pytest.raises(ReaderMismatch):
                op(x, y)


# --- bare numbers and floats (G2.2, G3.2, G3.3, G3.5) -----------------------
bare = st.one_of(st.integers(-5, 5), st.floats(allow_nan=True, allow_infinity=True),
                 st.booleans(), st.none(), st.text(max_size=3))


@REST
@given(quantities(), bare)
def test_bare_numbers_refused(x, b):
    for op in (lambda a, c: a + c, lambda a, c: a - c, lambda a, c: a < c, lambda a, c: a >= c):
        with pytest.raises(TypeError):
            op(x, b)


@REST
@given(dims, readers, roles, st.one_of(st.floats(allow_nan=True, allow_infinity=True), st.booleans(), st.none()))
def test_floats_refused_in_exact_constructor(d, r, role, v):
    with pytest.raises(TypeError):
        Quantity(v, d, r, role, 's')


@REST
@given(st.floats(allow_nan=False, allow_infinity=False, min_value=-1e6, max_value=1e6), dims, readers, roles)
def test_float_adapter_labels_and_propagates(f, d, r, role):
    a = from_float(f, dim=d, reader_id=r, role=role, source='f')
    assert a.exactness == 'FLOAT_APPROX' and str(a).startswith('~')
    e = Quantity(1, d, r, role, 'e')
    for z in (a + e, e - a, -a, a * 2, a ** 2, hull(a, e)):
        assert z.exactness == 'FLOAT_APPROX'
        assert z.result().error is None
    assert (e + e).exactness == 'EXACT'
    fv = to_float(a)
    assert fv.exactness == 'FLOAT_APPROX' and str(fv).startswith('~')


@REST
@given(st.sampled_from([float('nan'), float('inf'), float('-inf')]), dims)
def test_nonfinite_refused(f, d):
    with pytest.raises(Hold):
        from_float(f, dim=d, reader_id='A', role='MEASURED', source='s')


@REST
@given(quantities())
def test_no_nan_or_inf_in_results(x):
    r = x.result()
    vals = (r.value.lo, r.value.hi) if isinstance(r.value, Bounds) else (r.value,)
    assert all(isinstance(v, F) for v in vals)
    assert all(f == f and abs(f) != float('inf') for f in (to_float(x).value,))


# --- Result and display ------------------------------------------------------
@REST
@given(quantities())
def test_result_carries_unit_exactness_provenance(x):
    r = x.result()
    assert r.unit == x.unit and r.provenance == x.provenance and r.status == 'OK'
    assert r.exactness == 'EXACT' and r.role is x.role
    assert r.error == (x.value.width if isinstance(x.value, Bounds) else 0)


@CORE
@given(st.one_of(fracs, bounds()), st.integers(1, 60))
def test_round_outward_contains_and_respects_budget(v, d):
    r = round_outward(Quantity(v, NativeDim((0, 1, 0)), "A", "MEASURED", "s"), denominator=d).value
    b = v if isinstance(v, Bounds) else Bounds(v, v)
    assert r.lo <= b.lo and b.hi <= r.hi
    assert (r.lo * d).denominator == 1 and (r.hi * d).denominator == 1
    assert r.lo > b.lo - F(1, d) and r.hi < b.hi + F(1, d)


# --- Scale.convert ------------------------------------------------------------
scales = st.builds(
    lambda a, b, ctx: Scale(ctx, "s", Bounds(min(a, b), max(a, b)), ("anchor",), "SIMULATED", "A", NativeDim((0, 1, 0))),
    st.fractions(min_value=F(1, 10), max_value=10, max_denominator=20),
    st.fractions(min_value=F(1, 10), max_value=10, max_denominator=20),
    st.just('ctx'))


@CORE
@given(scales, quantities(dim=NativeDim((0, 1, 0)), reader="A", role=Role.PREDICTION), unit_t)
def test_scale_convert_encloses(sc, x, t):
    r = sc.convert(x, context='ctx')
    b = x.value if isinstance(x.value, Bounds) else Bounds(x.value, x.value)
    k = point_in(sc.bounds, t)
    v = point_in(b, t)
    assert r.value.contains(v * k) and r.unit == 's' and r.status == 'OK'
    assert r.role is Role.CALIBRATION_INPUT and any(p.startswith("SCALE:") for p in r.provenance)


@REST
@given(scales, quantities(dim=NativeDim((0, 1, 0)), role=Role.PREDICTION))
def test_scale_convert_refuses_other_reader(sc, x):
    if x.reader_id != 'A':
        with pytest.raises(ReaderMismatch):
            sc.convert(x, context='ctx')


@REST
@given(scales, quantities(dim=NativeDim((0, 1, 0)), reader="A"))
def test_scale_convert_anchor_is_calibration(sc, x):
    anchored = Quantity(x.value, x.dim, 'A', Role.PREDICTION, 'anchor')
    assert sc.convert(anchored, context='ctx').role is Role.CALIBRATION_INPUT


# --- equality, hash and reader guards ------------------------------------------
@CORE
@given(quantities(), quantities())
def test_eq_raises_exactly_when_add_raises_or_roles_differ(a, b):
    try:
        a + b
        guarded = False
    except (DimensionMismatch, ReaderMismatch):
        guarded = True
    if guarded or a.role is not b.role:
        with pytest.raises(Hold):
            a == b  # noqa: B015
    else:
        va = a.value if isinstance(a.value, Bounds) else Bounds(a.value, a.value)
        vb = b.value if isinstance(b.value, Bounds) else Bounds(b.value, b.value)
        if va.hi < vb.lo or vb.hi < va.lo:
            assert (a == b) is False and (a != b) is True
        elif va.lo == va.hi == vb.lo == vb.hi:
            assert (a == b) is True and hash(a) == hash(b)
        else:  # overlapping enclosures: undecidable, the same refusal as <
            with pytest.raises(Hold) as e:
                a == b  # noqa: B015
            assert e.value.code == 'OVERLAPPING_BOUNDS'


@CORE
@given(quantities(), quantities())
def test_product_refuses_any_reader_mismatch(a, b):
    if a.reader_id != b.reader_id:
        with pytest.raises(ReaderMismatch):
            a * b
        with pytest.raises(Hold):  # ReaderMismatch is a Hold; a zero divisor is a Hold too
            a / b


# --- exhaustive pair table (G2.3 analogue for native dims) ---------------------
def test_exhaustive_dimension_pairs():
    table = [NativeDim(p) for p in itertools.product((-1, 0, 1), repeat=3)]
    n_same = n_diff = 0
    for u, v in itertools.product(table, repeat=2):
        a, b = Quantity(2, u, 'A', 'PREDICTION', 'a'), Quantity(1, v, 'A', 'PREDICTION', 'b')
        for op in (lambda x, y: x + y, lambda x, y: x - y, lambda x, y: x < y,
                   lambda x, y: x <= y, hull, lambda x, y: qsum([x, y])):
            if u == v:
                op(a, b)
            else:
                with pytest.raises(DimensionMismatch):
                    op(a, b)
        n_same += u == v
        n_diff += u != v
    assert (n_same, n_diff) == (27, 27 * 27 - 27)
