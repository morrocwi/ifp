"""G2.1 and G2.11: every public callable is classed, and each unit-bearing one is asserted.

The sweep enumerates the public API by introspection (the same rule as
``scripts/check_numpydoc.py``). Every callable is either in ``UNIT_OF``, where the
test asserts the exact unit of what it returns, or in ``NO_UNIT`` with the reason
it has no unit to assert (a class that only builds data, a bool, a string, a
hash, a table of units). A new public callable fails the test until it is
classed. ``make coverage-map`` then lists, from pytest dynamic contexts, the
tests that execute each one.
"""
import importlib
import inspect
import pkgutil
from fractions import Fraction
from pathlib import Path

import pytest

import ifp
from ifp import (HOP, RD, TICK, Bounds, Quantity, Role, Series, display, from_float, hull, qmax,
                 qmin, qsum, round_outward, sqrt_bounds, to_float)
from ifp import landscape, si, units
from ifp.cone import cone_product, in_cone
from ifp.io import parse_lexeme, read_csv
from ifp.physical_readouts import ClockProtocol
from ifp.signal import analyze, hankel_decode, recurrence
from ifp.verify import series_hash, verify

V2 = HOP * HOP / (TICK * TICK)


def public_targets():
    """Dotted names of every public class, function, method and property."""
    out = set()
    for mi in pkgutil.iter_modules(ifp.__path__):
        if mi.name.startswith('_'):
            continue
        m = importlib.import_module('ifp.' + mi.name)
        for n, o in vars(m).items():
            if n.startswith('_') or getattr(o, '__module__', None) != m.__name__:
                continue
            if inspect.isclass(o):
                out.add('%s.%s' % (mi.name, n))
                for mn, mo in vars(o).items():
                    if not mn.startswith('_') and (
                            isinstance(mo, (property, classmethod, staticmethod)) or inspect.isfunction(mo)):
                        out.add('%s.%s.%s' % (mi.name, n, mn))
            elif inspect.isfunction(o):
                out.add('%s.%s' % (mi.name, n))
    return out


def Qt(value, dim=TICK, reader='r', role='MEASURED'):
    return Quantity(value, dim, reader, role, 's')


class Fx:
    """Shared inputs for the sweep."""

    def __init__(self, tmp_path):
        self.w = units.ClockWindow(('a', 'b'), 'r', 6, 3, True)
        self.p = ClockProtocol('r', 'scope')
        self.row = self.p.observation(self.w, Bounds(3, 4), source='s', kind='MEASURED', role='CAL')
        self.sc = self.p.fit([self.row], kind='MEASURED', max_width=1)
        self.val = self.p.observation(units.ClockWindow(('c', 'd'), 'r', 6, 3, True), Bounds(3, 4),
                                      source='s', kind='MEASURED', role='VALIDATE')
        self.ser = Series((1, 2, 4, 8, 16), 0, 1, 'Tick', '1', 'r', 'MEASURED', 'demo')
        self.q = Qt(Fraction(1, 3))
        self.x, self.t, self.v2 = Qt(3, HOP), Qt(2), Qt(4, V2)
        self.g = landscape.Graph(2, ((0, 1, 1),))
        self.scale = si.Scale('ctx', 's', Bounds(2, 3), ('e1',), 'MEASURED', 'r', TICK)
        csv = tmp_path / 'series.csv'
        csv.write_text('t,v\n0,1\n1,2\n2,4\n', encoding='utf-8')
        self.csv = csv
        self.rec = recurrence(self.ser)
        self.hd = hankel_decode([1, 0, 1, 0], 2)
        self.res = analyze(self.ser)


# target -> function(fx) returning (output, expected unit string)
UNIT_OF = {
    'cone.cone_product': lambda f: (cone_product(f.x, f.t, f.v2), 'Hop^2'),
    'cone.in_cone': lambda f: (in_cone(f.x, f.t, f.v2), '1'),
    'display.display': lambda f: (display(Qt(Fraction(1, 3)), denominator=10).split(' ')[2], 'Tick'),
    'display.round_outward': lambda f: (round_outward(f.q, denominator=4), 'Tick'),
    'floatio.FloatValue': lambda f: (to_float(f.q), 'Tick'),
    'floatio.from_float': lambda f: (from_float(0.5, dim=RD, reader_id='r', role='MEASURED',
                                                source='s'), 'RD'),
    'floatio.to_float': lambda f: (to_float(Qt(4, HOP * HOP)), 'Hop^2'),
    'idm_core.sqrt_bounds': lambda f: (sqrt_bounds(Qt(4, TICK * TICK), digits=2), 'Tick'),
    'io.parse_lexeme': lambda f: (parse_lexeme('0.5', dim=HOP, reader_id='r'), 'Hop'),
    'landscape.laplacian': lambda f: (landscape.laplacian(f.g, (3, 1), unit='s', reader_id='r'), 's'),
    'physical_readouts.ClockProtocol.observation': lambda f: (f.row, 's'),
    'physical_readouts.ClockProtocol.fit': lambda f: (f.sc, 's'),
    'physical_readouts.ClockProtocol.mapping': lambda f: (f.p.mapping, 's'),
    'physical_readouts.ClockProtocol.predict_elapsed':
        lambda f: (f.p.predict_elapsed(f.sc, f.w, kind='MEASURED'), 's'),
    'physical_readouts.ClockProtocol.ticks': lambda f: (f.p.ticks(f.w, source='s', role='MEASURED'), 'Tick'),
    'quantity.Quantity': lambda f: (f.q, 'Tick'),
    'quantity.Quantity.result': lambda f: (f.q.result(), 'Tick'),
    'quantity.Quantity.unit': lambda f: (Qt(1, TICK * TICK), 'Tick^2'),
    'quantity.hull': lambda f: (hull(f.q, f.q), 'Tick'),
    'quantity.qmin': lambda f: (qmin(f.q, f.q), 'Tick'),
    'quantity.qmax': lambda f: (qmax(f.q, f.q), 'Tick'),
    'quantity.qsum': lambda f: (qsum([f.q, f.q]), 'Tick'),
    'quantity.residual': lambda f: (
        ifp.residual(Qt(3, role='PREDICTION'), Qt(5)), 'Tick'),
    'quantity.Quantity.as_prediction': lambda f: (Qt(1, role='PREDICTION').as_prediction(), 'Tick'),
    'quantity.NativeDim.label': lambda f: ((HOP / TICK).label, 'Tick^-1*Hop'),
    'result.Result': lambda f: (f.res, '1'),
    'result.Result.hold': lambda f: (
        ifp.Result.hold('X', unit='s', role='MEASURED', reader_id='r'), 's'),
    'si.Observation': lambda f: (f.val, 's'),
    'si.Scale': lambda f: (f.scale, 's'),
    'si.Scale.convert': lambda f: (f.scale.convert(Qt(1), context='ctx'), 's'),
    'si.Validation': lambda f: (si.validate(f.sc, f.val, tolerance=1), 's'),
    'si.Validation.unit': lambda f: (si.validate(f.sc, f.val, tolerance=1), 's'),
    'si.fit': lambda f: (si.fit([f.row], kind='MEASURED', max_width=1, reader='r'), 's'),
    'si.validate': lambda f: (si.validate(f.sc, f.val, tolerance=1), 's'),
    'dimensions.Mapping': lambda f: (f.p.mapping, 's'),
    'dimensions.Mapping.convert': lambda f: (
        f.p.mapping.convert(f.sc, Bounds(3, 3), kind='MEASURED', reader_id='r'), 's'),
    'dimensions.Mapping.fit': lambda f: (
        f.p.mapping.fit([f.row], kind='MEASURED', max_width=1, reader='r'), 's'),
    'signal.HankelDecode': lambda f: (f.hd, '1'),
    'signal.HankelDecode.unit': lambda f: (f.hd, '1'),
    'signal.HankelDecode.result': lambda f: (f.hd.result(), '1'),
    'signal.Recurrence': lambda f: (f.rec, '1'),
    'signal.analyze': lambda f: (analyze(f.ser), '1'),
    'signal.hankel_decode': lambda f: (hankel_decode([1, 0, 1, 0], 2), '1'),
    'signal.recurrence': lambda f: (recurrence(f.ser), '1'),
    'units.ClockWindow.ticks_per_blink': lambda f: (f.w.ticks_per_blink(), 'Tick'),
    'units.blink_ratio': lambda f: (units.blink_ratio(f.w, f.w), '1'),
    'units.rd_count': lambda f: (units.rd_count(['a'], reader_id='r', source='s'), 'RD'),
    'io.read_csv': lambda f: (read_csv(f.csv, time_col='t', value_col='v', time_unit='Tick',
                                       value_unit='RD', reader_id='r', role='MEASURED').value_unit, 'RD'),
    'io.Series': lambda f: (f.ser.value_unit, '1'),
}

# target -> why a unit cannot be asserted on the return value
NO_UNIT = {
    'dimensions.Dimension': 'a dimension is itself the unit',
    'dimensions.Mapping.context': 'returns a context string',
    'dimensions.dimension': 'returns the Dimension of a unit label from the table',
    'dimensions.require_product': 'returns a Dimension checked against a product',
    'idm_core.Bounds': 'Bounds is the unitless interval primitive',
    'idm_core.Bounds.contains': 'returns a bool',
    'idm_core.Bounds.sign': 'returns the sign (-1, 0, 1), unitless',
    'idm_core.Bounds.width': 'unitless interval primitive; the unit lives on the Quantity',
    'idm_core.Hold': 'exception class',
    'io.Series.provenance': 'returns provenance labels',
    'landscape.Graph': 'dimensionless weighted graph',
    'landscape.cubic': 'dimensionless unit-weight graph',
    'physical_readouts.ClockProtocol': 'holds a reader and a scope',
    'physical_readouts.ClockProtocol.check': 'returns None or raises',
    'physical_readouts.require_bridge': 'raises the declared Hold for an unsupported readout',
    'quantity.DimensionMismatch': 'exception class',
    'quantity.NativeDim': 'a native dimension is itself the unit',
    'quantity.NativeDim.parse': 'returns a NativeDim',
    'quantity.Quantity.calibration_tainted': 'returns a bool',
    'quantity.ReaderMismatch': 'exception class',
    'quantity.Role': 'enum of roles',
    'quantity.Role.parse': 'returns a Role',
    'quantity.merge_roles': 'returns a Role',
    'signal.HankelDecode.exactness': 'returns a label',
    'signal.HankelDecode.provenance': 'returns provenance labels',
    'units.ClockWindow': 'holds counts of a window; its ticks_per_blink returns Tick',
    'verify.Receipt': 'holds hashes',
    'verify.series_hash': 'returns a hash string',
    'verify.verify': 'returns a Receipt of hashes',
}


def test_every_public_callable_is_classed_exactly_once():
    if 'mutants' in Path(__file__).parts:
        pytest.skip('mutation copies add generated trampoline functions to the package')
    targets = public_targets()
    assert len(targets) == 78
    assert set(UNIT_OF) | set(NO_UNIT) == targets
    assert not set(UNIT_OF) & set(NO_UNIT)


def test_every_unit_bearing_callable_returns_its_exact_unit(tmp_path):
    f = Fx(tmp_path)
    for name, make in sorted(UNIT_OF.items()):
        out, expected = make(f)
        got = out if isinstance(out, str) else out.unit
        assert got == expected, (name, got, expected)
        assert isinstance(got, str) and got, name


def test_no_unit_entries_have_a_reason_and_the_hash_is_a_string(tmp_path):
    assert all(isinstance(r, str) and len(r) > 8 for r in NO_UNIT.values())
    f = Fx(tmp_path)
    assert isinstance(series_hash(f.ser), str) and len(series_hash(f.ser)) == 64
    assert verify(f.res, f.ser).windows == 4
    assert Role.parse('CAL') is Role.CALIBRATION_INPUT
