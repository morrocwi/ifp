import unittest
from ifp.physical_readouts import ClockProtocol, READOUTS, require_bridge
from ifp.units import ClockWindow
from ifp.idm_core import Bounds, Hold
from ifp.quantity import Role
from ifp.result import Result
from ifp.si import Validation

class PhysicalReadouts(unittest.TestCase):
    def setUp(self):self.p=ClockProtocol('reader-A','fixture protocol')
    def window(self,a,b,ticks,blinks,complete=True,reader='reader-A'):
        return ClockWindow((a,b),reader,ticks,blinks,complete)
    def test_matched_windows(self):
        p=self.p; a=self.window('a','b',12,3); b=self.window('c','d',28,7)
        r=p.observation(a,Bounds(6,9),source='synthetic A',kind='SIMULATED',role='CAL')
        s=p.fit((r,),kind='SIMULATED',max_width=1)
        self.assertEqual(s.bounds,Bounds(2,3))
        self.assertEqual(p.predict_elapsed(s,b,kind='SIMULATED').value,Bounds(14,21))
        self.assertEqual(p.check(s,b,Bounds(14,21),source='synthetic B',kind='SIMULATED',tolerance=7).verdict,'PASS')
        self.assertEqual(p.check(s,b,Bounds(23,24),source='synthetic B',kind='SIMULATED',tolerance=1).verdict,'FAIL')
        self.assertEqual(p.check(s,b,Bounds(14,21),source='synthetic B',kind='SIMULATED',tolerance=1).verdict,'HOLD')
        with self.assertRaises(Hold):p.check(s,a,Bounds(6,9),source='alias source',kind='SIMULATED',tolerance=3)
        with self.assertRaises(Hold):p.predict_elapsed(s,b,kind='MEASURED')
        with self.assertRaises(Hold):ClockProtocol(p.reader,'other scope').predict_elapsed(s,b,kind='SIMULATED')
    def test_prediction_and_check_are_typed_with_a_unit(self):
        p=self.p; a=self.window('a','b',12,3); b=self.window('c','d',28,7)
        s=p.fit((p.observation(a,Bounds(6,9),source='synthetic A',kind='SIMULATED',role='CAL'),),kind='SIMULATED',max_width=1)
        r=p.predict_elapsed(s,b,kind='SIMULATED')
        self.assertIsInstance(r,Result)
        self.assertEqual((r.unit,r.error,r.status),('s',7,'OK'))
        self.assertIs(r.role,Role.CALIBRATION_INPUT)
        self.assertTrue(any(x.startswith('CALIBRATION_INPUT:') for x in r.provenance))
        v=p.check(s,b,Bounds(14,21),source='synthetic B',kind='SIMULATED',tolerance=7)
        self.assertIsInstance(v,Validation)
        self.assertEqual(v.unit,'s')
        self.assertEqual(v.error.value,Bounds(0,7))
    def test_counts_not_ticks(self):
        for t in (3,12,99):self.assertEqual(self.p._native(self.window('a','b',t,3)),Bounds(3,3))
    def test_guards(self):
        for w in (self.window('a','b',12,3,False),self.window('a','b',0,3),self.window('a','b',12,0),self.window('a','b',12,3,reader='B')):
            with self.assertRaises(Hold):self.p._native(w)
        with self.assertRaises(Hold):self.p.observation(self.window('a','b',12,3),Bounds(0,1),source='synthetic',kind='SIMULATED',role='CAL')
        with self.assertRaises(ValueError):self.p._native(self.window(1,2,12,3))
        self.assertIs(require_bridge('clock.elapsed.complete-blinks'),ClockProtocol)
        for name in READOUTS:
            if READOUTS[name][1]=='HOLD':
                with self.assertRaises(Hold):require_bridge(name)
        with self.assertRaises(Hold):require_bridge('unknown')
