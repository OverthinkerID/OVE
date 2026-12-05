"""Add OLIE foundation fields to script_segments

Revision ID: 0004_olie_foundation
Revises: 0003_shared_project_contract
Create Date: 2026-12-05 21:50:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_olie_foundation"
down_revision: str | None = "0003_shared_project_contract"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("script_segments", sa.Column("olie_metadata", sa.JSON(), nullable=True))
    op.add_column(
        "script_segments",
        sa.Column("processing_version", sa.String(length=30), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("script_segments", "processing_version")
    op.drop_column("script_segments", "olie_metadata")
