from pathlib import Path

from flask_migrate import upgrade
from sqlalchemy import text

from app import create_app, db


def test_migrations_build_schema_and_preserve_existing_student(tmp_path):
    database = tmp_path / "students.db"
    migrations = Path(__file__).resolve().parents[1] / "migrations"
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}"})

    with app.app_context():
        upgrade(directory=str(migrations), revision="0001_create_students")
        db.session.execute(text(
            "INSERT INTO students (name, email, age, created_at, updated_at) "
            "VALUES ('Ada', 'ada@example.com', 28, '2026-01-01', '2026-01-01')"
        ))
        db.session.commit()

        upgrade(directory=str(migrations))
        row = db.session.execute(text("SELECT name, age, course FROM students WHERE email = 'ada@example.com'")).one()
        assert tuple(row) == ("Ada", 28, None)
