import tempfile
import unittest
from pathlib import Path
from frameaudit import summarize, percentile, load_csv

class FrameTests(unittest.TestCase):
    def test_constant(self):
        r=summarize([10]*100)
        self.assertEqual(r["throughput_fps"],100)
        self.assertEqual(r["slowest_1pct_fps"],100)
        self.assertEqual(r["p99_ms"],10)
    def test_stutter(self):
        r=summarize([10]*99+[100])
        self.assertEqual(r["max_ms"],100)
        self.assertEqual(r["slowest_1pct_fps"],10)
        self.assertEqual(r["budgets"][0]["over_count"],1)
    def test_percentile(self):
        self.assertEqual(percentile([10,20],.5),15)
    def test_invalid(self):
        for values in ([],[0],[-1],[float("nan")],[float("inf")],[True]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError): summarize(values)
    def test_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"frames.csv"
            p.write_text("frame_ms,other\n10,a\n20,b\n",encoding="utf-8")
            self.assertEqual(list(load_csv(p,"frame_ms")),[10,20])
            with self.assertRaises(ValueError): list(load_csv(p,"missing"))
if __name__=="__main__":
    unittest.main()
