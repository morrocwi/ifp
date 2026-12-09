"""Exact refusals and messages of the Result, float, display, graph and cone code.

Each assertion pins one refusal (its type and its text) or one default, so a
silent change of a check shows up as a failing test.
"""
from fractions import Fraction

import pytest

from ifp import HOP, TICK, Bounds, DimensionMismatch, Hold, NativeDim, Quantity, ReaderMismatch
from ifp.cone import cone_product, in_cone
from ifp.display import display, round_outward
from ifp.floatio import FloatValue, from_float, to_float
from ifp.landscape import Graph, cubic, laplacian
from ifp.result import Result

V2 = HOP * HOP / (TICK * TICK)


def Q(value, dim=TICK, reader='r', role='PREDICTION'):
    return Quantity(value, dim, reader, role, 's')


# --- Result ---------------------------------------------------------------------

def _ok(**kw):
    args = dict(value=Fraction(1), unit='s', error=Fraction(0), status='OK', role='MEASURED', reader_id='r')
    args.update(kw)
    return Result(**args)


def test_result_refuses_each_bad_field_with_its_text():
    cases = (
        (dict(status='MAYBE'), ValueError, 'status must be OK or HOLD'),
        (dict(exactness='ROUGH'), ValueError, 'exactness must be EXACT or FLOAT_APPROX'),
        (dict(unit=''), ValueError, 'unit required'),
        (dict(unit=5), ValueError, 'unit required'),
        (dict(value=None), ValueError, 'OK needs a value; HOLD must have none'),
        (dict(status='HOLD'), ValueError, 'OK needs a value; HOLD must have none'),
        (dict(error=0.5), TypeError, 'error must be a Fraction or None'),
        (dict(reader_id=3), TypeError, 'reader_id must be a string'),
    )
    for kw, exc, text in cases:
        with pytest.raises(exc) as e:
            _ok(**kw)
        assert str(e.value) == text, kw
    with pytest.raises(Hold) as h:
        _ok(unit='parsec')
    assert h.value.code == 'UNIT_NOT_DECLARED' and 'parsec' in str(h.value)
    assert _ok(error=None).error is None
    assert _ok(unit='1').unit == '1'


def test_result_defaults_and_hold_builder():
    r = _ok(unit='1')
    assert (r.provenance, r.exactness, r.reason, r.reader_id) == ((), 'EXACT', '', 'r')
    h = Result.hold('NO_DATA', unit='m', role='MEASURED')
    assert (h.status, h.value, h.error, h.provenance, h.exactness, h.reason, h.reader_id) == (
        'HOLD', None, None, (), 'EXACT', 'NO_DATA', '')
    h2 = Result.hold('X', unit='s', role='COMPARATOR', provenance=('a', 'b'), reader_id='r')
    assert h2.provenance == ('a', 'b') and h2.role.value == 'COMPARATOR'
    assert Result.hold('X', unit='Tick', role='MEASURED', reader_id='q').reader_id == 'q'


def test_result_text():
    assert str(Result.hold('NO_DATA', unit='s', role='MEASURED', reader_id='r')) == 'HOLD NO_DATA [s]'
    assert str(_ok(role='PREDICTION')) == '1 s [PREDICTION, EXACT]'
    assert str(_ok(exactness='FLOAT_APPROX', error=None)) == '~1 s [MEASURED, FLOAT_APPROX]'
    assert str(_ok(value=Bounds(1, 2))) == '%s s [MEASURED, EXACT]' % Bounds(1, 2)


# --- float adapter -----------------------------------------------------------------

def test_float_adapter_refusals_and_labels():
    d = NativeDim((0, 1, 0))
    for bad in (1, '1', Fraction(1), None, True):
        with pytest.raises(TypeError) as e:
            from_float(bad, dim=d, reader_id='r', role='MEASURED', source='s')  # type: ignore[arg-type]
        assert str(e.value) == 'float required; exact values go through Quantity directly'
    for bad in (float('nan'), float('inf'), float('-inf')):
        with pytest.raises(Hold) as h:
            from_float(bad, dim=d, reader_id='r', role='MEASURED', source='s')
        assert h.value.code == 'NONFINITE_FLOAT'
        assert str(h.value) == 'HOLD NONFINITE_FLOAT: NaN and infinity are refused: %r' % (bad,)
    q = from_float(0.75, dim=d, reader_id='r', role='MEASURED', source='src')
    assert (q.value, q.dim, q.reader_id, q.role.value, q.exactness, q.provenance) == (
        Fraction(3, 4), d, 'r', 'MEASURED', 'FLOAT_APPROX', ('MEASURED:src',))


def test_to_float_refusals_and_text():
    with pytest.raises(TypeError) as e:
        to_float(1.5)  # type: ignore[arg-type]
    assert str(e.value) == 'Quantity required'
    with pytest.raises(Hold) as h:
        to_float(Q(10 ** 400))
    assert h.value.code == 'FLOAT_OVERFLOW'
    assert str(h.value) == 'HOLD FLOAT_OVERFLOW: value of Tick is outside the float range'
    fv = to_float(Q(Bounds(1, 2)))
    assert (fv.value, fv.unit, fv.reader_id, fv.exactness) == (1.5, 'Tick', 'r', 'FLOAT_APPROX')
    assert str(fv) == '~1.5 Tick [PREDICTION, FLOAT_APPROX]'
    assert FloatValue(1.0, 'Tick', Q(1).role, ()).exactness == 'FLOAT_APPROX'
    assert FloatValue(1.0, 'Tick', Q(1).role, ()).reader_id == ''


# --- display ------------------------------------------------------------------------

def test_display_refusals_and_text():
    for bad in (0, -1, 1.5, True, '3', None):
        with pytest.raises(ValueError) as e:
            round_outward(Q(1), denominator=bad)  # type: ignore[arg-type]
        assert str(e.value) == 'positive integer denominator budget required'
        with pytest.raises(ValueError):
            display(Fraction(1), denominator=bad)  # type: ignore[arg-type]
    with pytest.raises(TypeError) as e2:
        round_outward(Fraction(1, 3), denominator=3)  # type: ignore[arg-type]
    assert str(e2.value) == 'Quantity required: a bare number has no unit to keep'
    with pytest.raises(TypeError) as e3:
        display(Result((Fraction(1), Fraction(2)), '1', Fraction(0), 'OK', 'MEASURED'), denominator=2)
    assert str(e3.value) == 'a single value or interval is required'
    assert display(Fraction(1, 3), denominator=10) == '[3/10, 2/5] (outward, den<=10)'
    assert display(Q(Fraction(1, 3)), denominator=10) == '[3/10, 2/5] Tick (outward, den<=10)'
    assert display(Q(Bounds(Fraction(-1, 3), Fraction(1, 3))), denominator=3) == '[-1/3, 1/3] Tick (outward, den<=3)'
    assert display(Q(Fraction(7, 2)), denominator=1) == '[3, 4] Tick (outward, den<=1)'
    assert display(Result.hold('NO_DATA', unit='s', role='MEASURED', reader_id='r'), denominator=4) == 'HOLD NO_DATA'
    fl = from_float(0.5, dim=NativeDim((0, 1, 0)), reader_id='r', role='MEASURED', source='s')
    assert display(fl, denominator=4).startswith('~[1/2, 1/2] Tick')
    r = round_outward(fl, denominator=4)
    assert r.error is None and r.exactness == 'FLOAT_APPROX'
    r2 = round_outward(Q(Fraction(1, 3)), denominator=10)
    assert r2.error == Fraction(1, 10) and r2.value == Bounds(Fraction(3, 10), Fraction(2, 5))
    assert round_outward(Q(2), denominator=7).value == Bounds(2, 2)
    assert round_outward(Q(Fraction(-1, 3)), denominator=3).value == Bounds(Fraction(-1, 3), Fraction(-1, 3))


# --- graph ----------------------------------------------------------------------------

def test_graph_refusals_and_canonical_form():
    for bad in (0, -1, 1.0, True, '2', None):
        with pytest.raises(ValueError) as e:
            Graph(bad, ())  # type: ignore[arg-type]
        assert str(e.value) == 'positive finite node count required'
    for edge in ((1, 0, 1), (0, 0, 1), (0, 3, 1), (-1, 1, 1), (0, 1.0, 1), (0.0, 1, 1), (True, 2, 1)):
        with pytest.raises(ValueError) as e2:
            Graph(3, (edge,))
        assert str(e2.value) == 'distinct canonical edges required', edge
    with pytest.raises(ValueError) as e3:
        Graph(3, ((0, 1, 1), (0, 1, 2)))
    assert str(e3.value) == 'distinct canonical edges required'
    for w in (0, -1, '-1/2'):
        with pytest.raises(ValueError) as e4:
            Graph(3, ((0, 1, w),))
        assert str(e4.value) == 'positive weights required'
    g = Graph(3, ((1, 2, '1/2'), (0, 2, 3), (0, 1, Fraction(2))))
    assert g.edges == ((0, 1, Fraction(2)), (0, 2, Fraction(3)), (1, 2, Fraction(1, 2)))
    assert Graph(1, ()).edges == ()
    assert Graph(2, ((0, 1, 1),)).n == 2


def test_cubic_carrier():
    for shape in ((2, 2), (2, 2, 2, 2), (0, 1, 1), (1.0, 1, 1), (2, 2, 2)):
        if shape == (2, 2, 2):
            continue
        with pytest.raises(ValueError) as e:
            cubic(shape, periodic=False)
        assert str(e.value) == 'invalid three-axis shape'
    with pytest.raises(ValueError):
        cubic((2, 3, 3), periodic=True)
    with pytest.raises(TypeError) as e2:
        cubic((2, 1, 1), periodic=0)  # type: ignore[arg-type]
    assert str(e2.value) == 'periodic must be bool'
    assert cubic((1, 1, 1), periodic=False).edges == ()
    assert cubic((3, 1, 1), periodic=False).edges == ((0, 1, 1), (1, 2, 1))
    assert cubic((3, 3, 3), periodic=True).n == 27
    g = cubic((2, 2, 1), periodic=False)
    assert (g.n, len(g.edges)) == (4, 4)
    assert len(cubic((3, 3, 3), periodic=True).edges) == 81
    assert len(cubic((2, 2, 2), periodic=False).edges) == 12


def test_laplacian_text_and_values():
    g = Graph(3, ((0, 1, 1), (1, 2, 2)))
    with pytest.raises(ValueError) as e:
        laplacian(g, (1, 2))
    assert str(e.value) == 'node vector length mismatch'
    with pytest.raises(ValueError):
        laplacian(g, (1, 2, 3, 4))
    with pytest.raises(TypeError):
        laplacian(g, (1.0, 2, 3))  # type: ignore[arg-type]
    r = laplacian(g, ('1/2', 1, 3), role='PREDICTION')
    assert r.value == (Fraction(-1, 2), Fraction(1, 2) + -4, Fraction(4))
    assert (r.unit, r.error, r.status, r.exactness, r.role.value, r.provenance) == (
        '1', Fraction(0), 'OK', 'EXACT', 'PREDICTION', ('PREDICTION:laplacian',))
    assert laplacian(g, (1, 1, 1)).role.value == 'MEASURED'
    assert laplacian(g, (1, 1, 1), unit='s', reader_id='r').unit == 's'
    assert sum(laplacian(g, (5, -2, 7)).value) == 0


# --- cone -------------------------------------------------------------------------------

def test_cone_refusals_have_the_exact_text():
    x, t, v2 = Q(3, HOP), Q(2), Q(4, V2)
    for fn in (in_cone, cone_product):
        for name, unit, args in (('x', 'Hop', (3, t, v2)), ('t', 'Tick', (x, 2, v2)),
                                 ('v2', 'Tick^-2*Hop^2', (x, t, 4))):
            with pytest.raises(TypeError) as e:
                fn(*args)  # type: ignore[arg-type]
            assert str(e.value) == ('bare number refused for %s: expected a Quantity in %s, '
                                    'got a bare int (no unit)' % (name, unit))
        with pytest.raises(DimensionMismatch) as d:
            fn(Q(3, TICK), t, v2)
        assert d.value.code == 'DIMENSION_MISMATCH' and str(d.value).endswith('x must be in Hop, got Tick')
        with pytest.raises(DimensionMismatch) as d2:
            fn(x, Q(2, HOP), v2)
        assert str(d2.value).endswith('t must be in Tick, got Hop')
        with pytest.raises(DimensionMismatch) as d3:
            fn(x, t, Q(4, HOP))
        assert str(d3.value).endswith('v2 must be in Tick^-2*Hop^2, got Hop')
        with pytest.raises(ReaderMismatch) as r:
            fn(x, Q(2, TICK, 'q'), v2)
        assert r.value.code == 'READER_MISMATCH'
        assert str(r.value).endswith("x, t and v2 must share one reader, got 'r', 'q', 'r'")
        with pytest.raises(ReaderMismatch):
            fn(x, t, Q(4, V2, 'q'))
        with pytest.raises(ReaderMismatch):
            fn(Q(3, HOP, 'q'), t, v2)


def test_cone_results_carry_exactness_role_and_reader():
    x, t, v2 = Q(3, HOP), Q(2), Q(4, V2)
    r = in_cone(x, t, v2)
    assert (r.value, r.unit, r.error, r.reader_id, r.exactness) == (1, '1', 0, 'r', 'EXACT')
    assert in_cone(Q(5, HOP), t, v2).value == 0
    assert in_cone(Q(4, HOP), t, v2).value == 1
    cal = in_cone(Q(3, HOP, role='CAL'), t, v2)
    assert cal.role.value == 'CALIBRATION_INPUT'
    fl = from_float(3.0, dim=HOP, reader_id='r', role='PREDICTION', source='f')
    rf = in_cone(fl, t, v2)
    assert rf.exactness == 'FLOAT_APPROX' and rf.error is None
    assert cone_product(x, t, v2).value == 7
    assert cone_product(x, t, Q(Bounds(0, 4), V2)).value == Bounds(-9, 7)
    with pytest.raises(Hold) as h:
        in_cone(Q(Bounds(3, 5), HOP), t, v2)
    assert h.value.code == 'OVERLAPPING_BOUNDS'
