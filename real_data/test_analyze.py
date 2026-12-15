import os
import unittest
from datetime import datetime
from pathlib import Path

from analyze import HEADER, audit_rows, read_workbook, render, verify_hash


def fixture():
    return [HEADER, ("P06", "Road", 100, datetime(2020, 1, 1), 50, 30, 40, 50, 30, 40, .75, .6),
            ("P06", "Road", 100, datetime(2020, 2, 1), 100, 90, 95, 50, 60, 55, 90 / 95, .9)]


class ControlsTests(unittest.TestCase):
    def test_increments_and_ratios_reconcile(self):
        report = audit_rows(fixture())
        first = report["months"][0]
        self.assertEqual((first["spendGap"], first["costVariance"], first["scheduleVariance"]), (-10, -10, -20))
        self.assertEqual(first["cpi"], .75)
        self.assertEqual(report["audit"]["finalPvMinusBac"], 0)

    def test_wrong_increment_fails_closed(self):
        rows = fixture()
        row = list(rows[-1])
        row[9] = 50
        rows[-1] = tuple(row)
        with self.assertRaisesRegex(ValueError, "increments"):
            audit_rows(rows)

    def test_bad_ratio_fails_closed(self):
        rows = fixture()
        row = list(rows[-1])
        row[10] = .123
        rows[-1] = tuple(row)
        with self.assertRaisesRegex(ValueError, "ratio"):
            audit_rows(rows)

    def test_wrong_workbook_bytes_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            read_workbook(b"<html>not an archive</html>")

    def test_wrong_bac_fails_closed(self):
        rows = [r if i == 0 else (*r[:2], 110, *r[3:]) for i,r in enumerate(fixture())]
        with self.assertRaisesRegex(ValueError, "BAC"):
            audit_rows(rows)

    def test_duplicate_period_fails_closed(self):
        rows = fixture()
        rows[-1] = (*rows[-1][:3], rows[1][3], *rows[-1][4:])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit_rows(rows)

    def test_user_text_is_escaped_in_json_script(self):
        html = render({"name": "</script>"}, "<script>__PROJECT_DATA__</script>")
        self.assertNotIn('"</script>"',html)
        self.assertIn(r'\u003c/script>', html)


@unittest.skipUnless(os.environ.get("CONTROLS_ARCHIVE"), "Optional pinned-source integration test")
class SourceTests(unittest.TestCase):
    def test_monthly_p06_evidence(self):
        report = audit_rows(read_workbook(Path(os.environ["CONTROLS_ARCHIVE"]).read_bytes()))
        self.assertEqual(report["audit"]["sourcePanelRows"],76)
        months = report["months"]
        self.assertEqual(len(months),14)
        self.assertEqual((months[0]["period"],months[-1]["period"]),("2011-10","2012-11"))
        row=next(x for x in months if x["period"]=="2012-05")
        self.assertAlmostEqual(row["pv"],1_937_707.82,places=2)
        self.assertAlmostEqual(row["ev"],1_090_502.95,places=2)
        self.assertAlmostEqual(row["ac"],1_542_416.82,places=2)
        self.assertAlmostEqual(row["costVariance"],-451_913.87,places=2)
        self.assertAlmostEqual(row["scheduleVariance"],-847_204.87,places=2)
