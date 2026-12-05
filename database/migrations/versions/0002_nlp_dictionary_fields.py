"""Add pronunciation dictionary metadata, context, and project override fields

Revision ID: 0002_nlp_dictionary_fields
Revises: 0001_initial_schema
Create Date: 2026-12-05 17:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_nlp_dictionary_fields"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "pronunciation_rules",
        sa.Column("category", sa.String(length=60), nullable=False, server_default="umum"),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column("source", sa.String(length=60), nullable=False, server_default="manual"),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column(
            "verification_status", sa.String(length=40), nullable=False, server_default="verified"
        ),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column("variants", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column("context_before", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column("context_after", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "pronunciation_rules",
        sa.Column("project_id", sa.String(length=36), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("pronunciation_rules", "project_id")
    op.drop_column("pronunciation_rules", "context_after")
    op.drop_column("pronunciation_rules", "context_before")
    op.drop_column("pronunciation_rules", "variants")
    op.drop_column("pronunciation_rules", "verification_status")
    op.drop_column("pronunciation_rules", "source")
    op.drop_column("pronunciation_rules", "category")
