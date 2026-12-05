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
from app.schemas.common import NLPInspectRequest, NLPNormalizeRequest, NLPNormalizeResponse

_NLP_DIR = Path(__file__).resolve().parents[5] / "engines" / "indonesian-nlp"
if str(_NLP_DIR) not in sys.path:
    sys.path.insert(0, str(_NLP_DIR))

_SPEC = importlib.util.spec_from_file_location("ove_id_normalizer", _NLP_DIR / "normalizer.py")
assert _SPEC is not None and _SPEC.loader is not None
_NORMALIZER = importlib.util.module_from_spec(_SPEC)
sys.modules["ove_id_normalizer"] = _NORMALIZER
_SPEC.loader.exec_module(_NORMALIZER)

_PIPE_SPEC = importlib.util.spec_from_file_location("ove_id_pipeline", _NLP_DIR / "pipeline.py")
assert _PIPE_SPEC is not None and _PIPE_SPEC.loader is not None
_PIPELINE = importlib.util.module_from_spec(_PIPE_SPEC)
sys.modules["ove_id_pipeline"] = _PIPELINE
_PIPE_SPEC.loader.exec_module(_PIPELINE)

_PROS_SPEC = importlib.util.spec_from_file_location(
    "ove_id_prosody", _NLP_DIR / "prosody_planner.py"
)
assert _PROS_SPEC is not None and _PROS_SPEC.loader is not None
_PROSODY = importlib.util.module_from_spec(_PROS_SPEC)
sys.modules["ove_id_prosody"] = _PROSODY
_PROS_SPEC.loader.exec_module(_PROSODY)

_DICT_SPEC = importlib.util.spec_from_file_location(
    "ove_id_dict", _NLP_DIR / "pronunciation_dict.py"
)
assert _DICT_SPEC is not None and _DICT_SPEC.loader is not None
_DICT_MOD = importlib.util.module_from_spec(_DICT_SPEC)
sys.modules["ove_id_dict"] = _DICT_MOD
_DICT_SPEC.loader.exec_module(_DICT_MOD)

normalize_indonesian_text = _NORMALIZER.normalize_indonesian_text
run_indonesian_nlp_pipeline = _PIPELINE.run_indonesian_nlp_pipeline

router = APIRouter(prefix="/nlp", tags=["nlp"])

_ACRONYM_RE = re.compile(r"\b[A-Z]{2,6}\b")
_CURRENCY_RE = re.compile(r"Rp\s*[\d.,]+|\$\s*[\d.,]+")
_ABBR_RE = re.compile(r"\b(?:dll|dsb|dst|tgl|jl|no|prof|dr)\.", re.IGNORECASE)


@router.get("/profiles")
def list_content_profiles() -> list[dict[str, Any]]:
    return [p.to_dict() for p in _PROSODY.CONTENT_PROFILES.values()]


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
                    PronunciationRule.verification_status == "verified",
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
            if not r.context_before and not r.context_after and not r.project_id
        ]

    result = normalize_indonesian_text(payload.text, custom_rules=custom_rules)
    return NLPNormalizeResponse(**result.to_dict())


@router.post("/inspect")
def inspect_text_pipeline(
    payload: NLPInspectRequest,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    dictionary = _DICT_MOD.PronunciationDictionary()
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
        for r in rows:
            dictionary.add_or_update(
                _DICT_MOD.PronunciationEntry(
                    pattern=r.pattern,
                    replacement=r.replacement,
                    rule_type=r.rule_type,
                    language=r.language,
                    category=r.category,
                    source=r.source,
                    verification_status=r.verification_status,
                    variants=list(r.variants or []),
                    context_before=list(r.context_before or []),
                    context_after=list(r.context_after or []),
                    project_id=r.project_id,
                    is_enabled=r.is_enabled,
                    notes=r.notes,
                )
            )

    res = run_indonesian_nlp_pipeline(
        payload.text,
        dictionary=dictionary,
        project_id=payload.project_id,
        profile_id=payload.profile_id,
        model_slug=payload.model_slug,
    )
    return dict(res.to_dict())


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
