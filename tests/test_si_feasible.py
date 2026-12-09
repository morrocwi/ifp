"""Exact-Q correspondence checks for coq/SI_feasible.v, synthetic only."""
import unittest
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from ifp.idm_core import Bounds, Hold
from ifp import si
from ifp.si import Observation


def fit(rows, **kw):
    kw.setdefault('reader', 'r')
    return si.fit(rows, **kw)


def overlap(row, k):
    a,b=row.native.lo,row.native.hi
    c,d=row.observed.lo,row.observed.hi
    lo,hi=max(k*a,c),min(k*b,d)
    if lo>hi:return False
    # Explicit common-point witness and native preimage.
    return a<=lo/k<=b and c<=lo<=d


def rows():
    pairs=tuple(combinations_with_replacement((F(1,2),F(1),F(2)),2))
    return tuple(Observation(str(i),'synthetic','finite-reader','s',Bounds(*x),Bounds(*y),'SIMULATED','CAL')
                 for i,(x,y) in enumerate(product(pairs,repeat=2)))


def member(bounds,k):return bounds.lo<=k<=bounds.hi

class Feasible(unittest.TestCase):
    def test_single(self):
        for r in rows():
            s=fit((r,),kind='SIMULATED',max_width=10)
            self.assertEqual(s.bounds,Bounds(r.observed.lo/r.native.hi,r.observed.hi/r.native.lo))
            for k in (F(1,8),F(1,4),F(1,2),F(1),F(2),F(4),F(8),s.bounds.lo,s.bounds.hi):
                self.assertEqual(member(s.bounds,k),overlap(r,k))
    def test_batch(self):
        rs=rows()
        for a,b in product(rs,repeat=2):
            if a.event==b.event:continue
            lo=max(a.observed.lo/a.native.hi,b.observed.lo/b.native.hi)
            hi=min(a.observed.hi/a.native.lo,b.observed.hi/b.native.lo)
            if lo>hi:
                with self.assertRaises(Hold) as e:fit((a,b),kind='SIMULATED',max_width=10)
                self.assertEqual(e.exception.code,'INCONSISTENT_ANCHORS')
                continue
            s=fit((a,b),kind='SIMULATED',max_width=10)
            self.assertEqual(s.bounds,Bounds(lo,hi))
            self.assertEqual(s.bounds,fit((b,a),kind='SIMULATED',max_width=10).bounds)
            for k in (F(1,8),F(1,4),F(1,2),F(1),F(2),F(4),F(8),lo,hi,(lo+hi)/2):
                self.assertEqual(member(s.bounds,k),overlap(a,k) and overlap(b,k))
    def test_three_and_touch(self):
        rs=rows();a,b,c=rs[0],rs[1],rs[2]
        s=fit((a,b,c),kind='SIMULATED',max_width=10)
        self.assertEqual(s.bounds,Bounds(1,1))
        self.assertTrue(all(overlap(r,F(1)) for r in (a,b,c)))
        self.assertFalse(all(overlap(r,F(3,2)) for r in (a,b,c)))
