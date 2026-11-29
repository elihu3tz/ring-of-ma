import unittest
from datetime import datetime, timezone
import calibrate as c

class TestCalibration(unittest.TestCase):
    def test_mars24_epoch(self):
        self.assertAlmostEqual(c.jd_tt_to_msd(2451549.5),44795.9990374,places=8)
        self.assertAlmostEqual(c.split_clock(c.jd_tt_to_msd(2451549.5))[1],23.9768976,places=8)

    def test_utc_roundtrip(self):
        utc=datetime(2026,11,29,12,0,0,tzinfo=timezone.utc)
        msd=c.jd_tt_to_msd(c.utc_to_jd_tt(utc))
        self.assertLess(abs((utc-c.msd_to_utc(msd)).total_seconds()),0.0001)

    def test_local_roundtrip(self):
        for day in [0.001,1000.98,55000.01,-1.99]:
            for _,lon in c.SITES.values():
                sol,hour=c.local_clock(day,lon)
                self.assertAlmostEqual(c.local_to_msd(sol,hour,lon),day,places=9)

    def test_longitude_offsets(self):
        day=55000.0
        self.assertAlmostEqual(c.local_clock(day,255.92)[1],17.0613333333,places=8)
        self.assertAlmostEqual(c.local_clock(day,247.04)[1],16.4693333333,places=8)
        self.assertAlmostEqual(c.local_clock(day,239.91)[1],15.994,places=8)

    def test_mtm_roundtrip(self):
        for lat,lon in list(c.SITES.values())+[(89.9,-179.9),(-89.9,179.9),(0,180),(45,6),(0,-6)]:
            zone,x,y=c.mtm_forward(lat,lon)
            a,b=c.mtm_inverse(zone,x,y)
            self.assertAlmostEqual(a,lat,places=8)
            self.assertAlmostEqual(c.signed_lon(b-lon),0,places=8)

    def test_mtm_center(self):
        zone,x,y=c.mtm_forward(0,3)
        self.assertEqual(zone,31)
        self.assertAlmostEqual(x,0)
        self.assertAlmostEqual(y,0)

    def test_invalid(self):
        with self.assertRaises(ValueError): c.mtm_forward(90,0)
        with self.assertRaises(ValueError): c.mtm_forward(0,10,31)
        with self.assertRaises(ValueError): c.central_meridian(61)
        with self.assertRaises(ValueError): c.local_to_msd(0,24,0)

if __name__=="__main__":
    unittest.main()
