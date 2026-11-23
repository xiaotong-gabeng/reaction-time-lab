import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from analyze_trials import read_session, read_trials, summarize

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples" / "simulated-trials.csv"


class TrialAnalysisTests(unittest.TestCase):
    def test_sample_matches_browser_summary_and_thresholds(self):
        trials = read_trials(SAMPLE)
        circle = summarize(trials["circle"], 100)
        self.assertEqual((circle["scored"], circle["correct"], circle["timeouts"]), (12, 10, 1))
        self.assertAlmostEqual(circle["accuracy_pct"], 83.33333333333333)
        self.assertEqual((circle["usable"], circle["median_ms"]), (9, 319))
        square = summarize(trials["square"], 100)
        self.assertEqual((square["scored"], square["interrupted"], square["accuracy_pct"]), (11, 1, 100))
        self.assertEqual((square["usable"], square["median_ms"]), (11, 334))
        for shape in trials:
            self.assertEqual(summarize(trials[shape], 100), summarize(trials[shape], 150))

    def test_threshold_excludes_a_synthetic_fast_response(self):
        source = SAMPLE.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            edited = Path(directory) / "modified.csv"
            edited.write_text(source.replace(",F,F,285,correct,1,1", ",F,F,120,correct,1,1"),
                              encoding="utf-8")
            circle = read_trials(edited)["circle"]
            self.assertEqual((summarize(circle, 100)["usable"], summarize(circle, 100)["median_ms"]), (9, 319))
            self.assertEqual((summarize(circle, 150)["usable"], summarize(circle, 150)["median_ms"]), (8, 321.5))

    def test_preserves_unrounded_browser_flag_and_handles_no_valid_responses(self):
        rounded_up = [("correct", 100.0, False), ("interrupted", None, False)]
        summary = summarize(rounded_up, 100)
        self.assertEqual((summary["usable"], summary["median_ms"], summary["accuracy_pct"]), (0, None, 100))
        self.assertIsNone(summarize([("interrupted", None, False)], 100)["accuracy_pct"])

    def test_key_mapping_reversal_and_mixed_rows(self):
        source = ROOT / "examples" / "simulated-rotation.csv"
        with source.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            fields = reader.fieldnames + ["key_mapping"]
            rows = list(reader)
        swapped = {"F": "J", "J": "F", "": ""}
        for row in rows:
            row["key_mapping"] = "same_j"
            row["expected_key"] = swapped[row["expected_key"]]
            row["response_key"] = swapped[row["response_key"]]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.csv"
            def save():
                with path.open("w", newline="", encoding="utf-8") as file:
                    writer = csv.DictWriter(file, fieldnames=fields)
                    writer.writeheader()
                    writer.writerows(rows)
            save()
            parsed, mapping = read_session(path)
            self.assertEqual(mapping, "same_j")
            self.assertEqual(parsed, read_trials(source))
            rows[-1]["key_mapping"] = "same_f"
            save()
            with self.assertRaisesRegex(ValueError, "consistent key mapping"):
                read_session(path)

    def test_rotation_sample_keeps_each_angle_and_relation_separate(self):
        trials = read_trials(ROOT / "examples" / "simulated-rotation.csv")
        self.assertEqual(len(trials), 6)
        self.assertTrue(all(len(rows) == 4 for rows in trials.values()))
        self.assertEqual(summarize(trials["90 deg / mirror"], 100)["timeouts"], 1)
        same = summarize(trials["180 deg / same"], 100)
        self.assertEqual((same["scored"], same["interrupted"]), (3, 1))

    def test_command_line_outputs_and_rejects_invalid_threshold(self):
        command = [sys.executable, str(ROOT / "analyze_trials.py"), str(SAMPLE)]
        valid = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertIn("319.0 ms", valid.stdout)
        self.assertIn("334.0 ms", valid.stdout)
        invalid = subprocess.run(command + ["--threshold", "NaN"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("finite, nonnegative threshold", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
