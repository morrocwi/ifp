"""Regression tests for the rule that units are never wrong.

Each test here fails on the earlier code (before the fix it guards) and passes now.
"""
import itertools
from fractions import Fraction

import pytest

from ifp import (ONE, RD, TICK, TICK_POINT, HOP, Bounds, DimensionMismatch, Hold, NativeDim,
                 Quantity, ReaderMismatch, Result, Role, Series, from_float, hull, qmax, qmin, qsum,
                 residual)
from ifp.cone import cone_product, in_cone
from ifp.signal import HankelDecode, hankel_decode


def Qt(value, dim=TICK, reader='r', role='MEASURED', source='s'):
    return Quantity(value, dim, reader, role, source)


V2 = HOP * HOP / (TICK * TICK)


# --- G3.3: in_cone passes exactness through ------------------------------------

def test_in_cone_float_input_is_never_labelled_exact():
    x = from_float(0.1, dim=HOP, reader_id='A', role='PREDICTION', source='f')
    t = Quantity(2, TICK, 'A', 'PREDICTION', 'e')
    v2 = Quantity(4, V2, 'A', 'PREDICTION', 'e')
    r = in_cone(x, t, v2)
    assert (r.exactness, r.error) == ('FLOAT_APPROX', None)
    assert str(r) == '~1 1 [PREDICTION, FLOAT_APPROX]'
    # each of the three inputs can carry the label
    for args in ((Quantity(1, HOP, 'A', 'PREDICTION', 'e'),
                  from_float(2.0, dim=TICK, reader_id='A', role='PREDICTION', source='f'), v2),
                 (Quantity(1, HOP, 'A', 'PREDICTION', 'e'), t,
                  from_float(4.0, dim=V2, reader_id='A', role='PREDICTION', source='f'))):
        assert in_cone(*args).exactness == 'FLOAT_APPROX'
    # cone_product agrees
    assert cone_product(x, t, v2).exactness == 'FLOAT_APPROX'


def test_in_cone_exact_input_stays_exact():
    x = Quantity(3, HOP, 'A', 'PREDICTION', 'e')
    t = Quantity(2, TICK, 'A', 'PREDICTION', 'e')
    v2 = Quantity(4, V2, 'A', 'PREDICTION', 'e')
    r = in_cone(x, t, v2)
    assert (r.exactness, r.error, r.value, r.unit) == ('EXACT', 0, 1, '1')
    assert in_cone(Quantity(5, HOP, 'A', 'PREDICTION', 'e'), t, v2).value == 0


# --- G2.4: rad vs sr, Hz vs Bq ---------------------------------------------------

def test_radian_steradian_hertz_becquerel_cannot_be_mixed():
    from ifp import dimensions as d
    pairs = (('rad', 'sr'), ('rad', '1'), ('sr', '1'), ('Hz', 'Bq'))
    for a, b in pairs:
        assert d.dimension(a) != d.dimension(b)
        with pytest.raises(Hold) as e:
            d.require_product(a, [(b, 1)])
        assert e.value.code == 'DIMENSION_MISMATCH'
    # a scale to rad is refused for a mapping that asks for sr, and the reverse
    m_rad = d.Mapping('angle', 'scope', 'rad', 'p', native_dim=ONE)
    m_sr = d.Mapping('angle', 'scope', 'sr', 'p', native_dim=ONE)
    from ifp.si import Observation
    row = Observation('e1', 'src', m_rad.context, 'rad', Bounds(1, 1), Bounds(2, 2), 'MEASURED', 'CAL',
                      ONE)
    scale = m_rad.fit([row], kind='MEASURED', max_width=1, reader='r')
    with pytest.raises(Hold):
        m_sr.convert(scale, Bounds(1, 1), kind='MEASURED', reader_id='r')
    assert m_rad.convert(scale, Bounds(1, 1), kind='MEASURED', reader_id='r').unit == 'rad'


# --- G2.5: Tick POINT vs DELTA -----------------------------------------------------

def P(v, reader='r', role='MEASURED', source='s'):
    return Quantity(v, TICK_POINT, reader, role, source)


def test_tick_point_and_delta_are_different_dimensions():
    assert TICK_POINT != TICK
    assert (TICK_POINT.label, TICK.label) == ('Tick[point]', 'Tick')
    assert NativeDim.parse('Tick[point]') == TICK_POINT
    assert NativeDim.parse(TICK_POINT.label) == TICK_POINT
    assert NativeDim((0, 1, 0), True) == TICK_POINT
    assert NativeDim((0, 1, 0), False) == TICK
    assert hash(TICK_POINT) != hash(TICK)
    for bad in ((1, 0, 0), (0, 2, 0), (0, 0, 1)):
        with pytest.raises(ValueError):
            NativeDim(bad, True)
    for bad in (1, 'yes', None):
        with pytest.raises(ValueError):
            NativeDim((0, 1, 0), bad)  # type: ignore[arg-type]


def test_point_arithmetic_is_affine():
    p5, p7, d2 = P(5), P(7), Qt(2)
    assert (p7 - p5).dim == TICK and (p7 - p5).value == 2
    assert (p5 + d2).dim == TICK_POINT and (p5 + d2).value == 7
    assert (d2 + p5).dim == TICK_POINT and (d2 + p5).value == 7
    assert (p7 - d2).dim == TICK_POINT and (p7 - d2).value == 5
    assert (Qt(5) + Qt(7)).dim == TICK
    assert (p5 + d2).unit == 'Tick[point]'


def test_two_points_cannot_be_added_and_a_point_cannot_be_subtracted_from_a_duration():
    p5, p7, d2 = P(5), P(7), Qt(2)
    with pytest.raises(DimensionMismatch) as e:
        p5 + p7
    assert str(e.value) == 'HOLD DIMENSION_MISMATCH: cannot apply + to Tick[point] and Tick[point]'
    with pytest.raises(DimensionMismatch) as e:
        d2 - p5
    assert str(e.value) == 'HOLD DIMENSION_MISMATCH: cannot apply - to Tick and Tick[point]'
    for other_dim in (HOP, RD, ONE, TICK * TICK):
        with pytest.raises(DimensionMismatch):
            p5 + Qt(1, other_dim)
        with pytest.raises(DimensionMismatch):
            p5 - Qt(1, other_dim)
        with pytest.raises(DimensionMismatch):
            Qt(1, other_dim) + p5
        with pytest.raises(DimensionMismatch):
            Qt(1, other_dim) - p5


def test_point_arithmetic_checks_reader_and_bare_numbers():
    with pytest.raises(ReaderMismatch):
        P(5) - P(7, reader='q')
    with pytest.raises(ReaderMismatch):
        P(5) + Qt(1, reader='q')
    with pytest.raises(ReaderMismatch):
        Qt(1, reader='q') + P(5)
    for bare in (1, 1.5, None):
        for op, fn in (('+', lambda b: P(5) + b), ('-', lambda b: P(5) - b)):
            with pytest.raises(TypeError) as e:
                fn(bare)
            assert str(e.value) == ('bare number refused for %s: cannot apply %s to Tick[point] and '
                                    'a bare %s (no unit); a Quantity with a unit is required'
                                    % (op, op, type(bare).__name__))
    with pytest.raises(TypeError) as e:
        Qt(1, HOP) + 1  # type: ignore[operator]
    assert str(e.value) == ('bare number refused for +: cannot apply + to Hop and a bare int (no unit); '
                            'a Quantity with a unit is required')
    # hull with a bare first operand is a TypeError that names the unit, never an AttributeError
    with pytest.raises(TypeError) as e:
        hull(1, Qt(1))  # type: ignore[arg-type]
    assert str(e.value) == ('bare number refused for hull: cannot apply hull to a bare int (no unit) and '
                            'Tick; a Quantity with a unit is required')


def test_points_have_no_product_power_scalar_or_negation():
    p = P(5)
    d = Qt(2)
    HOPQ = Qt(2, HOP)
    ops = (lambda: p * d, lambda: d * p, lambda: p / d, lambda: d / p, lambda: p * p,
           lambda: p * 2, lambda: 2 * p, lambda: p / 2, lambda: p ** 2, lambda: p ** 1, lambda: -p)
    for op in ops:
        with pytest.raises(Hold) as e:
            op()
        assert e.value.code == 'POINT_ARITHMETIC'
        assert 'Tick[point]' in str(e.value)
    with pytest.raises(Hold) as e:
        TICK_POINT * TICK
    assert str(e.value) == ('HOLD POINT_ARITHMETIC: cannot apply * to Tick[point] and Tick: '
                            'a point on the Tick axis has no product or power')
    for fn in (lambda: TICK / TICK_POINT, lambda: TICK_POINT ** 2):
        with pytest.raises(Hold):
            fn()
    # G1.10: each refusal names the operation and every unit involved
    tail = ': only a duration can be scaled, multiplied, divided or negated'
    for fn, shown in ((lambda: p * HOPQ, 'Tick[point] and Hop'), (lambda: HOPQ * p, 'Hop and Tick[point]'),
                      (lambda: p / HOPQ, 'Tick[point] and Hop'), (lambda: HOPQ / p, 'Hop and Tick[point]'),
                      (lambda: p * d, 'Tick[point] and Tick'), (lambda: d * p, 'Tick and Tick[point]'),
                      (lambda: p * 2, 'Tick[point] and a bare int (no unit)'),
                      (lambda: p / 2, 'Tick[point] and a bare int (no unit)')):
        with pytest.raises(Hold) as e:
            fn()
        assert str(e.value).startswith('HOLD POINT_ARITHMETIC: cannot apply ')
        assert str(e.value).endswith(' to ' + shown + tail), str(e.value)
    with pytest.raises(Hold) as e:
        -p
    assert str(e.value) == 'HOLD POINT_ARITHMETIC: cannot apply - to Tick[point]' + tail
    with pytest.raises(Hold) as e:
        p ** 2
    assert str(e.value) == 'HOLD POINT_ARITHMETIC: cannot apply ** to Tick[point]' + tail
    with pytest.raises(Hold) as e:
        p * HOPQ
    assert str(e.value) == 'HOLD POINT_ARITHMETIC: cannot apply * to Tick[point] and Hop' + tail
    with pytest.raises(Hold) as e:
        HOPQ / p
    assert str(e.value) == 'HOLD POINT_ARITHMETIC: cannot apply / to Hop and Tick[point]' + tail
    with pytest.raises(Hold) as e:
        TICK_POINT / TICK
    assert str(e.value) == ('HOLD POINT_ARITHMETIC: cannot apply / to Tick[point] and Tick: '
                            'a point on the Tick axis has no product or power')
    with pytest.raises(Hold) as e:
        TICK_POINT ** 2
    assert str(e.value) == ('HOLD POINT_ARITHMETIC: cannot apply ** to Tick[point]: '
                            'a point on the Tick axis has no product or power')
    # a duration is unchanged by all of these
    assert (d * 2).dim == TICK and (-d).dim == TICK and (d ** 2).dim == TICK * TICK


def test_points_compare_only_with_points_and_equality_raises_otherwise():
    assert P(5) < P(7) and P(7) > P(5) and P(5) <= P(5) and P(5) >= P(5)
    assert P(5) == P(5) and P(5) != P(7)
    with pytest.raises(DimensionMismatch):
        P(5) < Qt(5)
    with pytest.raises(DimensionMismatch):
        P(5) == Qt(5)
    with pytest.raises(DimensionMismatch):
        Qt(5) == P(5)
    assert hull(P(1), P(3)).dim == TICK_POINT
    assert qmin(P(1), P(3)).value == 1 and qmax(P(1), P(3)).value == 3
    with pytest.raises(DimensionMismatch):
        qsum([P(1), P(3)])
    assert qsum([Qt(1), P(3)]).dim == TICK_POINT
    assert qsum([P(1), Qt(3)]).dim == TICK_POINT


def test_point_taint_and_provenance_follow_affine_results():
    cal = P(5, role='CAL', source='anchor')
    r = cal + Qt(2, role='PREDICTION', source='d')
    assert r.role is Role.CALIBRATION_INPUT and r.calibration_tainted
    assert 'CALIBRATION_INPUT:anchor' in r.provenance and 'PREDICTION:d' in r.provenance
    with pytest.raises(Hold):
        residual(P(1, role='PREDICTION'), P(2, role='MEASURED')).as_prediction()


def test_tick_count_example_from_the_audit():
    # two Tick values add to a Tick; with a point type, two points are refused
    assert (Qt(5) + Qt(7)).value == 12
    with pytest.raises(DimensionMismatch):
        P(5) + P(7)


def test_a_point_cannot_enter_a_scale():
    from ifp.si import Scale
    with pytest.raises(Hold) as e:
        Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED', 'r', native_dim=TICK_POINT)
    assert e.value.code == 'POINT_NOT_CONVERTIBLE'
    ok = Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED', 'r', native_dim=TICK)
    with pytest.raises(DimensionMismatch):
        ok.convert(P(3), context='ctx')
    assert ok.convert(Qt(3), context='ctx').unit == 's'


def test_sqrt_of_a_point_is_refused():
    from ifp import sqrt_bounds
    with pytest.raises(Hold) as e:
        sqrt_bounds(P(4), digits=2)
    assert e.value.code == 'UNIT_NOT_SQUARE'


# --- G2.6: unknown units are refused everywhere ----------------------------------

def test_result_refuses_unknown_unit_names_the_unit():
    for bad in ('banana', 'furlong', 'parsec?', 'Ticks', 'rd'):
        with pytest.raises(Hold) as e:
            Result(Fraction(1), bad, None, 'OK', 'PREDICTION')
        assert e.value.code == 'UNIT_NOT_DECLARED'
        assert repr(bad) in str(e.value)
        with pytest.raises(Hold):
            Result.hold('X', unit=bad, role='MEASURED')
    for good in ('1', 'Tick', 'RD*Tick^-1', 'Tick[point]', 's', 'Hz', 'rad', 'm/s'):
        assert Result(Fraction(1), good, None, 'OK', 'PREDICTION', reader_id='r').unit == good


def test_series_time_unit_must_be_a_time():
    ok = Series((1, 2, 4), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'd')
    assert ok.time_unit == 'Tick'
    assert Series((1, 2, 4), 0, 1, 's', '1', 'r', 'MEASURED', 'd').time_unit == 's'
    for bad in ('RD', 'Hop', '1', 'Tick^2', 'RD*Tick^-1', 'Tick[point]'):
        with pytest.raises(Hold) as e:
            Series((1, 2, 4), 0, 1, bad, '1', 'r', 'MEASURED', 'd')
        assert e.value.code == 'UNIT_NOT_TIME'
        assert repr(bad) in str(e.value)
    with pytest.raises(Hold) as e:
        Series((1, 2, 4), 0, 1, 'banana', '1', 'r', 'MEASURED', 'd')
    assert e.value.code == 'UNIT_NOT_DECLARED'


# --- G2.1: the formerly bare returns carry a unit ----------------------------------

def test_hankel_decode_has_a_unit_and_a_typed_result():
    h = hankel_decode([1, 0, 1, 0], 2)
    assert isinstance(h, HankelDecode)
    assert h.unit == '1' and h.role is Role.MEASURED
    r = h.result()
    assert isinstance(r, Result)
    assert (r.value, r.unit, r.error, r.status) == (h.char_poly, '1', 0, 'OK')
    assert r.provenance == ('MEASURED:hankel_decode',)
    p = hankel_decode([1, 0, 1, 0], 2, role='PREDICTION')
    assert p.role is Role.PREDICTION and p.result().role is Role.PREDICTION
    assert hankel_decode([0, 0, 0, 0], 2).role is Role.MEASURED
    with pytest.raises(Hold):
        hankel_decode([1, 0, 1, 0], 2, role='NOPE')


def test_every_public_callable_that_yields_a_number_reports_a_unit():
    """Callables that used to return a bare value return objects with a unit."""
    from ifp import display, landscape, round_outward, sqrt_bounds, units
    from ifp.physical_readouts import ClockProtocol
    from ifp.si import validate
    r1 = sqrt_bounds(2, digits=2)
    r2 = round_outward(Qt(F13), denominator=4)
    r3 = units.rd_count(['a'], reader_id='r', source='s')
    w = units.ClockWindow(('a', 'b'), 'r', 6, 3, True)
    r4 = units.blink_ratio(w, w)
    r5 = landscape.laplacian(landscape.Graph(2, ((0, 1, 1),)), (3, 1))
    r6 = hankel_decode([1, 0, 1, 0], 2)
    p = ClockProtocol('r', 'scope')
    row = p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
    sc = p.fit([row], kind='MEASURED', max_width=1)
    assert sc.native_dim == ONE and sc.reader == 'r'
    r7 = p.predict_elapsed(sc, w, kind='MEASURED')
    val = p.observation(units.ClockWindow(('c', 'd'), 'r', 6, 3, True), Bounds(3, 4), source='s',
                        kind='MEASURED', role='VALIDATE')
    r8 = validate(sc, val, tolerance=1)
    for r in (r1, r2, r3, r4, r5, r6, r7, r8):
        assert isinstance(r.unit, str) and r.unit
    assert display is not None


F13 = Fraction(1, 3)


# --- G2.3: == through the same guard as + --------------------------------------------

def test_equality_exhaustive_over_native_dimension_pairs():
    dims = [NativeDim(p) for p in itertools.product((-1, 0, 1), repeat=3)]
    same = diff = 0
    for u, v in itertools.product(dims, repeat=2):
        a, b = Qt(2, u, 'A', 'PREDICTION', 'a'), Qt(2, v, 'A', 'PREDICTION', 'b')
        if u == v:
            assert (a == b) is True
            assert (a != b) is False
            same += 1
        else:
            with pytest.raises(DimensionMismatch):
                a == b  # noqa: B015
            with pytest.raises(DimensionMismatch):
                a != b  # noqa: B015
            diff += 1
    assert (same, diff) == (27, 27 * 27 - 27)


def test_equality_across_readers_and_roles_raises_and_membership_follows():
    a = Qt(1, TICK, 'A', 'MEASURED', 'x')
    assert a == Qt(1, TICK, 'A', 'MEASURED', 'other-source')
    assert a in {Qt(1, TICK, 'A', 'MEASURED', 'other-source')}
    assert a in [Qt(1, TICK, 'A', 'MEASURED', 'other-source')]
    for other in (Qt(1, TICK, 'B', 'MEASURED', 'x'), Qt(1, TICK, 'A', 'PREDICTION', 'x')):
        with pytest.raises(Hold):
            a == other  # noqa: B015
        with pytest.raises(Hold):
            a in [other]  # noqa: B015
    with pytest.raises(TypeError):
        a == 1  # noqa: B015
    with pytest.raises(TypeError):
        a in [1]  # noqa: B015


# --- G3.2: nan, inf and text are typed ------------------------------------------------

def test_text_that_is_not_a_number_is_a_typed_hold_everywhere():
    for bad in ('nan', 'inf', '-inf', 'abc'):
        with pytest.raises(Hold) as e:
            Quantity(bad, TICK, 'r', 'MEASURED', 's')
        assert e.value.code == 'NOT_AN_EXACT_NUMBER'
        with pytest.raises(Hold):
            Bounds(bad, 1)
        with pytest.raises(Hold):
            Bounds(0, bad)
    with pytest.raises(TypeError):
        Qt(1) * 'nan'  # type: ignore[operator]
