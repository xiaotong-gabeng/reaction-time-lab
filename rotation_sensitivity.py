"""Compare spatial-rotation results across six trial-inclusion rules."""
import argparse
import csv
from pathlib import Path

from analyze_rotation_sessions import analyze


def sensitivity(paths):
    rows = []
    for threshold in (100, 150):
        for minimum in (2, 3, 4):
            _, _, comparisons = analyze(paths, threshold, minimum)
            rows.extend({
                "minimum_rt_ms": threshold,
                "minimum_trials_per_condition": minimum,
                **comparison,
            } for comparison in comparisons)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_files", nargs="+", type=Path, metavar="SESSION.csv")
    parser.add_argument("--output", type=Path, required=True, help="Write the comparison table as CSV.")
    args = parser.parse_args(argv)

    try:
        if args.output.resolve() in {path.resolve() for path in args.csv_files}:
            raise ValueError("Choose an output path that does not overwrite a session file.")
        rows = sensitivity(args.csv_files)
        with args.output.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Could not compare inclusion rules: {error}\n")

    print(f"Wrote {len(rows)} comparisons to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
