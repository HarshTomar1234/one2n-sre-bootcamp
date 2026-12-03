from app import create_app


def test_healthcheck(client):
    response = client.get("/healthcheck")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_healthcheck_reports_unavailable_database(tmp_path):
    database = tmp_path / "missing-directory" / "students.db"
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}"})

    response = app.test_client().get("/healthcheck")
    assert response.status_code == 503
    assert response.json == {"status": "degraded", "database": "unavailable"}


def test_browser_docs_and_openapi_contract(client):
    guide = client.get("/")
    assert guide.status_code == 200
    assert b"/docs" in guide.data

    docs = client.get("/docs")
    assert docs.status_code == 200
    assert b"SwaggerUIBundle" in docs.data
    assert b"/openapi.yaml" in docs.data

    spec = client.get("/openapi.yaml")
    assert spec.status_code == 200
    assert b"openapi: 3.0.3" in spec.data
    assert b"StudentUpdate" in spec.data

    icon = client.get("/favicon.ico", follow_redirects=True)
    assert icon.status_code == 200
    assert b"<svg" in icon.data


def test_student_crud(client):
    created = client.post("/api/v1/students", json={"name": "Ada", "email": "ada@example.com", "age": 28})
    assert created.status_code == 201
    student_id = created.json["data"]["id"]

    listed = client.get("/api/v1/students")
    assert listed.status_code == 200
    assert len(listed.json["data"]) == 1

    updated = client.put(f"/api/v1/students/{student_id}", json={"age": 29})
    assert updated.status_code == 200
    assert updated.json["data"]["age"] == 29

    fetched = client.get(f"/api/v1/students/{student_id}")
    assert fetched.status_code == 200

    deleted = client.delete(f"/api/v1/students/{student_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/students/{student_id}").status_code == 404


def test_validation_and_duplicate_email(client):
    assert client.post("/api/v1/students", json={"name": "", "email": "bad", "age": 0}).status_code == 400
    payload = {"name": "Ada", "email": "ada@example.com", "age": 28}
    assert client.post("/api/v1/students", json=payload).status_code == 201
    assert client.post("/api/v1/students", json=payload).status_code == 409


def test_missing_student_and_wrong_method_return_json_errors(client):
    missing = client.get("/api/v1/students/999")
    assert missing.status_code == 404
    assert missing.json == {"error": "resource not found"}

    wrong_method = client.patch("/api/v1/students")
    assert wrong_method.status_code == 405
    assert wrong_method.json == {"error": "method not allowed"}


def test_optional_course_can_be_added_updated_and_cleared(client):
    created = client.post("/api/v1/students", json={"name": "Ada", "email": "ada@example.com", "age": 28, "course": "  Physics  "})
    assert created.status_code == 201
    student_id = created.json["data"]["id"]
    assert created.json["data"]["course"] == "Physics"

    updated = client.put(f"/api/v1/students/{student_id}", json={"course": "Mathematics"})
    assert updated.status_code == 200
    assert updated.json["data"]["course"] == "Mathematics"
    assert client.get(f"/api/v1/students/{student_id}").json["data"]["course"] == "Mathematics"

    cleared = client.put(f"/api/v1/students/{student_id}", json={"course": None})
    assert cleared.status_code == 200
    assert cleared.json["data"]["course"] is None
    assert client.put(f"/api/v1/students/{student_id}", json={"course": " "}).status_code == 400


def test_bulk_create_students(client):
    response = client.post("/api/v1/students/bulk", json={"students": [
        {"name": "Ada", "email": " Ada@Example.com ", "age": 28, "course": "Physics"},
        {"name": "Grace", "email": "grace@example.com", "age": 35},
    ]})
    assert response.status_code == 201
    assert response.json["count"] == 2
    assert [student["email"] for student in response.json["data"]] == ["ada@example.com", "grace@example.com"]
    assert [student["course"] for student in response.json["data"]] == ["Physics", None]
    listed = client.get("/api/v1/students")
    assert len(listed.json["data"]) == 2


def test_bulk_create_is_atomic_on_invalid_or_duplicate_records(client):
    existing = {"name": "Ada", "email": "ada@example.com", "age": 28}
    fresh = {"name": "Grace", "email": "grace@example.com", "age": 35}
    assert client.post("/api/v1/students", json=existing).status_code == 201

    invalid = client.post("/api/v1/students/bulk", json={"students": [fresh, {"name": "No Age", "email": "new@example.com"}]})
    assert invalid.status_code == 400
    assert "students[1]" in invalid.json["error"]

    duplicate_in_request = client.post("/api/v1/students/bulk", json={"students": [fresh, {"name": "Another Grace", "email": "GRACE@example.com", "age": 36}]})
    assert duplicate_in_request.status_code == 409

    duplicate_in_database = client.post("/api/v1/students/bulk", json={"students": [fresh, existing]})
    assert duplicate_in_database.status_code == 409
    assert duplicate_in_database.json["emails"] == ["ada@example.com"]
    assert [student["email"] for student in client.get("/api/v1/students").json["data"]] == ["ada@example.com"]


def test_bulk_create_requires_bounded_list(client):
    for body in ({}, {"students": []}, {"students": "not a list"}, {"students": [{}] * 101}):
        assert client.post("/api/v1/students/bulk", json=body).status_code == 400
