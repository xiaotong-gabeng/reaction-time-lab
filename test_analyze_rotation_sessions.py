import tempfile
import unittest
from pathlib import Path

from analyze_rotation_sessions import analyze, write_tables

ROOT = Path(__file__).resolve().parent
SESSIONS = sorted((ROOT / "examples" / "rotation-sessions").glob("*.csv"))


class RotationSessionsTests(unittest.TestCase):
    def test_pairing_excludes_only_the_affected_comparison(self):
        _, pairs, comparisons = analyze(SESSIONS, 100, 2)
        self.assertEqual(len(pairs), 12)
        self.assertEqual([row["sessions_included"] for row in comparisons], [3, 3, 3, 2])
        for pair in pairs:
            if not pair["included"]:
                self.assertEqual((pair["session"], pair["relation"], pair["angle_deg"]), ("S03", "mirror", 180))
                self.assertIsNone(pair["difference_ms"])

    def test_paired_median_uses_differences_not_trial_pooling(self):
        _, pairs, comparisons = analyze(SESSIONS, 100, 2)
        differences = [row["difference_ms"] for row in pairs if row["relation"] == "same" and row["angle_deg"] == 90]
        self.assertEqual(differences, [37.0, 80.0, 10.0])
        self.assertEqual(comparisons[0]["median_difference_ms"], 37.0)

    def test_no_eligible_pairs_and_csv_output(self):
        tables = analyze(SESSIONS, 100, 5)
        self.assertTrue(all(row["median_difference_ms"] is None for row in tables[2]))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            write_tables(path, tables)
            self.assertEqual(len(list(path.glob("*.csv"))), 3)
            with self.assertRaisesRegex(ValueError, "overwrite a session file"):
                write_tables(path, tables, [path / "session_conditions.csv"])

    def test_duplicate_file_and_wrong_task_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "only once"):
            analyze([SESSIONS[0], SESSIONS[0]], 100, 2)
        with self.assertRaisesRegex(ValueError, "spatial-rotation"):
            analyze([ROOT / "examples" / "simulated-trials.csv"], 100, 2)


if __name__ == "__main__":
    unittest.main()
