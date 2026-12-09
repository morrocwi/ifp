"""Exact refusal messages, boundary cases and reader selection of the unit core.

These tests pin the text and code of every refusal in ``quantity``, ``units``,
``si`` and ``dimensions``, and the operator and boundary choices that a
mutation run showed to be unguarded.
"""
from fractions import Fraction

import pytest

from ifp import dimensions, si, units
from ifp.idm_core import Bounds, Hold
from ifp.quantity import (
    HOP, ONE, RD, TICK, TICK_POINT, DimensionMismatch, NativeDim, Quantity, ReaderMismatch,
    Role, hull, qmax, qmin, qsum,
)


def text(info: pytest.ExceptionInfo[BaseException]) -> str:
    return str(info.value)


def Qt(value, dim=TICK, reader='r', role='MEASURED', source='s', **kw):
    return Quantity(value, dim, reader, role, source, **kw)


def _fit(rows, **kw):
    kw.setdefault('reader', 'r')
    return si.fit(rows, **kw)


def obs(event='e1', *, kind='MEASURED', role='CAL', native=Bounds(1, 1),
        observed=Bounds(2, 3), unit='s', context='ctx', native_dim=None):
    return si.Observation(event, 'src', context, unit, native, observed, kind, role, native_dim)


# --- Observation ---------------------------------------------------------

@pytest.mark.parametrize('field', ['event', 'source', 'context', 'unit'])
@pytest.mark.parametrize('bad', ['', '  ', 5])
def test_observation_label_refused(field, bad):
    args = dict(event='e', source='s', context='c', unit='u')
    args[field] = bad
    with pytest.raises(ValueError) as e:
        si.Observation(args['event'], args['source'], args['context'], args['unit'],
                       Bounds(1, 1), Bounds(1, 1), 'MEASURED', 'CAL')
    assert text(e) == 'provenance required'


def test_observation_kind_role_and_bounds_messages():
    with pytest.raises(ValueError) as e:
        obs(kind='GUESS')
    assert text(e) == 'kind'
    with pytest.raises(ValueError) as e:
        obs(role='OTHER')
    assert text(e) == 'role'
    for native, observed in ((1, Bounds(1, 1)), (Bounds(1, 1), 1), (1, 1)):
        with pytest.raises(TypeError) as e:
            obs(native=native, observed=observed)
        assert text(e) == 'Bounds required'


# --- Scale.convert -------------------------------------------------------

def test_scale_context_and_reader_messages():
    s = si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r', TICK)
    with pytest.raises(Hold) as e:
        s.convert(Qt(1), context='other')
    assert text(e) == "HOLD CONTEXT_MISMATCH: scale context 'ctx', got 'other'"
    assert e.value.code == 'CONTEXT_MISMATCH'
    with pytest.raises(ReaderMismatch) as e:
        s.convert(Qt(1, reader='q'), context='ctx')
    assert text(e) == "HOLD READER_MISMATCH: scale for reader 'r' applied to Tick of reader 'q'"
    assert e.value.code == 'READER_MISMATCH'
    with pytest.raises(TypeError) as e:
        s.convert(5, context='ctx')  # type: ignore[arg-type]
    assert text(e) == 'Quantity required: Scale.convert to s needs a Quantity in Tick, got a bare int (no unit)'
    with pytest.raises(TypeError) as e:
        s.convert(Bounds(1, 1), context='ctx')  # type: ignore[arg-type]
    assert text(e) == ('Quantity required: Scale.convert to s needs a Quantity in Tick, '
                       'got a bare Bounds (no unit)')
    undeclared = si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')
    with pytest.raises(TypeError) as e:
        undeclared.convert(1.5, context='ctx')  # type: ignore[arg-type]
    assert text(e) == ('Quantity required: Scale.convert to s needs a Quantity '
                       '(this scale declares no native unit), got a bare float (no unit)')


def test_scale_checks_native_dimension_and_names_both_units():
    s = si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r', native_dim=TICK)
    with pytest.raises(DimensionMismatch) as e:
        s.convert(Qt(1, dim=HOP), context='ctx')
    assert text(e) == 'HOLD DIMENSION_MISMATCH: the scale converts Tick to s, got a value in Hop'
    undeclared = si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')
    with pytest.raises(Hold) as e:
        undeclared.convert(Qt(1), context='ctx')
    assert e.value.code == 'NATIVE_DIM_NOT_DECLARED'
    assert text(e) == ('HOLD NATIVE_DIM_NOT_DECLARED: the scale to s declares no native unit, '
                       'so a value in Tick cannot be converted')


def test_scale_refuses_unknown_unit_and_point_dimension():
    for bad in ('furlong', 'parsec?', 'banana', 'cm', 'degC', '', 'S'):
        with pytest.raises(Hold) as e:
            si.Scale('ctx', bad, Bounds(1, 2), ('e1',), 'MEASURED', 'r', native_dim=TICK)
        assert e.value.code == 'UNIT_NOT_DECLARED'
        assert repr(bad) in text(e)
    with pytest.raises(Hold) as e:
        si.Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED', 'r', native_dim=TICK_POINT)
    assert text(e) == ('HOLD POINT_NOT_CONVERTIBLE: a scale is a pure product and cannot '
                       'convert a position (Tick[point]) to s')
    with pytest.raises(TypeError) as e:
        si.Scale('ctx', 's', Bounds(1, 2), ('e1',), 'MEASURED', 'r', native_dim='Tick')  # type: ignore[arg-type]
    assert text(e) == 'native_dim must be a NativeDim or None'


def test_observation_refuses_unknown_unit_and_bad_native_dim():
    for bad in ('furlong', 'parsec?', 'banana'):
        with pytest.raises(Hold) as e:
            obs(unit=bad)
        assert e.value.code == 'UNIT_NOT_DECLARED'
        assert repr(bad) in text(e)
    with pytest.raises(TypeError) as e:
        si.Observation('e', 'src', 'ctx', 's', Bounds(1, 1), Bounds(2, 3), 'MEASURED', 'CAL',
                       'Tick')  # type: ignore[arg-type]
    assert text(e) == 'native_dim must be a NativeDim or None'


def test_scale_convert_always_calibration_input_with_label():
    s = si.Scale('ctx', 's', Bounds(2, 3), ('a:b',), 'MEASURED', 'r', native_dim=TICK)
    for role in ('MEASURED', 'PREDICTION', 'COMPARATOR', 'CAL'):
        r = s.convert(Qt(1, role=role, source='other'), context='ctx')
        assert r.role is Role.CALIBRATION_INPUT
        assert 'CALIBRATION_INPUT:scale:s:a:b' in r.provenance
        assert 'SCALE:s:a:b' in r.provenance


def test_scale_provenance_label_joins_events_with_comma():
    s = si.Scale('ctx', 's', Bounds(2, 3), ('e1', 'e2'), 'MEASURED', 'r', native_dim=TICK)
    r = s.convert(Qt(1), context='ctx')
    assert 'SCALE:s:e1,e2' in r.provenance
    assert 'CALIBRATION_INPUT:scale:s:e1,e2' in r.provenance
    assert r.provenance == tuple(sorted(r.provenance))


# --- fit -----------------------------------------------------------------

def test_fit_defaults_and_measured_kind():
    sc = _fit([obs()], kind='MEASURED', max_width=2)
    assert sc.reader == 'r'
    assert sc.kind == 'MEASURED'
    assert sc.bounds == Bounds(2, 3)
    sim = _fit([obs(kind='SIMULATED')], kind='SIMULATED', max_width=2)
    assert sim.kind == 'SIMULATED'


def test_fit_refusal_messages():
    with pytest.raises(ValueError) as e:
        _fit([obs()], kind='MEASURED', max_width=-1)
    assert text(e) == 'width'
    cases = [
        ([obs(kind='COMPARATOR')], 'COMPARATOR', 'COMPARATOR_NOT_REFERENCE'),
        ([], 'MEASURED', 'NO_CALIBRATION'),
        ([obs(role='VALIDATE')], 'MEASURED', 'INVALID_CALIBRATION_KIND_OR_ROLE'),
        ([obs(kind='SIMULATED')], 'MEASURED', 'INVALID_CALIBRATION_KIND_OR_ROLE'),
        ([obs('a'), obs('b', context='other')], 'MEASURED', 'CONTEXT_OR_UNIT_MISMATCH'),
        ([obs('a'), obs('b', unit='m')], 'MEASURED', 'CONTEXT_OR_UNIT_MISMATCH'),
        ([obs('a'), obs('a')], 'MEASURED', 'DUPLICATE_EVENT'),
    ]
    for rows, kind, code in cases:
        with pytest.raises(Hold) as e:
            _fit(rows, kind=kind, max_width=5)
        if code == 'CONTEXT_OR_UNIT_MISMATCH':
            assert text(e).startswith('HOLD ' + code + ': row ')
        else:
            assert text(e) == 'HOLD ' + code
        assert e.value.code == code
    with pytest.raises(Hold) as e:
        _fit([obs()], kind='MEASURED', max_width=0)
    assert text(e) == 'HOLD SCALE_NOT_RESOLVED'


def test_fit_unit_mismatch_names_both_units_and_native_dim_is_carried():
    with pytest.raises(Hold) as e:
        _fit([obs('a'), obs('b', unit='m')], kind='MEASURED', max_width=5)
    assert text(e) == ("HOLD CONTEXT_OR_UNIT_MISMATCH: row 'b' is in unit 'm' of context 'ctx', "
                       "the first row is in unit 's' of context 'ctx'")
    with pytest.raises(Hold) as e:
        _fit([obs('a', native_dim=TICK), obs('b', native_dim=HOP)], kind='MEASURED', max_width=5)
    assert text(e) == ("HOLD NATIVE_DIM_MISMATCH: row 'b' has native unit Hop, "
                       "the first row has Tick (target unit s)")
    with pytest.raises(Hold) as e:
        _fit([obs('a', native_dim=TICK), obs('b')], kind='MEASURED', max_width=5)
    assert 'has native unit undeclared, the first row has Tick' in text(e)
    sc = _fit([obs('a', native_dim=TICK), obs('b', native_dim=TICK)], kind='MEASURED', max_width=5)
    assert sc.native_dim == TICK
    assert _fit([obs()], kind='MEASURED', max_width=5).native_dim is None


@pytest.mark.parametrize('native,observed', [
    (Bounds(0, 1), Bounds(2, 3)),
    (Bounds(1, 1), Bounds(0, 3)),
    (Bounds(0, 1), Bounds(0, 3)),
    (Bounds(-1, 1), Bounds(2, 3)),
    (Bounds(1, 1), Bounds(-1, 3)),
])
def test_fit_nonpositive_anchor(native, observed):
    with pytest.raises(Hold) as e:
        _fit([obs(native=native, observed=observed)], kind='MEASURED', max_width=100)
    assert text(e) == 'HOLD NONPOSITIVE_ANCHOR'


# --- validate ------------------------------------------------------------

def _scale():
    return si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r')


def _val(observed, **kw):
    return obs('e2', role='VALIDATE', observed=observed, **kw)


def test_validate_refusal_messages():
    with pytest.raises(ValueError) as e:
        si.validate(_scale(), _val(Bounds(2, 3)), tolerance=-1)
    assert text(e) == 'tolerance'
    bad = [
        (obs('e2', role='CAL'), 'INVALID_VALIDATION_KIND_OR_ROLE'),
        (_val(Bounds(2, 3), kind='SIMULATED'), 'INVALID_VALIDATION_KIND_OR_ROLE'),
        (obs('e2', role='CAL', kind='SIMULATED'), 'INVALID_VALIDATION_KIND_OR_ROLE'),
        (obs('e1', role='VALIDATE'), 'CAL_VALIDATION_REUSE'),
    ]
    for row, code in bad:
        with pytest.raises(Hold) as e:
            si.validate(_scale(), row, tolerance=1)
        assert text(e) == 'HOLD ' + code
    with pytest.raises(Hold) as e:
        si.validate(_scale(), _val(Bounds(2, 3), unit='m'), tolerance=1)
    assert text(e) == "HOLD UNIT_MISMATCH: validation row is in 'm' but the scale is to 's'"
    with pytest.raises(Hold) as e:
        si.validate(_scale(), _val(Bounds(2, 3), context='other'), tolerance=1)
    assert text(e) == "HOLD CONTEXT_MISMATCH: scale context 'ctx', got 'other'"
    with pytest.raises(Hold) as e:
        si.validate(_scale(), _val(Bounds(2, 3), native_dim=TICK), tolerance=1)
    assert text(e) == ('HOLD NATIVE_DIM_MISMATCH: validation row has native unit Tick, '
                       'the scale converts undeclared (to s)')


def _check(observed, tol):
    v = si.validate(_scale(), _val(observed), tolerance=tol)
    assert v.error.status == 'OK' and v.error.unit == 's' and v.unit == 's'
    return v.verdict, v.error.value


def test_validate_bounds_and_verdicts():
    # overlapping: the lower bound of the error is 0, never negative
    assert _check(Bounds(2, 3), 1) == ('PASS', Bounds(0, 1))
    # prediction above the measurement: the lower bound comes from p.lo - m.hi
    assert _check(Bounds(Fraction(1, 2), 1), Fraction(1, 2)) == ('FAIL', Bounds(1, Fraction(5, 2)))
    # lower bound equal to the tolerance is HOLD, not FAIL
    assert _check(Bounds(Fraction(1, 2), 1), 1) == ('HOLD', Bounds(1, Fraction(5, 2)))
    # measurement above the prediction: the lower bound comes from m.lo - p.hi
    assert _check(Bounds(5, 6), 1) == ('FAIL', Bounds(2, 4))


def test_validate_error_is_a_typed_comparator_result():
    v = si.validate(_scale(), _val(Bounds(5, 6)), tolerance=1)
    assert (v.error.role, v.error.error, v.error.exactness) == (Role.COMPARATOR, 2, 'EXACT')
    assert v.error.provenance == ('COMPARATOR:validate:e2', 'SCALE:s:e1')


# --- dimensions ----------------------------------------------------------

def test_dimension_messages_and_normalisation():
    with pytest.raises(ValueError) as e:
        dimensions.Dimension((1, 2))
    assert text(e) == 'seven integer exponents required'
    d = dimensions.Dimension([0] * 7)  # type: ignore[arg-type]
    assert type(d.powers) is tuple
    assert d == dimensions.ONE
    with pytest.raises(TypeError) as e:
        dimensions.ONE ** 1.5  # type: ignore[operator]
    assert text(e) == 'integer exponent required'
    with pytest.raises(Hold) as e:
        dimensions.dimension('furlong')
    assert text(e).startswith("HOLD UNIT_NOT_DECLARED: unit 'furlong' is not declared; declared units: 1, rad, sr, kg, m, s")
    for bad in (None, 5, ['m']):
        with pytest.raises(Hold) as e:
            dimensions.dimension(bad)  # type: ignore[arg-type]
        assert e.value.code == 'UNIT_NOT_DECLARED'
    with pytest.raises(Hold) as e:
        dimensions.require_product('N', [('kg', 1), ('m', 1)])
    assert text(e) == 'HOLD DIMENSION_MISMATCH: the product kg^1 * m^1 does not have the dimension of N'
    with pytest.raises(Hold) as e:
        dimensions.require_product('1', [])
        dimensions.require_product('kg', [])
    assert text(e) == 'HOLD DIMENSION_MISMATCH: the product 1 does not have the dimension of kg'


def test_dimension_signatures_keep_rad_sr_hz_bq_apart():
    d = dimensions
    assert d.dimension('rad') != d.dimension('sr') != d.dimension('1')
    assert d.dimension('rad') != d.dimension('1')
    assert d.dimension('Hz') != d.dimension('Bq')
    for a, b in (('rad', 'sr'), ('rad', '1'), ('sr', '1'), ('Hz', 'Bq')):
        assert d.dimension(a).powers == d.dimension(b).powers
        with pytest.raises(Hold) as e:
            d.require_product(a, [(b, 1)])
        assert e.value.code == 'DIMENSION_MISMATCH'
        assert b in text(e) and a in text(e)
    # the signature multiplies and cancels like an exponent
    assert d.require_product('rad', [('rad', 2), ('rad', -1)]) == d.dimension('rad')
    assert d.require_product('1', [('rad', 1), ('rad', -1)]) == d.ONE
    assert d.require_product('Hz', [('1', 1), ('Hz', 1)]) == d.dimension('Hz')
    with pytest.raises(Hold):
        d.require_product('Bq', [('Hz', 1), ('s', 1), ('Bq', 1)])
    assert (d.dimension('rad') ** 2).tags == (('angle', 2),)
    assert (d.dimension('rad') / d.dimension('sr')).tags == (('angle', 1), ('solid_angle', -1))
    assert d.Dimension((0,) * 7, (('b', 1), ('a', 2), ('b', -1))).tags == (('a', 2),)
    # unit table is plain: no prefixed or offset units
    for bad in ('cm', 'km', 'degC', 'count', 'cycle'):
        with pytest.raises(Hold):
            d.dimension(bad)


@pytest.mark.parametrize('args', [
    ('', 'scope', 's', 'p'), ('r', ' ', 's', 'p'), ('r', 'scope', '', 'p'),
    ('r', 'scope', 's', ''), (5, 'scope', 's', 'p'), ('r', 'scope', 's', None),
])
def test_mapping_refuses_blank_or_non_string(args):
    with pytest.raises(ValueError) as e:
        dimensions.Mapping(*args)
    assert text(e) == 'explicit mapping required'


def _mapping():
    return dimensions.Mapping('r', 'scope', 's', 'p', native_dim=ONE)


def _scale_for(m, bounds=Bounds(1, 2), kind='MEASURED', context=None, unit='s', native_dim=ONE):
    return si.Scale(m.context if context is None else context, unit, bounds, ('e1',), kind, 'clk',
                    native_dim)


def _force(scale, **fields):
    """Build a scale that bypasses Scale's own validation, to reach Mapping's second check."""
    for k, v in fields.items():
        object.__setattr__(scale, k, v)
    return scale


def test_mapping_fit_mismatch_and_reader_is_required():
    m = _mapping()
    row = obs(context=m.context, native_dim=ONE)
    assert m.fit([row], kind='MEASURED', max_width=2, reader='clk').reader == 'clk'
    with pytest.raises(TypeError):
        m.fit([row], kind='MEASURED', max_width=2)  # type: ignore[call-arg]
    with pytest.raises(Hold) as e:
        m.fit([obs(context='other', native_dim=ONE)], kind='MEASURED', max_width=2, reader='clk')
    assert text(e) == ("HOLD MAPPING_MISMATCH: mapping r is in unit 's', "
                       "but row 'e1' is in unit 's' or another context")
    with pytest.raises(Hold) as e:
        m.fit([obs(context=m.context, unit='m', native_dim=ONE)], kind='MEASURED', max_width=2,
              reader='clk')
    assert text(e) == ("HOLD MAPPING_MISMATCH: mapping r is in unit 's', "
                       "but row 'e1' is in unit 'm' or another context")
    with pytest.raises(Hold) as e:
        m.fit([obs(context=m.context, native_dim=TICK)], kind='MEASURED', max_width=2, reader='clk')
    assert e.value.code == 'NATIVE_DIM_MISMATCH'
    assert text(e) == ("HOLD NATIVE_DIM_MISMATCH: mapping r converts 1 to s, "
                       "but row 'e1' has native unit Tick")
    with pytest.raises(Hold) as e:
        m.fit([obs(context=m.context)], kind='MEASURED', max_width=2, reader='clk')
    assert 'has native unit undeclared' in text(e)


def test_mapping_convert_messages_and_boundaries():
    m = _mapping()
    good = _scale_for(m)
    r = m.convert(good, Bounds(2, 2), kind='MEASURED', reader_id='clk')
    assert (r.value, r.unit, r.status, r.error, r.exactness) == (Bounds(2, 4), 's', 'OK', 2, 'EXACT')
    assert r.role is Role.CALIBRATION_INPUT
    assert r.reader_id == 'clk'
    assert r.provenance == ('CALIBRATION_INPUT:r', 'READER:clk', 'SCALE:s:e1')
    half = _scale_for(m, Bounds(Fraction(1, 2), 2))
    assert m.convert(half, Bounds(2, 2), kind='MEASURED', reader_id='clk').value == Bounds(1, 4)
    sim = _scale_for(m, kind='SIMULATED')
    assert m.convert(sim, Bounds(1, 1), kind='SIMULATED', reader_id='clk').value == Bounds(1, 2)
    with pytest.raises(TypeError) as e:
        m.convert('x', Bounds(1, 1), kind='MEASURED', reader_id='clk')  # type: ignore[arg-type]
    assert text(e) == 'Scale required'
    for bad in (1, '1', Fraction(1), None):
        with pytest.raises(TypeError) as e:
            m.convert(good, bad, kind='MEASURED', reader_id='clk')  # type: ignore[arg-type]
        assert text(e) == 'Bounds required'
    for scale in (_scale_for(m, context='other'), _scale_for(m, unit='m')):
        with pytest.raises(Hold) as e:
            m.convert(scale, Bounds(1, 1), kind='MEASURED', reader_id='clk')
        assert text(e) == ("HOLD MAPPING_MISMATCH: mapping is r in unit 's', "
                           "scale is for another context or unit '%s'" % scale.unit)
    with pytest.raises(Hold) as e:
        m.convert(good, Bounds(1, 1), kind='SIMULATED', reader_id='clk')
    assert text(e) == ("HOLD CALIBRATION_KIND_MISMATCH: conversion to s asked for kind "
                       "'SIMULATED', scale kind is 'MEASURED'")
    odd = _force(_scale_for(m), kind='COMPARATOR')
    with pytest.raises(Hold) as e:
        m.convert(odd, Bounds(1, 1), kind='COMPARATOR', reader_id='clk')
    assert e.value.code == 'CALIBRATION_KIND_MISMATCH'
    for scale in (_force(_scale_for(m), bounds=Bounds(0, 2)),
                  _force(_scale_for(m), bounds=Bounds(-1, 2)),
                  _force(_scale_for(m), calibration=()),
                  _force(_scale_for(m), bounds=Bounds(0, 2), calibration=())):
        with pytest.raises(Hold) as e:
            m.convert(scale, Bounds(1, 1), kind='MEASURED', reader_id='clk')
        assert text(e) == 'HOLD INVALID_SCALE: scale to s needs positive bounds and a calibration anchor'


def test_mapping_convert_checks_the_native_dimension_and_the_reader():
    """The second SI door must refuse what Scale.convert refuses."""
    m = _mapping()
    for wrong in (HOP, TICK):
        with pytest.raises(DimensionMismatch) as e:
            m.convert(_scale_for(m, native_dim=wrong), Bounds(1, 1), kind='MEASURED', reader_id='clk')
        assert text(e) == ('HOLD DIMENSION_MISMATCH: mapping r converts 1 to s, the scale converts %s'
                           % wrong.label)
    undeclared = _scale_for(m, native_dim=None)
    with pytest.raises(Hold) as e:
        m.convert(undeclared, Bounds(1, 1), kind='MEASURED', reader_id='clk')
    assert e.value.code == 'NATIVE_DIM_NOT_DECLARED'
    assert text(e) == ('HOLD NATIVE_DIM_NOT_DECLARED: mapping r (native unit 1) and its scale '
                       '(native unit undeclared) must both declare the native unit before a value '
                       'can be converted to s')
    bare = dimensions.Mapping('r', 'scope', 's', 'p')
    with pytest.raises(Hold) as e:
        bare.convert(_scale_for(bare), Bounds(1, 1), kind='MEASURED', reader_id='clk')
    assert e.value.code == 'NATIVE_DIM_NOT_DECLARED'
    assert 'mapping r (native unit undeclared)' in text(e)
    with pytest.raises(ReaderMismatch) as e:
        m.convert(_scale_for(m), Bounds(1, 1), kind='MEASURED', reader_id='other')
    assert text(e) == "HOLD READER_MISMATCH: scale for reader 'clk' applied to a value of reader 'other'"
    with pytest.raises(TypeError):
        dimensions.Mapping('r', 'scope', 's', 'p', native_dim='Tick')  # type: ignore[arg-type]


# --- units ---------------------------------------------------------------

def test_units_messages():
    with pytest.raises(ValueError) as e:
        units.rd_count(['a', 'a'], reader_id='r', source='s')
    assert text(e) == 'record identities must be distinct'
    ab = ('a', 'b')
    bad_interval = [
        dict(interval=('a', 'b'), reader=''),
        dict(interval=('a', 'b', 'c'), reader='r'),
        dict(interval=('a', 'a'), reader='r'),
        dict(interval=['a', 'b'], reader='r'),
        dict(interval=('a',), reader='r'),
    ]
    for kw in bad_interval:
        with pytest.raises(ValueError) as e:
            units.ClockWindow(kw['interval'], kw['reader'], 1, 1, True)  # type: ignore[arg-type]
        assert text(e) == 'declare interval and reader'
    bad_counts = [(-1, 1, True), (1, -1, True), ('3', 1, True), (1, '3', True),
                  (1, 1, 1), (1, 1, None)]
    for ticks, blinks, complete in bad_counts:
        with pytest.raises(ValueError) as e:
            units.ClockWindow(ab, 'r', ticks, blinks, complete)  # type: ignore[arg-type]
        assert text(e) == 'invalid counts'
    for kw in ((6, 2, False), (6, 0, True), (0, 2, True)):
        with pytest.raises(Hold) as e:
            units.ClockWindow(ab, 'r', *kw).ticks_per_blink()
        assert text(e) == 'HOLD INCOMPLETE_OR_ZERO_CLOCK_WINDOW'
    with pytest.raises(ValueError) as e:
        units.blink_ratio(units.ClockWindow(ab, 'r', 6, 3, True),
                          units.ClockWindow(('a', 'c'), 'r', 4, 2, True))
    assert text(e) == 'HOLD unmatched intervals'


# --- NativeDim and Role --------------------------------------------------

def test_nativedim_messages_and_normalisation():
    with pytest.raises(ValueError) as e:
        NativeDim((1, 2))
    assert text(e) == 'three integer exponents required'
    d = NativeDim([1, 0, 0])  # type: ignore[arg-type]
    assert d.powers == (1, 0, 0)
    assert d == RD
    for op in ('mul', 'div'):
        with pytest.raises(TypeError) as e:
            (TICK * 2) if op == 'mul' else (TICK / 2)  # type: ignore[operator]
        assert text(e) == 'cannot apply %s to Tick and 2: a NativeDim is required' % ('*' if op == 'mul' else '/')
    with pytest.raises(TypeError) as e:
        TICK ** 1.5  # type: ignore[operator]
    assert text(e) == 'cannot apply ** to Tick: an integer exponent is required, got 1.5'


def test_nativedim_parse_messages_and_repeated_axis():
    cases = [
        (5, "unit string required, got 5"),
        ('', "unit string required, got ''"),
        ('Foo', "unknown unit 'Foo'"),
        ('Tick*Foo', "unknown unit 'Tick*Foo'"),
        ('Tick^x', "bad exponent in 'Tick^x'"),
        ('Tick^01', "bad exponent in 'Tick^01'"),
        ('Tick^+1', "bad exponent in 'Tick^+1'"),
    ]
    for arg, detail in cases:
        with pytest.raises(Hold) as e:
            NativeDim.parse(arg)  # type: ignore[arg-type]
        assert text(e) == 'HOLD UNIT_NOT_DECLARED: ' + detail
    assert NativeDim.parse('Tick*Tick') == TICK * TICK
    assert NativeDim.parse('Tick^2*Tick^-1') == TICK
    assert NativeDim.parse('1') == ONE


def test_role_parse_message():
    with pytest.raises(Hold) as e:
        Role.parse('bogus')
    assert text(e) == "HOLD UNKNOWN_ROLE: unknown role 'bogus'"
    with pytest.raises(Hold) as e:
        Role.parse(5)
    assert text(e) == 'HOLD UNKNOWN_ROLE: unknown role 5'


# --- Quantity ------------------------------------------------------------

def test_quantity_init_messages_and_str():
    with pytest.raises(TypeError) as e:
        Quantity(1, 'Tick', 'r', 'MEASURED', 's')  # type: ignore[arg-type]
    assert text(e) == ("NativeDim required: pass a NativeDim such as ifp.TICK or "
                       "NativeDim.parse('Tick'), got str")
    with pytest.raises(TypeError) as e:
        Quantity(1, None, 'r', 'MEASURED', 's')  # type: ignore[arg-type]
    assert text(e) == ("NativeDim required: pass a NativeDim such as ifp.TICK or "
                       "NativeDim.parse('Tick'), got NoneType")
    with pytest.raises(ValueError) as e:
        Qt(1, reader='')
    assert text(e) == 'reader_id required'
    with pytest.raises(ValueError) as e:
        Qt(1, source=' ')
    assert text(e) == 'source required'
    with pytest.raises(ValueError) as e:
        Qt(1, exactness='MAYBE')
    assert text(e) == 'exactness must be EXACT or FLOAT_APPROX'
    assert str(Qt(1)) == '1 Tick [MEASURED, r]'
    assert str(Qt(1, exactness='FLOAT_APPROX')) == '~1 Tick [MEASURED, r]'


def test_as_prediction_messages():
    cal = Qt(1, role='CAL')
    with pytest.raises(Hold) as e:
        cal.as_prediction()
    assert text(e) == ('HOLD CALIBRATION_INPUT_NOT_PREDICTION: value %s carries CALIBRATION_INPUT '
                       'in provenance %s; it cannot be scored as a prediction' % (cal, cal.provenance))
    with pytest.raises(Hold) as e:
        Qt(1).as_prediction()
    assert text(e) == 'HOLD ROLE_NOT_PREDICTION: value of Tick has role MEASURED, a PREDICTION is required'


@pytest.mark.parametrize('op,fn', [
    ('+', lambda a, b: a + b), ('-', lambda a, b: a - b),
    ('<', lambda a, b: a < b), ('<=', lambda a, b: a <= b),
    ('>', lambda a, b: a > b), ('>=', lambda a, b: a >= b),
    ('hull', lambda a, b: hull(a, b)),
])
def test_peer_guard_messages(op, fn):
    a = Qt(1)
    with pytest.raises(TypeError) as e:
        fn(a, 1)
    assert text(e) == ('bare number refused for %s: cannot apply %s to Tick and a bare int (no unit); '
                       'a Quantity with a unit is required' % (op, op))
    with pytest.raises(DimensionMismatch) as e:
        fn(a, Qt(1, dim=HOP))
    assert text(e) == 'HOLD DIMENSION_MISMATCH: cannot apply %s to Tick and Hop' % op
    with pytest.raises(ReaderMismatch) as e:
        fn(a, Qt(1, reader='q'))
    assert text(e) == ("HOLD READER_MISMATCH: cannot apply %s to Tick of reader 'r' "
                       "and Tick of reader 'q'" % op)


def test_scalar_and_bare_number_refusals():
    a = Qt(1)
    with pytest.raises(TypeError) as e:
        a * 1.5  # type: ignore[operator]
    assert text(e) == ('bare number refused for *: cannot apply * to Tick and a bare float (no unit); '
                       'use a Quantity or an exact int/Fraction scalar')
    with pytest.raises(TypeError) as e:
        a / 1.5  # type: ignore[operator]
    assert text(e) == ('bare number refused for /: cannot apply / to Tick and a bare float (no unit); '
                       'use a Quantity or an exact int/Fraction scalar')
    with pytest.raises(TypeError) as e:
        a ** 1.5  # type: ignore[operator]
    assert text(e) == 'cannot apply ** to Tick: an integer exponent is required, got 1.5'
    with pytest.raises(Hold) as e:
        a / 0
    assert text(e) == 'HOLD ZERO_DENOMINATOR: division of %s by zero' % a


def test_scalar_multiplication_of_bounds():
    b = Qt(Bounds(1, 2))
    assert (b * 2).value == Bounds(2, 4)
    assert (2 * b).value == Bounds(2, 4)
    assert (b / 2).value == Bounds(Fraction(1, 2), 1)
    assert (b ** 2).value == Bounds(1, 4)
    assert (b ** -1).value == Bounds(Fraction(1, 2), 1)


def test_negation_keeps_role_reader_and_provenance():
    q = Qt(Bounds(1, 2), role='PREDICTION')
    n = -q
    assert n.value == Bounds(-2, -1)
    assert (n.role, n.reader_id, n.provenance) == (q.role, q.reader_id, q.provenance)


def test_mixed_exact_and_interval_quotient():
    iv, pt = Qt(Bounds(1, 2)), Qt(2)
    assert (iv / pt).value == Bounds(Fraction(1, 2), 1)
    assert (pt / iv).value == Bounds(1, 2)
    assert (iv * pt).value == Bounds(2, 4)
    assert (pt * iv).value == Bounds(2, 4)


def test_product_reader_must_match_even_for_dimensionless_values():
    """A dimensionless value of another reader must not launder a cross-clock product."""
    a_one = Qt(2, dim=ONE, reader='a')
    b_tick = Qt(3, reader='b')
    for x, y, ux, uy, rx, ry in ((a_one, b_tick, '1', 'Tick', 'a', 'b'),
                                 (b_tick, a_one, 'Tick', '1', 'b', 'a'),
                                 (Qt(2, dim=RD, reader='a'), b_tick, 'RD', 'Tick', 'a', 'b'),
                                 (a_one, Qt(3, dim=ONE, reader='b'), '1', '1', 'a', 'b')):
        for op, fn in (('*', lambda x, y: x * y), ('/', lambda x, y: x / y)):
            with pytest.raises(ReaderMismatch) as e:
                fn(x, y)
            assert text(e) == ("HOLD READER_MISMATCH: cannot apply %s to %s of reader %r "
                               "and %s of reader %r" % (op, ux, rx, uy, ry))
    assert (b_tick * Qt(3, reader='b')).reader_id == 'b'
    assert (a_one * Qt(3, dim=ONE, reader='a')).reader_id == 'a'


def test_cross_clock_value_cannot_be_built_by_a_dimensionless_product():
    """The chain Tick_B(7)/Tick_B(1) * Tick_A(1) + Tick_A(3) is refused at the first step."""
    b7, b1 = Qt(7, reader='B'), Qt(1, reader='B')
    a1, a3 = Qt(1, reader='A'), Qt(3, reader='A')
    ratio = b7 / b1
    assert (ratio.dim, ratio.reader_id) == (ONE, 'B')
    with pytest.raises(ReaderMismatch):
        ratio * a1
    with pytest.raises(ReaderMismatch):
        a1 * ratio
    assert (a1 + a3).reader_id == 'A'


def test_equality_is_value_equality_that_raises_on_any_mismatch():
    a, b = Qt(1), Qt(1, source='other-label')
    assert a == b and not (a != b)
    assert a != Qt(2)
    assert Qt(1) == Qt(Bounds(1, 1))
    assert Qt(Bounds(1, 2)) != Qt(3)
    assert Qt(3) != Qt(Bounds(1, 2))
    assert Qt(1, exactness='FLOAT_APPROX') == a
    with pytest.raises(DimensionMismatch) as e:
        a == Qt(1, dim=HOP)
    assert text(e) == 'HOLD DIMENSION_MISMATCH: cannot apply == to Tick and Hop'
    with pytest.raises(DimensionMismatch):
        a != Qt(1, dim=HOP)
    with pytest.raises(ReaderMismatch) as e:
        a == Qt(1, reader='q')
    assert text(e) == "HOLD READER_MISMATCH: cannot apply == to Tick of reader 'r' and Tick of reader 'q'"
    with pytest.raises(Hold) as e:
        a == Qt(1, role='PREDICTION')
    assert e.value.code == 'ROLE_MISMATCH'
    assert text(e) == ('HOLD ROLE_MISMATCH: cannot apply == to Tick of role MEASURED '
                       'and Tick of role PREDICTION')
    for bare in (1, 1.0, '1', None, True, Fraction(1)):
        with pytest.raises(TypeError) as e:
            a == bare  # noqa: B015
        assert text(e) == ('bare number refused for ==: cannot apply == to Tick and a bare %s (no unit); '
                           'a Quantity with a unit is required' % type(bare).__name__)


def test_hash_agrees_with_equality_and_a_cross_unit_lookup_raises():
    a = Qt(1)
    assert hash(a) == hash(Qt(1, source='x', exactness='FLOAT_APPROX'))
    assert hash(a) == hash(Qt(Bounds(1, 1)))
    assert len({a, Qt(1, source='x')}) == 1
    assert len({a, Qt(2)}) == 2
    # equal values have equal hashes, whatever else differs (the hash axiom)
    assert hash(a) == hash(Qt(1, dim=HOP)) == hash(Qt(1, reader='q')) == hash(Qt(1, role='PREDICTION'))
    # every probe reaches ==, so a lookup across dimension, reader or role raises, whatever the values
    for other, exc in ((Qt(1, dim=HOP), DimensionMismatch), (Qt(2, dim=HOP), DimensionMismatch),
                       (Qt(1, reader='q'), ReaderMismatch), (Qt(2, reader='q'), ReaderMismatch),
                       (Qt(2, role='PREDICTION'), Hold)):
        with pytest.raises(exc):
            a in {other}
        with pytest.raises(exc):
            {a: 1}.get(other)
        with pytest.raises(exc):
            {a, other}
    with pytest.raises(Hold) as e:
        {Qt(Bounds(1, 2)), Qt(Bounds(2, 3))}
    assert e.value.code == 'OVERLAPPING_BOUNDS'
    assert Qt(Bounds(1, 2)) not in {Qt(Bounds(5, 6))}


def test_order_messages_and_boundaries():
    lo, hi = Qt(Bounds(1, 3)), Qt(Bounds(3, 5))
    for op, fn in (('<',lambda a, b: a < b), ('<=', lambda a, b: a <= b)):
        with pytest.raises(Hold) as e:
            fn(Qt(Bounds(1, 4)), hi)
        assert text(e) == ('HOLD OVERLAPPING_BOUNDS: cannot decide %s %s %s: the enclosures overlap'
                           % (Qt(Bounds(1, 4)), op, hi))
    for op, fn in (('>', lambda a, b: a > b), ('>=', lambda a, b: a >= b)):
        with pytest.raises(Hold) as e:
            fn(hi, Qt(Bounds(1, 4)))
        # the operands are printed in the order the caller wrote them
        assert text(e) == ('HOLD OVERLAPPING_BOUNDS: cannot decide %s %s %s: the enclosures overlap'
                           % (hi, op, Qt(Bounds(1, 4))))
    x, y = Qt(Bounds(2, 4)), Qt(Bounds(1, 3))
    with pytest.raises(Hold) as e:
        x > y
    assert text(e) == ('HOLD OVERLAPPING_BOUNDS: cannot decide %s > %s: the enclosures overlap' % (x, y))
    assert str(x) in text(e) and text(e).index(str(x)) < text(e).index(str(y))
    # touching intervals: <= is undecided on the boundary except at a point
    with pytest.raises(Hold):
        Qt(Bounds(3, 5)) <= lo
    assert (lo <= hi) is True
    assert (Qt(1) <= Qt(1)) is True
    assert (Qt(1) < Qt(2)) is True
    assert (Qt(2) > Qt(1)) is True
    assert (Qt(2) >= Qt(2)) is True


def test_min_max_sum_boundaries_and_messages():
    lo, hi = Qt(Bounds(1, 3)), Qt(Bounds(3, 5))
    with pytest.raises(Hold) as e:
        qmin(lo, hi)
    assert e.value.code == 'OVERLAPPING_BOUNDS'
    with pytest.raises(Hold) as e:
        qmax(lo, hi)
    assert e.value.code == 'OVERLAPPING_BOUNDS'
    assert qmin(Qt(1), Qt(2)).value == 1
    assert qmax(Qt(1), Qt(2)).value == 2
    with pytest.raises(ValueError) as e:
        qsum([])
    assert text(e) == 'at least one Quantity required (the unit of an empty sum is unknown)'
