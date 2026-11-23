"""Summarize a single Reaction Time Lab CSV with Python's standard library."""

import argparse
import csv
import math
import statistics
import sys
from pathlib import Path

SHAPES = ("circle", "square")
RELATIONS = ("same", "mirror")
ANGLES = (0, 90, 180)
OUTCOMES = {"correct", "incorrect", "timeout", "interrupted"}
COLUMNS = {"trial", "condition", "outcome", "reaction_ms", "valid_for_rt"}


def read_session(path):
    mapping = None
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if not COLUMNS.issubset(reader.fieldnames or ()):
            raise ValueError("Expected a Reaction Time Lab CSV with trial-level fields.")
        rotation = "angle_deg" in reader.fieldnames
        has_mapping = "key_mapping" in reader.fieldnames
        if has_mapping and (not rotation or "expected_key" not in reader.fieldnames):
            raise ValueError("A key mapping requires rotation data and expected_key.")
        groups = (f"{angle} deg / {relation}" for angle in ANGLES for relation in RELATIONS) if rotation else SHAPES
        trials = dict((group, []) for group in groups)
        for row in reader:
            try:
                number = int(row["trial"])
                shape, outcome = row["condition"], row["outcome"]
                group = f"{int(row['angle_deg'])} deg / {shape}" if rotation else shape
                flag = row["valid_for_rt"]
                latency = None if row["reaction_ms"] == "" else float(row["reaction_ms"])
                if None in row or any(row[field] is None for field in COLUMNS):
                    raise ValueError("Malformed row.")
                if number < 1 or number in seen:
                    raise ValueError("Trial IDs must be positive and unique within a session.")
                if group not in trials or outcome not in OUTCOMES or flag not in {"0", "1"}:
                    raise ValueError("Unknown condition, angle, outcome, or eligibility flag.")
                if has_mapping:
                    current = row["key_mapping"]
                    if current not in {"same_f", "same_j"} or mapping not in {None, current}:
                        raise ValueError("Expected one consistent key mapping within the session.")
                    mapping = current
                    same = "F" if mapping == "same_f" else "J"
                    expected = same if shape == "same" else ("J" if same == "F" else "F")
                    if row["expected_key"] != expected:
                        raise ValueError("expected_key does not match key_mapping.")
                if (outcome in {"correct", "incorrect"}) != (latency is not None):
                    raise ValueError("Reaction time must be present only for key responses.")
                if latency is not None and (not math.isfinite(latency) or latency < 0):
                    raise ValueError("Reaction time must be finite and nonnegative.")
                if flag == "1" and (outcome != "correct" or latency < 100):
                    raise ValueError("An eligible response must be correct and at least 100 ms.")
            except (TypeError, ValueError) as error:
                raise ValueError(f"Line {reader.line_num}: {error}") from error
            seen.add(number)
            trials[group].append((outcome, latency, flag == "1"))
    if not seen:
        raise ValueError("The CSV contains no trials.")
    return trials, (mapping or "legacy_same_f") if rotation else None


def read_trials(path):
    return read_session(path)[0]


def summarize(rows, threshold):
    scored = sum(outcome != "interrupted" for outcome, _, _ in rows)
    correct = sum(outcome == "correct" for outcome, _, _ in rows)
    timeouts = sum(outcome == "timeout" for outcome, _, _ in rows)
    # At 100 ms, preserve the eligibility decision made before browser rounding.
    latencies = [
        latency
        for outcome, latency, eligible in rows
        if outcome == "correct" and (eligible if threshold == 100 else latency >= threshold)
    ]
    return {
        "scored": scored,
        "correct": correct,
        "timeouts": timeouts,
        "interrupted": len(rows) - scored,
        "accuracy_pct": 100 * correct / scored if scored else None,
        "usable": len(latencies),
        "median_ms": statistics.median(latencies) if latencies else None,
    }


def threshold_value(text):
    try:
        number = float(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use a numeric threshold in milliseconds.") from error
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("Use a finite, nonnegative threshold.")
    return number


def format_value(value, suffix=""):
    return "n/a" if value is None else f"{value:.1f}{suffix}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--threshold", type=threshold_value, action="append", metavar="MS",
                        help="Minimum correct RT. Repeat to compare thresholds (default: 100 and 150).")
    args = parser.parse_args(argv)

    try:
        trials = read_trials(args.csv_path)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        parser.exit(2, f"Could not analyze CSV: {error}\n")

    width = max(len("Condition"), max(map(len, trials)))
    print(f"Threshold | {'Condition':<{width}} | Scored | Correct | Timeouts | Interrupted | Accuracy | Usable RT | Median RT")
    for threshold in dict.fromkeys(args.threshold or [100, 150]):
        for group, records in trials.items():
            row = summarize(records, threshold)
            print(
                f"{threshold:>6g} ms | {group:<{width}} | {row['scored']:>6} | {row['correct']:>7} | "
                f"{row['timeouts']:>8} | {row['interrupted']:>11} | "
                f"{format_value(row['accuracy_pct'], '%'):>8} | {row['usable']:>9} | "
                f"{format_value(row['median_ms'], ' ms'):>9}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
