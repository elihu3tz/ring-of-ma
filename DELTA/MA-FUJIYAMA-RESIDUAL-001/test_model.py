import math
import random
import tempfile
import unittest
from pathlib import Path
from model import Reg, LocalHistory, encode,decode,pack24,unpack24,phase_residual,metrics

class TestModel(unittest.TestCase):
    def test_all_byte_roundtrip(self):
        for raw in [b'',bytes(range(256)),b'\0\0\xff\0', '間　🌋'.encode('utf-8')]:
            self.assertEqual(decode(encode(raw)),raw)
            self.assertEqual(unpack24(*pack24(raw)),raw)
        self.assertEqual(encode(bytes([85,15,25]))['base64'],'VQ8Z')
    def test_lengths_and_noncanonical(self):
        rng=random.Random(85)
        for n in range(257):
            raw=rng.randbytes(n)
            self.assertEqual(unpack24(*pack24(raw)),raw)
            self.assertEqual(decode(encode(raw)),raw)
        bad=encode(b'a');bad['hex']='62'
        with self.assertRaises(ValueError):decode(bad)
        with self.assertRaises(ValueError):unpack24(1,[0x010001])
    def test_unicode(self):
        s='　'*5+'\n'+'　'*2+'間'+'　'*2+'\n'+'　'*5
        for codec,size in [('utf-8',47),('utf-16le',34)]:
            raw=s.encode(codec);self.assertEqual(len(raw),size);self.assertEqual(decode(encode(raw)).decode(codec),s)
    def test_independent_time_exit_residual(self):
        for exit_code in [None,0,1]:
            for elapsed in [999,1000,1001]:
                r=Reg.observe(elapsed,1000,exit_code,None)
                self.assertEqual(r.remaining_ms,1000-elapsed);self.assertEqual(r.exit_code,exit_code);self.assertIsNone(r.residual)
        self.assertEqual(Reg.observe(1001,1000,0,0).remaining_ms,-1)
        with self.assertRaises(ValueError):Reg.observe(0,2**63)
    def test_mod_pi(self):
        for k in range(-10,11):self.assertAlmostEqual(phase_residual(.3+k*math.pi,.1),.2)
        self.assertAlmostEqual(phase_residual(math.pi/2,0),-math.pi/2)
    def test_metrics(self):
        self.assertIsNone(metrics([None])['mse']);self.assertEqual(metrics([0,None])['mse'],0)
        base=metrics([18,.3,.006,None]);self.assertAlmostEqual(base['mse'],108.030012)
        scaled=metrics([90,1.5,.03,None]);self.assertAlmostEqual(scaled['mse'],base['mse']*25);self.assertAlmostEqual(scaled['rmse'],base['rmse']*5)
    def test_local_history_and_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            h=LocalHistory(Path(d))
            for i,residual in enumerate([0,.3,None,.006,0]):h.append(Reg.observe(i*1000,3000,None if i<4 else 0,residual),bytes([i]))
            self.assertEqual(h.spatial_trail()['segments'],[[[0.,0],[1.,.3]],[[3.,.006],[4.,0]]])
            self.assertEqual(h.summary()['residual_metrics']['observed'],4);self.assertEqual(h.summary()['over_budget'],1)
            self.assertNotIn('bytes',h.summary())
            with self.assertRaises(ValueError):h.append(Reg.observe(0,1000),b'')

if __name__=='__main__':unittest.main()
