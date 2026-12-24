import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from frameaudit import summarize,compare,load_csv,main

class RegressionTests(unittest.TestCase):
    def test_episodes(self):
        b=summarize([10,30,35,10,40,10,25,26],(20,))["budgets"][0]
        self.assertEqual((b["episodes"],b["longest_episode_frames"],b["over_count"]),(3,2,5))
        self.assertEqual(b["overrun_ms"],56)
        self.assertAlmostEqual(b["over_budget_time_fraction"],156/186)
    def test_equal_budget_not_over(self):
        self.assertEqual(summarize([20],(20,))["budgets"][0]["episodes"],0)
    def test_digest_order(self):
        a=summarize([10,20])
        self.assertEqual(a["capture_sha256"],summarize([10.,20.])["capture_sha256"])
        self.assertNotEqual(a["capture_sha256"],summarize([20,10])["capture_sha256"])
    def test_mad_and_duration(self):
        r=summarize([10,10,20,30,40])
        self.assertEqual(r["mad_ms"],10)
        self.assertEqual(r["duration_ms"],110)
    def test_gate_direction(self):
        baseline=summarize([10]*1000)
        current=summarize([12]*1000)
        r=compare(current,baseline,{"max_p99_regression_pct":19,"max_fps_drop_pct":17})
        self.assertFalse(r["passed"])
        self.assertFalse(r["gates"][0]["passed"])
        self.assertTrue(r["gates"][1]["passed"])
        self.assertAlmostEqual(r["relative_change_pct"]["mean_ms"],20)
        self.assertAlmostEqual(r["relative_change_pct"]["throughput_fps"],-100/6)
    def test_gate_boundary(self):
        self.assertTrue(compare(summarize([12]),summarize([10]),{"max_mean_regression_pct":20})["passed"])
    def test_gate_improvement(self):
        r=compare(summarize([8]),summarize([10]),{"max_fps_drop_pct":0,"max_p99_regression_pct":0})
        self.assertTrue(r["passed"])
    def test_budget_mismatch(self):
        with self.assertRaises(ValueError):
            compare(summarize([10],(15,)),summarize([10],(20,)))
    def test_invalid_budget(self):
        for budgets in ((),(20,20),(True,),(float("nan"),)):
            with self.assertRaises(ValueError): summarize([10],budgets)
    def test_invalid_gate(self):
        for gates in ({"unknown":1},{"max_fps_drop_pct":-1},{"max_fps_drop_pct":float("nan")}):
            with self.assertRaises(ValueError): compare(summarize([10]),summarize([10]),gates)
    def test_units_and_invalid_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"f.csv"
            p.write_text("duration\n10000\n",encoding="utf-8")
            self.assertEqual(list(load_csv(p,"duration","us")),[10.0])
            p.write_text("duration\nNaN\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"row 2"): list(load_csv(p,"duration"))
    def test_cli_gate_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            a,b,o=p/"a.csv",p/"b.csv",p/"out.json"
            a.write_text("frame_ms\n20\n",encoding="utf-8")
            b.write_text("frame_ms\n10\n",encoding="utf-8")
            args=[str(a),"--baseline",str(b),"--max-p99-regression-pct","10","--output",str(o)]
            self.assertEqual(main(args),1)
            self.assertFalse(json.loads(o.read_text())["passed"])
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args),2)
            self.assertFalse(json.loads(o.read_text())["passed"])
    def test_no_baseline_gate(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["missing.csv","--max-fps-drop-pct","10"]),2)
