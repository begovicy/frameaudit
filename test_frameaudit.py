import tempfile
import unittest
from pathlib import Path
from frameaudit import summarize, percentile, load_csv, compare

class FrameTests(unittest.TestCase):
    def test_budget_regression_gate(self):
        baseline=summarize([10,10,20,10],[16])
        candidate=summarize([20,20,20,10],[16])
        report=compare(candidate,baseline,{"max_over_budget_regression_pp":20})
        self.assertFalse(report["passed"])
        self.assertEqual(report["gates"][0]["budget_ms"],16)
        self.assertAlmostEqual(report["gates"][0]["observed_regression_pp"],50)
        self.assertEqual(report["budget_delta"][0]["episode_count_delta"],0)
        self.assertEqual(report["budget_delta"][0]["longest_episode_frames_delta"],2)
        self.assertEqual(report["budget_delta"][0]["overrun_ms_delta"],8)
        self.assertTrue(compare(candidate,baseline,{"max_over_budget_regression_pp":50})["passed"])
    def test_budget_gate_all_budgets(self):
        baseline=summarize([10,10,10,10],[16,33])
        candidate=summarize([20,20,10,10],[16,33])
        report=compare(candidate,baseline,{"max_over_budget_regression_pp":10})
        self.assertEqual([g["passed"] for g in report["gates"]],[False,True])
        self.assertFalse(report["passed"])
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
    def test_episode_ranking_and_timeline(self):
        v=[10,20,30,10,80,10,25,25]
        r=summarize(v,[16])["budgets"][0]
        self.assertEqual(r["episodes"],3)
        self.assertEqual(r["longest_episode_frames"],2)
        a,b,c=r["worst_episodes"]
        self.assertEqual((a["first_frame"],a["last_frame"],a["start_ms"],a["duration_ms"],a["overrun_ms"]),(5,5,70,80,64))
        self.assertEqual((b["first_frame"],b["last_frame"],b["overrun_ms"]),(2,3,18))
        self.assertEqual((c["first_frame"],c["last_frame"],c["overrun_ms"]),(7,8,18))
    def test_episode_output_bounded(self):
        r=summarize([1,20]*25,[10])["budgets"][0]
        self.assertTrue(r["episodes_truncated"])
        self.assertEqual(len(r["worst_episodes"]),10)
        self.assertEqual(r["worst_episodes"][-1]["first_frame"],20)
    def test_unrepresentable_timing_rejected(self):
        with self.assertRaises(ValueError):summarize([5e-324])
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
