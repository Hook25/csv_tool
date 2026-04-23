import argparse
import csv
import json
import sys
from contextlib import suppress
from functools import partial
from collections import defaultdict
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="csv_tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    concat = subparsers.add_parser("concat", help="Concatenate CSV files")
    concat.add_argument(
        "files", type=Path, nargs="+", help="CSV files to concatenate"
    )
    concat.add_argument(
        "-o", "--output", type=Path, help="Output file (default: stdout)"
    )

    json_translate = subparsers.add_parser(
        "json_translate", help="Convert a CSV file to a JSON array of objects"
    )
    json_translate.add_argument("file", type=Path, help="CSV file to convert")
    json_translate.add_argument(
        "-o", "--output", type=Path, help="Output file (default: stdout)"
    )

    return parser.parse_args()


def concat_command(files: list[Path], output: Path | None) -> None:
    rows = defaultdict(list)

    for path in files:
        with path.open() as f:
            reader = csv.reader(f)
            file_header = next(reader)
            file_header_set = set(file_header)
            extra_keys = file_header_set - rows.keys()
            for extra_key in extra_keys:
                # pad with nones if we are not in the first file
                try:
                    rows[extra_key] = [None] * len(
                        rows[next(iter(rows.keys()))]
                    )
                except StopIteration:
                    # first file
                    pass
            for line in reader:
                for key, value in zip(file_header, line):
                    rows[key].append(value)
                missing_keys = (
                    rows.keys() - file_header_set - {"__concat_source"}
                )
                for key in missing_keys:
                    rows[key].append(None)
                rows["__concat_source"].append(str(path.resolve()))

    out_ctx = partial(output.open, "w") if output else suppress
    with out_ctx() as f:
        out = f or sys.stdout
        writer = csv.writer(out)
        writer.writerow(rows.keys())
        writer.writerows(zip(*rows.values()))


def json_translate_command(file: Path, output: Path | None) -> None:
    with file.open() as f:
        reader = csv.DictReader(f)
        records = list(reader)

    out_ctx = partial(output.open, "w") if output else suppress
    with out_ctx() as f:
        out = f or sys.stdout
        json.dump(records, out)


def main():
    args = parse_args()
    if args.command == "concat":
        concat_command(args.files, args.output)
    elif args.command == "json_translate":
        json_translate_command(args.file, args.output)


if __name__ == "__main__":
    main()
