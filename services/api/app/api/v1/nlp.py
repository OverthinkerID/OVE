from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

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

_ACRONYM_RE = re.compile(r"\b[A-Z]{2,6}\b")
_CURRENCY_RE = re.compile(r"Rp\s*[\d.,]+|\$\s*[\d.,]+")
_ABBR_RE = re.compile(r"\b(?:dll|dsb|dst|tgl|jl|no|prof|dr)\.", re.IGNORECASE)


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


@router.post("/analyze-risks")
def analyze_pronunciation_risks(payload: NLPNormalizeRequest) -> dict[str, Any]:
    text = payload.text
    risks: list[dict[str, str]] = []
    for match in _ACRONYM_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "acronym"})
    for match in _CURRENCY_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "currency"})
    for match in _ABBR_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "abbreviation"})

    norm = normalize_indonesian_text(text)
    return {
        "risk_count": len(risks),
        "risks": risks,
        "normalized_preview": norm.normalized_text,
    }
