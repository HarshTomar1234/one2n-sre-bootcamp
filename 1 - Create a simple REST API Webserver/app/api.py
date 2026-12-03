from flask import Blueprint, current_app, request
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Student

api_bp = Blueprint("api", __name__)


def validate_student_payload(payload, partial=False):
    if not isinstance(payload, dict):
        return "request body must be a JSON object"
    required = {"name", "email", "age"} if not partial else set(payload)
    missing = {field for field in required if field not in payload}
    if missing:
        return f"missing required fields: {', '.join(sorted(missing))}"
    if "name" in payload and (not isinstance(payload["name"], str) or not payload["name"].strip()):
        return "name must be a non-empty string"
    if "email" in payload and (not isinstance(payload["email"], str) or "@" not in payload["email"]):
        return "email must be a valid email address"
    if "age" in payload and (not isinstance(payload["age"], int) or isinstance(payload["age"], bool) or not 1 <= payload["age"] <= 150):
        return "age must be an integer between 1 and 150"
    if "course" in payload and payload["course"] is not None:
        if not isinstance(payload["course"], str) or not 1 <= len(payload["course"].strip()) <= 120:
            return "course must be a non-empty string of at most 120 characters or null"
    return None


@api_bp.get("/students")
def list_students():
    students = Student.query.order_by(Student.id).all()
    return {"data": [student.to_dict() for student in students]}, 200


@api_bp.post("/students")
def create_student():
    payload = request.get_json(silent=True)
    error = validate_student_payload(payload)
    if error:
        return {"error": error}, 400

    course = payload.get("course")
    student = Student(name=payload["name"].strip(), email=payload["email"].strip().lower(), age=payload["age"], course=course.strip() if course is not None else None)
    db.session.add(student)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "a student with this email already exists"}, 409
    current_app.logger.info("student_created", extra={"student_id": student.id})
    return {"data": student.to_dict()}, 201


@api_bp.post("/students/bulk")
def create_students_bulk():
    payload = request.get_json(silent=True)
    items = payload.get("students") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        return {"error": "students must be a list of 1 to 100 records"}, 400

    students = []
    emails = set()
    for index, item in enumerate(items):
        error = validate_student_payload(item)
        if error:
            return {"error": f"students[{index}]: {error}"}, 400

        email = item["email"].strip().lower()
        if email in emails:
            return {"error": f"students[{index}]: duplicate email in request"}, 409
        emails.add(email)
        course = item.get("course")
        students.append(Student(name=item["name"].strip(), email=email, age=item["age"], course=course.strip() if course is not None else None))

    existing_emails = db.session.query(Student.email).filter(Student.email.in_(emails)).all()
    if existing_emails:
        return {"error": "student emails already exist", "emails": sorted(email for (email,) in existing_emails)}, 409

    db.session.add_all(students)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "one or more student emails already exist"}, 409

    current_app.logger.info("students_created", extra={"count": len(students)})
    return {"data": [student.to_dict() for student in students], "count": len(students)}, 201


@api_bp.get("/students/<int:student_id>")
def get_student(student_id):
    student = db.get_or_404(Student, student_id)
    return {"data": student.to_dict()}, 200


@api_bp.put("/students/<int:student_id>")
def update_student(student_id):
    student = db.get_or_404(Student, student_id)
    payload = request.get_json(silent=True)
    error = validate_student_payload(payload, partial=True)
    if error:
        return {"error": error}, 400
    for field in ("name", "email", "age", "course"):
        if field in payload:
            value = payload[field]
            if field == "email":
                value = value.strip().lower()
            elif field in ("name", "course") and value is not None:
                value = value.strip()
            setattr(student, field, value)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {"error": "a student with this email already exists"}, 409
    current_app.logger.info("student_updated", extra={"student_id": student.id})
    return {"data": student.to_dict()}, 200


@api_bp.delete("/students/<int:student_id>")
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    db.session.delete(student)
    db.session.commit()
    current_app.logger.info("student_deleted", extra={"student_id": student_id})
    return "", 204
