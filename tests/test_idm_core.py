import unittest
from fractions import Fraction as F
from ifp import TICK, Quantity
from ifp.idm_core import _q, Hold, Bounds, _divide, _certify_root, sqrt_bounds

class IDMCore(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(_divide(0,3),0)
        for a,b,code in [(0,0,'INDETERMINATE_0_OVER_0'),(1,0,'ZERO_DENOMINATOR')]:
            with self.assertRaises(Hold) as e:_divide(a,b)
            self.assertEqual(e.exception.code,code)
        with self.assertRaises(Hold):_q('1/0')
        for x in (True,0.1,float('inf'),float('nan'),None):
            with self.assertRaises(TypeError):_q(x)
        self.assertEqual(_q('0.1'),F(1,10))
    def test_text_that_is_not_a_number_is_a_typed_hold(self):
        for s in ('nan','inf','-inf','abc','1/x',''):
            with self.assertRaises(Hold) as e:_q(s)
            self.assertEqual(e.exception.code,'NOT_AN_EXACT_NUMBER')
            self.assertIn(repr(s),str(e.exception))
        with self.assertRaises(Hold) as e:_q('1/0')
        self.assertEqual(e.exception.code,'ZERO_DENOMINATOR')
        self.assertIn("'1/0'",str(e.exception))
    def test_bounds(self):
        for x in (F(0),F(4,9),F(2),F(1,10),F(10**100+1)):
            for n in (0,6,30):
                r=sqrt_bounds(x,digits=n).value
                self.assertLessEqual(r.lo*r.lo,x);self.assertGreaterEqual(r.hi*r.hi,x)
                self.assertLessEqual(r.width,F(1,10**n))
        self.assertEqual(sqrt_bounds('4/9',digits=0).value,Bounds('2/3','2/3'))
        self.assertIsNone(Bounds(-1,1).sign)
        self.assertEqual(Bounds(0,0).sign,0)
        with self.assertRaises(Hold):Bounds(1,2)/Bounds(-1,1)
        with self.assertRaises(Hold):sqrt_bounds(-1,digits=8)
        self.assertEqual(Bounds(1,2)/Bounds(-2,-1),Bounds(-2,'-1/2'))
    def test_bounds_sign_all_cases(self):
        self.assertEqual(Bounds(1,2).sign,1)
        self.assertEqual(Bounds(-2,-1).sign,-1)
        self.assertEqual(Bounds(0,0).sign,0)
        self.assertIsNone(Bounds(0,1).sign)
        self.assertIsNone(Bounds(-1,0).sign)
        self.assertIsNone(Bounds(-1,1).sign)
    def test_root_certificate_failure_is_refused(self):
        self.assertEqual(_certify_root(F(1),F(2),F(2)),Bounds(1,2))
        for lo,hi,v in ((F(2),F(3),F(2)),(F(1),F(2),F(4)),(F(1),F(2),F(5))):
            with self.assertRaises(ArithmeticError) as e:_certify_root(lo,hi,v)
            self.assertIn('root certificate failed',str(e.exception))
        self.assertEqual(_certify_root(F(1),F(2),F(1)),Bounds(1,2))
    def test_sub_neg_contains(self):
        self.assertEqual(Bounds(1,3)-Bounds(0,2),Bounds(-1,3))
        self.assertEqual(-Bounds(1,3),Bounds(-3,-1))
        self.assertTrue(Bounds(1,3).contains('3/2'))
        self.assertFalse(Bounds(1,3).contains(4))
        with self.assertRaises(TypeError):Bounds(1,3).contains(1.5)
    def test_hold_message(self):
        h=Hold('X','a detail')
        self.assertEqual((h.code,h.detail,str(h)),('X','a detail','HOLD X: a detail'))
        self.assertEqual(str(Hold('Y')),'HOLD Y')
    def test_reversed_and_digit_budget(self):
        with self.assertRaises(ValueError):Bounds(2,1)
        with self.assertRaises(ValueError):sqrt_bounds(2,digits=-1)
        with self.assertRaises(ValueError):sqrt_bounds(2,digits=True)
        with self.assertRaises(ValueError):sqrt_bounds(2,digits=10001)
        self.assertEqual(sqrt_bounds(2,digits=0).value,Bounds(1,2))
        self.assertEqual(sqrt_bounds(2,digits=10000).unit,'1')

class SqrtUnits(unittest.TestCase):
    """sqrt_bounds is a typed Result and the unit of the root is the half unit."""
    def test_bare_number_is_dimensionless_with_role(self):
        r=sqrt_bounds(2,digits=2)
        self.assertEqual((r.unit,r.status,r.error,r.exactness),('1','OK',F(1,100),'EXACT'))
        self.assertEqual(r.role.value,'MEASURED')
        self.assertEqual(r.provenance,('MEASURED:sqrt_bounds',))
        self.assertEqual(sqrt_bounds(2,digits=2,role='PREDICTION').role.value,'PREDICTION')
        self.assertEqual(sqrt_bounds(4,digits=2).error,0)
    def test_quantity_unit_is_halved(self):
        q=Quantity(9,TICK*TICK,'r','PREDICTION','src')
        r=sqrt_bounds(q,digits=3)
        self.assertEqual((r.value,r.unit,r.role.value),(Bounds(3,3),'Tick','PREDICTION'))
        self.assertEqual(r.provenance,q.provenance)
        h=Quantity(8,TICK**2,'r','MEASURED','s')
        self.assertEqual(sqrt_bounds(h,digits=1).unit,'Tick')
    def test_odd_exponent_names_the_unit(self):
        for dim,unit in ((TICK,'Tick'),(TICK**3,'Tick^3')):
            with self.assertRaises(Hold) as e:sqrt_bounds(Quantity(4,dim,'r','MEASURED','s'),digits=2)
            self.assertEqual(e.exception.code,'UNIT_NOT_SQUARE')
            self.assertIn(unit,str(e.exception))
    def test_quantity_refusals(self):
        with self.assertRaises(Hold) as e:sqrt_bounds(Quantity(Bounds(1,4),TICK**2,'r','MEASURED','s'),digits=2)
        self.assertEqual(e.exception.code,'SQRT_OF_INTERVAL')
        self.assertIn('Tick^2',str(e.exception))
        with self.assertRaises(Hold) as e:sqrt_bounds(Quantity(-1,TICK**2,'r','MEASURED','s'),digits=2)
        self.assertEqual(e.exception.code,'NEGATIVE_RADICAND_REAL_READOUT')
        self.assertIn('Tick^2',str(e.exception))
        with self.assertRaises(Hold) as e:sqrt_bounds(-1,digits=2)
        self.assertIn('unit 1',str(e.exception))
    def test_float_label_survives(self):
        from ifp import from_float
        q=from_float(4.0,dim=TICK**2,reader_id='r',role='MEASURED',source='f')
        r=sqrt_bounds(q,digits=2)
        self.assertEqual((r.exactness,r.error),('FLOAT_APPROX',None))

if __name__=="__main__": unittest.main()
