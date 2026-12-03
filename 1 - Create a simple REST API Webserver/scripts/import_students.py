"""Import students from CSV through the running REST API."""

import argparse
import csv
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def read_students(path):
    students = []
    seen_emails = set()
    duplicates = 0
    errors = []

    with Path(path).open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not {"name", "email", "age"}.issubset(reader.fieldnames):
            raise ValueError("CSV must have name,email,age columns")

        for row in reader:
            line_number = reader.line_num
            if None in row:
                errors.append(f"line {line_number}: too many columns; expected name,email,age")
                continue
            missing = [field for field in ("name", "email", "age") if row.get(field) is None or not row[field].strip()]
            if missing:
                errors.append(f"line {line_number}: missing {', '.join(missing)}")
                continue
            name = row["name"].strip()
            email = row["email"].strip().lower()
            try:
                age = int(row["age"].strip())
            except ValueError:
                errors.append(f"line {line_number}: age must be an integer")
                continue
            if "@" not in email:
                errors.append(f"line {line_number}: email must contain @")
                continue
            if not 1 <= age <= 150:
                errors.append(f"line {line_number}: age must be between 1 and 150")
                continue
            course = (row.get("course") or "").strip()
            if len(course) > 120:
                errors.append(f"line {line_number}: course must be at most 120 characters")
                continue
            if email in seen_emails:
                duplicates += 1
                continue
            seen_emails.add(email)
            student = {"name": name, "email": email, "age": age}
            if course:
                student["course"] = course
            students.append(student)

    if errors:
        raise ValueError("\n".join(errors))
    return students, duplicates


def api_json(url, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=data, headers={"Content-Type": "application/json"} if data else {}, method="POST" if data else "GET")
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"cannot reach API: {exc.reason}") from exc


def import_students(path, base_url, batch_size=100, dry_run=False):
    students, input_duplicates = read_students(path)
    endpoint = f"{base_url.rstrip('/')}/api/v1/students"
    existing = {item["email"].lower() for item in api_json(endpoint)["data"]}
    pending = [student for student in students if student["email"] not in existing]
    skipped_existing = len(students) - len(pending)

    if not dry_run:
        for start in range(0, len(pending), batch_size):
            api_json(f"{endpoint}/bulk", {"students": pending[start:start + batch_size]})

    return len(pending), skipped_existing, input_duplicates


def main():
    parser = argparse.ArgumentParser(description="Import students from CSV through the running API")
    parser.add_argument("csv_file", help="CSV file with name,email,age columns and optional course")
    parser.add_argument("--url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--batch-size", type=int, default=100, help="records per request, from 1 to 100")
    parser.add_argument("--dry-run", action="store_true", help="validate and count records without creating them")
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 100:
        parser.error("--batch-size must be from 1 to 100")

    try:
        count, existing, repeated = import_students(args.csv_file, args.url, args.batch_size, args.dry_run)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.exit(1, f"Import failed: {exc}\n")

    action = "Would create" if args.dry_run else "Created"
    print(f"{action} {count} students; skipped {existing} already in the database and {repeated} repeated CSV rows.")


if __name__ == "__main__":
    main()
