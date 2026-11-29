import unittest,math
from model import Reg,metrics,phase_residual
from godots import Event,sparse

class TestGodots(unittest.TestCase):
    def test_external_numbers_with_explicit_synthetic_inputs(self):
        self.assertAlmostEqual(metrics([.1,.3])['mse'],.05)
        self.assertAlmostEqual(metrics([.1,.3])['rmse'],.22360679774997896)
        self.assertAlmostEqual(phase_residual(math.pi-.02,0),-.02)
        for seconds,remaining,code,residual in [(13999,1,None,None),(14000,0,0,0),(14001,-1,0,.006)]:
            r=Reg.observe(seconds*1000,14000000,code,residual);self.assertEqual(r.remaining_ms,remaining*1000)
    def test_sparse_state_changes_and_wrap(self):
        rows=[Event(Reg.observe(1000,14000000,None,None),1000,'PENDING'),Event(Reg.observe(2000,14000000,None,None),2000,'PENDING'),Event(Reg.observe(13999*1000,14000000,0,0),13999*1000,'PASS'),Event(Reg.observe(14000*1000,14000000,0,0),14000*1000,'PASS'),Event(Reg.observe(14001*1000,14000000,0,.006),14001*1000,'PASS')]
        r=sparse(rows);self.assertEqual(r['selected_event_count'],4);self.assertEqual(r['source_event_count'],5);self.assertIsNone(r['gaps'][0]['normalized_distance']);self.assertLess(r['gaps'][1]['normalized_distance'],.001);self.assertAlmostEqual(r['points'][2]['xyz'][0],0)
    def test_missing_epoch_is_not_run_elapsed(self):
        r=sparse([Event(Reg.observe(1000,14000000,None,None),None,'FAIL')]);self.assertEqual(r['points'][0]['xyz'],[None,13999,None]);self.assertIsNone(r['transitions_per_s']);self.assertEqual(r['points'][0]['color'],'orange')
    def test_hard_anchor_and_density(self):
        rows=[Event(Reg.observe(0,10000,0,0),0,'PASS','a'*40),Event(Reg.observe(1000,10000,0,.1),1000,'PASS')];r=sparse(rows);self.assertEqual(r['points'][0]['color'],'red');self.assertEqual(r['points'][1]['color'],'green');self.assertEqual(r['transitions_per_s'],1);self.assertIsNotNone(r['gaps'][0]['normalized_distance'])

if __name__=='__main__':unittest.main()
