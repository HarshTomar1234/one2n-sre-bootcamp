import json

from app import create_app


def test_logging_writes_to_stdout_and_respects_log_level(capsys, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})

    app.logger.info("hidden_event")
    app.logger.warning("visible_event")

    output = capsys.readouterr()
    event = json.loads(output.out)
    assert event["level"] == "WARNING"
    assert event["event"] == "visible_event"
    assert "timestamp" in event
    assert "hidden_event" not in output.out
    assert output.err == ""
