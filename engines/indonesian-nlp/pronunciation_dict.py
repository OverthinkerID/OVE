from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import asdict, dataclass, field


@dataclass
class PronunciationEntry:
    pattern: str
    replacement: str
    rule_type: str = "custom"
    language: str = "id-ID"
    category: str = "umum"
    source: str = "manual"
    verification_status: str = "verified"
    variants: list[str] = field(default_factory=list)
    context_before: list[str] = field(default_factory=list)
    context_after: list[str] = field(default_factory=list)
    project_id: str | None = None
    is_enabled: bool = True
    notes: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class PronunciationDictionary:
    """In-memory & serializable pronunciation dictionary with global + per-project overrides."""

    def __init__(self, entries: list[PronunciationEntry] | None = None) -> None:
        self._entries: list[PronunciationEntry] = list(entries or [])

    def add_or_update(self, entry: PronunciationEntry) -> PronunciationEntry:
        for idx, existing in enumerate(self._entries):
            if (
                existing.pattern == entry.pattern
                and existing.language == entry.language
                and existing.project_id == entry.project_id
                and existing.context_before == entry.context_before
                and existing.context_after == entry.context_after
            ):
                self._entries[idx] = entry
                return entry
        self._entries.append(entry)
        return entry

    def remove(self, pattern: str, project_id: str | None = None) -> bool:
        before = len(self._entries)
        self._entries = [
            e for e in self._entries if not (e.pattern == pattern and e.project_id == project_id)
        ]
        return len(self._entries) < before

    def list_entries(
        self,
        *,
        project_id: str | None = None,
        only_verified: bool = False,
        category: str | None = None,
    ) -> list[PronunciationEntry]:
        out: list[PronunciationEntry] = []
        for entry in self._entries:
            if not entry.is_enabled:
                continue
            if only_verified and entry.verification_status != "verified":
                continue
            if category and entry.category != category:
                continue
            if project_id is None and entry.project_id is not None:
                continue
            if project_id is not None and entry.project_id not in (None, project_id):
                continue
            out.append(entry)
        return out

    def get_effective_rules(
        self,
        *,
        project_id: str | None = None,
        only_verified: bool = True,
    ) -> list[PronunciationEntry]:
        """Returns global rules overridden by per-project rules for matching patterns."""
        candidates = self.list_entries(project_id=project_id, only_verified=only_verified)
        # Sort so per-project and context-specific entries take precedence
        candidates.sort(
            key=lambda e: (
                1 if e.project_id == project_id and project_id is not None else 0,
                len(e.context_before) + len(e.context_after),
            ),
            reverse=True,
        )
        return candidates

    def lookup(
        self,
        word: str,
        *,
        left_context: str | None = None,
        right_context: str | None = None,
        project_id: str | None = None,
        only_verified: bool = True,
    ) -> PronunciationEntry | None:
        left_l = (left_context or "").lower()
        right_l = (right_context or "").lower()

        for entry in self.get_effective_rules(project_id=project_id, only_verified=only_verified):
            flags = 0 if entry.rule_type == "acronym" else re.IGNORECASE
            if not re.fullmatch(re.escape(entry.pattern), word, flags):
                continue
            if entry.context_before and left_l not in [c.lower() for c in entry.context_before]:
                continue
            if entry.context_after and right_l not in [c.lower() for c in entry.context_after]:
                continue
            return entry
        return None

    def apply_to_text(
        self,
        text: str,
        *,
        project_id: str | None = None,
        only_verified: bool = True,
        applied: list[str] | None = None,
    ) -> str:
        rules = self.get_effective_rules(project_id=project_id, only_verified=only_verified)
        # First apply context-free rules? No: apply context-specific rules first on token windows,
        # then context-free overrides without double-replacing.
        working = text
        applied_patterns: set[str] = set()

        for entry in rules:
            if not entry.context_before and not entry.context_after:
                continue
            flags = 0 if entry.rule_type == "acronym" else re.IGNORECASE
            pat_re = re.compile(rf"(?<!\w){re.escape(entry.pattern)}(?!\w)", flags)
            tokens = re.findall(r"\w+|\W+", working)
            word_indices = [i for i, tok in enumerate(tokens) if re.match(r"^\w+$", tok)]
            changed = False
            for pos, tok_idx in enumerate(word_indices):
                tok = tokens[tok_idx]
                if not pat_re.fullmatch(tok):
                    continue
                left_tok = tokens[word_indices[pos - 1]].lower() if pos > 0 else ""
                right_tok = (
                    tokens[word_indices[pos + 1]].lower() if pos + 1 < len(word_indices) else ""
                )
                if entry.context_before and left_tok not in [
                    c.lower() for c in entry.context_before
                ]:
                    continue
                if entry.context_after and right_tok not in [
                    c.lower() for c in entry.context_after
                ]:
                    continue
                tokens[tok_idx] = entry.replacement
                changed = True
            if changed:
                working = "".join(tokens)
                applied_patterns.add(entry.pattern.lower())
                if applied is not None:
                    applied.append(f"dict_ctx:{entry.pattern}")

        for entry in rules:
            if entry.context_before or entry.context_after:
                continue
            if entry.pattern.lower() in applied_patterns:
                continue
            flags = 0 if entry.rule_type == "acronym" else re.IGNORECASE
            regex = re.compile(rf"(?<!\w){re.escape(entry.pattern)}(?!\w)", flags)
            if regex.search(working):
                working = regex.sub(entry.replacement, working)
                applied_patterns.add(entry.pattern.lower())
                if applied is not None:
                    scope = "proj" if entry.project_id else "global"
                    applied.append(f"dict_{scope}:{entry.pattern}")

        return working

    def export_json(self) -> str:
        return json.dumps([e.to_dict() for e in self._entries], indent=2, ensure_ascii=False)

    @classmethod
    def import_json(cls, raw: str) -> PronunciationDictionary:
        data = json.loads(raw)
        entries = [PronunciationEntry(**item) for item in data]
        return cls(entries)

    def export_csv(self) -> str:
        buf = io.StringIO()
        fieldnames = [
            "pattern",
            "replacement",
            "rule_type",
            "language",
            "category",
            "source",
            "verification_status",
            "variants",
            "context_before",
            "context_after",
            "project_id",
            "is_enabled",
            "notes",
        ]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for e in self._entries:
            writer.writerow(
                {
                    "pattern": e.pattern,
                    "replacement": e.replacement,
                    "rule_type": e.rule_type,
                    "language": e.language,
                    "category": e.category,
                    "source": e.source,
                    "verification_status": e.verification_status,
                    "variants": "|".join(e.variants),
                    "context_before": "|".join(e.context_before),
                    "context_after": "|".join(e.context_after),
                    "project_id": e.project_id or "",
                    "is_enabled": "true" if e.is_enabled else "false",
                    "notes": e.notes or "",
                }
            )
        return buf.getvalue()

    @classmethod
    def import_csv(cls, raw: str) -> PronunciationDictionary:
        reader = csv.DictReader(io.StringIO(raw))
        entries: list[PronunciationEntry] = []
        for row in reader:
            entries.append(
                PronunciationEntry(
                    pattern=row["pattern"].strip(),
                    replacement=row["replacement"].strip(),
                    rule_type=(row.get("rule_type") or "custom").strip(),
                    language=(row.get("language") or "id-ID").strip(),
                    category=(row.get("category") or "umum").strip(),
                    source=(row.get("source") or "manual").strip(),
                    verification_status=(row.get("verification_status") or "verified").strip(),
                    variants=[v for v in (row.get("variants") or "").split("|") if v],
                    context_before=[v for v in (row.get("context_before") or "").split("|") if v],
                    context_after=[v for v in (row.get("context_after") or "").split("|") if v],
                    project_id=(row.get("project_id") or "").strip() or None,
                    is_enabled=(row.get("is_enabled") or "true").strip().lower() == "true",
                    notes=(row.get("notes") or "").strip() or None,
                )
            )
        return cls(entries)
