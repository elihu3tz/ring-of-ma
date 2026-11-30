import unittest, math, json
from pathlib import Path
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
    def test_assert_current_run(self):
        e=json.loads(Path(__file__).with_name("run-evidence.json").read_text())
        assert e["repository"]=="elihu3tz/ring-of-ma"
        assert e["run_id"]==46284954154
        assert e["status"]=="queued" and e["conclusion"] is None
        assert all(j["status"]=="queued" and not j["steps"] for j in e["jobs"])
        a=projection("R/libdyn.so",None,event=str(e["run_id"]))
        b=projection("GODOT/godot.so",None,event=str(e["run_id"]))
        a["commit"]=b["commit"]=e["head_sha"]
        result=compare(a,b)
        assert result["status"]=="UNOBSERVED" and result["delta"] is None
        assert result["godot_bypass"]["active"] is None
        assert not result["fuse_changed"] and not result["current_changed"]
        # Synthetic boundary probes, not observations of this run.
        for v in (.20,.30):
            assert self.pair(.25,v)["godot_bypass"]["active"] is True
        assert self.pair(.25,.301)["godot_bypass"]["active"] is False
        assert self.pair(.25,.30)["godot_bypass"]["width"]==0.10
if __name__=="__main__": unittest.main()
