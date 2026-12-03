"""Copy student fields from the host SQLite database through the running API."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def read_host_students(database_path):
    database = Path(database_path).expanduser().resolve()
    if not database.is_file():
        raise ValueError(f"host database does not exist: {database}")

    try:
        with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT id, name, email, age, course FROM students ORDER BY id"
            ).fetchall()
    except sqlite3.Error as exc:
        raise ValueError(f"cannot read students from {database}: {exc}") from exc

    students = []
    seen_emails = set()
    for row in rows:
        student_id = row["id"]
        name = row["name"]
        email = row["email"]
        age = row["age"]
        course = row["course"]

        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"host student {student_id}: invalid name")
        if not isinstance(email, str) or "@" not in email:
            raise ValueError(f"host student {student_id}: invalid email")
        if not isinstance(age, int) or not 1 <= age <= 150:
            raise ValueError(f"host student {student_id}: invalid age")
        if course is not None and (
            not isinstance(course, str) or not 1 <= len(course.strip()) <= 120
        ):
            raise ValueError(f"host student {student_id}: invalid course")

        normalized_email = email.strip().lower()
        if normalized_email in seen_emails:
            raise ValueError(f"host student {student_id}: duplicate email after normalization")
        seen_emails.add(normalized_email)

        student = {"name": name.strip(), "email": normalized_email, "age": age}
        if course is not None:
            student["course"] = course.strip()
        students.append(student)

    return students


def api_json(url, payload=None):
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"} if body is not None else {},
        method="POST" if body is not None else "GET",
    )
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"cannot reach the container API: {exc.reason}") from exc


def import_host_students(database_path, base_url, dry_run=False):
    students = read_host_students(database_path)
    endpoint = f"{base_url.rstrip('/')}/api/v1/students"
    response = api_json(endpoint)
    existing = response.get("data") if isinstance(response, dict) else None
    if not isinstance(existing, list):
        raise RuntimeError("API response has no student list")

    existing_emails = {student["email"].strip().lower() for student in existing}
    pending = [student for student in students if student["email"] not in existing_emails]

    if not dry_run:
        for start in range(0, len(pending), 100):
            batch = pending[start:start + 100]
            result = api_json(f"{endpoint}/bulk", {"students": batch})
            if not isinstance(result, dict) or result.get("count") != len(batch):
                raise RuntimeError("API response did not confirm the full batch")

    return len(students), len(pending)


def main():
    parser = argparse.ArgumentParser(
        description="Import host SQLite students into the running container through its API"
    )
    parser.add_argument("--db", required=True, help="path to the Exercise 1 SQLite database")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="container API base URL")
    parser.add_argument("--dry-run", action="store_true", help="preview without creating records")
    args = parser.parse_args()

    try:
        total, new = import_host_students(args.db, args.url, args.dry_run)
    except (ValueError, RuntimeError, KeyError, OSError) as exc:
        parser.exit(1, f"Import failed: {exc}\n")

    action = "Would import" if args.dry_run else "Imported"
    print(f"{action} {new} students; skipped {total - new} emails already in the container.")


if __name__ == "__main__":
    main()
