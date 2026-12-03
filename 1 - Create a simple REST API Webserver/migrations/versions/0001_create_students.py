"""create students table

Revision ID: 0001_create_students
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_create_students"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_students_email", "students", ["email"], unique=True)


def downgrade():
    op.drop_index("ix_students_email", table_name="students")
    op.drop_table("students")
