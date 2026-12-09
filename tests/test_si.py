import unittest
from ifp import si
from ifp.si import Observation, validate
from ifp.idm_core import Bounds, Hold
from ifp.quantity import TICK, Quantity


def fit(rows, **kw):
    kw.setdefault('reader', 'r')
    return si.fit(rows, **kw)


def obs(e,n,m,role='CAL',kind='SIMULATED',context='fixture-reader',unit='s',native_dim=TICK):
    return Observation(e,'synthetic fixture',context,unit,Bounds(*n),Bounds(*m),kind,role,native_dim)

def tq(lo,hi=None):
    return Quantity(Bounds(lo,lo if hi is None else hi),TICK,'r','PREDICTION','x')

class SI(unittest.TestCase):
    def test_intersection(self):
        s=fit([obs('a',(2,2),(3,5)),obs('b',(4,4),(8,12))],kind='SIMULATED',max_width='1/2')
        self.assertEqual(s.bounds,Bounds(2,'5/2'))
        self.assertEqual(s.native_dim,TICK)
        self.assertEqual(s.convert(tq(-3,4),context='fixture-reader').value,Bounds('-15/2',10))
        self.assertEqual(s.convert(tq(0),context='fixture-reader').value,Bounds(0,0))
    def test_validation(self):
        s=fit([obs('a',(2,2),(4,4))],kind='SIMULATED',max_width=0)
        for n,m,t,expected in [((3,3),(6,6),0,'PASS'),((3,3),(8,9),1,'FAIL'),((3,3),(5,8),1,'HOLD')]:
            self.assertEqual(validate(s,obs('b',n,m,'VALIDATE'),tolerance=t).verdict,expected)
        with self.assertRaises(Hold):validate(s,obs('a',(3,3),(6,6),'VALIDATE'),tolerance=0)
        with self.assertRaises(Hold):validate(s,obs('b',(3,3),(6,6),'VALIDATE',unit='m'),tolerance=0)
        with self.assertRaises(Hold):s.convert(tq(1),context='other')
    def test_holds(self):
        for rows,kind,width in [([], 'SIMULATED',1),([obs('a',(0,1),(1,2))],'SIMULATED',1),([obs('a',(1,1),(1,2)),obs('b',(1,1),(3,4))],'SIMULATED',1),([obs('a',(1,1),(1,2))],'SIMULATED',0),([obs('a',(1,1),(1,1),kind='COMPARATOR')],'MEASURED',1),([obs('a',(1,1),(1,1))],'MEASURED',1),([obs('a',(1,1),(1,1))]*2,'SIMULATED',1)]:
            with self.assertRaises(Hold):fit(rows,kind=kind,max_width=width)
    def test_no_float(self):
        with self.assertRaises(TypeError):obs('a',(1.,1),(1,1))
        with self.assertRaises(TypeError):fit([obs('a',(1,1),(1,1))],kind='SIMULATED',max_width=.1)
