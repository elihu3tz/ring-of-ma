import itertools
import unittest
from honeycomb import *

class TestHoneycomb(unittest.TestCase):
    def test_eps(self):
        for value, expected in [(None,State.U),("-0.051",State.TRANSITION),("-0.05",State.HOLD),(0,State.HOLD),("0.05",State.HOLD),("0.051",State.TRANSITION)]:
            self.assertEqual(classify(value),expected)
    def test_masks(self):
        for values in itertools.product("IOU",repeat=6):
            m=neighbor_masks(values)
            self.assertEqual(m["known"] & m["active"],m["active"])
            for i,v in enumerate(values):
                self.assertEqual(bool(m["known"] & (1<<i)),v!="U")
                self.assertEqual(bool(m["active"] & (1<<i)),v=="I")
    def test_gates(self):
        for a,b in itertools.product("IOU",repeat=2):
            expected="U" if "U" in (a,b) else "I" if a!=b else "O"
            self.assertEqual(xor(a,b),expected)
    def test_reverse(self):
        a=dict(schema="ring-of-ma/fet-projection/1",event_id="TEST",frame="F",commit="a"*40,quantity="godot_volume_allocation",unit="normalized_volume",runtime="R/libdyn.so",status="OBSERVED",value=0.25)
        b=dict(a,runtime="GODOT/godot.so",value=0.30)
        self.assertEqual(compare(a,b)["state"],"HOLD")
        self.assertEqual(compare(a,b)["delta"],"0.05")
        self.assertEqual(compare(b,a)["delta"],"-0.05")
        self.assertEqual(compare(a,dict(b,status="UNOBSERVED",value=None))["state"],"U")
        with self.assertRaises(ValueError): compare(a,dict(b,frame="OTHER"))
        with self.assertRaises(ValueError): compare(a,dict(b,value=True))
        self.assertIn('h:state "HOLD"',event_rdf(compare(a,b)))
        self.assertNotIn("h:delta",event_rdf(compare(a,b)))
    def test_geometry(self):
        n=neighbors(0,0)
        self.assertEqual(len(set(n)),6)
        self.assertIn((7,0),n)
        edges={(q,r,nq,nr) for q in range(8) for r in range(8) for nq,nr in neighbors(q,r)}
        self.assertEqual(len(edges),384)
        self.assertTrue(all((nq,nr,q,r) in edges for q,r,nq,nr in edges))
        for p in n:
            self.assertIn((0,0),neighbors(*p))
if __name__=="__main__": unittest.main()
