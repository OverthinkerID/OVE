from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from database.schemas.models import PronunciationRule
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.schemas.common import NLPNormalizeRequest, NLPNormalizeResponse

_NORMALIZER_PATH = (
    Path(__file__).resolve().parents[5] / "engines" / "indonesian-nlp" / "normalizer.py"
)
_SPEC = importlib.util.spec_from_file_location("ove_id_normalizer", _NORMALIZER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_NORMALIZER = importlib.util.module_from_spec(_SPEC)
sys.modules["ove_id_normalizer"] = _NORMALIZER
_SPEC.loader.exec_module(_NORMALIZER)

normalize_indonesian_text = _NORMALIZER.normalize_indonesian_text

router = APIRouter(prefix="/nlp", tags=["nlp"])


@router.post("/normalize", response_model=NLPNormalizeResponse)
def normalize_text(
    payload: NLPNormalizeRequest,
    db: Session = Depends(get_db_session),
) -> NLPNormalizeResponse:
    custom_rules: list[dict[str, str]] = []
    if payload.use_custom_dictionary:
        rows = (
            db.execute(
                select(PronunciationRule).where(
                    PronunciationRule.is_enabled.is_(True),
                    PronunciationRule.language == payload.language,
                )
            )
            .scalars()
            .all()
        )
        custom_rules = [
            {
                "pattern": r.pattern,
                "replacement": r.replacement,
                "rule_type": r.rule_type,
            }
            for r in rows
        ]

    result = normalize_indonesian_text(payload.text, custom_rules=custom_rules)
    return NLPNormalizeResponse(**result.to_dict())
