from alembic import context
from flask import current_app

from app import db
from app.models import Student  # noqa: F401

target_metadata = db.metadata


def get_url():
    return current_app.extensions["migrate"].db.engine.url.render_as_string(hide_password=False)


def run_migrations_offline():
    context.configure(url=get_url(), target_metadata=target_metadata, literal_binds=True, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    with current_app.app_context():
        connectable = current_app.extensions["migrate"].db.engine
        with connectable.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
            with context.begin_transaction():
                context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
