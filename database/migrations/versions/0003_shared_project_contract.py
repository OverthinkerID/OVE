"""Add shared project contract tables (Direction, Composer, Track, Clip, Export, Version)

Revision ID: 0003_shared_project_contract
Revises: 0002_nlp_dictionary_fields
Create Date: 2026-12-05 18:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_shared_project_contract"
down_revision: str | None = "0002_nlp_dictionary_fields"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column("schema_version", sa.String(length=20), nullable=False, server_default="1.0.0"),
    )

    op.create_table(
        "direction_profiles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("style", sa.String(length=80), nullable=False, server_default="documentary"),
        sa.Column("emotion", sa.String(length=80), nullable=False, server_default="neutral"),
        sa.Column("speaking_rate", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("intensity", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("pause_ms", sa.Integer(), nullable=False, server_default="250"),
        sa.Column("emphasis", sa.String(length=40), nullable=False, server_default="moderate"),
        sa.Column("timeline_cues", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("schema_version", sa.String(length=20), nullable=False, server_default="1.0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "composer_projects",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False, server_default="basic"),
        sa.Column("master_sample_rate", sa.Integer(), nullable=False, server_default="48000"),
        sa.Column("master_lufs_target", sa.Float(), nullable=False, server_default="-16.0"),
        sa.Column("timeline_state", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("schema_version", sa.String(length=20), nullable=False, server_default="1.0.0"),
        sa.Column("autosaved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "audio_tracks",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "composer_project_id",
            sa.String(length=36),
            sa.ForeignKey("composer_projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("track_type", sa.String(length=30), nullable=False, server_default="narration"),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("volume_db", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("pan", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("is_muted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_solo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("fx_chain", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("automation", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "audio_clips",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "track_id",
            sa.String(length=36),
            sa.ForeignKey("audio_tracks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "audio_asset_id",
            sa.String(length=36),
            sa.ForeignKey("audio_assets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "segment_id",
            sa.String(length=36),
            sa.ForeignKey("script_segments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("start_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("trim_start_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("trim_end_ms", sa.Integer(), nullable=True),
        sa.Column("fade_in_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fade_out_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("gain_db", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "export_jobs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "composer_project_id",
            sa.String(length=36),
            sa.ForeignKey("composer_projects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("export_scope", sa.String(length=30), nullable=False, server_default="full_mix"),
        sa.Column("output_format", sa.String(length=20), nullable=False, server_default="wav"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="queued"),
        sa.Column("output_asset_ids", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("loudness_report", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "project_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "project_id",
            sa.String(length=36),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("trigger_type", sa.String(length=30), nullable=False, server_default="manual"),
        sa.Column("schema_version", sa.String(length=20), nullable=False, server_default="1.0.0"),
        sa.Column("summary", sa.String(length=255), nullable=True),
        sa.Column("snapshot_payload", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("project_versions")
    op.drop_table("export_jobs")
    op.drop_table("audio_clips")
    op.drop_table("audio_tracks")
    op.drop_table("composer_projects")
    op.drop_table("direction_profiles")
    op.drop_column("projects", "schema_version")
