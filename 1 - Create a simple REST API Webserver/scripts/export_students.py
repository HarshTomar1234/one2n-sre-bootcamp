"""Export the running REST API's current students to an import-compatible CSV."""

import argparse
import csv
import os
import tempfile
from pathlib import Path

from scripts.import_students import api_json


def export_students(path, base_url):
    endpoint = f"{base_url.rstrip('/')}/api/v1/students"
    students = api_json(endpoint)["data"]
    if not isinstance(students, list):
        raise ValueError("API response has no student list")

    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", newline="", encoding="utf-8", dir=destination.parent, prefix=f".{destination.name}.", delete=False) as file:
            temporary = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=("name", "email", "age", "course"))
            writer.writeheader()
            for student in students:
                writer.writerow({field: student.get(field) for field in ("name", "email", "age", "course")})
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

    return len(students)


def main():
    parser = argparse.ArgumentParser(description="Export all current students from the running API to CSV")
    parser.add_argument("csv_file", help="destination CSV; existing contents will be replaced")
    parser.add_argument("--url", default="http://localhost:8000", help="API base URL")
    args = parser.parse_args()

    try:
        count = export_students(args.csv_file, args.url)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")
    print(f"Exported {count} students to {args.csv_file}.")


if __name__ == "__main__":
    main()
