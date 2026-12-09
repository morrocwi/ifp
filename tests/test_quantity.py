"""Unit tests for ifp.quantity, ifp.result, ifp.display, ifp.floatio and Scale.convert."""
import itertools
import unittest
from dataclasses import replace
from fractions import Fraction as F

from ifp import (Quantity, NativeDim, Role, Result, Bounds, Hold, DimensionMismatch,
                 ReaderMismatch, ONE, RD, TICK, TICK_POINT, HOP, hull, qmin, qmax, qsum, residual,
                 merge_roles, round_outward, from_float, to_float, FloatValue)
from ifp.display import display
from ifp.si import Observation, fit
from ifp.physical_readouts import ClockProtocol
from ifp.units import ClockWindow, rd_count, blink_ratio


def q(v, dim=TICK, reader='A', role='PREDICTION', source='s'):
    return Quantity(v, dim, reader, role, source)


class TestNativeDim(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(ONE.label, '1')
        self.assertEqual(RD.label, 'RD')
        self.assertEqual((TICK ** 2).label, 'Tick^2')
        self.assertEqual((RD / TICK).label, 'RD*Tick^-1')
        self.assertEqual(HOP.label, 'Hop')

    def test_parse_roundtrip_all(self):
        for p in itertools.product(range(-2, 3), repeat=3):
            d = NativeDim(p)
            self.assertEqual(NativeDim.parse(d.label), d)

    def test_parse_refuses_unknown(self):
        for bad in ('', 'm', 'RD*kg', 'RD^x', 'RD^01', 'Tick^', None, 3, 'RD**Tick'):
            with self.assertRaises(Hold) as e:
                NativeDim.parse(bad)
            self.assertEqual(e.exception.code, 'UNIT_NOT_DECLARED')

    def test_construction_guards(self):
        for bad in ((1, 2), (1, 2, 3, 4), (True, 0, 0), (1.0, 0, 0)):
            with self.assertRaises(ValueError):
                NativeDim(bad)
        with self.assertRaises(TypeError):
            TICK * 2
        with self.assertRaises(TypeError):
            TICK / 2
        with self.assertRaises(TypeError):
            TICK ** 1.5
        with self.assertRaises(TypeError):
            TICK ** True


class TestRole(unittest.TestCase):
    def test_parse(self):
        self.assertIs(Role.parse('CAL'), Role.CALIBRATION_INPUT)
        self.assertIs(Role.parse('MEASURED'), Role.MEASURED)
        self.assertIs(Role.parse(Role.PREDICTION), Role.PREDICTION)
        for bad in ('cal', 'X', None, 3):
            with self.assertRaises(Hold) as e:
                Role.parse(bad)
            self.assertEqual(e.exception.code, 'UNKNOWN_ROLE')

    def test_merge(self):
        P, M, C, K = Role.PREDICTION, Role.MEASURED, Role.CALIBRATION_INPUT, Role.COMPARATOR
        self.assertIs(merge_roles(P, P), P)
        self.assertIs(merge_roles(P, M), K)
        self.assertIs(merge_roles(M, P), K)
        self.assertIs(merge_roles(C, P), C)
        self.assertIs(merge_roles(K, C), C)
        self.assertIs(merge_roles(K, M), K)


class TestQuantity(unittest.TestCase):
    def test_construct_and_views(self):
        a = q('1/2')
        self.assertEqual(a.value, F(1, 2))
        self.assertEqual(a.unit, 'Tick')
        self.assertEqual(a.exactness, 'EXACT')
        self.assertEqual(a.provenance, ('PREDICTION:s',))
        self.assertIn('Tick', str(a))
        self.assertNotIn('~', str(a))

    def test_construct_refuses(self):
        for bad in (0.5, True, None, float('nan'), float('inf'), [1]):
            with self.assertRaises(TypeError):
                q(bad)
        with self.assertRaises(TypeError):
            Quantity(1, 'Tick', 'A', 'PREDICTION', 's')
        for r, s in (('', 's'), (' ', 's'), ('A', ''), (3, 's')):
            with self.assertRaises(ValueError):
                Quantity(1, TICK, r, 'PREDICTION', s)
        with self.assertRaises(ValueError):
            Quantity(1, TICK, 'A', 'PREDICTION', 's', exactness='APPROX')
        with self.assertRaises(Hold):
            Quantity(1, TICK, 'A', 'GUESS', 's')

    def test_add_sub_neg(self):
        a, b = q('1/2'), q('1/3')
        self.assertEqual((a + b).value, F(5, 6))
        self.assertEqual((a - b).value, F(1, 6))
        self.assertEqual((-a).value, F(-1, 2))
        self.assertEqual((a + b).unit, 'Tick')
        x, y = q(Bounds(1, 2)), q(Bounds(3, 5))
        self.assertEqual((x + y).value, Bounds(4, 7))
        self.assertEqual((x - y).value, Bounds(-4, -1))
        self.assertEqual((-x).value, Bounds(-2, -1))
        self.assertEqual((x + a).value, Bounds('3/2', '5/2'))

    def test_add_refuses_mismatch_with_informative_message(self):
        with self.assertRaises(DimensionMismatch) as e:
            q(1, TICK) + q(1, RD)
        msg = str(e.exception)
        self.assertIn('Tick', msg)
        self.assertIn('RD', msg)
        self.assertIn('+', msg)
        self.assertEqual(e.exception.code, 'DIMENSION_MISMATCH')
        with self.assertRaises(DimensionMismatch) as e:
            q(1, TICK) - q(1, HOP)
        self.assertIn('-', str(e.exception))
        with self.assertRaises(ReaderMismatch) as e:
            q(1, reader='A') + q(1, reader='B')
        self.assertIn("'A'", str(e.exception))
        self.assertIn("'B'", str(e.exception))
        self.assertEqual(e.exception.code, 'READER_MISMATCH')

    def test_bare_numbers_refused(self):
        a = q(1)
        for bad in (1, 1.5, True, F(1, 2), '1', None):
            for op in (lambda x, y: x + y, lambda x, y: x - y, lambda x, y: x < y,
                       lambda x, y: x <= y, lambda x, y: x > y, lambda x, y: x >= y):
                with self.assertRaises(TypeError):
                    op(a, bad)
        for bad in (1.5, True, '2', None):
            with self.assertRaises(TypeError):
                a * bad
            with self.assertRaises(TypeError):
                a / bad
        with self.assertRaises(TypeError):
            1 + a

    def test_mul_div_pow(self):
        a, b = q(2, RD), q(3, TICK)
        p = a * b
        self.assertEqual((p.value, p.unit), (6, 'RD*Tick'))
        r = a / b
        self.assertEqual((r.value, r.unit), (F(2, 3), 'RD*Tick^-1'))
        self.assertEqual((a / a).unit, '1')
        self.assertEqual((a * 3).value, 6)
        self.assertEqual((3 * a).value, 6)
        self.assertEqual((a * F(1, 2)).value, 1)
        self.assertEqual((a / 4).value, F(1, 2))
        self.assertEqual((b ** 3).unit, 'Tick^3')
        self.assertEqual((b ** 3).value, 27)
        self.assertEqual((b ** -2).value, F(1, 9))
        self.assertEqual((b ** 0).value, 1)
        self.assertEqual((b ** 0).unit, '1')
        with self.assertRaises(Hold):
            a / 0
        with self.assertRaises(Hold):
            a / q(0, TICK)
        with self.assertRaises(Hold):
            q(0, TICK) ** -1
        with self.assertRaises(TypeError):
            b ** 1.5
        x = q(Bounds(1, 2), TICK)
        self.assertEqual((x * x).value, Bounds(1, 4))
        self.assertEqual((x ** 2).value, Bounds(1, 4))
        self.assertEqual((x ** -1).value, Bounds('1/2', 1))
        self.assertEqual((x / q(Bounds(2, 4), RD)).value, Bounds('1/4', 1))
        self.assertEqual((x / 2).value, Bounds('1/2', 1))
        with self.assertRaises(Hold):
            x / q(Bounds(-1, 1), RD)

    def test_product_reader_rule(self):
        a, b = q(2, RD, 'A'), q(3, TICK, 'B')
        with self.assertRaises(ReaderMismatch):
            a * b
        with self.assertRaises(ReaderMismatch):
            a / b
        # a dimensionless value of another reader may not take part either
        k = q(5, ONE, 'B')
        for fn in (lambda: a * k, lambda: k * a, lambda: a / k, lambda: k / a):
            with self.assertRaises(ReaderMismatch):
                fn()
        kA = q(5, ONE, 'A')
        self.assertEqual((a * kA).reader_id, 'A')
        self.assertEqual((kA * a).reader_id, 'A')
        self.assertEqual((a / kA).reader_id, 'A')

    def test_order(self):
        a, b = q(1), q(2)
        self.assertTrue(a < b)
        self.assertTrue(a <= b)
        self.assertTrue(b > a)
        self.assertTrue(b >= a)
        self.assertFalse(b < a)
        self.assertFalse(b <= a)
        self.assertFalse(a > b)
        self.assertFalse(a >= b)
        self.assertTrue(a <= a)
        self.assertFalse(a < a)
        x, y = q(Bounds(1, 2)), q(Bounds(3, 4))
        self.assertTrue(x < y)
        self.assertTrue(x <= y)
        self.assertFalse(y < x)
        z = q(Bounds(2, 3))
        with self.assertRaises(Hold) as e:
            x < z
        self.assertEqual(e.exception.code, 'OVERLAPPING_BOUNDS')
        with self.assertRaises(DimensionMismatch):
            q(1, TICK) < q(1, RD)
        with self.assertRaises(ReaderMismatch):
            q(1, reader='A') <= q(1, reader='B')
        with self.assertRaises(DimensionMismatch):
            q(1, TICK) > q(1, RD)
        with self.assertRaises(ReaderMismatch):
            q(1, reader='A') >= q(1, reader='B')

    def test_hull_min_max_sum(self):
        a, b = q(1), q(3)
        self.assertEqual(hull(a, b).value, Bounds(1, 3))
        self.assertEqual(hull(q(Bounds(0, 2)), q(Bounds(1, 5))).value, Bounds(0, 5))
        self.assertEqual(qmin(a, b).value, 1)
        self.assertEqual(qmax(a, b).value, 3)
        self.assertEqual(qmin(b, a).value, 1)
        self.assertEqual(qmax(b, a).value, 3)
        self.assertEqual(qmin(a, q(1)).value, 1)
        self.assertEqual(qmax(a, q(1)).value, 1)
        self.assertEqual(qsum([a, b, q(5)]).value, 9)
        self.assertEqual(qsum([a]).value, 1)
        with self.assertRaises(ValueError):
            qsum([])
        for f in (hull, qmin, qmax):
            with self.assertRaises(DimensionMismatch):
                f(q(1, TICK), q(1, RD))
            with self.assertRaises(ReaderMismatch):
                f(q(1, reader='A'), q(1, reader='B'))
            with self.assertRaises(TypeError):
                f(a, 1)
        with self.assertRaises(DimensionMismatch):
            qsum([q(1, TICK), q(1, RD)])
        with self.assertRaises(ReaderMismatch):
            qsum([q(1, reader='A'), q(1, reader='B')])

    def test_result_view(self):
        r = q(F(1, 2)).result()
        self.assertEqual((r.value, r.unit, r.error, r.status), (F(1, 2), 'Tick', F(0), 'OK'))
        r = q(Bounds(1, 3), RD).result()
        self.assertEqual((r.error, r.unit), (F(2), 'RD'))
        self.assertIs(r.role, Role.PREDICTION)
        self.assertEqual(r.exactness, 'EXACT')
        self.assertEqual(q(1, ONE).result().unit, '1')


class TestRolesAndProvenance(unittest.TestCase):
    def test_as_prediction(self):
        p = q(1, role='PREDICTION')
        self.assertIs(p.as_prediction(), p)
        for role in ('MEASURED', 'COMPARATOR'):
            with self.assertRaises(Hold) as e:
                q(1, role=role).as_prediction()
            self.assertEqual(e.exception.code, 'ROLE_NOT_PREDICTION')
        for role in ('CAL', 'CALIBRATION_INPUT'):
            with self.assertRaises(Hold) as e:
                q(1, role=role).as_prediction()
            self.assertEqual(e.exception.code, 'CALIBRATION_INPUT_NOT_PREDICTION')

    def test_taint_propagates(self):
        cal, pred = q(1, role='CAL', source='anchor'), q(2, role='PREDICTION')
        for r in (cal + pred, pred + cal, pred - cal, -cal, cal * 2, cal / 2, cal ** 2,
                  pred * cal, hull(pred, cal), qsum([pred, cal])):
            self.assertTrue(r.calibration_tainted)
            self.assertIs(r.role, Role.CALIBRATION_INPUT)
            with self.assertRaises(Hold) as e:
                r.as_prediction()
            self.assertEqual(e.exception.code, 'CALIBRATION_INPUT_NOT_PREDICTION')
            self.assertIn('CALIBRATION_INPUT:anchor', r.provenance)
        clean = pred + q(3, role='PREDICTION')
        self.assertFalse(clean.calibration_tainted)
        self.assertIs(clean.as_prediction(), clean)

    def test_residual(self):
        pred, meas = q(2, role='PREDICTION'), q(3, role='MEASURED', source='obs')
        r = residual(pred, meas)
        self.assertEqual(r.value, 1)
        self.assertIs(r.role, Role.COMPARATOR)
        self.assertEqual(r.provenance, ('MEASURED:obs', 'PREDICTION:s'))
        with self.assertRaises(Hold):
            residual(q(2, role='CAL'), meas)
        with self.assertRaises(Hold):
            residual(meas, pred)
        with self.assertRaises(Hold):
            residual(pred + q(1, role='CAL'), meas)
        with self.assertRaises(DimensionMismatch):
            residual(pred, q(1, RD, role='MEASURED'))

    def test_provenance_union_sorted(self):
        r = q(1, source='b') + q(1, source='a', role='MEASURED')
        self.assertEqual(r.provenance, ('MEASURED:a', 'PREDICTION:b'))
        self.assertIs(r.role, Role.COMPARATOR)


class TestResult(unittest.TestCase):
    def test_ok_and_hold(self):
        r = Result(F(1), 's', F(0), 'OK', 'PREDICTION', ('x',), reader_id='r')
        self.assertIs(r.role, Role.PREDICTION)
        self.assertEqual(r.provenance, ('x',))
        self.assertIn('s', str(r))
        h = Result.hold('NO_ANCHOR', unit='s', role=Role.MEASURED, reader_id='r')
        self.assertEqual((h.status, h.value, h.error, h.reason), ('HOLD', None, None, 'NO_ANCHOR'))
        self.assertIn('HOLD NO_ANCHOR', str(h))

    def test_invariants(self):
        with self.assertRaises(ValueError):
            Result(None, 's', None, 'OK', 'PREDICTION', reader_id='r')
        with self.assertRaises(ValueError):
            Result(F(1), 's', None, 'HOLD', 'PREDICTION', reader_id='r')
        with self.assertRaises(ValueError):
            Result(F(1), 's', None, 'MAYBE', 'PREDICTION', reader_id='r')
        with self.assertRaises(ValueError):
            Result(F(1), 's', None, 'OK', 'PREDICTION', exactness='X', reader_id='r')
        with self.assertRaises(ValueError):
            Result(F(1), '', None, 'OK', 'PREDICTION')
        with self.assertRaises(TypeError):
            Result(F(1), 's', 0.5, 'OK', 'PREDICTION', reader_id='r')
        with self.assertRaises(Hold):
            Result(F(1), 's', None, 'OK', 'NOPE', reader_id='r')


class TestDisplay(unittest.TestCase):
    def test_round_outward(self):
        self.assertEqual(round_outward(q('1/3'), denominator=10).value, Bounds('3/10', '2/5'))
        self.assertEqual(round_outward(q('1/2'), denominator=10).value, Bounds('1/2', '1/2'))
        self.assertEqual(round_outward(q(Bounds('1/3', '2/3')), denominator=4).value,
                         Bounds('1/4', 3 * F(1, 4)))
        self.assertEqual(round_outward(q('-1/3'), denominator=10).value, Bounds('-2/5', '-3/10'))
        self.assertEqual(round_outward(q(2), denominator=1).value, Bounds(2, 2))
        for d in (0, -1, 1.5, True, '2', None):
            with self.assertRaises(ValueError):
                round_outward(q(1), denominator=d)
        for bare in (0.5, 1, '1/3', Bounds(1, 2)):
            with self.assertRaises(TypeError):
                round_outward(bare, denominator=2)

    def test_round_outward_is_typed(self):
        r = round_outward(q('1/3', RD, 'A', 'MEASURED'), denominator=10)
        self.assertIsInstance(r, Result)
        self.assertEqual((r.unit, r.status, r.error, r.exactness), ('RD', 'OK', F(1, 10), 'EXACT'))
        self.assertIs(r.role, Role.MEASURED)
        self.assertEqual(r.provenance, ('MEASURED:s',))
        f = round_outward(from_float(0.5, dim=TICK, reader_id='r', role='MEASURED', source='s'),
                          denominator=4)
        self.assertEqual((f.exactness, f.error), ('FLOAT_APPROX', None))

    def test_display(self):
        s = display(q(F(1, 3)), denominator=10)
        self.assertEqual(s, '[3/10, 2/5] Tick (outward, den<=10)')
        self.assertEqual(display(F(1, 2), denominator=2), '[1/2, 1/2] (outward, den<=2)')
        self.assertEqual(display(Bounds(0, 1), denominator=3), '[0, 1] (outward, den<=3)')
        self.assertEqual(display(q(1).result(), denominator=1), '[1, 1] Tick (outward, den<=1)')
        h = Result.hold('X', unit='s', role='MEASURED', reader_id='r')
        self.assertEqual(display(h, denominator=3), 'HOLD X')
        self.assertTrue(display(from_float(0.5, dim=TICK, reader_id='r', role='MEASURED', source='s'),
                                denominator=4).startswith('~'))
        with self.assertRaises(ValueError):
            display(q(1), denominator=0)


class TestFloatIO(unittest.TestCase):
    def test_from_float(self):
        a = from_float(0.25, dim=TICK, reader_id='r', role='MEASURED', source='s')
        self.assertEqual(a.value, F(1, 4))
        self.assertEqual(a.exactness, 'FLOAT_APPROX')
        self.assertTrue(str(a).startswith('~'))
        self.assertIsNone(a.result().error)
        self.assertEqual(a.result().exactness, 'FLOAT_APPROX')
        self.assertTrue(str(a.result()).startswith('~'))

    def test_label_survives_arithmetic(self):
        a = from_float(0.25, dim=TICK, reader_id='r', role='PREDICTION', source='s')
        e = Quantity(1, TICK, 'r', 'PREDICTION', 's2')
        for r in (a + e, e + a, a - e, -a, a * 2, a / 2, a ** 2, a * e, e / a, hull(a, e), qsum([e, a])):
            self.assertEqual(r.exactness, 'FLOAT_APPROX')
        self.assertEqual((e + e).exactness, 'EXACT')

    def test_refusals(self):
        for bad in (1, '1', True, None, F(1, 2)):
            with self.assertRaises(TypeError):
                from_float(bad, dim=TICK, reader_id='r', role='MEASURED', source='s')
        for bad in (float('nan'), float('inf'), float('-inf')):
            with self.assertRaises(Hold) as e:
                from_float(bad, dim=TICK, reader_id='r', role='MEASURED', source='s')
            self.assertEqual(e.exception.code, 'NONFINITE_FLOAT')
        self.assertEqual(from_float(-0.0, dim=TICK, reader_id='r', role='MEASURED', source='s').value, 0)

    def test_to_float(self):
        v = to_float(q(F(1, 4)))
        self.assertIsInstance(v, FloatValue)
        self.assertEqual((v.value, v.unit, v.exactness), (0.25, 'Tick', 'FLOAT_APPROX'))
        self.assertTrue(str(v).startswith('~'))
        self.assertEqual(to_float(q(Bounds(0, 1))).value, 0.5)
        with self.assertRaises(Hold) as e:
            to_float(q(10 ** 400))
        self.assertEqual(e.exception.code, 'FLOAT_OVERFLOW')
        with self.assertRaises(TypeError):
            to_float(0.5)


class TestScaleConvert(unittest.TestCase):
    def setUp(self):
        self.p = ClockProtocol('A', 'fixture')
        w = ClockWindow(('a', 'b'), 'A', 12, 3, True)
        row = self.p.observation(w, Bounds(6, 9), source='synthetic', kind='SIMULATED', role='CAL')
        # the clock protocol declares a Blink count as the dimensionless native unit
        self.s = replace(self.p.fit((row,), kind='SIMULATED', max_width=1), native_dim=ONE)
        self.ctx = self.p.mapping.context

    def test_quantity_conversion(self):
        n = q(4, ONE, 'A', 'PREDICTION', 'x')
        r = self.s.convert(n, context=self.ctx)
        self.assertIsInstance(r, Result)
        self.assertEqual((r.value, r.unit, r.status), (Bounds(8, 12), 's', 'OK'))
        self.assertEqual(r.error, F(4))
        # a converted value is a calibration result, never a prediction
        self.assertIs(r.role, Role.CALIBRATION_INPUT)
        self.assertTrue(any(p.startswith('SCALE:s:') for p in r.provenance))
        self.assertTrue(any(p.startswith('CALIBRATION_INPUT:') for p in r.provenance))

    def test_every_role_comes_out_as_calibration_input(self):
        for role in ('PREDICTION', 'MEASURED', 'COMPARATOR', 'CAL'):
            n = q(3, ONE, 'A', role, 'other')
            r = self.s.convert(n, context=self.ctx)
            self.assertIs(r.role, Role.CALIBRATION_INPUT, role)

    def test_anchor_stays_calibration(self):
        event = self.s.calibration[0]
        n = q(3, ONE, 'A', 'PREDICTION', event)
        r = self.s.convert(n, context=self.ctx)
        self.assertIs(r.role, Role.CALIBRATION_INPUT)
        n = q(3, ONE, 'A', 'PREDICTION', 'other') + q(1, ONE, 'A', 'CAL', 'k')
        self.assertIs(self.s.convert(n, context=self.ctx).role, Role.CALIBRATION_INPUT)

    def test_reader_and_context_guards(self):
        with self.assertRaises(ReaderMismatch):
            self.s.convert(q(4, ONE, 'B'), context=self.ctx)
        with self.assertRaises(Hold):
            self.s.convert(q(4, ONE, 'A'), context='other')
        for bad in (1, 0.5, '2', None, Bounds(1, 1)):
            with self.assertRaises(TypeError):
                self.s.convert(bad, context=self.ctx)

    def test_native_dimension_must_match(self):
        for dim in (TICK, HOP, RD, TICK * TICK, TICK_POINT):
            with self.assertRaises(DimensionMismatch) as e:
                self.s.convert(q(4, dim, 'A'), context=self.ctx)
            self.assertIn('1 to s', str(e.exception))
            self.assertIn(dim.label, str(e.exception))

    def test_undeclared_native_dimension_converts_nothing(self):
        bare = replace(self.s, native_dim=None)
        with self.assertRaises(Hold) as e:
            bare.convert(q(4, TICK, 'A'), context=self.ctx)
        self.assertEqual(e.exception.code, 'NATIVE_DIM_NOT_DECLARED')
        self.assertIn('s', str(e.exception))
        self.assertIn('Tick', str(e.exception))

    def test_float_label_through_scale(self):
        n = from_float(4.0, dim=ONE, reader_id='A', role='PREDICTION', source='x')
        r = self.s.convert(n, context=self.ctx)
        self.assertEqual((r.exactness, r.error), ('FLOAT_APPROX', None))

    def test_clock_ticks_quantity(self):
        w = ClockWindow(('a', 'b'), 'A', 12, 3, True)
        t = self.p.ticks(w, source='w', role='MEASURED')
        self.assertEqual((t.value, t.unit, t.reader_id), (12, 'Tick', 'A'))
        with self.assertRaises(Hold):
            self.p.ticks(ClockWindow(('a', 'b'), 'B', 12, 3, True), source='w', role='MEASURED')
        with self.assertRaises(Hold):
            self.p.ticks(ClockWindow(('a', 'b'), 'A', 12, 3, False), source='w', role='MEASURED')
        with self.assertRaises(ReaderMismatch):
            t + q(1, TICK, 'B')

    def test_units_helpers(self):
        c = rd_count(['a', 'b', 'c'], reader_id='A', source='ids')
        self.assertEqual((c.value, c.unit, c.reader_id, c.role), (3, 'RD', 'A', Role.MEASURED))
        self.assertIs(rd_count(['a'], reader_id='A', source='ids', role='PREDICTION').role, Role.PREDICTION)
        with self.assertRaises(ValueError):
            rd_count(['a', 'a'], reader_id='A', source='ids')
        a = ClockWindow(('a', 'b'), 'A', 12, 3, True)
        b = ClockWindow(('a', 'b'), 'B', 28, 7, True)
        ratio = blink_ratio(a, b)
        self.assertEqual((ratio.value, ratio.unit, ratio.error, ratio.status), (F(3, 7), '1', 0, 'OK'))
        self.assertIs(ratio.role, Role.COMPARATOR)
        self.assertEqual(ratio.provenance, ('COMPARATOR:blink_ratio', 'READER:A', 'READER:B'))
        tpb = a.ticks_per_blink()
        self.assertEqual((tpb.value, tpb.unit, tpb.reader_id, tpb.exactness), (4, 'Tick', 'A', 'EXACT'))
        with self.assertRaises(ValueError):
            blink_ratio(a, ClockWindow(('c', 'd'), 'B', 28, 7, True))
        with self.assertRaises(Hold):
            blink_ratio(a, ClockWindow(('a', 'b'), 'B', 28, 7, False))

    def test_observation_alias(self):
        o = Observation('e', 's', 'c', 's', Bounds(1, 1), Bounds(1, 1), 'MEASURED', 'CALIBRATION_INPUT')
        self.assertEqual(o.role, 'CAL')
        with self.assertRaises(ValueError):
            Observation('e', 's', 'c', 's', Bounds(1, 1), Bounds(1, 1), 'MEASURED', 'X')
        with self.assertRaises(Hold):
            fit([], kind='MEASURED', max_width=0, reader='r')


if __name__ == '__main__':
    unittest.main()
