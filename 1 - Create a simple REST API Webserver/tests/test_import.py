import csv

import pytest

from scripts import export_students as exporter
from scripts import import_students as importer


def test_csv_import_skips_existing_and_repeated_emails(client, monkeypatch, tmp_path):
    client.post("/api/v1/students", json={"name": "Ada", "email": "ada@example.com", "age": 28})
    csv_file = tmp_path / "students.csv"
    csv_file.write_text(
        "name,email,age\n"
        "Ada,ADA@example.com,28\n"
        "Grace,grace@example.com,35\n"
        "Lin,lin@example.com,31\n"
        "Grace Again,GRACE@example.com,36\n",
        encoding="utf-8",
    )
    posted_batches = []

    def api_json(url, payload=None):
        if payload is None:
            response = client.get("/api/v1/students")
        else:
            posted_batches.append(payload)
            response = client.post("/api/v1/students/bulk", json=payload)
        assert response.status_code in (200, 201)
        return response.json

    monkeypatch.setattr(importer, "api_json", api_json)
    assert importer.import_students(csv_file, "http://example.test", batch_size=1) == (2, 1, 1)
    assert len(posted_batches) == 2
    assert [student["email"] for student in client.get("/api/v1/students").json["data"]] == [
        "ada@example.com", "grace@example.com", "lin@example.com"
    ]

    assert importer.import_students(csv_file, "http://example.test", batch_size=1) == (0, 3, 1)
    assert len(posted_batches) == 2


def test_csv_import_validates_entire_file_before_api_request(monkeypatch, tmp_path):
    csv_file = tmp_path / "students.csv"
    csv_file.write_text("name,email,age\nGrace,grace@example.com,35\nBad,bad@example.com,abc\n", encoding="utf-8")
    monkeypatch.setattr(importer, "api_json", lambda *args, **kwargs: pytest.fail("API should not be called"))

    with pytest.raises(ValueError, match="line 3: age must be an integer"):
        importer.import_students(csv_file, "http://example.test")


def test_csv_import_reports_every_invalid_row(tmp_path):
    csv_file = tmp_path / "students.csv"
    csv_file.write_text(
        "name,email,age\n"
        "Grace,grace@example.com,35\n"
        "Brad Pitt,bradpitt.gmail.com,42\n"
        "Andrew,andrew@example.com\n"
        "Freddy,freddy@example.com\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError) as exc:
        importer.read_students(csv_file)
    assert str(exc.value).splitlines() == [
        "line 3: email must contain @",
        "line 4: missing age",
        "line 5: missing age",
    ]


def test_export_includes_existing_students_and_remains_import_compatible(client, monkeypatch, tmp_path):
    client.post("/api/v1/students", json={"name": "Ada", "email": "ada@example.com", "age": 28})
    csv_file = tmp_path / "students.csv"
    csv_file.write_text("outdated content\n", encoding="utf-8")

    def api_json(url, payload=None):
        response = client.get("/api/v1/students") if payload is None else client.post("/api/v1/students/bulk", json=payload)
        assert response.status_code in (200, 201)
        return response.json

    monkeypatch.setattr(exporter, "api_json", api_json)
    monkeypatch.setattr(importer, "api_json", api_json)
    assert exporter.export_students(csv_file, "http://example.test") == 1
    with csv_file.open(newline="", encoding="utf-8") as file:
        assert list(csv.DictReader(file)) == [{"name": "Ada", "email": "ada@example.com", "age": "28", "course": ""}]

    with csv_file.open("a", encoding="utf-8") as file:
        file.write("Grace,grace@example.com,35,Physics\n")
    assert importer.import_students(csv_file, "http://example.test") == (1, 1, 0)
    assert client.get("/api/v1/students/2").json["data"]["course"] == "Physics"
    assert exporter.export_students(csv_file, "http://example.test") == 2
    with csv_file.open(newline="", encoding="utf-8") as file:
        assert [(row["name"], row["course"]) for row in csv.DictReader(file)] == [("Ada", ""), ("Grace", "Physics")]


def test_import_accepts_optional_course_column(tmp_path):
    csv_file = tmp_path / "students.csv"
    csv_file.write_text("name,email,age,course\nAda,ada@example.com,28\nGrace,grace@example.com,35,Physics\n", encoding="utf-8")
    students, duplicates = importer.read_students(csv_file)
    assert duplicates == 0
    assert students == [
        {"name": "Ada", "email": "ada@example.com", "age": 28},
        {"name": "Grace", "email": "grace@example.com", "age": 35, "course": "Physics"},
    ]
