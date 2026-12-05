from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

_ID_DIR = Path(__file__).resolve().parents[2] / "indonesian-nlp"
if str(_ID_DIR) not in sys.path:
    sys.path.insert(0, str(_ID_DIR))

from context_resolver import resolve_context_and_ambiguity  # noqa: E402
from g2p_id import text_to_phonemes  # noqa: E402
from pipeline import run_indonesian_nlp_pipeline  # noqa: E402
from segmentation import segment_sentences  # noqa: E402


@dataclass(frozen=True)
class OLIEEvaluationReport:
    total_cases: int
    passed_cases: int
    normalization_accuracy: float
    number_symbol_accuracy: float
    homograph_accuracy: float
    phonetic_accuracy: float
    segmentation_accuracy: float
    average_latency_ms: float
    p95_latency_ms: float
    missing_rule_tokens: list[str] = field(default_factory=list)
    category_breakdown: dict[str, dict[str, Any]] = field(default_factory=dict)
    failures: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_olie_dataset(dataset_path: Path) -> OLIEEvaluationReport:
    raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = list(raw.get("cases", []))
    if not cases:
        raise ValueError(f"OLIE evaluation dataset is empty: {dataset_path}")

    latencies_ms: list[float] = []
    passed = 0
    failures: list[dict[str, Any]] = []
    missing_tokens: set[str] = set()

    cat_stats: dict[str, dict[str, int]] = {}
    num_total = num_pass = 0
    homo_total = homo_pass = 0
    phon_total = phon_pass = 0
    seg_total = seg_pass = 0

    for case in cases:
        cat = str(case.get("category", "general"))
        cat_stats.setdefault(cat, {"total": 0, "passed": 0})
        cat_stats[cat]["total"] += 1

        text = str(case["input_text"])
        expected_norm = str(case["expected_normalized_text"])
        expected_sense = case.get("expected_sense")
        expected_ipa_sub = case.get("expected_ipa_contains")
        expected_segments = case.get("expected_segments")

        t0 = time.perf_counter()
        pipe_res = run_indonesian_nlp_pipeline(text)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        for unk in pipe_res.unknown_foreign_tokens:
            missing_tokens.add(unk)

        ok = pipe_res.final_tts_text == expected_norm

        if cat == "numbers_symbols":
            num_total += 1
            if ok:
                num_pass += 1

        if expected_sense:
            homo_total += 1
            ctx_res = resolve_context_and_ambiguity(text)
            if any(r.selected_sense == expected_sense for r in ctx_res.resolutions):
                homo_pass += 1
            else:
                ok = False

        if expected_ipa_sub:
            phon_total += 1
            g2p = text_to_phonemes(pipe_res.final_tts_text)
            if expected_ipa_sub in g2p.ipa_text:
                phon_pass += 1
            else:
                ok = False

        if expected_segments is not None:
            seg_total += 1
            segs = segment_sentences(text)
            if len(segs) == int(expected_segments):
                seg_pass += 1
            else:
                ok = False

        if ok:
            passed += 1
            cat_stats[cat]["passed"] += 1
        elif len(failures) < 25:
            failures.append(
                {
                    "id": case.get("id"),
                    "category": cat,
                    "input_text": text,
                    "expected": expected_norm,
                    "actual": pipe_res.final_tts_text,
                }
            )

    total = len(cases)
    sorted_lat = sorted(latencies_ms)
    p95_idx = min(len(sorted_lat) - 1, int(len(sorted_lat) * 0.95))

    breakdown = {
        cat: {
            "total": st["total"],
            "passed": st["passed"],
            "accuracy": round(st["passed"] / max(1, st["total"]), 4),
        }
        for cat, st in cat_stats.items()
    }

    return OLIEEvaluationReport(
        total_cases=total,
        passed_cases=passed,
        normalization_accuracy=round(passed / total, 4),
        number_symbol_accuracy=round(num_pass / max(1, num_total), 4),
        homograph_accuracy=round(homo_pass / max(1, homo_total), 4),
        phonetic_accuracy=round(phon_pass / max(1, phon_total), 4),
        segmentation_accuracy=round(seg_pass / max(1, seg_total), 4),
        average_latency_ms=round(sum(latencies_ms) / len(latencies_ms), 3),
        p95_latency_ms=round(sorted_lat[p95_idx], 3),
        missing_rule_tokens=sorted(missing_tokens)[:50],
        category_breakdown=breakdown,
        failures=failures,
    )
