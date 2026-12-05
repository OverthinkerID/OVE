from __future__ import annotations

import re
import sys
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from config import (  # noqa: E402
    DEFAULT_ABBREVIATIONS,
    DEFAULT_ACRONYMS,
    DEFAULT_FOREIGN_TERMS,
    DEFAULT_TITLES,
)


def resolve_abbreviations_and_acronyms(
    text: str,
    custom_rules: list[dict[str, str]] | None,
    applied: list[str],
) -> str:
    if custom_rules:
        for rule in custom_rules:
            pattern = rule.get("pattern", "")
            replacement = rule.get("replacement", "")
            if not pattern:
                continue
            rule_type = rule.get("rule_type", "custom")
            flags = 0 if rule_type == "acronym" else re.IGNORECASE
            regex = re.compile(rf"(?<!\w){re.escape(pattern)}(?!\w)", flags)
            if regex.search(text):
                text = regex.sub(replacement, text)
                applied.append(f"custom:{pattern}")

    # Case-sensitive titles/honorifics (e.g. Dr. vs dr.)
    for title, expansion in DEFAULT_TITLES.items():
        regex = re.compile(rf"(?<!\w){re.escape(title)}(?!\w)")
        if regex.search(text):
            text = regex.sub(expansion, text)
            applied.append(f"title:{title}")

    for abbr, expansion in DEFAULT_ABBREVIATIONS.items():
        regex = re.compile(rf"(?<!\w){re.escape(abbr)}(?!\w)", re.IGNORECASE)
        if regex.search(text):
            text = regex.sub(expansion, text)
            applied.append(f"abbr:{abbr}")

    for acr, expansion in DEFAULT_ACRONYMS.items():
        regex = re.compile(rf"\b{re.escape(acr)}\b")
        if regex.search(text):
            text = regex.sub(expansion, text)
            applied.append(f"acronym:{acr}")

    for term, phonetic in DEFAULT_FOREIGN_TERMS.items():
        regex = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
        if regex.search(text):
            text = regex.sub(phonetic, text)
            applied.append(f"foreign:{term}")

    return text
