import unittest
from frameaudit import timeline
class TimelineTests(unittest.TestCase):
    def test_bins_cover_capture_exactly(self):
        r=timeline([10,30,20,5,40],16,2)
        self.assertEqual([(x["first_frame"],x["last_frame"],x["over_count"]) for x in r],[(1,2,1),(3,5,2)])
        self.assertEqual([x["peak_ms"] for x in r],[30,40])
        self.assertEqual([x["start_ms"] for x in r],[0,40])
        self.assertEqual([x["duration_ms"] for x in r],[40,65])
    def test_no_empty_bins_and_bounds(self):
        self.assertEqual(len(timeline([10,20],16,100)),2)
        for bins in (0,401,True,1.5):
            with self.assertRaises(ValueError):timeline([10],16,bins)
        for budget in (0,float("inf"),True):
            with self.assertRaises(ValueError):timeline([10],budget,2)
        with self.assertRaises(ValueError):timeline([],16,2)

    def test_report_cli_and_no_overwrite(self):
        from report_html import make_report
        import subprocess,sys,tempfile
        from pathlib import Path
        html=make_report(iter([10,20]),iter([10,10]),16,2)
        self.assertIn("+50.00 pp",html)
        self.assertIn("Candidate detail",html)
        self.assertNotIn("<script",html)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"report.html"
            args=[sys.executable,"report_html.py","examples/candidate.csv","--baseline","examples/baseline.csv","--output",str(out)]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,0)
            original=out.read_bytes()
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
            self.assertEqual(out.read_bytes(),original)
