"""Add nullable profile fields to users.

Revision ID: c3d5a91b7e42
Revises: a8b5af26797b
Create Date: 2026-11-30
"""
from alembic import op
import sqlalchemy as sa


revision = "c3d5a91b7e42"
down_revision = "a8b5af26797b"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("profile_photo", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("gender", sa.String(length=32), nullable=True))
    op.add_column("users", sa.Column("date_of_birth", sa.Date(), nullable=True))
    op.add_column("users", sa.Column("address", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("city", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("state", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("pincode", sa.String(length=12), nullable=True))


def downgrade():
    op.drop_column("users", "pincode")
    op.drop_column("users", "state")
    op.drop_column("users", "city")
    op.drop_column("users", "address")
    op.drop_column("users", "date_of_birth")
    op.drop_column("users", "gender")
    op.drop_column("users", "profile_photo")
