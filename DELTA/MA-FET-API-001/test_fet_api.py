import unittest, math
from fet_api import compare

def projection(runtime, value, event="SYNTHETIC-001"):
    return dict(schema="ring-of-ma/fet-projection/1",event_id=event,frame="MARS-NORMALIZED-1",commit="0"*40,runtime=runtime,quantity="godot_volume_allocation",unit="normalized_volume",status="UNOBSERVED" if value is None else "OBSERVED",value=value)
class TestFet(unittest.TestCase):
    def pair(self,a,b,event="SYNTHETIC-001"):
        return compare(projection("R/libdyn.so",a),projection("GODOT/godot.so",b,event))
    def test_same(self): self.assertEqual(self.pair(math.pi/4,math.pi/4)["status"],"MATCH")
    def test_residual(self): self.assertAlmostEqual(self.pair(.25,.3)["delta"],.05); self.assertEqual(self.pair(.25,.3)["status"],"RESIDUAL")
    def test_zero(self): self.assertEqual(self.pair(0,0)["delta"],0)
    def test_missing(self): self.assertIsNone(self.pair(.25,None)["delta"]); self.assertEqual(self.pair(.25,None)["status"],"UNOBSERVED")
    def test_frame(self): self.assertEqual(self.pair(.25,.25,"OTHER")["status"],"FRAME_MISMATCH")
    def test_nonfinite(self):
        with self.assertRaises(ValueError): self.pair(.25,float("nan"))
    def test_reverse(self):
        a=projection("R/libdyn.so",.25)
        b=projection("GODOT/godot.so",.3)
        forward,reverse=compare(a,b),compare(b,a)
        self.assertEqual(forward["delta"],-reverse["delta"])
        self.assertEqual(forward["status"],reverse["status"])
        self.assertEqual(reverse["source"],b)
        self.assertEqual(reverse["drain"],a)
        missing=compare(projection("GODOT/godot.so",None),a)
        self.assertEqual(missing["status"],"UNOBSERVED")
        self.assertIsNone(missing["delta"])
if __name__=="__main__": unittest.main()
