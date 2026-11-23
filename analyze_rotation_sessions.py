"""Compare within-session reaction times across spatial-rotation angles."""
import argparse
import csv
import sys
from pathlib import Path
from statistics import median

from analyze_trials import ANGLES, RELATIONS, read_session, summarize, threshold_value


def group_name(angle, relation):
    return f"{angle} deg / {relation}"


def analyze(paths, threshold, min_usable):
    conditions, pairs, comparisons = [], [], []
    paths = [path.resolve() for path in paths]
    if len(set(paths)) != len(paths):
        raise ValueError("Supply each session file only once.")

    for number, path in enumerate(paths, start=1):
        try:
            trials, mapping = read_session(path)
            if group_name(0, "same") not in trials:
                raise ValueError("Expected a spatial-rotation CSV.")
        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            raise ValueError(f"{path.name}: {error}") from error

        session = f"S{number:02d}"
        for relation in RELATIONS:
            scores = {}
            for angle in ANGLES:
                score = summarize(trials[group_name(angle, relation)], threshold)
                scores[angle] = score
                conditions.append({
                    "session": session, "key_mapping": mapping, "relation": relation, "angle_deg": angle,
                    "scored_trials": score["scored"], "accuracy_pct": score["accuracy_pct"],
                    "usable_rt_trials": score["usable"], "median_rt_ms": score["median_ms"],
                })
            baseline = scores[0]
            for angle in ANGLES[1:]:
                target = scores[angle]
                included = min(baseline["usable"], target["usable"]) >= min_usable
                pairs.append({
                    "session": session, "key_mapping": mapping, "relation": relation, "angle_deg": angle,
                    "baseline_usable": baseline["usable"], "angle_usable": target["usable"],
                    "included": included,
                    "difference_ms": target["median_ms"] - baseline["median_ms"] if included else None,
                })

    for relation in RELATIONS:
        for angle in ANGLES[1:]:
            differences = [
                pair["difference_ms"] for pair in pairs
                if pair["relation"] == relation and pair["angle_deg"] == angle and pair["included"]
            ]
            comparisons.append({
                "relation": relation, "angle_deg": angle, "sessions_total": len(paths),
                "sessions_included": len(differences), "sessions_excluded": len(paths) - len(differences),
                "median_difference_ms": median(differences) if differences else None,
            })
    return conditions, pairs, comparisons


def write_tables(directory, tables, input_files=()):
    names = ("session_conditions", "paired_sessions", "angle_comparisons")
    destinations = [(directory / f"{name}.csv").resolve() for name in names]
    if set(destinations).intersection(path.resolve() for path in input_files):
        raise ValueError("Choose an output directory that does not overwrite a session file.")
    directory.mkdir(parents=True, exist_ok=True)
    for destination, rows in zip(destinations, tables):
        with destination.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_files", nargs="+", type=Path, metavar="SESSION.csv")
    parser.add_argument("--threshold", default=100, type=threshold_value, metavar="MS")
    parser.add_argument("--min-usable", default=2, type=int, metavar="N")
    parser.add_argument("--output-dir", type=Path, help="Save condition, pair, and comparison CSVs.")
    args = parser.parse_args(argv)
    if args.min_usable < 1:
        parser.error("--min-usable must be positive.")

    try:
        tables = analyze(args.csv_files, args.threshold, args.min_usable)
        if args.output_dir:
            write_tables(args.output_dir, tables, args.csv_files)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Could not analyze sessions: {error}\n")

    print(f"Minimum RT: {args.threshold:g} ms | Usable trials required per condition: {args.min_usable}")
    for row in tables[2]:
        value = row["median_difference_ms"]
        effect = "n/a" if value is None else f"{value:+.1f} ms"
        print(f"{row['relation']:6} | {row['angle_deg']:3} deg minus 0 deg | "
              f"{row['sessions_included']}/{row['sessions_total']} paired sessions | median {effect}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
