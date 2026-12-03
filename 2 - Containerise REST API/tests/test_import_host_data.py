import sqlite3

import pytest

import import_host_data


def create_host_database(path):
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, email TEXT, "
            "age INTEGER, course TEXT)"
        )
        connection.executemany(
            "INSERT INTO students (name, email, age, course) VALUES (?, ?, ?, ?)",
            [
                ("Ada", "ADA@example.com", 28, None),
                ("Grace", "grace@example.com", 35, "Physics"),
            ],
        )


def test_import_merges_without_overwriting_and_can_be_repeated(tmp_path, monkeypatch):
    database = tmp_path / "host.db"
    create_host_database(database)
    container_students = [{"email": "ada@example.com", "name": "Existing Ada"}]
    posted_batches = []

    def fake_api_json(url, payload=None):
        if payload is None:
            return {"data": container_students}
        posted_batches.append(payload["students"])
        container_students.extend(payload["students"])
        return {"count": len(payload["students"])}

    monkeypatch.setattr(import_host_data, "api_json", fake_api_json)

    assert import_host_data.import_host_students(database, "http://localhost:8000", dry_run=True) == (2, 1)
    assert posted_batches == []
    assert import_host_data.import_host_students(database, "http://localhost:8000") == (2, 1)
    assert posted_batches == [[{"name": "Grace", "email": "grace@example.com", "age": 35, "course": "Physics"}]]
    assert container_students[0]["name"] == "Existing Ada"
    assert import_host_data.import_host_students(database, "http://localhost:8000") == (2, 0)
    assert len(posted_batches) == 1


def test_missing_or_invalid_source_is_rejected_before_api_call(tmp_path, monkeypatch):
    database = tmp_path / "host.db"
    monkeypatch.setattr(import_host_data, "api_json", lambda *args, **kwargs: pytest.fail("API should not be called"))

    with pytest.raises(ValueError, match="does not exist"):
        import_host_data.import_host_students(database, "http://localhost:8000")
    assert not database.exists()

    create_host_database(database)
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE students SET age = 0 WHERE name = 'Grace'")
    with pytest.raises(ValueError, match="invalid age"):
        import_host_data.import_host_students(database, "http://localhost:8000")
