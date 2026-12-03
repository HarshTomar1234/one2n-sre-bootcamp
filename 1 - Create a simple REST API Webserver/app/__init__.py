import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, redirect, render_template, send_file, url_for
from flask.logging import default_handler
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()


class JsonLogFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        for key in ("student_id", "count"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///students.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    configure_logging(app)
    db.init_app(app)
    migrate.init_app(app, db)

    from app.api import api_bp
    from app.health import health_bp

    app.register_blueprint(api_bp, url_prefix="/api/v1")
    app.register_blueprint(health_bp)

    @app.get("/")
    def index():
        return render_template("docs.html")

    @app.get("/docs")
    def docs():
        return render_template("swagger.html")

    @app.get("/openapi.yaml")
    def openapi_spec():
        return send_file(Path(app.root_path).parent / "openapi.yaml", mimetype="application/yaml")

    @app.get("/favicon.ico")
    def favicon():
        return redirect(url_for("static", filename="favicon.svg"))

    @app.errorhandler(404)
    def not_found(_error):
        return {"error": "resource not found"}, 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return {"error": "method not allowed"}, 405

    return app


def configure_logging(app):
    logger = app.logger
    if default_handler in logger.handlers:
        logger.removeHandler(default_handler)
    for existing in list(logger.handlers):
        if getattr(existing, "student_api_stdout", False):
            logger.removeHandler(existing)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())
    handler.student_api_stdout = True
    logger.addHandler(handler)
    logger.propagate = False
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
