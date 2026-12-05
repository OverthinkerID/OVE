from __future__ import annotations

import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from pronunciation_dict import PronunciationDictionary  # noqa: E402

FOREIGN_PHONETIC_LEXICON: dict[str, str] = {
    "software": "sofwer",
    "hardware": "hardwer",
    "streaming": "striming",
    "server": "server",
    "download": "daunlod",
    "upload": "aplod",
    "update": "apdet",
    "backup": "bekap",
    "feedback": "fidbek",
    "meeting": "miting",
    "deadline": "dedlain",
    "podcast": "podkes",
    "cloud": "klaud",
    "database": "databeis",
    "browser": "brauser",
    "website": "websait",
    "online": "onlain",
    "offline": "oflain",
    "dashboard": "desbord",
    "workflow": "werkflo",
}

KNOWN_PROPER_NAMES: set[str] = {
    "Bruce",
    "Wayne",
    "Clark",
    "Kent",
    "Diana",
    "Prince",
    "Gotham",
    "Metropolis",
    "Indonesia",
    "Jakarta",
    "Bandung",
    "Surabaya",
    "Yogyakarta",
    "Magelang",
    "Overthinker",
}

_FOREIGN_ORTHOGRAPHY_RE = re.compile(
    r"(?:th|sh|ph|qu|oo|ee|tion$|ment$|ing$|ew$|ow$)",
    re.IGNORECASE,
)

# Common Indonesian words that match _FOREIGN_ORTHOGRAPHY_RE (e.g. -ing: penting, pusing)
_ID_FALSE_POSITIVE_WORDS: set[str] = {
    "penting",
    "pusing",
    "sering",
    "kering",
    "bening",
    "kuning",
    "anjing",
    "kucing",
    "piring",
    "dinding",
    "bising",
    "asing",
    "masing",
    "guling",
    "kambing",
    "daging",
    "kuping",
    "saring",
    "jaring",
    "banding",
    "saing",
    "tanding",
    "menteri",
    "sementara",
    "koordinator",
    "koor",
}


@dataclass(frozen=True)
class ForeignTokenInfo:
    token: str
    category: str  # proper_name | foreign_lexicon | unknown_foreign | override | language_override
    replacement: str
    was_adapted: bool
    language: str = "id-ID"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class ForeignResolutionResult:
    original_text: str
    resolved_text: str
    tokens: list[ForeignTokenInfo] = field(default_factory=list)
    proper_names: list[str] = field(default_factory=list)
    unknown_foreign_tokens: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def resolve_foreign_and_proper_names(
    text: str,
    *,
    dictionary: PronunciationDictionary | None = None,
    project_id: str | None = None,
    adapt_known_foreign: bool = True,
    language_overrides: dict[str, str] | None = None,
) -> ForeignResolutionResult:
    parts = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
    infos: list[ForeignTokenInfo] = []
    proper_names: list[str] = []
    unknown_foreign: list[str] = []
    lang_map = {k.lower(): v for k, v in (language_overrides or {}).items()}

    for idx, part in enumerate(parts):
        if not re.fullmatch(r"[A-Za-z]+", part):
            continue

        lower = part.lower()

        # 0. Explicit per-word language override (preserve original spelling for non-Indonesian)
        if lower in lang_map and lang_map[lower] != "id-ID":
            infos.append(
                ForeignTokenInfo(
                    token=part,
                    category="language_override",
                    replacement=part,
                    was_adapted=False,
                    language=lang_map[lower],
                )
            )
            continue

        # 1. Verified dictionary override always wins
        if dictionary is not None:
            override = dictionary.lookup(part, project_id=project_id, only_verified=True)
            if override is not None and override.category in (
                "nama_orang",
                "tempat",
                "asing",
                "serapan",
            ):
                parts[idx] = override.replacement
                infos.append(
                    ForeignTokenInfo(
                        token=part,
                        category="override",
                        replacement=override.replacement,
                        was_adapted=True,
                        language=override.language,
                    )
                )
                continue

        # 2. Proper names (known or capitalized mid-sentence)
        is_sentence_start = idx == 0 or (idx >= 1 and bool(re.search(r"[.!?]\s*$", parts[idx - 1])))
        if part in KNOWN_PROPER_NAMES or (part[0].isupper() and not is_sentence_start):
            proper_names.append(part)
            infos.append(
                ForeignTokenInfo(
                    token=part,
                    category="proper_name",
                    replacement=part,
                    was_adapted=False,
                    language="id-ID",
                )
            )
            continue

        # 3. Known foreign loanwords with verified phonetic adaptation
        if lower in FOREIGN_PHONETIC_LEXICON:
            repl = FOREIGN_PHONETIC_LEXICON[lower] if adapt_known_foreign else part
            parts[idx] = repl
            infos.append(
                ForeignTokenInfo(
                    token=part,
                    category="foreign_lexicon",
                    replacement=repl,
                    was_adapted=adapt_known_foreign and repl != part,
                    language="id-ID",
                )
            )
            continue

        # 4. Unknown likely-foreign word -> preserve & flag without speculative rewrite
        if lower not in _ID_FALSE_POSITIVE_WORDS and _FOREIGN_ORTHOGRAPHY_RE.search(lower):
            unknown_foreign.append(part)
            infos.append(
                ForeignTokenInfo(
                    token=part,
                    category="unknown_foreign",
                    replacement=part,
                    was_adapted=False,
                    language="foreign",
                )
            )

    return ForeignResolutionResult(
        original_text=text,
        resolved_text="".join(parts),
        tokens=infos,
        proper_names=list(dict.fromkeys(proper_names)),
        unknown_foreign_tokens=list(dict.fromkeys(unknown_foreign)),
    )
