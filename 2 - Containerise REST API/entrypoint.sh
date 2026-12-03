#!/bin/sh
set -eu

# The local SQLite volume starts empty, so apply versioned schema changes first.
python -m flask --app app.py db upgrade

# Preserve signals and the exit status of the Gunicorn server.
exec "$@"
