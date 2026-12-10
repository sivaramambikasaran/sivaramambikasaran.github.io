"""Synthetic fixture tests ONLY. These are never human evidence."""
import csv,io,unittest
from calibration import FIELDS,read_attempts,analyze,wilson
def entry(i,item,level,phase="clean",first="1",status="finished"):
    return dict(participant=f"synthetic-{i}",course="kpk",item=item,level=level,objective="draw",skill_band="1200-1599",
        policy="7",metric="1",first_exposure=first,status=status,phase_outcome=phase,
        formal_success="1" if status=="finished" else "",formal_perfect=str(int(phase=="clean")) if status=="finished" else "",decision_ms="")
def load(rows):
    s=io.StringIO();w=csv.DictWriter(s,fieldnames=FIELDS);w.writeheader();w.writerows(rows);s.seek(0)
    return read_attempts(s)
class TestCalibration(unittest.TestCase):
    def test_empty_not_calibrated(self):
        result=analyze(*load([]));self.assertEqual(result["status"],"no-human-data");self.assertFalse(result["calibratedLabels"])
    def test_paired_and_repeat(self):
        xs=[entry(i,"E","expert","clean" if i<20 else "error") for i in range(24)]
        xs += [entry(i,"M","master","clean" if i<8 else "error") for i in range(24)]
        xs += [entry(0,"E","expert",first="0")]
        result=analyze(*load(xs));self.assertEqual(result["firstExposures"],48);self.assertEqual(result["excludedRepeatExposures"],1)
        c=result["pairedExpertMaster"][0];self.assertAlmostEqual(c["completeCase"]["expertMinusMaster"],.5);self.assertEqual(c["completeCase"]["participants"],24);self.assertTrue(c["pilotMinimumMet"]);self.assertFalse(result["calibratedLabels"])
        self.assertLess(c["completeCase"]["participantBootstrap95"][0],.5);self.assertGreater(c["completeCase"]["participantBootstrap95"][1],.5)
    def test_abandonment(self):
        result=analyze(*load([entry(1,"E","expert"),entry(2,"E","expert","incomplete",status="abandoned")]))
        d=result["items"][0];self.assertEqual(d["completeCase"],1);self.assertEqual(d["missingAsFailure"],.5);self.assertEqual(d["missingAsSuccess"],1);self.assertEqual(d["abandoned"],1)
    def test_duplicate_and_inconsistent(self):
        with self.assertRaisesRegex(ValueError,"Duplicate first exposure"):load([entry(1,"E","expert"),entry(1,"E","expert")])
        with self.assertRaisesRegex(ValueError,"Inconsistent item metadata"):load([entry(1,"E","expert"),entry(2,"E","master")])
        with self.assertRaisesRegex(ValueError,"different policy"):load([entry(1,"E","expert"),dict(entry(2,"M","master"),policy="8")])
    def test_interval(self):
        self.assertIsNone(wilson(0,0));self.assertAlmostEqual(wilson(0,10)[0],0);self.assertAlmostEqual(wilson(10,10)[1],1)
if __name__=="__main__":unittest.main()
