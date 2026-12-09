import unittest
from itertools import product
from ifp.dimensions import Dimension, Mapping, UNITS, ONE, dimension, require_product
from ifp.quantity import ONE as COUNT
from ifp.si import Observation
from ifp.idm_core import Bounds, Hold

class Dimensions(unittest.TestCase):
    def test_algebra(self):
        for a,b,c in product(UNITS.values(),repeat=3):
            self.assertEqual((a*b)*c,a*(b*c))
            self.assertEqual(a*b,b*a)
            self.assertEqual(a/a,ONE)
            self.assertEqual((a*b)**2,a**2*b**2)
    def test_units(self):
        for u,f in [('m/s',(('m',1),('s',-1))),('N',(('kg',1),('m',1),('s',-2))),('J',(('N',1),('m',1))),('W',(('J',1),('s',-1))),('Pa',(('N',1),('m',-2))),('V',(('J',1),('C',-1)))]:
            self.assertEqual(require_product(u,f),dimension(u))
        with self.assertRaises(Hold):require_product('J',(('kg',1),))
        with self.assertRaises(Hold):dimension('cm')
        with self.assertRaises(ValueError):Dimension((1,)*6)
        with self.assertRaises(TypeError):ONE**True
    def test_scoped_calibration(self):
        m=Mapping('cycle-duration','window-A','s','PROPOSAL:test',COUNT)
        r=Observation('a','synthetic fixture',m.context,'s',Bounds(2,2),Bounds(3,5),'SIMULATED','CAL',COUNT)
        s=m.fit((r,),kind='SIMULATED',max_width=1,reader='r')
        self.assertEqual(m.convert(s,Bounds(4,4),kind='SIMULATED',reader_id='r').value,Bounds(6,10))
        for other in (Mapping('tick-duration','window-A','s',m.parent,COUNT),Mapping(m.readout,'window-B','s',m.parent,COUNT),Mapping(m.readout,m.scope,'m',m.parent,COUNT),Mapping(m.readout,m.scope,'s','PROPOSAL:other',COUNT)):
            with self.assertRaises(Hold):other.fit((r,),kind='SIMULATED',max_width=1,reader='r')
            with self.assertRaises(Hold):other.convert(s,Bounds(4,4),kind='SIMULATED',reader_id='r')
        with self.assertRaises(Hold):m.convert(s,Bounds(4,4),kind='MEASURED',reader_id='r')
    def test_equal_exponents_are_not_the_same_quantity(self):
        # Hz and Bq have the same base exponents but are different quantities
        self.assertEqual(dimension('Hz').powers,dimension('Bq').powers)
        self.assertNotEqual(dimension('Hz'),dimension('Bq'))
        self.assertNotEqual(dimension('rad'),dimension('sr'))
        self.assertNotEqual(dimension('rad'),dimension('1'))
        self.assertNotEqual(dimension('sr'),dimension('1'))
        for u in ('rad','sr','Hz','Bq'):
            self.assertNotEqual(dimension(u),ONE if u in ('rad','sr') else dimension('1'))
    def test_equal_dimensions_not_same_readout(self):
        a=Mapping('cycle-rate','window','Hz','PROPOSAL:test',COUNT)
        b=Mapping('cycle-rate','window','Bq','PROPOSAL:test',COUNT)
        r=Observation('a','synthetic fixture',a.context,'Hz',Bounds(1,1),Bounds(2,2),'SIMULATED','CAL',COUNT)
        s=a.fit((r,),kind='SIMULATED',max_width=0,reader='r')
        with self.assertRaises(Hold):b.fit((r,),kind='SIMULATED',max_width=0,reader='r')
        with self.assertRaises(Hold):b.convert(s,Bounds(1,1),kind='SIMULATED',reader_id='r')
        self.assertNotEqual(Mapping('a,b','c','1','p').context,Mapping('a','b,c','1','p').context)
