from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from config import NLPConfig  # noqa: E402
from context_resolver import resolve_context_and_ambiguity  # noqa: E402
from foreign_resolver import resolve_foreign_and_proper_names  # noqa: E402
from g2p_id import text_to_phonemes  # noqa: E402
from normalizer import normalize_indonesian_text  # noqa: E402
from pronunciation_dict import PronunciationDictionary, PronunciationEntry  # noqa: E402
from prosody_planner import plan_prosody  # noqa: E402
from text_cleaner import clean_text  # noqa: E402
from tts_adapter import adapt_for_tts_model  # noqa: E402


@dataclass(frozen=True)
class NLPPipelineResult:
    original_text: str
    cleaned_text: str
    normalized_text: str
    context_resolved_text: str
    final_tts_text: str
    g2p_ipa: str
    g2p_syllables: str
    profile_id: str
    model_slug: str
    ambiguous_resolutions: list[dict[str, Any]] = field(default_factory=list)
    flagged_for_review: list[dict[str, Any]] = field(default_factory=list)
    foreign_tokens: list[dict[str, Any]] = field(default_factory=list)
    proper_names: list[str] = field(default_factory=list)
    unknown_foreign_tokens: list[str] = field(default_factory=list)
    adapted_segments: list[dict[str, Any]] = field(default_factory=list)
    applied_rules: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def run_indonesian_nlp_pipeline(
    text: str,
    *,
    dictionary: PronunciationDictionary | None = None,
    custom_rules: list[dict[str, str]] | None = None,
    project_id: str | None = None,
    profile_id: str = "documentary",
    model_slug: str = "voxcpm-2",
    config: NLPConfig | None = None,
) -> NLPPipelineResult:
    """
    Full 7-stage Indonesian NLP pipeline:
    Original Text -> Text Cleaning -> Text Normalization -> Context Resolution
    -> Pronunciation/Foreign Resolution -> Prosody Planning -> Model-specific TTS Adapter
    """
    effective_dict = dictionary or PronunciationDictionary()
    if custom_rules:
        for rule in custom_rules:
            effective_dict.add_or_update(
                PronunciationEntry(
                    pattern=rule.get("pattern", ""),
                    replacement=rule.get("replacement", ""),
                    rule_type=rule.get("rule_type", "custom"),
                    language=rule.get("language", "id-ID"),
                    category=rule.get("category", "umum"),
                    source=rule.get("source", "manual"),
                    verification_status=rule.get("verification_status", "verified"),
                    project_id=rule.get("project_id") or None,
                )
            )

    # 1. Text Cleaning
    cleaned = clean_text(text)

    # 2. Text Normalization (numbers, currency, dates, time, versions, units, abbr, acronyms)
    # Pass dictionary rules into normalization only if context-free; context rules run in stage 3
    context_free_rules = [
        {
            "pattern": e.pattern,
            "replacement": e.replacement,
            "rule_type": e.rule_type,
        }
        for e in effective_dict.get_effective_rules(project_id=project_id, only_verified=True)
        if not e.context_before and not e.context_after
    ]
    norm_res = normalize_indonesian_text(
        text, custom_rules=context_free_rules or None, config=config
    )

    # 3. Context & Ambiguity Resolution (on cleaned text for homographs, or normalized text)
    ctx_res = resolve_context_and_ambiguity(
        norm_res.normalized_text,
        dictionary=effective_dict,
        project_id=project_id,
    )

    # 4. Foreign & Proper-Name Resolution + Pronunciation Dictionary
    foreign_res = resolve_foreign_and_proper_names(
        ctx_res.resolved_text,
        dictionary=effective_dict,
        project_id=project_id,
        adapt_known_foreign=True,
    )
    final_tts_text = foreign_res.resolved_text

    # 5. G2P Phoneme & Syllable Preview
    g2p_res = text_to_phonemes(final_tts_text)

    # 6. Prosody Planning (on original/sentence boundaries without mutating meaning)
    prosody_plan = plan_prosody(text, profile_id=profile_id)
    processed_sentences = norm_res.sentences or [final_tts_text]

    # 7. Model-specific TTS Adapter per segment
    adapted_segments: list[dict[str, Any]] = []
    for idx, instr in enumerate(prosody_plan.instructions):
        proc_chunk = processed_sentences[idx] if idx < len(processed_sentences) else final_tts_text
        adapted = adapt_for_tts_model(
            segment_id=instr.segment_id,
            original_text=instr.original_text,
            processed_text=proc_chunk,
            instruction=instr,
            model_slug=model_slug,
            profile_id=profile_id,
        )
        adapted_segments.append(
            {
                **adapted.to_dict(),
                "prosody": instr.to_dict(),
            }
        )

    return NLPPipelineResult(
        original_text=text,
        cleaned_text=cleaned.cleaned_text,
        normalized_text=norm_res.normalized_text,
        context_resolved_text=ctx_res.resolved_text,
        final_tts_text=final_tts_text,
        g2p_ipa=g2p_res.ipa_text,
        g2p_syllables=g2p_res.syllable_text,
        profile_id=prosody_plan.profile_id,
        model_slug=model_slug,
        ambiguous_resolutions=[r.to_dict() for r in ctx_res.resolutions],
        flagged_for_review=[f.to_dict() for f in ctx_res.flagged_for_review],
        foreign_tokens=[t.to_dict() for t in foreign_res.tokens],
        proper_names=foreign_res.proper_names,
        unknown_foreign_tokens=foreign_res.unknown_foreign_tokens,
        adapted_segments=adapted_segments,
        applied_rules=norm_res.applied_rules,
        warnings=norm_res.warnings,
    )
