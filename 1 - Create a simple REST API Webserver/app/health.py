from flask import Blueprint, current_app
from sqlalchemy import text

from app import db

health_bp = Blueprint("health", __name__)


@health_bp.get("/healthcheck")
def healthcheck():
    try:
        db.session.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}, 200
    except Exception:
        current_app.logger.exception("healthcheck_database_failed")
        return {"status": "degraded", "database": "unavailable"}, 503
