import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import score  # noqa: E402

LABELS = json.loads((ROOT / "tests" / "eval" / "labels.json").read_text())
CASES = json.loads((ROOT / "tests" / "eval" / "cases.json").read_text())


def perfect_run():
    """A run that answers every case exactly as labeled ("*" filled with a guess)."""
    cases = []
    for c in LABELS["cases"]:
        offers = []
        for o in c.get("offers", []):
            o = {k: (None if v == "*" else v[0] if isinstance(v, list) and k != "states" else v)
                 for k, v in o.items()}
            o["fee"] = {k: (None if v == "*" else v) for k, v in (o.get("fee") or {}).items()}
            offers.append(o)
        act = c["action"][0] if isinstance(c["action"], list) else c["action"]
        cases.append({"id": c["id"], "action": act, "offers": offers})
    return {"cases": cases}


class ScoreTest(unittest.TestCase):
    def test_labels_and_cases_line_up(self):
        self.assertEqual([c["id"] for c in LABELS["cases"]], [c["id"] for c in CASES["cases"]])
        for c in CASES["cases"]:
            self.assertTrue({"id", "title"} <= set(c) <= {"id", "title", "url"})
            self.assertNotIn("offers", c)

    def test_perfect_run_scores_full_marks(self):
        s = score.score(perfect_run(), LABELS)
        self.assertEqual(s["actionRight"], s["cases"])
        self.assertEqual(s["fieldsRight"], s["fields"])
        self.assertEqual(s["misses"], [])
        self.assertGreaterEqual(s["kept"], 7)
        self.assertGreaterEqual(s["skipped"], 12)

    def test_wrong_numbers_and_actions_are_counted(self):
        run = perfect_run()
        by = {c["id"]: c for c in run["cases"]}
        by["netspend"]["offers"][0]["bonus"] = 100
        by["binance"]["action"] = "add"
        by["alliant"]["offers"][0]["needsVerification"] = False
        del by["keypoint"]["offers"][0]
        s = score.score(run, LABELS)
        self.assertEqual(s["actionRight"], s["cases"] - 1)
        self.assertEqual(s["skippedRight"], s["skipped"] - 1)
        text = "\n".join(s["misses"])
        self.assertIn("netspend: bonus", text)
        self.assertIn("alliant: needsVerification", text)
        self.assertIn("keypoint: missing an offer", text)

    def test_no_closing_fee_needs_no_window(self):
        w = {"fee": {"earlyCloseFee": 0, "earlyCloseDays": None}}
        for days in (0, None):
            self.assertEqual(score.compare(w, {"fee": {"earlyCloseFee": 0, "earlyCloseDays": days}})[2], [])
        self.assertTrue(score.compare(w, {"fee": {"earlyCloseFee": 0, "earlyCloseDays": 90}})[2])
        w = {"fee": {"earlyCloseFee": 25, "earlyCloseDays": 90}}
        self.assertTrue(score.compare(w, {"fee": {"earlyCloseFee": 25, "earlyCloseDays": 0}})[2])

    def test_names_match_loosely(self):
        self.assertTrue(score.same("institution", "Fifth Third", "Fifth Third Essential Checking"))
        self.assertTrue(score.same("institution", "U.S. Bank", "US Bank"))
        self.assertTrue(score.same("institution", "Alliant Credit Union", "Alliant"))
        self.assertFalse(score.same("institution", "Wells Fargo", "Citizens Bank"))

    def test_lists_accept_any_value(self):
        self.assertTrue(score.same("expires", ["2026-12-30", "2027-06-01"], "2027-06-01"))
        self.assertFalse(score.same("expires", ["2026-12-30", "2027-06-01"], "2027-01-01"))
        self.assertFalse(score.same("states", ["IN", "OH"], "IN"))

    def test_any_and_empty(self):
        self.assertTrue(score.same("bonus", "*", 12345))
        self.assertTrue(score.same("minBalance", None, ""))
        self.assertTrue(score.same("states", None, []))
        self.assertFalse(score.same("directDepositTotal", 0, None))


if __name__ == "__main__":
    unittest.main()
