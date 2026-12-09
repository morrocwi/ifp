"""Tests for ifp.cone: exact, boundary, mismatch and Hypothesis cases."""
from fractions import Fraction as F

import pytest
from hypothesis import given, settings, strategies as st

from ifp import Quantity, Bounds, Hold, DimensionMismatch, ReaderMismatch, HOP, TICK, RD
from ifp.cone import in_cone, cone_product

V2 = HOP * HOP / (TICK * TICK)


def mk(x, t, v2, rx='A', rt='A', rv='A', role='PREDICTION'):
    return (Quantity(x, HOP, rx, role, 's'), Quantity(t, TICK, rt, role, 's'),
            Quantity(v2, V2, rv, role, 's'))


def test_exact_inside_outside():
    assert in_cone(*mk(3, 2, 4)).value == 1      # 9 <= 16
    assert in_cone(*mk(5, 2, 4)).value == 0      # 25 > 16
    assert cone_product(*mk(3, 2, 4)).value == 7
    assert cone_product(*mk(3, 2, 4)).unit == 'Hop^2'
    assert cone_product(*mk(5, 2, 4)).value == -9


def test_rational_v2_no_sqrt():
    r = in_cone(*mk('1/2', 3, '1/9'))     # 1/4 <= 1
    assert r.value == 1 and r.unit == '1' and r.exactness == 'EXACT' and r.error == 0
    assert cone_product(*mk('1/2', 3, '1/9')).value == F(3, 4)


def test_boundary_equality_is_inside():
    assert in_cone(*mk(6, 3, 4)).value == 1
    assert cone_product(*mk(6, 3, 4)).value == 0
    assert in_cone(*mk(-6, 3, 4)).value == 1


def test_zero_cases():
    assert in_cone(*mk(0, 0, 4)).value == 1
    assert in_cone(*mk(1, 0, 4)).value == 0
    assert in_cone(*mk(1, 5, 0)).value == 0


def test_reader_mismatch():
    for kw in ({'rx': 'B'}, {'rt': 'B'}, {'rv': 'B'}):
        with pytest.raises(ReaderMismatch):
            in_cone(*mk(1, 1, 1, **kw))
        with pytest.raises(ReaderMismatch):
            cone_product(*mk(1, 1, 1, **kw))


def test_dimension_mismatch():
    x, t, v2 = mk(1, 1, 1)
    bad = Quantity(1, RD, 'A', 'PREDICTION', 's')
    for args in ((bad, t, v2), (x, bad, v2), (x, t, bad), (t, x, v2), (x, t, x)):
        with pytest.raises(DimensionMismatch):
            in_cone(*args)
        with pytest.raises(DimensionMismatch):
            cone_product(*args)
    with pytest.raises(Hold) as e:
        in_cone(bad, t, v2)
    assert e.value.code == 'DIMENSION_MISMATCH'


def test_bare_number_refused():
    x, t, v2 = mk(1, 1, 1)
    with pytest.raises(TypeError):
        in_cone(1, t, v2)
    with pytest.raises(TypeError):
        cone_product(x, 1.0, v2)


def test_bounds_decided_and_undecided():
    t = Quantity(2, TICK, 'A', 'PREDICTION', 's')
    v2 = Quantity(1, V2, 'A', 'PREDICTION', 's')
    inside = Quantity(Bounds(F(1), F(2)), HOP, 'A', 'PREDICTION', 's')
    assert in_cone(inside, t, v2).value == 1
    straddle = Quantity(Bounds(F(1), F(3)), HOP, 'A', 'PREDICTION', 's')
    with pytest.raises(Hold) as e:
        in_cone(straddle, t, v2)
    assert e.value.code == 'OVERLAPPING_BOUNDS'


def test_calibration_taints_result():
    r = in_cone(*mk(1, 2, 1, role='CAL'))
    assert r.role.value == 'CALIBRATION_INPUT'
    assert any(p.startswith('CALIBRATION_INPUT:') for p in r.provenance)
    assert cone_product(*mk(1, 2, 1, role='CAL')).calibration_tainted


fr = st.fractions(min_value=-50, max_value=50, max_denominator=20)
pos = st.fractions(min_value=0, max_value=50, max_denominator=20)
S = settings(max_examples=1000, deadline=None)


@S
@given(fr, fr, pos)
def test_prop_cone_matches_fraction_arithmetic(x, t, v2):
    X, T, V = mk(x, t, v2)
    assert (in_cone(X, T, V).value == 1) == (x * x <= v2 * t * t)
    assert cone_product(X, T, V).value == v2 * t * t - x * x


@S
@given(fr, fr, pos)
def test_prop_membership_iff_product_nonneg(x, t, v2):
    X, T, V = mk(x, t, v2)
    assert (in_cone(X, T, V).value == 1) == (cone_product(X, T, V).value >= 0)


@S
@given(fr, fr, pos)
def test_prop_sign_symmetry(x, t, v2):
    a = in_cone(*mk(x, t, v2)).value
    assert in_cone(*mk(-x, t, v2)).value == a
    assert in_cone(*mk(x, -t, v2)).value == a


@S
@given(fr, fr, pos, st.fractions(min_value=1, max_value=9, max_denominator=5))
def test_prop_scaling(x, t, v2, k):
    assert in_cone(*mk(k * x, k * t, v2)).value == in_cone(*mk(x, t, v2)).value


@S
@given(fr, pos)
def test_prop_boundary_point(t, v2):
    # v2 a perfect square of a rational s: x = s*t lies on the boundary
    s = F(3, 2)
    X, T, V = mk(s * t, t, s * s)
    assert in_cone(X, T, V).value == 1 and cone_product(X, T, V).value == 0


@S
@given(fr, fr, pos, st.sampled_from(['x', 't', 'v']))
def test_prop_reader_mismatch_always_raises(x, t, v2, which):
    kw = {'r' + which: 'B'}
    with pytest.raises(ReaderMismatch):
        in_cone(*mk(x, t, v2, **kw))
