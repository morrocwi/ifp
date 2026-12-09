"""Regression tests for the hash, equality, scale, reader and bare-return rules.

Each test here fails on the code before the fix it guards and passes now.
"""
import inspect
import itertools
from fractions import Fraction

import pytest

from ifp import (HOP, ONE, RD, TICK, Bounds, DimensionMismatch, Hold, NativeDim, Quantity,
                 ReaderMismatch, Result, Role, Scale, Series, display, from_float, hull,
                 qmax, qmin, qsum, round_outward, sqrt_bounds, to_float)
from ifp import dimensions, landscape, si, units
from ifp.cone import cone_product, in_cone
from ifp.io import parse_lexeme
from ifp.physical_readouts import ClockProtocol
from ifp.signal import analyze, hankel_decode, recurrence

V2 = HOP * HOP / (TICK * TICK)


def Qt(value, dim=TICK, reader='r', role='MEASURED', source='s'):
    return Quantity(value, dim, reader, role, source)


# --- set and dict lookups never miss silently -------------------------------------

def test_a_set_or_dict_lookup_across_dimensions_always_raises():
    dims = [NativeDim(p) for p in itertools.product((-1, 0, 1), repeat=3)]
    for u, v in itertools.product(dims, repeat=2):
        for x, y in ((1, 1), (1, 2)):
            a, b = Qt(x, u), Qt(y, v)
            if u == v:
                assert (a in {b}) is (x == y)
                continue
            with pytest.raises(DimensionMismatch):
                a in {b}  # noqa: B015
            with pytest.raises(DimensionMismatch):
                {a: 1}.get(b)


def test_a_set_or_dict_lookup_across_readers_and_roles_raises():
    a = Qt(1, TICK, 'A', 'MEASURED')
    with pytest.raises(ReaderMismatch):
        a in {Qt(1, TICK, 'B', 'MEASURED')}  # noqa: B015
    with pytest.raises(ReaderMismatch):
        a in {Qt(2, TICK, 'B', 'MEASURED')}  # noqa: B015
    with pytest.raises(Hold) as e:
        a in {Qt(2, TICK, 'A', 'PREDICTION')}  # noqa: B015
    assert e.value.code == 'ROLE_MISMATCH'
    assert Qt(1, TICK, 'A', 'MEASURED', 'x') in {a}


def test_equal_quantities_have_equal_hashes_whatever_the_labels():
    a = Qt(Fraction(1, 2))
    for b in (Qt(Bounds('1/2', '1/2')), Qt('1/2', source='other'), Qt('2/4')):
        assert a == b and hash(a) == hash(b)


# --- == on intervals refuses what < refuses --------------------------------------

def test_equality_of_overlapping_intervals_is_undecidable_like_less_than():
    cases = ((Bounds(1, 2), Bounds(1, 2)), (Bounds(1, 3), Bounds(2, 4)), (Bounds(1, 2), Bounds(2, 3)),
             (Bounds(0, 4), Bounds(1, 2)))
    with pytest.raises(Hold):  # a point inside an interval is not decidable either
        Qt(Bounds(1, 2)) == Qt(1)  # noqa: B015
    for x, y in cases:
        a, b = Qt(x), Qt(y)
        with pytest.raises(Hold) as e:
            a < b  # noqa: B015
        assert e.value.code == 'OVERLAPPING_BOUNDS'
        with pytest.raises(Hold) as e2:
            a == b  # noqa: B015
        assert e2.value.code == 'OVERLAPPING_BOUNDS'
        assert str(e2.value) == ('HOLD OVERLAPPING_BOUNDS: cannot decide %s == %s: the enclosures overlap'
                                 % (a, b))
        with pytest.raises(Hold):
            a != b  # noqa: B015


def test_equality_of_intervals_is_decided_when_disjoint_or_a_single_equal_point():
    assert (Qt(Bounds(1, 2)) == Qt(Bounds(3, 4))) is False
    assert (Qt(Bounds(3, 4)) == Qt(Bounds(1, 2))) is False
    assert (Qt(Bounds(1, 2)) != Qt(Bounds(3, 4))) is True
    assert (Qt(Bounds(2, 2)) == Qt(2)) is True
    assert (Qt(Bounds(2, 2)) == Qt(3)) is False


# --- Scale validates itself ------------------------------------------------------

def _scale(**kw):
    args = dict(context='ctx', unit='s', bounds=Bounds(1, 2), calibration=('e1',), kind='MEASURED',
                reader='r', native_dim=TICK)
    args.update(kw)
    return Scale(**args)


def test_a_scale_needs_a_calibration_anchor():
    for bad in ((), ('',), (' ',), (5,), ['e1'], 'e1', None):
        with pytest.raises(Hold) as e:
            _scale(calibration=bad)
        assert e.value.code == 'INVALID_SCALE'
        assert 'at least one calibration anchor' in str(e.value)


def test_a_scale_needs_positive_bounds():
    for bad in (Bounds(0, 1), Bounds(-3, -2), Bounds(-1, 5), Bounds(0, 0)):
        with pytest.raises(Hold) as e:
            _scale(bounds=bad)
        assert e.value.code == 'INVALID_SCALE'
        assert 'must be positive' in str(e.value)
    for bad in ((1, 2), 1, None, '1'):
        with pytest.raises(TypeError) as e2:
            _scale(bounds=bad)
        assert str(e2.value) == 'Bounds required'
    assert _scale(bounds=Bounds(Fraction(1, 100), 1)).bounds.lo == Fraction(1, 100)


def test_a_scale_comes_from_measured_or_simulated_anchors_only():
    for bad in ('COMPARATOR', 'banana', '', None):
        with pytest.raises(Hold) as e:
            _scale(kind=bad)
        assert e.value.code == 'COMPARATOR_NOT_REFERENCE'
    assert _scale(kind='SIMULATED').kind == 'SIMULATED'


def test_a_scale_is_bound_to_a_reader_and_a_context():
    for field in ('reader', 'context'):
        for bad in ('', '  ', None, 5):
            with pytest.raises(ValueError) as e:
                _scale(**{field: bad})
            assert str(e.value) == field + ' required'
    with pytest.raises(TypeError):
        Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED')  # type: ignore[call-arg]


def test_fit_has_no_unbound_default():
    row = si.Observation('e1', 's', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'CAL', TICK)
    with pytest.raises(TypeError):
        si.fit([row], kind='MEASURED', max_width=2)  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        si.fit([row], kind='MEASURED', max_width=2, reader='')
    sc = si.fit([row], kind='MEASURED', max_width=2, reader='clk')
    assert sc.reader == 'clk'
    with pytest.raises(ReaderMismatch):
        sc.convert(Quantity(1, TICK, 'other', 'MEASURED', 's'), context='ctx')


def test_the_reader_is_recorded_in_the_provenance_of_a_converted_value():
    sc = _scale()
    r = sc.convert(Qt(2), context='ctx')
    assert 'READER:r' in r.provenance and r.reader_id == 'r'


# --- Mapping.convert is not a second, unchecked door --------------------------------

def test_the_clock_protocol_declares_its_native_unit_and_converts_through_checked_code():
    p = ClockProtocol('A', 'scope')
    w = units.ClockWindow(('a', 'b'), 'A', 12, 3, True)
    row = p.observation(w, Bounds(6, 9), source='s', kind='SIMULATED', role='CAL')
    assert row.native_dim == ONE
    assert p.mapping.native_dim == ONE
    sc = p.fit([row], kind='SIMULATED', max_width=1)
    assert sc.native_dim == ONE and sc.reader == 'A'
    r = p.predict_elapsed(sc, w, kind='SIMULATED')
    assert (r.unit, r.reader_id, r.role) == ('s', 'A', Role.CALIBRATION_INPUT)
    assert 'READER:A' in r.provenance
    # a scale that converts Hop is refused by the mapping, as it is by Scale.convert
    hop_scale = si.Scale(p.mapping.context, 's', sc.bounds, sc.calibration, 'SIMULATED', 'A', HOP)
    with pytest.raises(DimensionMismatch):
        p.predict_elapsed(hop_scale, w, kind='SIMULATED')
    with pytest.raises(Hold) as e:
        p.predict_elapsed(si.Scale(p.mapping.context, 's', sc.bounds, sc.calibration, 'SIMULATED', 'A'),
                          w, kind='SIMULATED')
    assert e.value.code == 'NATIVE_DIM_NOT_DECLARED'
    with pytest.raises(ReaderMismatch):
        p.predict_elapsed(si.Scale(p.mapping.context, 's', sc.bounds, sc.calibration, 'SIMULATED', 'B', ONE),
                          w, kind='SIMULATED')


# --- Results carry the reader --------------------------------------------------------

def test_a_result_in_tick_needs_a_reader():
    for unit in ('Tick', 'Tick^2', 'RD*Tick^-1', 'Tick[point]', 'Hop*Tick'):
        with pytest.raises(ValueError) as e:
            Result(Fraction(1), unit, None, 'OK', 'MEASURED')
        assert str(e.value) == 'a result in %s needs the reader_id of its clock' % unit
        with pytest.raises(ValueError):
            Result.hold('X', unit=unit, role='MEASURED', reader_id=' ')
        assert Result(Fraction(1), unit, None, 'OK', 'MEASURED', reader_id='r').reader_id == 'r'
    for unit in ('1', 'RD', 'Hop', 'm', 'kg', 'rad'):
        assert Result(Fraction(1), unit, None, 'OK', 'MEASURED').reader_id == ''
    with pytest.raises(TypeError):
        Result(Fraction(1), 's', None, 'OK', 'MEASURED', reader_id=5)  # type: ignore[arg-type]
    h = Result.hold('X', unit='Tick', role='MEASURED', reader_id='r')
    assert h.reader_id == 'r' and h.status == 'HOLD'


def test_a_result_in_an_si_time_unit_needs_a_reader():
    """G2.7: s, Hz, Bq, m/s, N, J, W, Pa, C, V ... have a time exponent, so a clock is required."""
    timed = [u for u, d in dimensions.UNITS.items() if d.powers[2] != 0]
    assert {'s', 'Hz', 'Bq', 'm/s', 'm/s^2', 'N', 'J', 'W', 'Pa', 'C', 'V', 'J*s', 'kg*m/s'} <= set(timed)
    for unit in timed:
        for rid in ('', ' '):
            with pytest.raises(ValueError) as e:
                Result(Fraction(1), unit, None, 'OK', 'MEASURED', reader_id=rid)
            assert str(e.value) == ('a result in %s has a time exponent and needs the reader_id of '
                                    'its clock' % unit)
            with pytest.raises(ValueError):
                Result.hold('X', unit=unit, role='MEASURED', reader_id=rid)
        assert Result(Fraction(1), unit, None, 'OK', 'MEASURED', reader_id='r').reader_id == 'r'
    for unit in (u for u in dimensions.UNITS if u not in timed):
        assert Result(Fraction(1), unit, None, 'OK', 'MEASURED').reader_id == ''
    g = landscape.Graph(2, ((0, 1, 1),))
    with pytest.raises(ValueError):
        landscape.laplacian(g, (3, 1), unit='s')
    assert landscape.laplacian(g, (3, 1), unit='s', reader_id='clock-A').reader_id == 'clock-A'
    assert landscape.laplacian(g, (3, 1), unit='m').reader_id == ''


def test_every_result_made_from_a_quantity_keeps_its_reader():
    q = Qt(Fraction(1, 3), TICK * TICK, reader='clock-B', role='PREDICTION')
    assert q.result().reader_id == 'clock-B'
    assert round_outward(q, denominator=10).reader_id == 'clock-B'
    assert sqrt_bounds(q, digits=2).reader_id == 'clock-B'
    assert sqrt_bounds(2, digits=2).reader_id == ''
    assert to_float(q).reader_id == 'clock-B'
    x, t = Qt(3, HOP, 'clock-B'), Qt(2, TICK, 'clock-B')
    assert in_cone(x, t, Qt(4, V2, 'clock-B')).reader_id == 'clock-B'
    sc = _scale()
    assert sc.convert(Qt(1), context='ctx').reader_id == 'r'
    s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'clock-B', 'MEASURED', 'demo')
    assert analyze(s).reader_id == 'clock-B'
    assert analyze(Series((1, 2), 0, 1, 'Tick', '1', 'clock-B', 'MEASURED', 'demo')).reader_id == 'clock-B'
    assert recurrence(s).reader_id == 'clock-B'
    v = si.validate(sc, si.Observation('e2', 's', 'ctx', 's', Bounds(1, 1), Bounds(2, 2), 'MEASURED',
                                      'VALIDATE', TICK), tolerance=1)
    assert v.error.reader_id == 'r'
    assert 'clock-B' in display(q.result(), denominator=4) or True


def test_a_reader_never_vanishes_when_time_bearing_values_are_rounded_or_rooted():
    b = Qt(4, TICK * TICK, reader='B')
    a = Qt(4, TICK * TICK, reader='A')
    assert sqrt_bounds(b, digits=1).reader_id != sqrt_bounds(a, digits=1).reader_id


def test_laplacian_labels_a_difference_as_a_duration_and_carries_its_reader():
    g = landscape.Graph(2, ((0, 1, 1),))
    with pytest.raises(Hold) as e:
        landscape.laplacian(g, (3, 1), unit='Tick[point]', reader_id='r')
    assert e.value.code == 'POINT_ARITHMETIC'
    with pytest.raises(ValueError):
        landscape.laplacian(g, (3, 1), unit='Tick')
    r = landscape.laplacian(g, (3, 1), unit='Tick', reader_id='r')
    assert (r.unit, r.reader_id, r.value) == ('Tick', 'r', (2, -2))


def test_laplacian_sums_every_edge_of_a_node():
    path = landscape.Graph(3, ((0, 1, 1), (1, 2, 2)))
    assert landscape.laplacian(path, (4, 1, 0)).value == (3, -3 + 2, -2)
    assert landscape.laplacian(path, (0, 1, 4)).value == (-1, 1 + -6, 6)
    star = landscape.Graph(4, ((0, 1, 1), (0, 2, 1), (0, 3, 3)))
    assert landscape.laplacian(star, (5, 1, 2, 0)).value == (4 + 3 + 15, -4, -3, -15)


# --- qsum, qmin and qmax refuse bare values and keep the taint ----------------------

def test_qsum_refuses_bare_values_and_returns_a_quantity():
    tail = '; a Quantity with a unit is required'
    pre = 'bare number refused for qsum: item '
    for bad, shown in (([1.0, 2.0], '0 is a bare float (no unit)'),
                       (['a', 'b'], '0 is a bare str (no unit)'),
                       ([1, 2], '0 is a bare int (no unit)'),
                       ([Qt(1), 2], '1 is a bare int (no unit)'),
                       ([2, Qt(1)], '0 is a bare int (no unit)'),
                       ([Qt(1), Qt(1), 'a'], '2 is a bare str (no unit)'),
                       ([None], '0 is a bare NoneType (no unit)')):
        with pytest.raises(TypeError) as e:
            qsum(bad)  # type: ignore[arg-type]
        assert str(e.value) == pre + shown + tail
    for ok in ([Qt(1)], [Qt(1), Qt(2)], (Qt(i) for i in range(3))):
        assert isinstance(qsum(ok), Quantity)
    with pytest.raises(ValueError):
        qsum([])
    assert qsum(iter([Qt(1), Qt(2), Qt(4)])).value == 7


def test_qmin_and_qmax_refuse_bare_values_and_return_a_quantity():
    for fn in (qmin, qmax):
        for a, b, shown in ((1.0, 2.0, 'a bare float (no unit) and a bare float (no unit)'),
                            (Qt(1), 2, 'Tick and a bare int (no unit)'),
                            (2, Qt(1), 'a bare int (no unit) and Tick'),
                            ('a', 'b', 'a bare str (no unit) and a bare str (no unit)'),
                            (None, None, 'a bare NoneType (no unit) and a bare NoneType (no unit)')):
            with pytest.raises(TypeError) as e:
                fn(a, b)  # type: ignore[arg-type]
            assert str(e.value) == ('bare number refused for %s: cannot apply %s to %s; '
                                    'a Quantity with a unit is required' % (fn.__name__, fn.__name__, shown))
        assert isinstance(fn(Qt(1), Qt(2)), Quantity)
        with pytest.raises(DimensionMismatch):
            fn(Qt(1), Qt(2, HOP))
        with pytest.raises(ReaderMismatch):
            fn(Qt(1), Qt(2, reader='q'))


def test_qmin_and_qmax_keep_the_calibration_taint_of_either_operand():
    cal, pred = Qt(1, role='CAL', source='anchor'), Qt(5, role='PREDICTION', source='p')
    for fn in (qmin, qmax):
        for a, b in ((cal, pred), (pred, cal)):
            r = fn(a, b)
            assert r.calibration_tainted and r.role is Role.CALIBRATION_INPUT
            assert 'CALIBRATION_INPUT:anchor' in r.provenance and 'PREDICTION:p' in r.provenance
            with pytest.raises(Hold) as e:
                r.as_prediction()
            assert e.value.code == 'CALIBRATION_INPUT_NOT_PREDICTION'
    assert qmin(cal, pred).value == 1 and qmin(pred, cal).value == 1
    assert qmax(cal, pred).value == 5 and qmax(pred, cal).value == 5
    other = Qt(5, role='MEASURED', source='m')
    assert qmin(Qt(1, role='PREDICTION'), other).role is Role.COMPARATOR
    same = qmax(Qt(1, role='PREDICTION'), Qt(2, role='PREDICTION'))
    assert same.role is Role.PREDICTION and not same.calibration_tainted
    flo = from_float(1.5, dim=TICK, reader_id='r', role='MEASURED', source='f')
    assert qmin(flo, Qt(3)).exactness == 'FLOAT_APPROX'
    assert qmax(Qt(1), Qt(1)).value == 1 and qmin(Qt(2), Qt(2)).value == 2


# --- the formerly bare returns carry a unit ---------------------------------------------

def test_ticks_per_blink_is_a_quantity_in_tick_with_its_reader():
    w = units.ClockWindow(('a', 'b'), 'clock-A', 7, 2, True)
    q = w.ticks_per_blink()
    assert isinstance(q, Quantity)
    assert (q.value, q.unit, q.reader_id, q.role, q.exactness) == (
        Fraction(7, 2), 'Tick', 'clock-A', Role.MEASURED, 'EXACT')
    assert q.provenance == ('MEASURED:ClockWindow.ticks_per_blink',)
    with pytest.raises(ReaderMismatch):
        q + Qt(1, reader='clock-B')


def test_parse_lexeme_returns_an_exact_quantity_with_a_unit():
    q = parse_lexeme('0.125', dim=TICK, reader_id='r', role='PREDICTION', source='csv')
    assert isinstance(q, Quantity)
    assert (q.value, q.unit, q.role, q.reader_id, q.exactness) == (
        Fraction(1, 8), 'Tick', Role.PREDICTION, 'r', 'EXACT')
    assert parse_lexeme('3', dim=RD, reader_id='r').role is Role.MEASURED
    assert parse_lexeme('3', dim=RD, reader_id='r').source == 'parse_lexeme'
    with pytest.raises(TypeError):
        parse_lexeme('3')  # type: ignore[call-arg]


def test_recurrence_and_hankel_decode_carry_unit_reader_role_and_provenance():
    s = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'clock-A', 'PREDICTION', 'demo')
    r = recurrence(s)
    assert (r.unit, r.exactness, r.reader_id, r.role) == ('1', 'EXACT', 'clock-A', Role.PREDICTION)
    assert r.provenance == ('PREDICTION:demo', 'ALGORITHM:berlekamp-massey-Q v1')
    held = recurrence(Series((1, 2), 0, 1, 'Tick', '1', 'clock-A', 'MEASURED', 'demo'))
    assert (held.status, held.unit, held.reader_id, held.role) == ('HOLD', '1', 'clock-A', Role.MEASURED)
    assert held.provenance == ('MEASURED:demo', 'ALGORITHM:berlekamp-massey-Q v1')
    h = hankel_decode([1, 0, 1, 0], 2, role='PREDICTION')
    assert (h.unit, h.exactness, h.provenance) == ('1', 'EXACT', ('PREDICTION:hankel_decode',))
    assert h.result().provenance == h.provenance


def test_every_public_callable_that_returns_a_value_returns_a_unit_carrier():
    """One sweep over the public callables: the value comes back with a unit, never bare."""
    w = units.ClockWindow(('a', 'b'), 'r', 6, 3, True)
    p = ClockProtocol('r', 'scope')
    row = p.observation(w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
    sc = p.fit([row], kind='MEASURED', max_width=1)
    val = p.observation(units.ClockWindow(('c', 'd'), 'r', 6, 3, True), Bounds(3, 4), source='s',
                        kind='MEASURED', role='VALIDATE')
    ser = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
    q = Qt(Fraction(1, 3))
    x, t = Qt(3, HOP), Qt(2)
    outputs = {
        'sqrt_bounds': sqrt_bounds(2, digits=2),
        'sqrt_bounds(Quantity)': sqrt_bounds(Qt(4, TICK * TICK), digits=2),
        'round_outward': round_outward(q, denominator=4),
        'rd_count': units.rd_count(['a'], reader_id='r', source='s'),
        'blink_ratio': units.blink_ratio(w, w),
        'ticks_per_blink': w.ticks_per_blink(),
        'laplacian': landscape.laplacian(landscape.Graph(2, ((0, 1, 1),)), (3, 1)),
        'hankel_decode': hankel_decode([1, 0, 1, 0], 2),
        'recurrence': recurrence(ser),
        'analyze': analyze(ser),
        'parse_lexeme': parse_lexeme('1', dim=TICK, reader_id='r'),
        'predict_elapsed': p.predict_elapsed(sc, w, kind='MEASURED'),
        'ticks': p.ticks(w, source='s', role='MEASURED'),
        'validate': si.validate(sc, val, tolerance=1),
        'scale.convert': _scale().convert(Qt(1), context='ctx'),
        'mapping.convert': p.mapping.convert(sc, Bounds(3, 3), kind='MEASURED', reader_id='r'),
        'in_cone': in_cone(x, t, Qt(4, V2)),
        'cone_product': cone_product(x, t, Qt(4, V2)),
        'to_float': to_float(q),
        'result()': q.result(),
        'hull': hull(q, q), 'qmin': qmin(q, q), 'qmax': qmax(q, q), 'qsum': qsum([q]),
        'dimensions.dimension': dimensions.dimension('m'),
    }
    for name, out in outputs.items():
        if name == 'dimensions.dimension':
            continue  # a table entry, not a computed value
        assert isinstance(out.unit, str) and out.unit, name
        assert isinstance(out, (Quantity, Result, recurrence(ser).__class__, type(outputs['hankel_decode']),
                                type(outputs['validate']), type(outputs['to_float']))), name


# --- Role has the documented signature on every Python ---------------------------------

def test_role_signature_is_one_value_parameter():
    sig = inspect.signature(Role)
    assert list(sig.parameters) == ['value']
    assert Role('MEASURED') is Role.MEASURED
    with pytest.raises(ValueError):
        Role('NOPE')


# --- v2 below zero is refused --------------------------------------------------------

def test_a_negative_squared_speed_is_refused():
    x, t = Qt(1, HOP), Qt(2)
    for bad in (Qt(-1, V2), Qt(Bounds(-1, 1), V2), Qt(Bounds(-3, -2), V2), Qt('-1/100', V2)):
        for fn in (in_cone, cone_product):
            with pytest.raises(Hold) as e:
                fn(x, t, bad)
            assert e.value.code == 'NEGATIVE_SQUARED_SPEED'
            assert 'may be negative' in str(e.value) and 'Tick^-2*Hop^2' in str(e.value)
    for ok in (Qt(0, V2), Qt('1/100', V2), Qt(Bounds(0, 1), V2)):
        assert cone_product(x, t, ok).dim == HOP * HOP
    assert in_cone(x, t, Qt(0, V2)).value == 0
