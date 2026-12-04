from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from database.schemas.models import Base, ModelRecord, User, VoicePreset, Workspace
from sqlalchemy import Engine, create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker


def create_db_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    engine = create_engine(database_url, connect_args=connect_args, future=True)

    if database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _connection_record) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.close()

    return engine


def init_db_schema(engine: Engine) -> None:
    Base.metadata.create_all(bind=engine)


def ensure_default_workspace(session: Session, storage_root: Path) -> Workspace:
    user = session.execute(select(User).where(User.username == "local_owner")).scalar_one_or_none()
    if user is None:
        user = User(
            username="local_owner",
            display_name="Local Studio Owner",
            is_local_owner=True,
        )
        session.add(user)
        session.flush()

    workspace = session.execute(
        select(Workspace).where(Workspace.owner_id == user.id, Workspace.is_default.is_(True))
    ).scalar_one_or_none()
    if workspace is None:
        workspace = Workspace(
            owner_id=user.id,
            name="Default Studio Workspace",
            storage_root=str(storage_root),
            is_default=True,
        )
        session.add(workspace)
        session.flush()

    # Seed baseline model registry (metadata only; status stays not_installed)
    baseline_models = [
        {
            "slug": "voxcpm-2",
            "name": "VoxCPM 2",
            "adapter_type": "voxcpm2",
            "version": "2.0.0",
            "license_name": "Apache-2.0",
            "supported_languages": ["id-ID", "en-US", "zh-CN"],
            "capabilities": {
                "voice_cloning": True,
                "zero_shot_reference": True,
                "max_sample_rate": 48000,
                "native_emotion_controls": False,
            },
            "hardware_requirements": {
                "min_ram_gb": 12,
                "recommended_vram_gb": 8,
                "supports_cuda": True,
                "supports_mps": True,
                "supports_cpu": True,
            },
        },
        {
            "slug": "fish-speech",
            "name": "Fish Speech",
            "adapter_type": "fish_speech",
            "version": "1.5.0",
            "license_name": "BSD-3-Clause / CC-BY-NC-SA (verify in Phase 02)",
            "supported_languages": ["id-ID", "en-US", "zh-CN", "ja-JP"],
            "capabilities": {
                "voice_cloning": True,
                "zero_shot_reference": True,
                "max_sample_rate": 44100,
                "native_emotion_controls": True,
            },
            "hardware_requirements": {
                "min_ram_gb": 8,
                "recommended_vram_gb": 6,
                "supports_cuda": True,
                "supports_mps": True,
                "supports_cpu": True,
            },
        },
    ]

    for item in baseline_models:
        existing = session.execute(
            select(ModelRecord).where(ModelRecord.slug == item["slug"])
        ).scalar_one_or_none()
        if existing is None:
            session.add(ModelRecord(**item))

    baseline_presets = [
        {
            "name": "Documentary Default",
            "style": "documentary",
            "parameters": {"pace": 1.0, "intensity": 0.5, "pause_ms": 300, "emphasis": "moderate"},
            "is_system": True,
        },
        {
            "name": "Storytelling Warm",
            "style": "storytelling",
            "parameters": {
                "pace": 0.96,
                "intensity": 0.65,
                "pause_ms": 350,
                "emphasis": "moderate",
            },
            "is_system": True,
        },
        {
            "name": "Cinematic Dramatic",
            "style": "cinematic",
            "parameters": {"pace": 0.92, "intensity": 0.85, "pause_ms": 500, "emphasis": "strong"},
            "is_system": True,
        },
        {
            "name": "News Anchor Crisp",
            "style": "news",
            "parameters": {"pace": 1.06, "intensity": 0.4, "pause_ms": 200, "emphasis": "moderate"},
            "is_system": True,
        },
        {
            "name": "Calm Narration",
            "style": "calm",
            "parameters": {"pace": 0.94, "intensity": 0.35, "pause_ms": 400, "emphasis": "none"},
            "is_system": True,
        },
    ]

    for preset in baseline_presets:
        existing_preset = session.execute(
            select(VoicePreset).where(VoicePreset.name == preset["name"])
        ).scalar_one_or_none()
        if existing_preset is None:
            session.add(VoicePreset(**preset))

    session.commit()
    return workspace


class DatabaseManager:
    def __init__(self, database_url: str, storage_root: Path) -> None:
        self.engine = create_db_engine(database_url)
        self.session_factory = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        self.storage_root = storage_root

    def initialize(self) -> None:
        init_db_schema(self.engine)
        with self.session_factory() as session:
            ensure_default_workspace(session, self.storage_root)

    def get_session(self) -> Generator[Session, None, None]:
        session = self.session_factory()
        try:
            yield session
        finally:
            session.close()
