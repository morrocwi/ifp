import unittest
from fractions import Fraction as F
from ifp import landscape as l
from ifp import Hold, Result

class CoreTests(unittest.TestCase):
    def test_cubic(self):
        g=l.cubic((3,3,3),periodic=True)
        self.assertEqual((g.n,len(g.edges)),(27,81))
        self.assertEqual(l.laplacian(g,[1]*27).value,(0,)*27)
    def test_rational(self):
        with self.assertRaises(TypeError): l._q(.1)
    def test_laplacian_is_a_typed_result(self):
        g=l.Graph(2,((0,1,1),))
        r=l.laplacian(g,(3,1))
        self.assertIsInstance(r,Result)
        self.assertEqual((r.value,r.unit,r.error,r.status),((F(2),F(-2)),'1',F(0),'OK'))
        self.assertEqual((r.role.value,r.provenance),('MEASURED',('MEASURED:laplacian',)))
        s=l.laplacian(g,(3,1),unit='s',role='PREDICTION',reader_id='r')
        self.assertEqual((s.unit,s.role.value,s.provenance),('s','PREDICTION',('PREDICTION:laplacian',)))
        with self.assertRaises(Hold) as e:l.laplacian(g,(3,1),unit='furlong')
        self.assertEqual(e.exception.code,'UNIT_NOT_DECLARED')
        self.assertIn('furlong',str(e.exception))
        with self.assertRaises(ValueError):l.laplacian(g,(1,))

if __name__=="__main__": unittest.main()
