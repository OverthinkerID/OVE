from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from database.schemas.models import PronunciationRule
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.schemas.common import NLPInspectRequest, NLPNormalizeRequest, NLPNormalizeResponse

_REPO_ROOT = Path(__file__).resolve().parents[5]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from engines.olie import get_language_pack_registry, run_olie_pipeline  # noqa: E402

router = APIRouter(prefix="/olie", tags=["olie"])

_ACRONYM_RE = re.compile(r"\b[A-Z]{2,6}\b")
_CURRENCY_RE = re.compile(r"Rp\s*[\d.,]+|\$\s*[\d.,]+")
_ABBR_RE = re.compile(r"\b(?:dll|dsb|dst|tgl|jl|no|prof|dr)\.", re.IGNORECASE)


@router.get("/languages")
def list_language_packs() -> list[dict[str, Any]]:
    """List all registered OLIE Language Packs (active and planned)."""
    return get_language_pack_registry().list_packs()


@router.get("/profiles")
def list_olie_profiles(language: str = "id-ID") -> list[dict[str, Any]]:
    try:
        pack = get_language_pack_registry().get(language)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "LANGUAGE_PACK_NOT_FOUND", "message": str(exc)},
        ) from exc
    return pack.list_profiles()


@router.post("/normalize", response_model=NLPNormalizeResponse)
def normalize_olie_text(
    payload: NLPNormalizeRequest,
    db: Session = Depends(get_db_session),
) -> NLPNormalizeResponse:
    try:
        pack = get_language_pack_registry().get(payload.language)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "LANGUAGE_PACK_NOT_FOUND", "message": str(exc)},
        ) from exc

    if pack.info.status != "active":
        raise HTTPException(
            status_code=501,
            detail={
                "code": "LANGUAGE_PACK_PLANNED",
                "message": f"Language pack '{pack.info.language_code}' is planned.",
            },
        )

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

    result = pack.normalize_text(payload.text, custom_rules=custom_rules)
    return NLPNormalizeResponse(**result)


@router.post("/inspect")
def inspect_olie_pipeline(
    payload: NLPInspectRequest,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    custom_rules: list[dict[str, Any]] = []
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
                "language": r.language,
                "category": r.category,
                "source": r.source,
                "verification_status": r.verification_status,
                "variants": list(r.variants or []),
                "context_before": list(r.context_before or []),
                "context_after": list(r.context_after or []),
                "project_id": r.project_id,
                "is_enabled": r.is_enabled,
                "notes": r.notes,
            }
            for r in rows
        ]

    try:
        res = run_olie_pipeline(
            payload.text,
            language=payload.language,
            custom_rules=custom_rules,
            project_id=payload.project_id,
            profile_id=payload.profile_id,
            model_slug=payload.model_slug,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "LANGUAGE_PACK_NOT_FOUND", "message": str(exc)},
        ) from exc
    except NotImplementedError as exc:
        raise HTTPException(
            status_code=501,
            detail={"code": "LANGUAGE_PACK_PLANNED", "message": str(exc)},
        ) from exc

    return dict(res.to_dict())


@router.post("/analyze-risks")
def analyze_olie_risks(payload: NLPNormalizeRequest) -> dict[str, Any]:
    text = payload.text
    risks: list[dict[str, str]] = []
    for match in _ACRONYM_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "acronym"})
    for match in _CURRENCY_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "currency"})
    for match in _ABBR_RE.finditer(text):
        risks.append({"token": match.group(0), "category": "abbreviation"})

    pack = get_language_pack_registry().get(payload.language)
    norm = pack.normalize_text(text)
    return {
        "risk_count": len(risks),
        "risks": risks,
        "normalized_preview": norm["normalized_text"],
    }


@router.post("/g2p")
def convert_olie_g2p(payload: NLPNormalizeRequest) -> dict[str, Any]:
    try:
        pack = get_language_pack_registry().get(payload.language)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "LANGUAGE_PACK_NOT_FOUND", "message": str(exc)},
        ) from exc

    if pack.info.status != "active":
        raise HTTPException(
            status_code=501,
            detail={
                "code": "LANGUAGE_PACK_PLANNED",
                "message": f"Language pack '{pack.info.language_code}' is planned.",
            },
        )

    from engines.olie.packs.indonesian.g2p import text_to_phonemes

    return dict(text_to_phonemes(payload.text).to_dict())


@router.post("/style/detect")
def detect_olie_style(payload: NLPNormalizeRequest) -> dict[str, Any]:
    try:
        pack = get_language_pack_registry().get(payload.language)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"code": "LANGUAGE_PACK_NOT_FOUND", "message": str(exc)},
        ) from exc

    if pack.info.status != "active":
        raise HTTPException(
            status_code=501,
            detail={
                "code": "LANGUAGE_PACK_PLANNED",
                "message": f"Language pack '{pack.info.language_code}' is planned.",
            },
        )

    from engines.olie.packs.indonesian.style_engine import detect_language_style

    return dict(detect_language_style(payload.text).to_dict())


@router.post("/scripts/{script_id}/consistency")
def check_script_long_form_consistency(
    script_id: str,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from database.schemas.models import Script, ScriptSegment
    from engines.olie.core.long_form import analyze_long_form_consistency

    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "SCRIPT_NOT_FOUND", "message": "Script not found."},
        )

    segs = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script_id)
            .order_by(ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    rules = (
        db.execute(
            select(PronunciationRule).where(
                PronunciationRule.is_enabled.is_(True),
                PronunciationRule.verification_status == "verified",
            )
        )
        .scalars()
        .all()
    )
    dict_patterns = [
        {"pattern": r.pattern, "replacement": r.replacement}
        for r in rules
        if r.project_id is None or r.project_id == script.project_id
    ]
    report = analyze_long_form_consistency(
        [{"id": s.id, "text": s.text, "normalized_text": s.normalized_text} for s in segs],
        dictionary_patterns=dict_patterns,
    )
    return report.to_dict()


@router.post("/scripts/{script_id}/affected-segments")
def get_script_affected_segments(
    script_id: str,
    payload: dict[str, str],
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from database.schemas.models import Script, ScriptSegment
    from engines.olie.core.long_form import find_affected_segments

    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "SCRIPT_NOT_FOUND", "message": "Script not found."},
        )

    pattern = str(payload.get("pattern", "")).strip()
    segs = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script_id)
            .order_by(ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    affected = find_affected_segments(
        [{"id": s.id, "text": s.text, "normalized_text": s.normalized_text} for s in segs],
        pattern,
    )
    return {
        "script_id": script_id,
        "pattern": pattern,
        "affected_count": len(affected),
        "affected_segment_ids": affected,
    }


@router.get("/regional-profiles")
def get_olie_regional_profiles(model_slug: str = "voxcpm-2") -> list[dict[str, Any]]:
    from engines.olie.packs.indonesian.regional_profiles import list_regional_profiles

    return list_regional_profiles(model_slug=model_slug)


@router.post("/evaluation/run")
def run_olie_evaluation_endpoint(dataset: str = "2500") -> dict[str, Any]:
    from engines.olie.core.evaluation import evaluate_olie_dataset

    filename = "olie_eval_2500.json" if dataset == "2500" else "indonesian_nlp_eval_500.json"
    target = _REPO_ROOT / "tests" / "fixtures" / filename
    if not target.exists():
        raise HTTPException(
            status_code=404,
            detail={"code": "DATASET_NOT_FOUND", "message": f"Dataset not found: {filename}"},
        )
    return evaluate_olie_dataset(target).to_dict()


@router.post("/feedback", status_code=201)
def submit_olie_feedback(
    payload: dict[str, Any],
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from database.schemas.models import AuditLog

    pattern = str(payload.get("pattern", "")).strip()
    replacement = str(payload.get("replacement", "")).strip()
    if not pattern or not replacement:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_FEEDBACK",
                "message": "Both 'pattern' and 'replacement' are required.",
            },
        )
    language = str(payload.get("language", "id-ID")).strip()
    category = str(payload.get("category", "umum")).strip()
    project_id = payload.get("project_id")
    notes = payload.get("notes")

    existing = db.execute(
        select(PronunciationRule).where(
            PronunciationRule.pattern == pattern,
            PronunciationRule.language == language,
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.replacement = replacement
        existing.category = category
        existing.source = "human_feedback"
        existing.verification_status = "verified"
        existing.project_id = project_id
        existing.notes = notes
        db.flush()
        rule = existing
    else:
        rule = PronunciationRule(
            pattern=pattern,
            replacement=replacement,
            rule_type="custom",
            language=language,
            category=category,
            source="human_feedback",
            verification_status="verified",
            project_id=project_id,
            is_enabled=True,
            notes=notes,
        )
        db.add(rule)
        db.flush()

    db.add(
        AuditLog(
            action="olie.feedback_recorded",
            resource_type="pronunciation_rule",
            resource_id=rule.id,
            details={"pattern": pattern, "replacement": replacement, "language": language},
        )
    )
    db.commit()
    db.refresh(rule)
    return {
        "status": "recorded",
        "rule_id": rule.id,
        "pattern": rule.pattern,
        "replacement": rule.replacement,
        "source": rule.source,
    }
